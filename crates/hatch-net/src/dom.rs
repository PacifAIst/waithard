//! Small helpers, from tailzap.

use js_sys::{Function, Promise};
use wasm_bindgen::prelude::*;
use wasm_bindgen_futures::JsFuture;
use web_sys::{EventTarget, Window};

/// Whatever a browser function may throw.
pub type Result<T = (), E = JsValue> = std::result::Result<T, E>;

pub fn window() -> Window {
    web_sys::window().expect("a page has a window")
}

/// Listens to something until this is dropped.
pub struct Listener {
    target: EventTarget,
    name: &'static str,
    work: Closure<dyn Fn(JsValue)>,
}

impl Listener {
    pub fn new(target: &EventTarget, name: &'static str, work: impl Fn(JsValue) + 'static) -> Self {
        let listener = Self {
            target: target.clone(),
            name,
            work: Closure::<dyn Fn(JsValue)>::new(work),
        };
        let _ = target.add_event_listener_with_callback(name, listener.function());
        listener
    }

    /// Goes on listening for as long as the page is open.
    pub fn forever(self) {
        std::mem::forget(self);
    }

    fn function(&self) -> &Function {
        self.work.as_ref().unchecked_ref()
    }
}

impl Drop for Listener {
    fn drop(&mut self) {
        let _ = self
            .target
            .remove_event_listener_with_callback(self.name, self.function());
    }
}

/// Waits for a browser function to finish.
pub async fn wait(promise: Promise) -> Result<JsValue> {
    JsFuture::from(promise).await
}

/// Milliseconds since the page was opened. Never goes back.
pub fn now() -> f64 {
    window().performance().map_or(0.0, |clock| clock.now())
}
