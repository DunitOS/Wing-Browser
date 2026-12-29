#![cfg(test)]
#![allow(dead_code)]
extern crate alloc;
#[path = "../src/model.rs"]
mod model;
use model::{Action as A, Browser, Panel, Settings, ThemeMode, Tool as T, DEFAULTS};

fn browser() -> Browser {
    Browser::new(Settings::parse(DEFAULTS).unwrap())
}
fn type_in(b: &mut Browser, text: &str) {
    for c in text.chars() {
        b.input(0, c as u32)
    }
}
#[test]
fn settings_round_trip() {
    let mut b = browser();
    b.act(A::Toggle(0));
    b.act(A::Cycle(T::History, false));
    b.act(A::Shift(T::Address, false));
    b.act(A::Panel(Panel::Add));
    type_in(&mut b, "doc.rust-lang.org");
    b.act(A::Go);
    let s = toml::to_string(&b.settings).unwrap();
    assert_eq!(Settings::parse(&s), Some(b.settings.clone()));
    assert!(
        Settings::parse(&s.replace(&format!("glass = {}", b.settings.glass), "glass = 103"))
            .is_none()
    );
    assert!(Settings::parse(&DEFAULTS.replace("Back", "Forward")).is_none());
    b.act(A::Defaults);
    assert_eq!(b.settings.shortcuts, ["doc.rust-lang.org"]);
    assert_eq!(b.settings.theme, ThemeMode::System);
}
#[test]
fn navigate_and_bookmark() {
    let mut b = browser();
    b.act(A::Search);
    type_in(&mut b, "dunit.org");
    b.act(A::Go);
    assert_eq!(b.tab().url(), "https://dunit.org");
    b.act(A::Tool(T::Star));
    b.act(A::Tool(T::Back));
    assert!(b.tab().url().is_empty());
    b.act(A::Tool(T::Forward));
    b.act(A::New);
    b.act(A::Panel(Panel::Bookmarks));
    b.act(A::Visit(0));
    assert_eq!(b.tab().url(), "https://dunit.org");
    b.act(A::Close(0));
    assert_eq!(b.current, 0);
    b.act(A::Close(0));
    assert_eq!(b.tabs.len(), 1);
}
#[test]
fn unicode_edit_and_query() {
    let mut b = browser();
    b.act(A::Search);
    type_in(&mut b, "\u{044f} ?");
    b.input(0x4b, 0);
    b.input(0xe, 0);
    assert_eq!(b.text, "\u{044f}?");
    b.act(A::Go);
    assert!(b.tab().url().ends_with("%D1%8F%3F"));
}

#[test]
fn layout_presets() {
    let minimal = Settings::parse(DEFAULTS).unwrap();
    let air = Settings::parse(include_str!("../assets/air.toml")).unwrap();
    assert!(
        minimal.compact
            && !minimal.search
            && !minimal.sidebar
            && !minimal.customize
            && !minimal.quick_access
    );
    assert!(minimal.toolbar.contains(&T::Address) && minimal.toolbar.contains(&T::Settings));
    assert!(air.search && air.sidebar && air.customize && air.quick_access);
}

#[test]
fn iris_profile_and_legacy_settings() {
    let old = DEFAULTS.replace("theme = \"system\"", "dark = true");
    let mut b = Browser::new(Settings::parse(&old).unwrap());
    assert_eq!(b.settings.theme, ThemeMode::Dark);
    for mode in [ThemeMode::Light, ThemeMode::Dark, ThemeMode::System] {
        b.act(A::Theme(mode));
        assert_eq!(
            Settings::parse(&toml::to_string(&b.settings).unwrap())
                .unwrap()
                .theme,
            mode
        );
    }
}

#[path = "../src/frame.rs"]
mod frame;

#[test]
fn bounded_webkit_frames() {
    let url = "https://example.org/";
    let mut body = b"DSW1".to_vec();
    body.extend(42u32.to_le_bytes());
    body.extend((url.len() as u16).to_le_bytes());
    body.extend(5u16.to_le_bytes());
    body.extend(url.as_bytes());
    body.extend(b"Orbit");
    for i in 0..body.len() {
        assert!(frame::decode(&body[..i], Some(42)).is_none());
    }
    assert!(frame::decode(&body, None).is_none());
    let unchanged = frame::decode(&body, Some(42)).unwrap();
    assert_eq!(unchanged.id, 42);
    assert_eq!(unchanged.title, "Orbit");
    assert_eq!(unchanged.url, url);
    assert!(unchanged.pixels.is_none());
    let size = frame::WIDTH * frame::HEIGHT * 4;
    for len in [8, size, size + 1] {
        let mut frame = body.clone();
        frame.extend(miniz_oxide::deflate::compress_to_vec_zlib(
            &vec![128; len],
            1,
        ));
        assert_eq!(frame::decode(&frame, None).is_some(), len == size);
    }
    body[12] = b'\n';
    assert!(frame::decode(&body, Some(42)).is_none());
}
