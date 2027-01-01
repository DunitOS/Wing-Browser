#![cfg(test)]
#![allow(dead_code)]
extern crate alloc;
mod model {
    include!("../src/model.rs");
    include!("../engine/native-platform/embed/frontend/src/native_location.rs");
}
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
fn native_commit_redirect_does_not_navigate_again_or_destroy_active_edits() {
    let mut b = browser();
    b.open("https://requested.test/".into());
    b.act(A::Tool(T::Address));
    b.select_all = true;
    type_in(&mut b, "typing");
    b.native_commit_location("https://final.test/", true);
    assert_eq!(b.tab().url(), "https://final.test/");
    assert_eq!(b.text, "typing");
    assert_eq!(b.focus, Some(model::Focus::Address));
    b.act(A::Tool(T::Back));
    assert_eq!(b.tab().url(), "");
    b.act(A::Tool(T::Forward));
    assert_eq!(b.tab().url(), "https://final.test/");
    b.native_commit_location("https://other.test/", false);
    b.native_commit_location("https://other.test/", false);
    b.act(A::Tool(T::Back));
    assert_eq!(b.tab().url(), "https://final.test/");
}

#[test]
fn settings_round_trip() {
    let mut b = browser();
    b.act(A::Tool(T::Night));
    b.act(A::Tool(T::Sidebar));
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
    assert_eq!(b.settings.shortcuts, ["doc.rust-lang.org"]);
    assert_eq!(b.settings.theme, ThemeMode::Dark);
    assert!(b.settings.sidebar && b.dirty);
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
fn address_bar_keeps_authority_path_and_query_intact() {
    let mut b = browser();
    for (typed, expected) in [
        ("  HTTP://Intranet:8000/P?V=a%2Fb#X  ", "http://Intranet:8000/P?V=a%2Fb#X"),
        ("HtTps://example.org/", "https://example.org/"),
        ("docs.example:8443/path", "https://docs.example:8443/path"),
        ("localhost:8080/app", "https://localhost:8080/app"),
        ("LOCALHOST", "https://LOCALHOST"),
        ("127.0.0.1:8000", "https://127.0.0.1:8000"),
        ("[2001:db8::1]:8443/a", "https://[2001:db8::1]:8443/a"),
        ("[::1]", "https://[::1]"),
    ] {
        b.act(A::Tool(T::Address));
        type_in(&mut b, typed);
        b.act(A::Go);
        assert_eq!(b.tab().url(), expected, "{typed}");
    }
}

#[test]
fn unsupported_or_malformed_explicit_address_does_not_search_or_navigate() {
    let mut b = browser();
    b.open("https://prior.test/".into());
    for typed in [
        "ftp://intranet/private", "file:///private", "custom+scheme:value",
        "mailto:person@example.org", "about:blank", "https://", "http:missing-slashes",
        "https:///no-host", "https://test.invalid/a b",
    ] {
        b.act(A::Tool(T::Address));
        type_in(&mut b, typed);
        b.act(A::Go);
        assert_eq!(b.message, "Enter an HTTP or HTTPS address", "{typed}");
        assert_eq!(b.text, typed);
        assert_eq!(b.focus, Some(model::Focus::Address));
        assert_eq!(b.tab().url(), "https://prior.test/");
        assert_eq!(b.history, ["https://prior.test/"]);
    }
}

#[test]
fn search_queries_encode_once_and_obey_the_final_byte_limit() {
    let mut b = browser();
    let prefix = "https://duckduckgo.com/?q=";
    b.act(A::Search);
    type_in(&mut b, "look up example.org &?");
    b.act(A::Go);
    assert_eq!(b.tab().url(), format!("{prefix}look%20up%20example%2Eorg%20%26%3F"));
    let query = "а".repeat((512 - prefix.len()) / 6);
    b.act(A::Tool(T::Address));
    type_in(&mut b, &query);
    b.act(A::Go);
    let accepted = format!("{prefix}{}", "%D0%B0".repeat(query.len() / 2));
    assert_eq!(b.tab().url(), accepted);
    assert_eq!(accepted.len(), 512);
    b.act(A::Tool(T::Address));
    type_in(&mut b, &(query + "x"));
    b.act(A::Go);
    assert_eq!(b.message, "Address too long");
    assert_eq!(b.tab().url(), accepted);
}

#[test]
fn layout_presets() {
    let minimal = Settings::parse(DEFAULTS).unwrap();
    let air = Settings::parse(include_str!("../assets/air.toml")).unwrap();
    assert!(
        minimal.compact
            && !minimal.search
            && !minimal.sidebar
            && !minimal.quick_access
    );
    assert!(minimal.toolbar.contains(&T::Address));
    assert!(air.search && air.sidebar && air.quick_access);
}

#[test]
fn iris_profile_and_legacy_settings() {
    let old = DEFAULTS.replace("theme = \"system\"", "dark = true");
    let mut b = Browser::new(Settings::parse(&old).unwrap());
    assert_eq!(b.settings.theme, ThemeMode::Dark);
    for mode in [ThemeMode::Light, ThemeMode::System, ThemeMode::Dark] {
        b.act(A::Tool(T::Night));
        assert_eq!(
            Settings::parse(&toml::to_string(&b.settings).unwrap())
                .unwrap()
                .theme,
            mode
        );
    }
}

#[test]
fn retired_settings_routes_are_not_restored_from_legacy_profiles() {
    let old = DEFAULTS
        .replace("toolbar = [", "customize = true\ntoolbar = [\"Settings\", ")
        .replace("rail = [", "rail = [\"Settings\", ");
    let old = format!("{old}\nbookmarks = [\"https://example.org\"]\nshortcuts = [\"example.org\"]");
    let parsed = Settings::parse(&old).unwrap();
    let baseline = Settings::parse(DEFAULTS).unwrap();
    assert_eq!(parsed.toolbar, baseline.toolbar);
    assert_eq!(parsed.rail, baseline.rail);
    assert_eq!(parsed.theme, baseline.theme);
    assert_eq!(parsed.bookmarks, ["https://example.org"]);
    assert_eq!(parsed.shortcuts, ["example.org"]);
    let saved = toml::to_string(&parsed).unwrap();
    assert!(!saved.contains("Settings") && !saved.contains("customize"));
    assert_eq!(Settings::parse(&saved), Some(parsed));
    assert!(Settings::parse(&old.replace("customize = true", "customize = 1")).is_none());
    assert!(Settings::parse(&old.replace("Settings", "UnknownTool")).is_none());
    let mut b = browser();
    for tool in baseline.toolbar.iter().chain(&baseline.rail) {
        b.act(A::Tool(*tool));
        assert!(matches!(b.panel, None | Some(Panel::Bookmarks | Panel::History | Panel::Tabs | Panel::Add)));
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
