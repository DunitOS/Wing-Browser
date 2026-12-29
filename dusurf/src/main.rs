#![no_std]
#![no_main]
extern crate alloc;
mod frame;
mod model;
mod paint;
mod theme;
mod view;
mod web;
use alloc::{format, vec::Vec};
use dunit::{canvas::Surface, fs, time::Duration, window::*};
use model::ThemeMode;
use model::{Action as A, Browser, Panel, Settings, Tool as T, DEFAULTS};
use paint::{target, Icons, Paint};
use theme::Appearance;

const CONFIG: &str = "/persist/config/dusurf.toml";
fn load() -> Option<Settings> {
    let bytes = fs::read_bounded(CONFIG, 64 * 1024).ok()?;
    Settings::parse(core::str::from_utf8(&bytes).ok()?)
}
fn save(s: &Settings) -> bool {
    // Never overwrite a hand-edited, currently invalid profile.
    if fs::metadata(CONFIG).is_ok() && load().is_none() {
        return false;
    }
    let Ok(data) = toml::to_string(s) else {
        return false;
    };
    if data.len() > 64 * 1024 || Settings::parse(&data).as_ref() != Some(s) {
        return false;
    }
    let _ = fs::create_dir("/persist/config");
    fs::write(CONFIG, data.as_bytes()).is_ok()
}
fn key(b: &mut Browser, i: Input) -> bool {
    let code = i.x;
    let ctrl = i.y as u8 & KEYMOD_CTRL != 0;
    let alt = i.y as u8 & KEYMOD_ALT != 0;
    let action = match (ctrl, alt, code) {
        (_, _, 1) => A::Dismiss,
        (true, _, 0x14) => A::New,
        (true, _, 0x11) => A::Close(b.current),
        (true, _, 0x26) => A::Tool(T::Address),
        (true, _, 0x1e) => {
            b.select_all = true;
            return true;
        }
        (true, _, 0x23) => A::Tool(T::History),
        (true, _, 0x30) => A::Tool(T::Bookmarks),
        (true, _, 0x20) => A::Tool(T::Star),
        (true, _, 0x33) => A::Tool(T::Settings),
        (true, _, 0x0f) => A::Select((b.current + 1) % b.tabs.len()),
        (_, true, 0x4b) => A::Tool(T::Back),
        (_, true, 0x4d) => A::Tool(T::Forward),
        (_, true, 0x47) => A::Tool(T::Home),
        (_, _, 0x1c) => A::Go,
        (_, _, 0x3f) | (true, _, 0x13) => A::Tool(T::Reload),
        (false, false, _) if b.focus.is_some() => {
            b.input(code, i.value);
            return true;
        }
        _ => return false,
    };
    apply(b, action);
    true
}
fn apply(b: &mut Browser, a: A) {
    b.act(a);
    if a == A::Tool(T::Reload) {
        if let Some(s) = load() {
            b.settings = s
        } else if fs::metadata(CONFIG).is_ok() {
            b.message = "Check dusurf.toml"
        }
    }
    if b.dirty {
        b.dirty = false;
        if !save(&b.settings) {
            b.message = "Changes apply until you quit"
        }
    }
}
#[dunit::main]
fn main() -> dunit::Result<()> {
    let connection = Window::connect(PixelFormat::Argb8888)?;
    let (w, h) = connection
        .screen_info()
        .map(|s| {
            (
                (s.work_area.w * 79 / 100).clamp(580, 1440),
                (s.work_area.h * 80 / 100).clamp(360, 920),
            )
        })
        .unwrap_or((960, 560));
    let mut win = connection.create(w, h)?;

    let mut b = Browser::new(load().unwrap_or_else(|| Settings::parse(DEFAULTS).unwrap()));
    let mut style = Appearance::load(b.settings.theme)
        .or_else(|| Appearance::load(ThemeMode::Dark))
        .ok_or(dunit::Error(dunit::errno::EINVAL))?;
    let mut web = web::Web::default();
    let mut refresh = false;
    let mut reload = false;
    let mut hits = Vec::new();
    let mut icons = Icons::default();
    let mut dirty = true;
    let mut first = true;
    loop {
        if reload {
            reload = false;
            web.url.clear();
        }
        dirty |= web.update(&mut b, false);
        if dirty {
            if style.mode != b.settings.theme || refresh {
                if let Some(new) = Appearance::load(b.settings.theme) {
                    style = new
                } else {
                    b.settings.theme = style.mode;
                    b.message = "Unable to load the DunitOS theme"
                }
                refresh = false;
            }
            win.draw(|frame| {
                let (w, h) = frame.size();
                hits.clear();
                let mut p = Paint {
                    s: Surface::new(frame.pixels_mut(), w as usize, h as usize),
                    font: &style.font,
                    icons: &mut icons,
                    hits: &mut hits,
                    hover: b.hover,
                    palette: style.palette,
                    width: w as i32,
                    height: h as i32,
                };
                view::draw(&mut p, &b, &mut web)
            })?;
            if first {
                dunit::println!("dusurf: SDK window ready {}x{}", win.size().0, win.size().1)?;
                first = false
            }
            dirty = false;
        }
        let delay = if b.tab().url().is_empty() || web.failed {
            500
        } else {
            90
        };
        match win.next_event(Duration::from_millis(delay))? {
            Some(WindowEvent::CloseRequested) => break,
            Some(WindowEvent::Resized { .. }) => dirty = true,
            Some(WindowEvent::Input(i)) => match i.kind {
                IN_QUIT => break,
                IN_MOVE | IN_LEAVE => {
                    let hover = if i.kind == IN_LEAVE {
                        A::Idle
                    } else {
                        target(&hits, i.x, i.y)
                    };
                    if hover != b.hover {
                        b.hover = hover;
                        dirty = true
                    }
                }
                IN_DOWN if i.pointer_button() == 0 => {
                    let a = target(&hits, i.x, i.y);
                    if a == A::Idle && b.panel.is_none() && web.click(i.x, i.y) {
                        b.dismiss();
                        continue;
                    }
                    refresh = a == A::Tool(T::Reload);
                    reload = refresh;
                    apply(&mut b, a);
                    b.hover = A::Idle;
                    dirty = true
                }
                IN_KEY => {
                    refresh = i.x == 0x3f || (i.x == 0x13 && i.y as u8 & KEYMOD_CTRL != 0);
                    reload = refresh;
                    if !b.tab().url().is_empty()
                        && b.focus.is_none()
                        && b.panel.is_none()
                        && i.y as u8 & (KEYMOD_CTRL | KEYMOD_ALT) == 0
                        && !refresh
                        && !web.failed
                    {
                        let sym = match i.x {
                            0x1c => 0xff0d,
                            0x0e => 0xff08,
                            0x0f => 0xff09,
                            1 => 0xff1b,
                            0x48 => 0xff52,
                            0x50 => 0xff54,
                            0x4b => 0xff51,
                            0x4d => 0xff53,
                            _ => i.value,
                        };
                        if sym != 0 {
                            web.pending = Some(format!("key {} {}", sym, i.x + 8));
                        }
                    } else {
                        dirty = key(&mut b, i)
                    }
                }
                IN_FOCUS_IN if b.settings.theme == ThemeMode::System => {
                    refresh = true;
                    dirty = true
                }
                IN_SCROLL
                    if matches!(
                        b.panel,
                        Some(Panel::History | Panel::Bookmarks | Panel::Tabs)
                    ) =>
                {
                    let len = if b.panel == Some(Panel::Tabs) {
                        b.tabs.len()
                    } else {
                        b.list().len()
                    };
                    b.act(A::Scroll(i.x.signum()));
                    b.offset = b.offset.min(len.saturating_sub(1));
                    dirty = true
                }
                IN_SCROLL if b.panel.is_none() && !b.tab().url().is_empty() && !web.failed => {
                    web.pending = Some(format!("scroll {} 0", i.x.signum() * 105))
                }
                IN_FOCUS_OUT => {
                    b.dismiss();
                    b.hover = A::Idle;
                    dirty = true
                }
                _ => {}
            },
            None if b.focus.is_none() && b.panel.is_none() => {
                dirty |= web.update(&mut b, true);
            }
            _ => {}
        }
    }
    win.close()
}
