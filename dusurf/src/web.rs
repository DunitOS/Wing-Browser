use crate::{
    frame::{self, HEIGHT, WIDTH},
    model::Browser,
};
use alloc::{format, string::String, vec, vec::Vec};
use dunit::{
    browser::{BrowserClient, FetchOutcome, FetchRequest, Header, Method, ResourceIntent},
    time::Duration,
};

#[derive(Default)]
pub struct Web {
    pub url: String,
    pixels: Vec<u8>,
    id: Option<u32>,
    pub pending: Option<String>,
    pub top: i32,
    pub size: (i32, i32),
    pub failed: bool,
}

impl Web {
    pub fn click(&mut self, x: i32, y: i32) -> bool {
        let (w, h) = self.size;
        if self.pixels.is_empty() || x < 0 || x >= w || y < self.top || y >= h {
            return false;
        }
        self.pending = Some(format!(
            "click {} {}",
            x * WIDTH as i32 / w,
            (y - self.top) * HEIGHT as i32 / (h - self.top)
        ));
        true
    }
    pub fn draw(&self, dst: &mut [u32]) -> bool {
        if self.pixels.is_empty() {
            return false;
        }
        let (w, h) = self.size;
        for y in self.top..h {
            let row = (y - self.top) as usize * HEIGHT / (h - self.top) as usize * WIDTH;
            let out = &mut dst[(y * w) as usize..((y + 1) * w) as usize];
            for (x, p) in out.iter_mut().enumerate() {
                let k = 4 * (row + x * WIDTH / w as usize);
                *p = u32::from_le_bytes([
                    self.pixels[k],
                    self.pixels[k + 1],
                    self.pixels[k + 2],
                    255,
                ])
            }
        }
        true
    }
    pub fn update(&mut self, b: &mut Browser, poll: bool) -> bool {
        let url = b.tab().url();
        let change = self.url != url;
        if !change && self.pending.is_none() && !(poll && self.id.is_some()) {
            return false;
        }
        if change {
            self.url = String::from(url);
            self.pixels.clear();
            self.failed = false;
            self.pending = None;
            self.id = None;
        }
        if url.is_empty() {
            return change;
        }
        let cmd = self.pending.take().unwrap_or_else(|| {
            if change {
                format!("open {url}")
            } else {
                format!("poll {}", self.id.unwrap_or(0))
            }
        });
        let request = FetchRequest {
            method: Method::Post,
            intent: ResourceIntent::Document,
            bypass_cache: true,
            url: "http://10.0.2.2:19761/view".into(),
            headers: vec![Header {
                name: "Content-Type".into(),
                value: "application/x-dusurf".into(),
            }],
            body: cmd.into_bytes(),
        };
        let mut client = BrowserClient::new();
        let result = client.fetch(&request, Duration::from_secs(6));
        let reply = match result {
            Ok(FetchOutcome::Ok(r)) if r.payload.status == 200 => {
                frame::decode(&r.payload.body, self.id)
            }
            Ok(FetchOutcome::Remote(e)) => {
                let _ = dunit::println!("dusurf: browser-netd {}", e);
                None
            }
            _ => None,
        };
        let Some(mut page) = reply else {
            self.failed = true;
            self.id = None;
            self.pixels.clear();
            let _ = dunit::println!("dusurf: WPE frame unavailable");
            return true;
        };
        self.failed = false;
        self.id = Some(page.id);
        let mut changed = false;
        if page.url != self.url {
            self.url = page.url.clone();
            b.open(page.url);
            changed = true;
        }
        if b.tab().page_title != page.title {
            b.tabs[b.current].page_title = page.title;
            changed = true
        }
        if let Some(px) = page.pixels.take() {
            if change {
                let _ = dunit::println!("dusurf: WPE frame {}x{}", WIDTH, HEIGHT);
            }
            self.pixels = px;
            changed = true;
        }
        changed
    }
}
