//! What the parts of the connection say to each other. Copied from tailzap, without the parts about films, files,
//! faces and voices.
//!
//! - [`room`]: the page and the handshake server.
//! - [`keys`]: the page and the worker that holds the keys.
//! - [`bytes`]: how messages become bytes.

pub mod bytes;
pub mod keys;
pub mod room;
