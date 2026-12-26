//! How two people get together and stay together. The logic is from tailzap's `app.rs`, without the page around it.

use std::cell::RefCell;
use std::rc::Rc;

use futures_channel::mpsc::UnboundedReceiver;
use futures_util::StreamExt as _;
use js_sys::{Array, Function};
use tz_crypto::LinkSecret;
use tz_wire::keys::{Order, Report};
use tz_wire::room::closed;
use wasm_bindgen::JsValue;
use web_sys::{MediaStream, MediaStreamTrack, RtcPeerConnectionState, RtcSdpType};

use crate::bytes;
use crate::call::{self, Call, Line, Own};
use crate::dom::{Result, now};
use crate::event::{Event, Events};
use crate::keys::Keys;
use crate::server::{self, Server};

/// Say that it takes long, and give up.
const SLOW_MS: f64 = 10_000.0;
const GIVE_UP_MS: f64 = 30_000.0;
/// When nothing arrives for this long, the connection is lost.
const SILENCE_MS: f64 = 2_500.0;
/// After losing it: how often to look for a new way. Outside of a match, both start over after a while.
const REROUTE_AGAIN_MS: f64 = 6_000.0;
const START_OVER_MS: f64 = 12_000.0;
/// One offer needs about this long to do its work.
const OFFER_MS: f64 = 1_500.0;
/// Someone with the link could sit in between and try until both sides show the same security code.
/// That takes about a million tries, so a few are enough for bad luck and too few for that.
const MAX_TRIES: u32 = 8;

#[allow(
    clippy::struct_excessive_bools,
    reason = "they are independent switches"
)]
pub struct Link {
    tell: Function,
    events: Events,
    servers: Array,
    keys: Keys,
    /// A random name for this tab, so that it can take back its place in the room.
    device: String,
    secret: Option<LinkSecret>,
    /// What the other one hears and sees.
    sound: Option<MediaStreamTrack>,
    picture: Option<MediaStreamTrack>,
    theirs: MediaStream,
    line: Rc<RefCell<Option<Line>>>,

    server: Option<Server>,
    /// When to connect to the server again, and how often that has failed in a row.
    server_again: Option<f64>,
    server_failed: u32,
    server_number: u32,
    /// The page wants to know whether the other one is still there.
    asked_for_them: bool,

    call: Option<Call>,
    call_number: u32,
    /// How many handshakes there were without a call.
    tries: u32,
    /// Since when both people are here, but not connected.
    connecting: Option<f64>,
    slow: bool,
    /// Since when the connection is lost, and when a new way was asked for last.
    lost: Option<f64>,
    asked: f64,
    /// When the last offer went out.
    offered: f64,
    /// Whether the browser has given up on the current way.
    failed: bool,
    has_key: bool,
    code: String,
    together: bool,
    /// What the other one has said before this side was ready. Their first words may be that fast.
    early: Vec<Vec<u8>>,
    /// A match goes on.
    patient: bool,
}

impl Link {
    pub fn new(
        events: &Events,
        tell: Function,
        line: &Rc<RefCell<Option<Line>>>,
        theirs: &MediaStream,
        servers: Array,
        device: String,
    ) -> Result<Self> {
        Ok(Self {
            keys: Keys::start(events)?,
            tell,
            events: events.clone(),
            servers,
            device,
            secret: None,
            sound: None,
            picture: None,
            theirs: Clone::clone(theirs),
            line: Rc::clone(line),
            server: None,
            server_again: None,
            server_failed: 0,
            server_number: 0,
            asked_for_them: false,
            call: None,
            call_number: 0,
            tries: 0,
            connecting: None,
            slow: false,
            lost: None,
            asked: 0.0,
            offered: 0.0,
            failed: false,
            has_key: false,
            code: String::new(),
            together: false,
            early: Vec::new(),
            patient: false,
        })
    }

    /// Takes one thing after the other out of the queue, for as long as the page is open.
    pub async fn run(mut self, mut queue: UnboundedReceiver<Event>) {
        while let Some(event) = queue.next().await {
            self.handle(event).await;
        }
    }

    async fn handle(&mut self, event: Event) {
        match event {
            Event::Enter(secret) => {
                self.leave();
                self.secret = Some(LinkSecret::from_bytes(secret));
                self.tell("waiting", &JsValue::NULL);
                self.connect();
            }
            Event::Say(message) => self.keys.order(&Order::Say(message)),
            Event::Speak(track) => {
                self.sound = track;
                if let Some(call) = &self.call {
                    call.speak(self.sound.as_ref()).await;
                }
            }
            Event::Show(track) => {
                self.picture = track;
                if let Some(call) = &self.call {
                    call.show(self.picture.as_ref()).await;
                }
            }
            Event::Patient(on) => self.patient = on,
            Event::Ask => {
                self.asked_for_them = true;
                if let Some(server) = &self.server {
                    server.ask();
                }
            }
            Event::Leave => self.leave(),
            Event::Keys(report) => self.report(report).await,
            Event::KeysBroken => self.over("nokeys"),
            Event::Server(number, news) if number == self.server_number => {
                self.server_news(news).await;
            }
            Event::Call(number, news) if number == self.call_number => self.call_news(news),
            // From a connection that is over
            Event::Server(..) | Event::Call(..) => {}
        }
    }

    fn tell(&self, what: &str, more: &JsValue) {
        if let Err(error) = self.tell.call2(&JsValue::NULL, &what.into(), more) {
            web_sys::console::error_1(&error);
        }
    }

    // ---- The server ---------------------------------------------------------------------------

    /// Connects to the handshake server.
    fn connect(&mut self) {
        let Some(secret) = &self.secret else { return };
        self.server_again = None;
        self.server_number += 1;
        let room = secret.room_id();
        self.server = Server::enter(&self.events, self.server_number, &room, &self.device).ok();
        if self.server.is_none() {
            self.server_failed += 1;
            self.server_again = Some(now() + 2_000.0);
        }
    }

    async fn server_news(&mut self, news: server::News) {
        use server::News;
        match news {
            News::Open => {
                self.server_failed = 0;
                if self.asked_for_them
                    && let Some(server) = &self.server
                {
                    server.ask();
                }
            }
            News::First | News::Second if self.has_key => {
                // The server connection is back in the middle of a call. If the call itself is
                // lost, this is the moment to look for a new way.
                self.is_there(true);
                if self.lost.is_some() {
                    self.reroute().await;
                }
            }
            News::First => self.begin(true).await,
            News::Second => self.begin(false).await,
            News::Still => self.is_there(true),
            News::Gone => {
                self.is_there(false);
                if !self.has_key && self.call.is_some() {
                    self.stop_call();
                    self.tell("waiting", &JsValue::NULL);
                }
            }
            News::Knock => self.tell("knock", &JsValue::NULL),
            News::Message(message) => self.keys.order(&Order::FromServer(message)),
            News::Closed(code) => {
                self.server = None;
                match code {
                    closed::FULL => self.over("full"),
                    closed::REPLACED => self.over("elsewhere"),
                    closed::EXPIRED if !self.has_key => self.over("expired"),
                    _ => {
                        self.server_failed += 1;
                        if self.server_failed > 4 && !self.has_key {
                            return self.over("noserver");
                        }
                        let pause = f64::from(1 << self.server_failed.min(5)) * 500.0;
                        let pause = if self.lost.is_some() { 1_000.0 } else { pause };
                        self.server_again = Some(now() + pause);
                    }
                }
            }
        }
    }

    fn is_there(&mut self, there: bool) {
        if core::mem::take(&mut self.asked_for_them) {
            self.tell("there", &there.into());
        }
    }

    // ---- The call -----------------------------------------------------------------------------

    /// Both people are here. Starts the handshake.
    async fn begin(&mut self, first: bool) {
        self.stop_call();
        self.tries += 1;
        if self.tries > MAX_TRIES {
            return self.over("blocked");
        }
        let Some(secret) = &self.secret else { return };
        self.call_number += 1;
        self.keys.order(&Order::Begin {
            first,
            secret: *secret.as_bytes(),
        });
        let call = Call::new(
            &self.events,
            self.call_number,
            first,
            &self.servers,
            &self.theirs,
            &self.tell,
            &self.line,
        );
        let mut call = match call {
            Ok(call) => call,
            Err(error) => return self.broken(&error),
        };
        if first {
            let own = Own {
                sound: self.sound.as_ref(),
                picture: self.picture.as_ref(),
            };
            match call.offer(&self.keys, own).await {
                Ok(text) => self.keys.order(&Order::Details { number: 0, text }),
                Err(error) => return self.broken(&error),
            }
        }
        self.call = Some(call);
        self.connecting = Some(now());
        self.slow = false;
        self.tell("connecting", &1.into());
    }

    async fn report(&mut self, report: Report) {
        match report {
            // This page has no files
            Report::Ready | Report::ToFiles(_) | Report::Given(_) => {}
            Report::ToServer(message) => {
                if let Some(server) = &self.server {
                    server.send(&message);
                }
            }
            Report::ToChannel(message) => {
                if let Some(call) = &self.call {
                    call.send(&message);
                }
            }
            Report::Details { number, text } => {
                let own = Own {
                    sound: self.sound.as_ref(),
                    picture: self.picture.as_ref(),
                };
                let Some(call) = &mut self.call else {
                    return;
                };
                let done = if call.first {
                    // An answer to an offer that was taken back meanwhile is of no use.
                    if number != call.number {
                        return;
                    }
                    call.accept(RtcSdpType::Answer, &text).await
                } else {
                    let answer = call.answer(&text, &self.keys, own).await;
                    answer.map(|text| self.keys.order(&Order::Details { number, text }))
                };
                if let Err(error) = done {
                    return self.broken(&error);
                }
                if !self.has_key {
                    self.tell("connecting", &2.into());
                }
            }
            Report::Address(address) => {
                if let Some(call) = &self.call {
                    call.add_address(&address).await;
                }
            }
            Report::Reroute => self.reroute().await,
            Report::NewKey { number, code } => {
                self.has_key = true;
                self.code = code;
                if number == 1 {
                    self.tell("connecting", &3.into());
                    self.start_call();
                }
            }
            Report::Said(message) if !self.together => self.early.push(message),
            Report::Said(message) => self.tell("said", &bytes(&message)),
            Report::Refused => self.over("unsafe"),
            Report::Second => self.second().await,
        }
    }

    fn call_news(&mut self, news: call::News) {
        use call::News;
        match news {
            News::Address(address) => self.keys.order(&Order::Address(address)),
            News::State(RtcPeerConnectionState::Connected) => {
                self.connecting = None;
                self.failed = false;
                self.start_call();
            }
            News::State(RtcPeerConnectionState::Failed) => self.failed = true,
            News::Open => self.start_call(),
            News::Message(message) => self.keys.order(&Order::FromChannel(message)),
            News::Closed => self.start_over(),
            News::State(_) => {}
        }
    }

    /// Both can talk as soon as there are a key, a connection and an open channel.
    fn start_call(&mut self) {
        let ready = self.call.as_ref().is_some_and(Call::is_ready);
        if self.together || !self.has_key || !ready {
            return;
        }
        self.tries = 0;
        self.together = true;
        let first = self.call.as_ref().is_some_and(|call| call.first);
        let more = Array::of2(&first.into(), &self.code.as_str().into());
        self.tell("together", &more);
        for message in core::mem::take(&mut self.early) {
            self.tell("said", &bytes(&message));
        }
    }

    /// The other one has gone, or can't be reached. If they come back, the server says so.
    fn start_over(&mut self) {
        let was_together = self.together;
        self.stop_call();
        self.tell(
            if was_together { "alone" } else { "waiting" },
            &JsValue::NULL,
        );
        if self.server.is_none() && self.server_again.is_none() {
            self.connect();
        }
    }

    /// The browser refused something that should always work. In a call there is another chance a few
    /// seconds later.
    fn broken(&mut self, error: &JsValue) {
        web_sys::console::warn_2(&"The connection could not be made:".into(), error);
        if !self.together {
            self.over("blocked");
        }
    }

    // ---- Every second -------------------------------------------------------------------------

    async fn second(&mut self) {
        let now = now();
        if self.server.as_mut().is_some_and(|server| !server.tick()) {
            self.server = None;
            self.server_again = Some(now);
        }
        if self.server_again.is_some_and(|time| now >= time) {
            self.connect();
        }
        if let (false, Some(since)) = (self.together, self.connecting) {
            if now - since > GIVE_UP_MS {
                return self.over("blocked");
            }
            if now - since > SLOW_MS && !self.slow {
                self.slow = true;
                self.tell("slow", &JsValue::NULL);
            }
            // The first try has failed. One more often helps.
            if self.failed && now - self.asked > REROUTE_AGAIN_MS {
                self.reroute().await;
            }
        }
        if self.together {
            self.watch().await;
        }
    }

    /// Notices when the call is lost, and looks for a new way.
    async fn watch(&mut self) {
        let Some(call) = &mut self.call else { return };
        let silent = call.silence().await > SILENCE_MS;
        if !silent {
            if self.lost.take().is_some() {
                self.tell("found", &JsValue::NULL);
            }
            return;
        }
        let now = now();
        if self.lost.is_none() {
            // The connection to the server is probably gone too. As soon as a new one stands, the
            // server says that both are here, and that starts the search.
            (self.lost, self.asked) = (Some(now), now);
            self.tell("lost", &JsValue::NULL);
            self.connect();
        }
        if !self.patient && self.lost.is_some_and(|since| now - since > START_OVER_MS) {
            self.start_over();
            return self.connect();
        }
        if now - self.asked > REROUTE_AGAIN_MS {
            self.reroute().await;
        }
    }

    /// Only the first side makes offers. The second side asks it to.
    async fn reroute(&mut self) {
        let Some(call) = &mut self.call else { return };
        let now = now();
        self.asked = now;
        if !call.first {
            return self.keys.order(&Order::Reroute);
        }
        // Both sides may ask at the same time.
        if now - self.offered < OFFER_MS {
            return;
        }
        self.offered = now;
        match call.reroute().await {
            Ok(text) => self.keys.order(&Order::Details {
                number: call.number,
                text,
            }),
            Err(error) => web_sys::console::warn_1(&error),
        }
    }

    // ---- The end ------------------------------------------------------------------------------

    fn stop_call(&mut self) {
        self.call = None;
        // The next one brings its own tracks
        for track in self.theirs.get_tracks().iter() {
            self.theirs.remove_track(&track.into());
        }
        self.keys.order(&Order::End);
        self.has_key = false;
        self.together = false;
        self.early.clear();
        self.connecting = None;
        self.lost = None;
        self.asked = 0.0;
        self.failed = false;
    }

    /// Ends everything: the call and the server connection.
    fn leave(&mut self) {
        self.stop_call();
        self.secret = None;
        self.server = None;
        self.server_again = None;
        self.server_failed = 0;
        self.server_number += 1;
        self.asked_for_them = false;
        self.patient = false;
        self.tries = 0;
    }

    fn over(&mut self, reason: &str) {
        self.leave();
        self.tell("over", &reason.into());
    }
}
