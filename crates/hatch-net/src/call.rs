//! The direct connection between the two browsers, from tailzap. New is a second channel for the keys of the game.

use std::cell::RefCell;
use std::rc::Rc;

use js_sys::{Array, ArrayBuffer, Function, Map, Reflect, Uint8Array};
use wasm_bindgen::prelude::*;
use web_sys::{
    MediaStream, MediaStreamTrack, MessageEvent, RtcBundlePolicy, RtcConfiguration, RtcDataChannel,
    RtcDataChannelInit, RtcDataChannelState, RtcDataChannelType, RtcIceCandidateInit, RtcIceServer,
    RtcOfferOptions, RtcPeerConnection, RtcPeerConnectionIceEvent, RtcPeerConnectionState,
    RtcRtpReceiver, RtcRtpSender, RtcRtpTransceiver, RtcRtpTransceiverDirection,
    RtcRtpTransceiverInit, RtcSdpType, RtcSessionDescriptionInit, RtcSignalingState, RtcTrackEvent,
};

use crate::dom::{Listener, Result, now, wait};
use crate::event::{Event, Events};
use crate::keys::Keys;

pub enum News {
    /// One more address where this browser can be reached.
    Address(String),
    /// The connection was made or lost.
    State(RtcPeerConnectionState),
    /// The channel for messages is open.
    Open,
    /// A message from the channel. Still sealed.
    Message(Vec<u8>),
    /// The other side has closed the connection.
    Closed,
}

/// Tells the browser its own public address.
const STUN: &str = "stun:stun.cloudflare.com:3478";
/// One byte alone means that the other page is closing.
const BYE: [u8; 1] = [0];

/// Who helps to find a way. `turn` is a relay that passes everything on where there is no direct way.
pub fn servers(turn: &str, user: &str, password: &str) -> Array {
    let stun = RtcIceServer::new();
    stun.set_urls(&STUN.into());
    let all = Array::of1(&stun);
    if !turn.is_empty() {
        let relay = RtcIceServer::new();
        relay.set_urls(&turn.into());
        relay.set_username(user);
        relay.set_credential(password);
        all.push(&relay);
    }
    all
}

/// The way for keys. It may lose something, but never holds up what comes after it. What goes through here has the
/// browser's own encryption only: the way through the worker would cost up to two pictures of time.
pub struct Line {
    connection: RtcPeerConnection,
    fast: RtcDataChannel,
}

impl Line {
    pub fn send(&self, message: &[u8]) {
        if self.fast.ready_state() == RtcDataChannelState::Open {
            let _ = self.fast.send_with_u8_array(message);
        }
    }

    /// Says goodbye while the page is closing. Nothing here may have to wait.
    pub fn goodbye(&self) {
        for _ in 0..3 {
            self.send(&BYE);
        }
        self.connection.close();
    }
}

/// The connection of one call. Closes when dropped.
pub struct Call {
    /// Whether this side makes the offers.
    pub first: bool,
    /// The number of the last offer.
    pub number: u32,
    connection: RtcPeerConnection,
    channel: RtcDataChannel,
    fast: RtcDataChannel,
    line: Rc<RefCell<Option<Line>>>,
    sound: Option<RtcRtpSender>,
    picture: Option<RtcRtpSender>,
    /// How many bytes have arrived, and when the last ones did.
    received: f64,
    heard: f64,
    listeners: Vec<Listener>,
}

impl Call {
    /// Prepares a connection. `number` comes back with every piece of news. What comes through the fast channel goes
    /// straight to `tell`, and what the page sends there goes through `line`.
    pub fn new(
        events: &Events,
        number: u32,
        first: bool,
        servers: &Array,
        theirs: &MediaStream,
        tell: &Function,
        line: &Rc<RefCell<Option<Line>>>,
    ) -> Result<Self> {
        let config = RtcConfiguration::new();
        // Chromium up to version 158 lets frames pass around the encryption, and never says so, if it isn't
        // there from the first moment on. With this, no frame moves at all without it. Other browsers ignore
        // the word.
        Reflect::set(&config, &"encodedInsertableStreams".into(), &JsValue::TRUE)?;
        config.set_ice_servers(servers);
        // One port for everything. That connects faster, and routers have less to get wrong.
        config.set_bundle_policy(RtcBundlePolicy::MaxBundle);
        let connection = RtcPeerConnection::new_with_configuration(&config)?;
        // Both sides open the same channels, so nobody has to announce them.
        let open = |id, name, fast: bool| {
            let init = RtcDataChannelInit::new();
            init.set_negotiated(true);
            init.set_id(id);
            if fast {
                init.set_ordered(false);
                init.set_max_retransmits(0);
            }
            let channel = connection.create_data_channel_with_data_channel_dict(name, &init);
            channel.set_binary_type(RtcDataChannelType::Arraybuffer);
            channel
        };
        let (channel, fast) = (open(0, "said", false), open(1, "keys", true));
        let listeners = listen(events, number, &connection, [&channel, &fast], theirs, tell);
        line.replace(Some(Line {
            connection: Clone::clone(&connection),
            fast: Clone::clone(&fast),
        }));
        Ok(Self {
            first,
            number: 0,
            connection,
            channel,
            fast,
            line: Rc::clone(line),
            sound: None,
            picture: None,
            received: 0.0,
            heard: now(),
            listeners,
        })
    }

    /// First side: offers a connection. Returns the details for the other browser.
    pub async fn offer(&mut self, keys: &Keys, own: Own<'_>) -> Result<String> {
        let init = RtcRtpTransceiverInit::new();
        init.set_direction(RtcRtpTransceiverDirection::Sendrecv);
        let add = |kind| {
            self.connection
                .add_transceiver_with_str_and_init(kind, &init)
        };
        self.fill(&[add("audio"), add("video")], keys, own).await?;
        self.describe(&RtcOfferOptions::new()).await
    }

    /// Second side: takes an offer. Returns the details for the other browser.
    pub async fn answer(&mut self, offer: &str, keys: &Keys, own: Own<'_>) -> Result<String> {
        self.accept(RtcSdpType::Offer, offer).await?;
        if self.picture.is_none() {
            let lines = self.connection.get_transceivers();
            let lines: Vec<_> = lines.iter().map(JsCast::unchecked_into).collect();
            self.fill(&lines, keys, own).await?;
        }
        let answer = wait(self.connection.create_answer()).await?;
        self.keep(&answer.unchecked_into()).await
    }

    /// Takes the other browser's details.
    pub async fn accept(&self, kind: RtcSdpType, details: &str) -> Result {
        let description = RtcSessionDescriptionInit::new(kind);
        description.set_sdp(&quiet(details));
        wait(self.connection.set_remote_description(&description))
            .await
            .map(drop)
    }

    /// First side: looks for a new way after the connection was lost. Returns new details. An
    /// offer that the other side has not answered is taken back, because it may never arrive.
    pub async fn reroute(&mut self) -> Result<String> {
        if self.connection.signaling_state() == RtcSignalingState::HaveLocalOffer {
            let back = RtcSessionDescriptionInit::new(RtcSdpType::Rollback);
            wait(self.connection.set_local_description(&back)).await?;
        }
        self.number += 1;
        let options = RtcOfferOptions::new();
        options.set_ice_restart(true);
        self.describe(&options).await
    }

    async fn describe(&self, options: &RtcOfferOptions) -> Result<String> {
        let offer = wait(self.connection.create_offer_with_rtc_offer_options(options)).await?;
        self.keep(&offer.unchecked_into()).await
    }

    async fn keep(&self, own: &RtcSessionDescriptionInit) -> Result<String> {
        wait(self.connection.set_local_description(own)).await?;
        let details = self
            .connection
            .local_description()
            .ok_or("no connection details")?;
        Ok(details.sdp())
    }

    /// Puts sound and picture on the lines of the call, through the encryption.
    async fn fill(&mut self, lines: &[RtcRtpTransceiver], keys: &Keys, own: Own<'_>) -> Result {
        // First of all, on every line, and without waiting for anything in between: so no frame ever takes
        // another way.
        for line in lines {
            lock(line, keys)?;
        }
        for line in lines {
            line.set_direction(RtcRtpTransceiverDirection::Sendrecv);
            let sender = line.sender();
            let track = if line.receiver().track().kind() == "video" {
                prefer_formats(line);
                self.picture = Some(sender.clone());
                own.picture
            } else {
                self.sound = Some(sender.clone());
                own.sound
            };
            // The browser keeps lips and voice together if both belong to one stream.
            if let Ok(set) = Reflect::get(&sender, &"setStreams".into())
                && let Some(set) = set.dyn_ref::<Function>()
            {
                OWN_STREAM.with(|stream| set.call1(&sender, stream))?;
            }
            wait(sender.replace_track(track)).await?;
        }
        Ok(())
    }

    /// Changes the picture that the other person sees.
    pub async fn show(&self, track: Option<&MediaStreamTrack>) {
        if let Some(sender) = &self.picture {
            let _ = wait(sender.replace_track(track)).await;
            // It is a small picture, and the keys of the game come first
            if track.is_some()
                && let Err(error) = modest(sender).await
            {
                web_sys::console::warn_1(&error);
            }
        }
    }

    /// Changes the sound that the other person hears.
    pub async fn speak(&self, track: Option<&MediaStreamTrack>) {
        if let Some(sender) = &self.sound {
            let _ = wait(sender.replace_track(track)).await;
        }
    }

    /// One more address where the other browser can be reached.
    pub async fn add_address(&self, address: &str) {
        let Ok(address) = js_sys::JSON::parse(address) else {
            return;
        };
        let address: RtcIceCandidateInit = address.unchecked_into();
        let added = self
            .connection
            .add_ice_candidate_with_opt_rtc_ice_candidate_init(Some(&address));
        let _ = wait(added).await;
    }

    /// Sends a sealed message.
    pub fn send(&self, message: &[u8]) {
        if self.channel.ready_state() == RtcDataChannelState::Open {
            let _ = self.channel.send_with_u8_array(message);
        }
    }

    /// Whether both sides can send something now.
    pub fn is_ready(&self) -> bool {
        self.connection.connection_state() == RtcPeerConnectionState::Connected
            && self.channel.ready_state() == RtcDataChannelState::Open
    }

    /// For how long nothing at all has arrived, in milliseconds. Browsers send something every
    /// second or so, even if both people are quiet and in the dark.
    pub async fn silence(&mut self) -> f64 {
        let entries = self.stats().await.unwrap_or_default();
        let counts = entries.iter().filter_map(|entry| {
            let counts = matches!(
                text(entry, "type")?.as_str(),
                "transport" | "candidate-pair"
            );
            let count = amount(entry, "bytesReceived")?;
            counts.then_some(count)
        });
        let received: f64 = counts.sum();
        // It can go down too, when the browser forgets an old way.
        if received.total_cmp(&self.received).is_ne() {
            self.received = received;
            self.heard = now();
        }
        now() - self.heard
    }

    async fn stats(&self) -> Option<Vec<JsValue>> {
        let report: Map = wait(self.connection.get_stats())
            .await
            .ok()?
            .unchecked_into();
        report.values().into_iter().collect::<Result<_>>().ok()
    }
}

/// How many bits per second the picture of a face may need.
const PICTURE_BITS: u32 = 320_000;

/// Tells the browser how much it may send.
async fn modest(sender: &RtcRtpSender) -> Result {
    let ask = |name: &str| -> Result<Function> {
        Ok(Reflect::get(sender, &name.into())?.unchecked_into())
    };
    let how = ask("getParameters")?.call0(sender)?;
    let ways = Array::from(&Reflect::get(&how, &"encodings".into())?);
    for way in ways.iter() {
        Reflect::set(&way, &"maxBitrate".into(), &PICTURE_BITS.into())?;
    }
    let done = ask("setParameters")?.call1(sender, &how)?;
    wait(done.unchecked_into()).await.map(drop)
}

/// The sound and the picture that this side sends when the call starts.
#[derive(Clone, Copy)]
pub struct Own<'a> {
    pub sound: Option<&'a MediaStreamTrack>,
    pub picture: Option<&'a MediaStreamTrack>,
}

/// Makes the sound tell nothing to people who watch the packets go by, although they can't open them.
///
/// Normally, a loud moment gives larger packets than a quiet one, and a number outside of the
/// encryption says how loud it is. Whole phrases have been guessed from that. So all packets get the
/// same size, and that number is left out. A browser sends what the other side asks for, so both
/// sides change what they have received before they use it.
fn quiet(details: &str) -> String {
    let opus = details.lines().find_map(|line| {
        let (number, name) = line.strip_prefix("a=rtpmap:")?.split_once(' ')?;
        name.starts_with("opus/").then_some(number)
    });
    let opus = opus.map(|number| format!("a=fmtp:{number} "));
    let mut out = String::with_capacity(details.len() + 8);
    for line in details.lines() {
        if line.starts_with("a=extmap:") && line.ends_with("ssrc-audio-level") {
            continue;
        }
        out += line;
        let is_opus = opus
            .as_ref()
            .is_some_and(|start| line.starts_with(start.as_str()));
        if is_opus && !line.contains("cbr=1") {
            out += ";cbr=1";
        }
        out += "\r\n";
    }
    out
}

/// One value of a report, if it is a number.
fn amount(entry: &JsValue, name: &str) -> Option<f64> {
    Reflect::get(entry, &name.into()).ok()?.as_f64()
}

/// One value of a report, if it is text.
fn text(entry: &JsValue, name: &str) -> Option<String> {
    Reflect::get(entry, &name.into()).ok()?.as_string()
}

impl Drop for Call {
    fn drop(&mut self) {
        self.listeners.clear();
        self.line.take();
        self.fast.close();
        self.channel.close();
        self.connection.close();
    }
}

thread_local! {
    /// Only its name matters: both tracks of this side carry it.
    static OWN_STREAM: MediaStream = MediaStream::new().expect("browsers with video have streams");
}

fn listen(
    events: &Events,
    number: u32,
    connection: &RtcPeerConnection,
    [channel, fast]: [&RtcDataChannel; 2],
    theirs: &MediaStream,
    page: &Function,
) -> Vec<Listener> {
    let tell = || {
        let events = events.clone();
        move |news| events.send(Event::Call(number, news))
    };
    let (address, state, open, message, closed, bye) =
        (tell(), tell(), tell(), tell(), tell(), tell());
    let bytes = |event: JsValue| {
        let data = event.unchecked_into::<MessageEvent>().data();
        data.dyn_into::<ArrayBuffer>()
            .map(|bytes| Uint8Array::new(&bytes))
    };
    let page = Clone::clone(page);
    // Streams have a function of their own called `clone`, which makes a new stream. Not this one.
    let (this, theirs) = (connection.clone(), Clone::clone(theirs));
    vec![
        Listener::new(connection, "icecandidate", move |event| {
            let found = event
                .unchecked_into::<RtcPeerConnectionIceEvent>()
                .candidate();
            if let Some(text) = found.and_then(|found| js_sys::JSON::stringify(&found).ok()) {
                address(News::Address(text.into()));
            }
        }),
        Listener::new(connection, "connectionstatechange", move |_| {
            state(News::State(this.connection_state()));
        }),
        Listener::new(connection, "track", move |event| {
            theirs.add_track(&event.unchecked_into::<RtcTrackEvent>().track());
        }),
        Listener::new(channel, "open", move |_| open(News::Open)),
        Listener::new(channel, "message", move |event| {
            if let Ok(bytes) = bytes(event) {
                message(News::Message(bytes.to_vec()));
            }
        }),
        Listener::new(channel, "close", move |_| closed(News::Closed)),
        Listener::new(fast, "message", move |event| {
            if let Ok(bytes) = bytes(event) {
                let leaves = bytes.length() == 1;
                let word = if leaves { "bye" } else { "heard" };
                let _ = page.call2(&JsValue::NULL, &word.into(), &bytes);
                if leaves {
                    // Browsers may report the end of the connection much later. Whoever comes back must not wait
                    // for that
                    bye(News::Closed);
                }
            }
        }),
    ]
}

/// Sends both directions of a line through the encryption.
fn lock(line: &RtcRtpTransceiver, keys: &Keys) -> Result {
    let (sender, receiver) = (line.sender(), line.receiver());
    let kind = receiver.track().kind();
    let [out, into] = ["out", "in"].map(|way| keys.transform(&format!("{kind} {way}")));
    sender.set_transform_opt_rtc_rtp_script_transform(Some(&out?));
    receiver.set_transform_opt_rtc_rtp_script_transform(Some(&into?));
    Ok(())
}

/// VP9 first, because every byte of it can be encrypted. VP8 if one side doesn't know VP9. Other
/// formats would break when they are encrypted.
fn prefer_formats(line: &RtcRtpTransceiver) {
    let Some(known) = RtcRtpReceiver::get_capabilities("video") else {
        return;
    };
    let Ok(known) = Reflect::get(&known, &"codecs".into()) else {
        return;
    };
    let known = Array::from(&known);
    let formats = Array::new();
    for name in ["video/VP9", "video/VP8", "video/rtx"] {
        for format in known.iter() {
            let kind = text(&format, "mimeType").unwrap_or_default();
            let options = text(&format, "sdpFmtpLine").unwrap_or_default();
            // Profile 0 of VP9 is the one that every browser knows.
            let special = options.contains("profile-id=") && !options.contains("profile-id=0");
            if kind.eq_ignore_ascii_case(name) && !special {
                formats.push(&format);
            }
        }
    }
    line.set_codec_preferences(&formats);
}

#[cfg(test)]
mod tests {
    use super::quiet;

    #[test]
    fn sound_packets_tell_nothing() {
        let details = "v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111 63\r\n\
            a=extmap:1 urn:ietf:params:rtp-hdrext:ssrc-audio-level\r\n\
            a=extmap:2 http://www.webrtc.org/experiments/rtp-hdrext/abs-send-time\r\n\
            a=rtpmap:111 opus/48000/2\r\na=fmtp:111 minptime=10;useinbandfec=1\r\n\
            a=rtpmap:63 red/48000/2\r\na=fmtp:63 111/111\r\n";
        let quiet_details = quiet(details);
        assert!(!quiet_details.contains("audio-level"));
        assert!(quiet_details.contains("abs-send-time\r\n"));
        assert!(quiet_details.contains("a=fmtp:111 minptime=10;useinbandfec=1;cbr=1\r\n"));
        assert!(quiet_details.contains("a=fmtp:63 111/111\r\n"));
        assert_eq!(quiet(&quiet_details), quiet_details, "twice is once");
        assert_eq!(quiet("v=0\r\n"), "v=0\r\n");
    }
}
