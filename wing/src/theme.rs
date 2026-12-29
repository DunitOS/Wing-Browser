//! Resolve colors from the same desktop document and DSS registry as Dunit-WM.
use crate::model::ThemeMode;
use alloc::string::String;
use dunit::{canvas::Font, fs, ui};
use dwm_settings::appearance::{profile, SDK_BASE, SHELL_TOKENS};

#[derive(Clone, Copy)]
pub struct Palette {
    pub bg: u32,
    pub surface: u32,
    pub text: u32,
    pub muted: u32,
    pub accent: u32,
    pub line: u32,
    pub selection: u32,
    pub title: u32,
    pub tabstrip: u32,
    pub dark: bool,
}

fn css(path: &str) -> Option<String> {
    String::from_utf8(fs::read_bounded(path, 64 * 1024).ok()?).ok()
}

pub struct Appearance {
    pub palette: Palette,
    pub font: Font,
    pub mode: ThemeMode,
}
impl Appearance {
    pub fn load(mode: ThemeMode) -> Option<Self> {
        let doc = match mode {
            ThemeMode::System => dwm_settings::load_document().ok()?,
            ThemeMode::Light => css("/assets/dwm/light-desktop.toml")?,
            ThemeMode::Dark => css("/assets/dwm/night-desktop.toml")?,
        };
        let config = dwm_settings::validate_installed_document(&doc).ok()?;
        if !config.valid {
            return None;
        }
        let desktop = &config.settings.desktop;
        let theme = ui::Theme::parse_shell(
            &profile(&css(desktop.sdk_theme.as_str())?, &config),
            &css(SHELL_TOKENS)?,
            &css(SDK_BASE)?,
            "",
        )
        .ok()?;
        let shell = ui::shell_palette(&theme.tokens);
        let token = |name| {
            theme
                .tokens
                .color(name)
                .map(|c| u32::from_be_bytes([255, c.r, c.g, c.b]))
        };
        let bg = token("window-bg")?;
        let palette = Palette {
            bg,
            surface: token("surface")?,
            text: token("text")?,
            muted: token("muted")?,
            accent: token("accent")?,
            line: token("line")?,
            selection: token("input-selection").unwrap_or(shell.menu_hover),
            title: shell.title_focused,
            tabstrip: shell.panel,
            dark: (bg >> 8) & 255 < 128,
        };
        let font = Font::load(&[desktop.font.as_str()]).ok()?;
        Some(Self {
            palette,
            font,
            mode,
        })
    }
}
