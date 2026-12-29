use crate::model::{Action, Tool};
use alloc::{format, vec::Vec};
use dunit::canvas::{Color, Font, Surface};

#[derive(Clone, Copy)]
pub struct Hit(pub i32, pub i32, pub i32, pub i32, pub Action);
pub fn target(hits: &[Hit], x: i32, y: i32) -> Action {
    hits.iter()
        .rev()
        .find(|r| x >= r.0 && x < r.0 + r.2 && y >= r.1 && y < r.1 + r.3)
        .map_or(Action::Idle, |r| r.4)
}

#[derive(Clone, Copy, PartialEq)]
pub enum Icon {
    Tool(Tool),
    Plus,
    Close,
    Arrow,
    Search,
    Brand,
    Shield,
    Grid,
    Checked,
    Down,
    Up,
    Saved,
    Palette,
}
fn path(key: Icon) -> &'static str {
    use Icon::Tool as Button;
    use Tool::*;
    match key {
        Button(Back)=>"M20 12H4m7-7-7 7 7 7",
        Button(Forward)|Icon::Arrow=>"M4 12h16m-7-7 7 7-7 7",
        Button(Reload)=>"M20 10a8 8 0 1 0 0 5M20 4v6h-6",
        Button(Home)=>"M3 10 12 3 21 10v9q0 2-2 2h-5v-7h-4v7H5q-2 0-2-2Z",
        Button(History)=>"M3.3 10a9 9 0 1 1 1 7M3 5v5h5m4-3v5l3 2",
        Button(Night)=>"M21 13A9 9 0 0 1 11 3a9 9 0 1 0 10 10Z",
        Icon::Palette=>"M3 21l5-1L21 7q1-1 0-2l-2-2q-1-1-2 0L4 16ZM14 6l4 4",
        Button(Settings)=>"M3 7h3m5 0h10M3 17h10m5 0h3M11 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0M18 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0",
        Button(Star)|Icon::Saved=>"M12 2.7l3 6 6.7 1-4.9 4.7 1.2 6.7-6-3.1-6 3.1 1.2-6.7-4.9-4.7 6.7-1Z",
        Button(Bookmarks)=>"M5 5q0-2 2-2h10q2 0 2 2v16l-7-4-7 4Z",
        Button(Sidebar)=>"M5 4h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V6q0-2 2-2ZM9 4v16",
        Icon::Search|Button(Address)=>"M17.5 10.5a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15.5 15.5l5 5",
        Icon::Plus=>"M12 4v16M4 12h16",
        Icon::Close=>"M5 5l14 14m0-14L5 19",
        Icon::Shield=>"M12 2.5 20 6v5q0 6-8 10.5Q4 17 4 11V6Z",
        Icon::Grid=>"M3 3h7v7H3ZM14 3h7v7h-7ZM3 14h7v7H3ZM14 14h7v7h-7Z",
        Icon::Checked=>"M4 12l5 5L20 6",
        Icon::Down=>"M5 9l7 7 7-7", Icon::Up=>"M5 15l7-7 7 7",
        Icon::Brand=>"",
    }
}
#[derive(Default)]
pub struct Icons(Vec<(Icon, i32, Vec<u8>)>);
impl Icons {
    fn get(&mut self, key: Icon, n: i32) -> &[u8] {
        if let Some(i) = self.0.iter().position(|v| v.0 == key && v.1 == n) {
            return &self.0[i].2;
        }
        let fill = if key == Icon::Saved { "black" } else { "none" };
        let svg = if key == Icon::Brand {
            include_str!("../assets/dusurf.svg").into()
        } else {
            format!("<svg viewBox='0 0 24 24' xmlns='http://www.w3.org/2000/svg'><path d='{}' fill='{fill}' stroke='black' stroke-width='1.85' stroke-linejoin='round' stroke-linecap='round'/></svg>",path(key))
        };
        let pixels = dunit_svg::render(&svg, n as u32, n as u32).unwrap_or_default();
        let data = pixels
            .into_iter()
            .flat_map(|p| [(p >> 16) as u8, (p >> 8) as u8, p as u8, (p >> 24) as u8])
            .collect();
        self.0.push((key, n, data));
        &self.0.last().unwrap().2
    }
}
pub struct Paint<'a, 'b> {
    pub s: Surface<'a>,
    pub font: &'b Font,
    pub icons: &'b mut Icons,
    pub hits: &'b mut Vec<Hit>,
    pub hover: Action,
    pub dark: bool,
    pub width: i32,
    pub height: i32,
}
pub fn color(c: u32) -> Color {
    Color::rgba((c >> 16) as u8, (c >> 8) as u8, c as u8, 255)
}
pub fn alpha(c: u32, a: u32) -> u32 {
    (a << 24) | (c & 0xffffff)
}
// Native windows consume straight-alpha ARGB. Preserve underlying coverage in glass layers.
fn over(dst: &mut u32, src: u32, a: u32) {
    if a == 255 {
        *dst = src | 0xff000000;
        return;
    }
    if a == 0 {
        return;
    }
    let b = (*dst >> 24) * (255 - a) / 255;
    let mix = |n: u32| (((src >> n) & 255) * a + ((*dst >> n) & 255) * b) / (a + b);
    *dst = ((a + b) << 24) | (mix(16) << 16) | (mix(8) << 8) | mix(0)
}
impl Paint<'_, '_> {
    pub fn tone(&self, l: u32, d: u32) -> u32 {
        if self.dark {
            d
        } else {
            l
        }
    }
    pub fn ink(&self) -> u32 {
        self.tone(0x193754, 0xf3faff)
    }
    pub fn muted(&self) -> u32 {
        self.tone(0x4c657d, 0xc0d5ed)
    }
    pub fn accent(&self) -> u32 {
        self.tone(0x126baa, 0x6fdaff)
    }
    pub fn sheet(&self) -> u32 {
        self.tone(0xffffff, 0x172b43)
    }
    pub fn pill(&self) -> u32 {
        self.tone(0xd0ffffff, 0xdc1c344f)
    }
    pub fn highlight(&self) -> u32 {
        self.tone(0xc0d8edff, 0xa040688a)
    }
    pub fn hit(&mut self, x: i32, y: i32, w: i32, h: i32, a: Action) {
        self.hits.push(Hit(x, y, w, h, a))
    }
    pub fn rect(&mut self, x: i32, y: i32, w: i32, h: i32, r: i32, c: u32) {
        let radius = r.min(w / 2).min(h / 2) as f32;
        for row in y.max(0)..(y + h).min(self.height) {
            let dy = (radius - ((row - y).min(y + h - 1 - row) as f32 + 0.5)).max(0.);
            let edge = radius - libm::sqrtf(radius * radius - dy * dy);
            let left = x + edge as i32;
            let right = x + w - 1 - edge as i32;
            let base = (row * self.width) as usize;
            for col in left.max(0)..=right.min(self.width - 1) {
                let a = if col == left || col == right {
                    ((1. - edge + edge as i32 as f32) * (c >> 24) as f32) as u32
                } else {
                    c >> 24
                };
                over(&mut self.s.pixels[base + col as usize], c, a);
            }
        }
    }
    pub fn glass(&mut self, x: i32, y: i32, w: i32, h: i32, r: i32, c: u32) {
        for i in 1..=7 {
            self.rect(x - i, y + 3 - i, w + 2 * i, h + 2 * i, r + i, 0x020f3760)
        }
        self.rect(x, y, w, h, r, self.tone(0x70ffffff, 0x7d96b2ce));
        self.rect(x + 1, y + 1, w - 2, h - 2, r - 1, c)
    }
    pub fn icon(&mut self, k: Icon, cx: i32, cy: i32, n: i32, c: u32) {
        let data = self.icons.get(k, n);
        for (i, p) in data.chunks_exact(4).enumerate() {
            let x = cx - n / 2 + i as i32 % n;
            let y = cy - n / 2 + i as i32 / n;
            if x < 0 || y < 0 || x >= self.width || y >= self.height {
                continue;
            }
            let rgb = if k == Icon::Brand {
                u32::from_be_bytes([255, p[0], p[1], p[2]])
            } else {
                c
            };
            over(
                &mut self.s.pixels[(y * self.width + x) as usize],
                rgb,
                p[3] as u32,
            )
        }
    }
    pub fn button(&mut self, k: Icon, a: Action, x: i32, y: i32, n: i32, sz: i32, c: u32) {
        self.hit(x - n / 2, y - n / 2, n, n, a);
        if a == self.hover && a != Action::Idle {
            self.rect(x - n / 2, y - n / 2, n, n, n / 2, self.highlight())
        }
        self.icon(k, x, y, sz, c)
    }
    pub fn tw(&self, t: &str, n: i32) -> i32 {
        (self.font.text_width(t, n as f32) + 0.5) as i32
    }
    pub fn text(&mut self, t: &str, x: i32, y: i32, n: i32, c: u32) {
        self.font.draw_baseline(
            &mut self.s,
            x,
            y + (n * 35 + 50) / 100,
            n as f32,
            t,
            color(c),
        )
    }
    pub fn fit(&mut self, t: &str, x: i32, y: i32, n: i32, c: u32, w: i32) {
        let clipped = self.font.fit(t, n as f32, w as f32);
        self.text(&clipped, x, y, n, c)
    }
    pub fn centered(&mut self, t: &str, x: i32, y: i32, n: i32, c: u32) {
        self.text(t, x - self.tw(t, n) / 2, y, n, c)
    }
}
