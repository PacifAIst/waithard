//! Two browsers together: the room, the direct connection, voice and picture.
//!
//! `link` decides what happens. `call` is the connection between the two browsers, `server` the one to the
//! handshake server, and `keys` the one to the worker that encrypts what people say. Most of it is from tailzap.
//!
//! The page gets a [`Link`] and a word for every piece of news:
//!
//! | News | What comes with it |
//! |---|---|
//! | `waiting` | this side is alone in the room |
//! | `connecting` | how far it is, 1 to 3 |
//! | `slow` | it takes longer than usual |
//! | `together` | whether this side was there first, and the digits that both can compare |
//! | `alone` | the other one has gone |
//! | `lost`, `found` | the direct connection |
//! | `there` | the answer to [`Link::ask`] |
//! | `said` | something in the channel that loses nothing |
//! | `heard` | something in the channel that is fast |
//! | `bye` | the other one has closed the page |
//! | `knock` | a third one was sent away |
//! | `over` | why it doesn't work |

mod call;
mod dom;
mod event;
mod keys;
mod link;
mod server;

use std::cell::RefCell;
use std::rc::Rc;

use js_sys::{Function, Uint8Array};
use wasm_bindgen::prelude::*;
use web_sys::{MediaStream, MediaStreamTrack};

use crate::call::Line;
use crate::event::{Event, Events};

/// The page's side of the connection to a friend.
#[wasm_bindgen]
pub struct Link {
    events: Events,
    line: Rc<RefCell<Option<Line>>>,
    theirs: MediaStream,
}

#[wasm_bindgen]
impl Link {
    /// `tell` is called with a word and what belongs to it. `turn` is the address of a relay, or empty.
    ///
    /// # Errors
    ///
    /// Fails in browsers that can't make calls.
    #[wasm_bindgen(constructor)]
    pub fn new(
        tell: Function,
        turn: &str,
        user: &str,
        password: &str,
        device: String,
    ) -> Result<Link, JsValue> {
        std::panic::set_hook(Box::new(|info| {
            web_sys::console::error_1(&info.to_string().into());
        }));
        let (events, queue) = Events::new();
        let line = Rc::new(RefCell::new(None));
        let theirs = MediaStream::new()?;
        let servers = call::servers(turn, user, password);
        let both = link::Link::new(&events, tell, &line, &theirs, servers, device)?;
        wasm_bindgen_futures::spawn_local(both.run(queue));
        Ok(Self {
            events,
            line,
            theirs,
        })
    }

    /// Goes into the room of this secret, and waits for the other one there.
    pub fn enter(&self, secret: &[u8]) {
        if let Ok(secret) = secret.try_into() {
            self.events.send(Event::Enter(secret));
        }
    }

    /// Something for the other page. It arrives, and in order.
    pub fn say(&self, message: Vec<u8>) {
        self.events.send(Event::Say(message));
    }

    /// Something for the other page that is worth nothing if it comes late. Keys, for example.
    pub fn play(&self, message: &[u8]) {
        if let Some(line) = &*self.line.borrow() {
            line.send(message);
        }
    }

    /// Changes what the other one hears.
    pub fn speak(&self, track: Option<MediaStreamTrack>) {
        self.events.send(Event::Speak(track));
    }

    /// Changes what the other one sees.
    pub fn show(&self, track: Option<MediaStreamTrack>) {
        self.events.send(Event::Show(track));
    }

    /// The other one's voice and picture.
    #[wasm_bindgen(getter)]
    pub fn theirs(&self) -> MediaStream {
        Clone::clone(&self.theirs)
    }

    /// During a match, a lost connection may come back for as long as it takes. Before and after, both start over.
    pub fn patient(&self, on: bool) {
        self.events.send(Event::Patient(on));
    }

    /// Asks the server whether the other one is still there.
    pub fn ask(&self) {
        self.events.send(Event::Ask);
    }

    /// The page closes. There is no time for anything that has to wait.
    pub fn goodbye(&self) {
        if let Some(line) = &*self.line.borrow() {
            line.goodbye();
        }
    }

    /// Leaves the room.
    pub fn leave(&self) {
        self.goodbye();
        self.events.send(Event::Leave);
    }
}

/// Bytes for a function of the page.
fn bytes(message: &[u8]) -> JsValue {
    Uint8Array::from(message).into()
}
