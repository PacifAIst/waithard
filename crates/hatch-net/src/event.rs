//! Everything that can happen, in one queue.
//!
//! The page, the server, the keys and the call all put their news here, and one loop takes them out in order. So
//! two things never happen at the same time.

use futures_channel::mpsc::{UnboundedReceiver, UnboundedSender, unbounded};
use tz_wire::keys::Report;
use web_sys::MediaStreamTrack;

use crate::{call, server};

pub enum Event {
    /// The page wants to go into the room of this secret.
    Enter([u8; 32]),
    /// Something for the other page.
    Say(Vec<u8>),
    /// The own voice has changed.
    Speak(Option<MediaStreamTrack>),
    /// The own picture has changed.
    Show(Option<MediaStreamTrack>),
    /// A match has begun or ended.
    Patient(bool),
    /// Is the other one still there?
    Ask,
    /// The page leaves the room.
    Leave,

    /// From the worker that holds the keys.
    Keys(Report),
    /// The worker that holds the keys has crashed or did not load.
    KeysBroken,
    /// From the server connection with this number.
    Server(u32, server::News),
    /// From the call with this number.
    Call(u32, call::News),
}

/// Puts news into the queue.
#[derive(Clone)]
pub struct Events(UnboundedSender<Event>);

impl Events {
    pub fn new() -> (Self, UnboundedReceiver<Event>) {
        let (sender, receiver) = unbounded();
        (Self(sender), receiver)
    }

    pub fn send(&self, event: Event) {
        let _ = self.0.unbounded_send(event);
    }
}
