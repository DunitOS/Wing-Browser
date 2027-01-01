use alloc::{string::String, vec, vec::Vec};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, PartialEq, Eq, Debug, Serialize, Deserialize)]
pub enum Tool {
    Back,
    Forward,
    Reload,
    Address,
    Star,
    Sidebar,
    Home,
    Bookmarks,
    History,
    Night,
}
use Tool::*;
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum ThemeMode {
    System,
    Dark,
    Light,
}

// Accept the original dark = true/false format on upgrade.
fn read_mode<'de, D: serde::Deserializer<'de>>(d: D) -> Result<ThemeMode, D::Error> {
    #[derive(Deserialize)]
    #[serde(untagged)]
    enum Value {
        Legacy(bool),
        Mode(ThemeMode),
    }
    Ok(match Value::deserialize(d)? {
        Value::Legacy(true) => ThemeMode::Dark,
        Value::Legacy(false) => ThemeMode::Light,
        Value::Mode(mode) => mode,
    })
}

#[derive(Clone, Serialize, Deserialize, PartialEq, Debug)]
#[serde(deny_unknown_fields)]
pub struct Settings {
    #[serde(alias = "dark", deserialize_with = "read_mode")]
    pub theme: ThemeMode,
    pub glass: u8,
    pub right: bool,
    pub compact: bool,
    pub wordmark: bool,
    pub search: bool,
    pub quick_access: bool,
    pub tabs: bool,
    pub sidebar: bool,
    pub toolbar: Vec<Tool>,
    pub rail: Vec<Tool>,
    #[serde(default)]
    pub shortcuts: Vec<String>,
    #[serde(default)]
    pub bookmarks: Vec<String>,
}
pub const DEFAULTS: &str = include_str!("../assets/default.toml");
impl Settings {
    pub fn parse(text: &str) -> Option<Self> {
        // Old profiles may contain only the retired native settings entry.
        // Discard those known fields without weakening validation of other input.
        let mut table: toml::Table = toml::from_str(text).ok()?;
        if let Some(value) = table.remove("customize") {
            if !value.is_bool() {
                return None;
            }
        }
        for field in ["toolbar", "rail"] {
            if let Some(values) = table.get_mut(field).and_then(toml::Value::as_array_mut) {
                values.retain(|v| v.as_str() != Some("Settings"));
            }
        }
        let s: Self = table.try_into().ok()?;
        if s.glass > 100
            || s.rail.contains(&Address)
            || s.rail.len() > 6
            || s.shortcuts.len() > 4
            || s.bookmarks.len() > 32
            || s.bookmarks
                .iter()
                .chain(&s.shortcuts)
                .any(|x| x.trim().is_empty() || x.len() > 512 || x.chars().any(char::is_control))
        {
            return None;
        }
        for list in [&s.rail, &s.toolbar] {
            if list.iter().enumerate().any(|(i, t)| list[..i].contains(t)) {
                return None;
            }
        }
        Some(s)
    }
}
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Panel {
    Bookmarks,
    History,
    Add,
    Tabs,
}
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Action {
    Idle,
    Tool(Tool),
    New,
    Close(usize),
    Select(usize),
    Panel(Panel),
    Dismiss,
    Search,
    Go,
    Pin(usize),
    RemovePin(usize),
    Visit(usize),
    Remove(usize),
    Clear,
    Scroll(i32),
}
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Focus {
    Address,
    Search,
    Pin,
}
const MAX_ADDRESS_BYTES: usize = 512;

// Classify a bare address before a scheme: example.org:443 and localhost:80
// are hosts with ports, not URI schemes. Leave URL parsing itself to WebKit.
fn bare_web_host(authority: &str) -> bool {
    let valid_port = |s: &str| {
        !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()) && s.parse::<u16>().is_ok()
    };
    if let Some(rest) = authority.strip_prefix('[') {
        return rest.split_once(']').is_some_and(|(address, suffix)| {
            address.parse::<core::net::Ipv6Addr>().is_ok()
                && (suffix.is_empty() || suffix.strip_prefix(':').is_some_and(valid_port))
        });
    }
    let (host, port) = authority.split_once(':').unwrap_or((authority, ""));
    (host.contains('.') || host.eq_ignore_ascii_case("localhost"))
        && (host.len() == authority.len() || valid_port(port))
}

fn resolve_address(input: &str) -> Result<String, &'static str> {
    const INVALID: &str = "Enter an HTTP or HTTPS address";
    const TOO_LONG: &str = "Address too long";
    const SEARCH: &str = "https://duckduckgo.com/?q=";
    if input.len() > MAX_ADDRESS_BYTES {
        return Err(TOO_LONG);
    }
    let no_space = !input.chars().any(|c| c.is_whitespace() || c.is_control());
    let authority = |s: &str| s.find(['/', '?', '#']).unwrap_or(s.len());
    let bare = bare_web_host(&input[..authority(input)]);
    let web_url = |prefix: &str, tail: &str| {
        if prefix.len() + tail.len() > MAX_ADDRESS_BYTES {
            return Err(TOO_LONG);
        }
        let mut url = String::with_capacity(prefix.len() + tail.len());
        url.push_str(prefix);
        url.push_str(tail);
        Ok(url)
    };
    if let Some((scheme, rest)) = input.split_once(':') {
        let is_scheme = scheme.as_bytes().first().is_some_and(u8::is_ascii_alphabetic)
            && scheme.bytes().all(|c| c.is_ascii_alphanumeric() || matches!(c, b'+' | b'-' | b'.'));
        if is_scheme && !bare {
            let prefix = if scheme.eq_ignore_ascii_case("http") {
                "http://"
            } else if scheme.eq_ignore_ascii_case("https") {
                "https://"
            } else {
                // An unsupported URI is not a request to send its text to search.
                return Err(INVALID);
            };
            let tail = rest.strip_prefix("//").ok_or(INVALID)?;
            if !no_space || authority(tail) == 0 {
                return Err(INVALID);
            }
            return web_url(prefix, tail);
        }
    }
    if bare && no_space {
        return web_url("https://", input);
    }
    let encoded = input.bytes().map(|b| if b.is_ascii_alphanumeric() { 1 } else { 3 }).sum::<usize>();
    if SEARCH.len() + encoded > MAX_ADDRESS_BYTES {
        return Err(TOO_LONG);
    }
    const HEX: &[u8; 16] = b"0123456789ABCDEF";
    let mut url = String::with_capacity(SEARCH.len() + encoded);
    url.push_str(SEARCH);
    for b in input.bytes() {
        if b.is_ascii_alphanumeric() {
            url.push(b as char);
        } else {
            url.push('%');
            url.push(HEX[(b >> 4) as usize] as char);
            url.push(HEX[(b & 15) as usize] as char);
        }
    }
    Ok(url)
}
#[derive(Default)]
pub struct Tab {
    pub page_title: String,
    entries: Vec<String>,
    cursor: usize,
}
impl Tab {
    pub fn url(&self) -> &str {
        self.entries
            .get(self.cursor)
            .map(String::as_str)
            .unwrap_or("")
    }
    pub fn title(&self) -> &str {
        if !self.page_title.is_empty() {
            &self.page_title
        } else if self.url().is_empty() {
            "New Tab"
        } else {
            self.url()
        }
    }
    fn visit(&mut self, url: String) {
        if self.url() == url {
            return;
        }
        if self.entries.is_empty() {
            self.entries.push(String::new())
        }
        self.entries.truncate(self.cursor + 1);
        self.entries.push(url);
        if self.entries.len() > 64 {
            self.entries.remove(0);
        }
        self.cursor = self.entries.len() - 1;
    }
    pub fn enabled(&self, t: Tool) -> bool {
        match t {
            Back => self.cursor > 0,
            Forward => self.cursor + 1 < self.entries.len(),
            Star => !self.url().is_empty(),
            _ => true,
        }
    }
}
pub struct Browser {
    pub settings: Settings,
    pub tabs: Vec<Tab>,
    pub current: usize,
    pub history: Vec<String>,
    pub panel: Option<Panel>,
    pub focus: Option<Focus>,
    pub text: String,
    pub caret: usize,
    pub select_all: bool,
    pub offset: usize,
    pub hover: Action,
    pub message: &'static str,
    pub dirty: bool,
}
impl Browser {
    pub fn new(settings: Settings) -> Self {
        Self {
            settings,
            tabs: vec![Tab::default()],
            current: 0,
            history: Vec::new(),
            panel: None,
            focus: None,
            text: String::new(),
            caret: 0,
            select_all: false,
            offset: 0,
            hover: Action::Idle,
            message: "",
            dirty: false,
        }
    }
    pub fn tab(&self) -> &Tab {
        &self.tabs[self.current]
    }
    pub fn open(&mut self, url: String) {
        if !url.is_empty() {
            self.history.retain(|v| *v != url);
            self.history.insert(0, url.clone());
            self.history.truncate(128);
        }
        self.tabs[self.current].page_title.clear();
        self.tabs[self.current].visit(url);
        self.dismiss()
    }
    pub fn dismiss(&mut self) {
        self.panel = None;
        self.focus = None;
        self.offset = 0;
        self.message = "";
        self.select_all = false;
    }
    fn edit(&mut self, f: Focus) {
        self.dismiss();
        self.focus = Some(f);
        self.text.clear();
        if f == Focus::Pin {
            self.panel = Some(Panel::Add)
        }
        if f == Focus::Address {
            self.text = self.tab().url().into();
            self.select_all = true
        }
        self.caret = self.text.len();
    }
    pub fn input(&mut self, code: i32, c: u32) {
        if self.focus.is_none() {
            return;
        }
        let s = &mut self.text;
        if matches!(code, 0x4b | 0x4d | 0x47 | 0x4f) {
            self.caret = match code {
                0x47 => 0,
                0x4f => s.len(),
                0x4b => s[..self.caret]
                    .char_indices()
                    .next_back()
                    .map(|(i, _)| i)
                    .unwrap_or(0),
                _ => {
                    self.caret
                        + s[self.caret..]
                            .chars()
                            .next()
                            .map(char::len_utf8)
                            .unwrap_or(0)
                }
            };
            self.select_all = false;
            return;
        }
        let ch = char::from_u32(c).filter(|v| !v.is_control());
        if !matches!(code, 0xe | 0x53) && ch.is_none() {
            return;
        }
        if self.select_all {
            s.clear();
            self.caret = 0;
            self.select_all = false;
        }
        match code {
            0xe => {
                if let Some((i, _)) = s[..self.caret].char_indices().next_back() {
                    s.remove(i);
                    self.caret = i
                }
            }
            0x53 => {
                if self.caret < s.len() {
                    s.remove(self.caret);
                }
            }
            _ => {
                if let Some(v) = ch {
                    if s.len() + v.len_utf8() <= MAX_ADDRESS_BYTES {
                        s.insert(self.caret, v);
                        self.caret += v.len_utf8()
                    }
                }
            }
        }
    }
    pub fn act(&mut self, action: Action) {
        use Action as A;
        self.message = "";
        match action {
            A::Idle | A::Dismiss => self.dismiss(),
            A::New => {
                if self.tabs.len() < 24 {
                    self.tabs.push(Tab::default());
                    self.current = self.tabs.len() - 1;
                    self.dismiss()
                } else {
                    self.message = "Tab limit reached (24)"
                }
            }
            A::Select(i) => {
                self.current = i;
                self.dismiss()
            }
            A::Close(i) => {
                self.tabs.remove(i);
                if self.tabs.is_empty() {
                    self.tabs.push(Tab::default())
                }
                if self.current > i || self.current == self.tabs.len() {
                    self.current -= 1
                }
                self.dismiss()
            }
            A::Panel(p) => {
                self.dismiss();
                if p == Panel::Add {
                    self.edit(Focus::Pin)
                } else {
                    self.panel = Some(p)
                }
            }
            A::Search => {
                if self.focus != Some(Focus::Search) {
                    self.edit(Focus::Search)
                }
            }
            A::Go => {
                let q = self.text.trim();
                if q.is_empty() {
                    return;
                }
                if self.focus == Some(Focus::Pin) {
                    if !self.settings.shortcuts.iter().any(|s| s == q)
                        && self.settings.shortcuts.len() < 4
                    {
                        self.settings.shortcuts.push(q.into());
                        self.dirty = true;
                    }
                    self.dismiss()
                } else if self.focus.is_some() {
                    match resolve_address(q) {
                        Ok(url) => self.open(url),
                        Err(message) => self.message = message,
                    }
                }
            }
            A::Pin(i) => {
                self.text = self.settings.shortcuts[i].clone();
                self.focus = Some(Focus::Search);
                self.act(A::Go)
            }
            A::RemovePin(i) => {
                self.settings.shortcuts.remove(i);
                self.dirty = true
            }
            A::Tool(t) => {
                if !self.tab().enabled(t) {
                    return;
                }
                self.dismiss();
                match t {
                    Back => {
                        self.tabs[self.current].cursor -= 1;
                        self.tabs[self.current].page_title.clear()
                    }
                    Forward => {
                        self.tabs[self.current].cursor += 1;
                        self.tabs[self.current].page_title.clear()
                    }
                    Home => self.open(String::new()),
                    Address => self.edit(Focus::Address),
                    Reload => {}
                    Bookmarks => self.panel = Some(Panel::Bookmarks),
                    History => self.panel = Some(Panel::History),
                    Night => {
                        self.settings.theme = match self.settings.theme {
                            ThemeMode::System => ThemeMode::Dark,
                            ThemeMode::Dark => ThemeMode::Light,
                            ThemeMode::Light => ThemeMode::System,
                        };
                        self.dirty = true;
                    }
                    Sidebar => {
                        self.settings.sidebar = !self.settings.sidebar;
                        self.dirty = true;
                    }
                    Star => {
                        let u = String::from(self.tab().url());
                        if let Some(i) = self.settings.bookmarks.iter().position(|v| *v == u) {
                            self.settings.bookmarks.remove(i);
                        } else if self.settings.bookmarks.len() < 32 {
                            self.settings.bookmarks.insert(0, u)
                        } else {
                            self.message = "Bookmark limit reached (32)";
                            return;
                        }
                        self.dirty = true;
                    }
                }
            }
            A::Visit(i) => {
                let u = self.list()[i].clone();
                self.open(u)
            }
            A::Remove(i) => {
                if self.panel == Some(Panel::Bookmarks) {
                    self.settings.bookmarks.remove(i);
                    self.dirty = true
                } else {
                    self.history.remove(i);
                }
                self.offset = self.offset.min(self.list().len().saturating_sub(1))
            }
            A::Clear => {
                self.history.clear();
                self.offset = 0
            }
            A::Scroll(d) => self.offset = self.offset.saturating_add_signed(d as isize),
        }
    }
    pub fn list(&self) -> &[String] {
        if self.panel == Some(Panel::Bookmarks) {
            &self.settings.bookmarks
        } else {
            &self.history
        }
    }
}
