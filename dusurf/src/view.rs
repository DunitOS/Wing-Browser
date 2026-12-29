use crate::model::{Action as A, Browser, Focus, Panel, Tool as T, TOOLS};
use crate::paint::{alpha, Icon as I, Paint};
use alloc::format;

pub fn draw(p: &mut Paint, b: &Browser) {
    let (w, h) = (p.width, p.height);
    let s = &b.settings;
    let a = 255 - ((if s.dark { 144 } else { 238 }) * s.glass as u32 / 100);
    p.s.pixels.fill(alpha(p.tone(0xebf8ff, 0x0b1c34), a));
    let row = if s.compact { 36 } else { 44 };
    let tab_h = if s.tabs { row } else { 0 };
    let top = tab_h + if s.toolbar.is_empty() { 0 } else { row + 4 };
    p.rect(
        0,
        0,
        w,
        top,
        0,
        alpha(p.tone(0xe4f3ff, 0x0c2036), 255 - (s.glass as u32 * 15 / 10)),
    );
    p.rect(0, top, w, 1, 0, p.tone(0x49ffffff, 0x37a7d8ff));
    if s.tabs {
        tabs(p, b, row)
    }
    if !s.toolbar.is_empty() {
        toolbar(p, b, tab_h + row / 2, row)
    }
    let center = top + (h - top) * 43 / 100;
    if b.tab().url().is_empty() {
        start(p, b, w / 2, center)
    } else {
        let x = w / 2;
        let d = (w - 168).min(510);
        p.glass(x - d / 2, center - 86, d, 172, 26, alpha(p.sheet(), 242));
        p.centered("Страница недоступна", x, center - 48, 20, p.ink());
        p.centered("WPE WebKit ещё не подключён", x, center - 11, 14, p.muted());
        chip(
            p,
            "На главную",
            x - 67,
            center + 22,
            134,
            36,
            A::Tool(T::Home),
            true,
        )
    }
    if s.sidebar && !s.rail.is_empty() {
        let x = if s.right { w - 40 } else { 40 };
        let n = s.rail.len() as i32;
        let step = row.min((h - top - 88) / n).max(28);
        let y = top + (h - top - step * n) / 2;
        p.glass(
            x - 23,
            y - 5,
            46,
            n * step + 10,
            23,
            p.tone(0x81f9fdff, 0xdc18293d),
        );
        for (i, t) in s.rail.iter().enumerate() {
            tool(p, b, *t, x, y + step * i as i32 + step / 2, step.min(36))
        }
    }
    if s.customize {
        let x = if s.right { 40 } else { w - 40 };
        let y = h - 38;
        p.glass(x - 19, y - 19, 38, 38, 19, p.pill());
        p.button(I::Palette, A::Panel(Panel::Look), x, y, 36, 19, p.ink())
    }
    if b.focus == Some(Focus::Address) && !s.toolbar.contains(&T::Address) {
        p.glass(30, 12, w - 60, 48, 24, alpha(p.sheet(), 250));
        edit(p, b, 52, 36, w - 104, 15)
    }
    if let Some(panel) = b.panel {
        overlay(p, b, panel)
    }
    if !b.message.is_empty() {
        let d = p.tw(b.message, 14) + 40;
        p.rect((w - d) / 2, h - 56, d, 38, 19, 0xf219344e);
        p.centered(b.message, w / 2, h - 37, 14, 0xffffff)
    }
}
fn tabs(p: &mut Paint, b: &Browser, row: i32) {
    let y = row / 2;
    let w = p.width;
    p.button(I::Brand, A::Tool(T::Home), 26, y, 34, 27, p.ink());
    let count = b.tabs.len() as i32;
    let visible = count.min(((w - 144) / 126).max(1));
    let width = ((w - 144) / visible).min(210);
    let first = (b.current as i32 + 1 - visible).max(0);
    for j in 0..visible {
        let i = (first + j) as usize;
        let x = 51 + j * width;
        let sel = b.current == i;
        let act = A::Select(i);
        if sel || p.hover == act {
            p.rect(
                x,
                5,
                width - 5,
                row - 10,
                (row - 10) / 2,
                if sel { p.pill() } else { p.highlight() },
            )
        }
        p.hit(x, 4, width - 5, row - 8, act);
        p.icon(
            I::Grid,
            x + 21,
            y,
            16,
            if sel { p.accent() } else { p.muted() },
        );
        p.fit(b.tabs[i].title(), x + 38, y, 13, p.ink(), width - 80);
        p.button(I::Close, A::Close(i), x + width - 24, y, 23, 13, p.muted())
    }
    p.button(I::Plus, A::New, 68 + visible * width, y, 30, 19, p.ink());
    p.button(I::Down, A::Panel(Panel::Tabs), w - 27, y, 30, 18, p.ink());
}
fn tool(p: &mut Paint, b: &Browser, t: T, x: i32, y: i32, d: i32) {
    let active = t == T::Star && b.settings.bookmarks.iter().any(|u| u == b.tab().url());
    let enabled = b.tab().enabled(t);
    let c = if !enabled {
        p.tone(0x8ca4bc, 0x7990a9)
    } else if active {
        p.accent()
    } else {
        p.ink()
    };
    p.button(
        if active { I::Saved } else { I::Tool(t) },
        if enabled { A::Tool(t) } else { A::Idle },
        x,
        y,
        d,
        20,
        c,
    )
}
fn toolbar(p: &mut Paint, b: &Browser, y: i32, row: i32) {
    let mut x = 10;
    let items = &b.settings.toolbar;
    let step = row.min(38);
    let field = p.width - 20 - (items.len() as i32 - 1) * step;
    for t in items {
        if *t == T::Address {
            let d = field - 14;
            let h = row - 9;
            p.hit(x + 7, y - h / 2, d, h, A::Tool(T::Address));
            p.rect(
                x + 7,
                y - h / 2,
                d,
                h,
                h / 2,
                p.tone(0x9bffffff, 0xb41b344c),
            );
            p.icon(I::Shield, x + 28, y, 17, p.muted());
            if b.focus == Some(Focus::Address) {
                edit(p, b, x + 46, y, d - 55, 14)
            } else if b.tab().url().is_empty() {
                p.fit("Поиск или адрес сайта", x + 46, y, 13, p.muted(), d - 55)
            } else {
                p.fit(b.tab().url(), x + 46, y, 14, p.ink(), d - 55)
            }
            x += field;
        } else {
            tool(p, b, *t, x + step / 2, y, step - 4);
            x += step
        }
    }
}
fn edit(p: &mut Paint, b: &Browser, x: i32, y: i32, w: i32, n: i32) {
    let mut start = 0;
    while start < b.caret && p.tw(&b.text[start..b.caret], n) > w - 2 {
        start += b.text[start..].chars().next().unwrap().len_utf8()
    }
    let shown = p.font.fit(&b.text[start..], n as f32, w as f32);
    let dx = p.tw(&b.text[start..b.caret], n);
    if b.select_all && !shown.is_empty() {
        p.rect(
            x - 1,
            y - n / 2 - 3,
            p.tw(&shown, n) + 3,
            n + 6,
            3,
            p.highlight(),
        )
    } else {
        p.rect(x + dx, y - n / 2 - 2, 2, n + 4, 0, alpha(p.accent(), 255))
    }
    p.text(&shown, x, y, n, p.ink())
}
fn start(p: &mut Paint, b: &Browser, x: i32, y: i32) {
    let s = &b.settings;
    if s.wordmark {
        let cy = if s.search { y - 72 } else { y };
        let size = if p.height < 480 { 30 } else { 40 };
        let left = x - (p.tw("dusurf", size) + size + 16) / 2;
        p.icon(I::Brand, left + size / 2, cy, size + 5, 0);
        p.text("dusurf", left + size + 14, cy, size, p.ink())
    }
    let d = (p.width - 202).min(540);
    let left = x - d / 2;
    if s.search {
        p.glass(left, y - 29, d, 58, 29, p.tone(0xb7ffffff, 0xef1b344c));
        p.hit(left, y - 29, d, 58, A::Search);
        p.icon(I::Search, left + 29, y, 23, p.accent());
        if b.focus == Some(Focus::Search) {
            edit(p, b, left + 54, y, d - 121, 16)
        } else {
            p.fit(
                "Поиск или адрес сайта",
                left + 54,
                y,
                16,
                p.muted(),
                d - 115,
            )
        }
        let action = if b.focus == Some(Focus::Search) && !b.text.is_empty() {
            A::Go
        } else {
            A::Search
        };
        p.button(I::Arrow, action, left + d - 30, y, 40, 22, p.accent())
    }
    if !s.quick_access {
        return;
    }
    let count = s.shortcuts.len() as i32;
    let add = count < 4;
    let step = ((d - 56) / count.max(1)).min(134);
    let cy = y + 71;
    let mut px = x - (count * step + if add { 38 } else { 0 }) / 2;
    for (i, v) in s.shortcuts.iter().enumerate() {
        p.glass(px, cy - 18, step - 6, 36, 18, p.pill());
        p.hit(px, cy - 18, step - 6, 36, A::Pin(i));
        p.fit(
            v.trim_start_matches("https://"),
            px + 12,
            cy,
            13,
            p.ink(),
            step - 46,
        );
        p.button(
            I::Close,
            A::RemovePin(i),
            px + step - 22,
            cy,
            22,
            12,
            p.muted(),
        );
        px += step
    }
    if add {
        p.glass(px, cy - 19, 38, 38, 19, p.tone(0x94ffffff, 0xdc18293d));
        p.button(I::Plus, A::Panel(Panel::Add), px + 19, cy, 36, 20, p.ink())
    }
}
fn chip(p: &mut Paint, t: &str, x: i32, y: i32, w: i32, h: i32, a: A, active: bool) {
    p.hit(x, y, w, h, a);
    let c = if active {
        0xff19699f
    } else if p.hover == a {
        p.highlight()
    } else {
        p.tone(0xaddef0ff, 0xc9324e69)
    };
    p.rect(x, y, w, h, h / 2, c);
    p.centered(
        t,
        x + w / 2,
        y + h / 2,
        13,
        if active { 0xffffff } else { p.ink() },
    )
}
fn overlay(p: &mut Paint, b: &Browser, panel: Panel) {
    use Panel::*;
    let (w, h) = (p.width, p.height);
    let n = if panel == Add { 184 } else { (h - 34).min(508) };
    let width = if panel == Layout { 522 } else { 456 };
    let left = (w - width) / 2;
    let y = (h - n) / 2;
    let x = left + 28;
    let right = left + width - 28;
    p.hits.clear();
    p.rect(0, 0, w, h, 0, 0x36122542);
    p.glass(left, y, width, n, 26, alpha(p.sheet(), 249));
    p.hit(left, y, width, n, A::Scroll(0));
    let title = match panel {
        Look => "Оформление",
        Layout => "Панели",
        History => "История",
        Bookmarks => "Закладки",
        Add => "Быстрый доступ",
        Tabs => "Вкладки",
    };
    p.text(title, x, y + 35, 21, p.ink());
    p.button(I::Close, A::Dismiss, right - 3, y + 35, 30, 17, p.ink());
    let s = &b.settings;
    match panel {
        Look => {
            let opts = [
                ("Тёмная тема", s.dark),
                ("Боковая панель", s.sidebar),
                ("Панель справа", s.right),
                ("Компактный режим", s.compact),
                ("Логотип", s.wordmark),
                ("Поиск по центру", s.search),
                ("Кнопка оформления", s.customize),
                ("Строка вкладок", s.tabs),
                ("Прозрачность", false),
                ("Быстрый доступ", s.quick_access),
            ];
            let row = (n - 120) / opts.len() as i32;
            for (i, (name, on)) in opts.iter().enumerate() {
                let cy = y + 58 + row / 2 + i as i32 * row;
                let a = A::Toggle(i);
                p.hit(x - 6, cy - row / 2, width - 44, row, a);
                if p.hover == a {
                    p.rect(x - 8, cy - row / 2, width - 40, row, 10, p.highlight())
                }
                p.text(name, x, cy, 14, p.ink());
                if i == 8 {
                    let start = right - 184;
                    let fill = 120 * s.glass as i32 / 100;
                    p.rect(start, cy - 2, 120, 4, 2, 0xffa4bacd);
                    p.rect(start, cy - 2, fill, 4, 2, 0xff1984bc);
                    p.rect(start + fill - 7, cy - 7, 14, 14, 7, 0xff1984bc);
                    for i in 0..=20 {
                        p.hit(start + 6 * i - 3, cy - 10, 6, 20, A::Glass((i * 5) as u8))
                    }
                    p.text(&format!("{}%", s.glass), right - 47, cy, 14, p.accent());
                    continue;
                }
                p.rect(
                    right - 36,
                    cy - 10,
                    36,
                    20,
                    10,
                    if *on { 0xff1984bc } else { 0xff96a9b8 },
                );
                p.rect(
                    right - if *on { 19 } else { 33 },
                    cy - 7,
                    14,
                    14,
                    7,
                    0xffffffff,
                )
            }
            chip(
                p,
                "Сбросить вид",
                x,
                y + n - 48,
                136,
                32,
                A::Defaults,
                false,
            );
            chip(
                p,
                "Настроить панели",
                right - 166,
                y + n - 48,
                166,
                32,
                A::Panel(Layout),
                true,
            )
        }
        Layout => {
            let row = (n - 136) / TOOLS.len() as i32;
            p.text("Сверху", right - 200, y + 65, 13, p.muted());
            p.text("Сбоку", right - 81, y + 65, 13, p.muted());
            for (i, &t) in TOOLS.iter().enumerate() {
                let cy = y + 79 + i as i32 * row + row / 2;
                p.icon(I::Tool(t), x + 8, cy, 16, p.accent());
                p.text(t.label(), x + 26, cy, 13, p.ink());
                for rail in [true, false] {
                    if rail && t == T::Address {
                        continue;
                    }
                    let col = right - if rail { 62 } else { 178 };
                    let list = if rail { &s.rail } else { &s.toolbar };
                    let idx = list.iter().position(|k| *k == t);
                    let a = A::Cycle(t, rail);
                    if let Some(j) = idx {
                        p.centered(&format!("{}", j + 1), col - 24, cy, 13, p.ink());
                        p.button(
                            I::Arrow,
                            A::Shift(t, rail),
                            col + 27,
                            cy,
                            row.min(24),
                            16,
                            p.muted(),
                        )
                    }
                    p.button(
                        if idx.is_some() { I::Checked } else { I::Plus },
                        a,
                        col,
                        cy,
                        row.min(24),
                        16,
                        p.accent(),
                    );
                }
            }
            chip(
                p,
                "Оформление",
                x,
                y + n - 45,
                135,
                30,
                A::Panel(Look),
                false,
            );
            p.text(
                "→  Сдвинуть на одну позицию",
                right - 222,
                y + n - 30,
                13,
                p.muted(),
            )
        }
        Add => {
            p.rect(x, y + 67, width - 56, 42, 16, p.highlight());
            edit(p, b, x + 14, y + 88, width - 84, 15);
            p.text("Адрес сайта", x, y + 141, 13, p.muted());
            chip(
                p,
                "Добавить",
                right - 112,
                y + 124,
                112,
                34,
                A::Go,
                !b.text.trim().is_empty(),
            )
        }
        _ => {
            let len = if panel == Tabs {
                b.tabs.len()
            } else {
                b.list().len()
            };
            let page = ((n - 118) / 40).max(1) as usize;
            if len == 0 {
                p.centered(
                    if panel == History {
                        "Здесь появятся введённые адреса"
                    } else {
                        "Пока нет закладок"
                    },
                    w / 2,
                    h / 2,
                    15,
                    p.muted(),
                )
            }
            for i in b.offset..len.min(b.offset + page) {
                let cy = y + 85 + 40 * (i - b.offset) as i32;
                let (label, go, remove) = if panel == Tabs {
                    (b.tabs[i].title(), A::Select(i), A::Close(i))
                } else {
                    (b.list()[i].as_str(), A::Visit(i), A::Remove(i))
                };
                p.hit(x - 8, cy - 19, width - 75, 38, go);
                if p.hover == go {
                    p.rect(x - 8, cy - 19, width - 75, 38, 12, p.highlight())
                }
                p.fit(label, x, cy, 14, p.ink(), width - 105);
                p.button(I::Close, remove, right - 5, cy, 30, 15, p.muted())
            }
            if panel == History && len > 0 {
                chip(p, "Очистить", x, y + n - 50, 110, 32, A::Clear, false)
            }
            if panel == Tabs {
                chip(p, "Новая вкладка", x, y + n - 50, 148, 32, A::New, true)
            }
            if b.offset > 0 {
                p.button(
                    I::Up,
                    A::Scroll(-(page as i32)),
                    right - 56,
                    y + n - 34,
                    30,
                    17,
                    p.ink(),
                )
            }
            if len > b.offset + page {
                p.button(
                    I::Down,
                    A::Scroll(page as i32),
                    right - 10,
                    y + n - 34,
                    30,
                    17,
                    p.ink(),
                )
            }
        }
    }
}
