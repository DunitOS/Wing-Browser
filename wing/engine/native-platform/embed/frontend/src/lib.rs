#![no_std]
extern crate alloc;
mod model;
mod paint;
mod theme;
mod view;
mod native_web;
mod native_owner;
mod native_session;
use alloc::{string::String, vec::Vec};
use core::sync::atomic::{AtomicBool, Ordering};
use native_owner::Owner;
use native_session::Session;
use dunit::{fs, time::{Duration,kernel_uptime}, window::*};
use model::ThemeMode;
use model::{Action as A, Browser, Panel, Settings, Tool as T, DEFAULTS};
use paint::{target, Icons};
use theme::Appearance;

const CONFIG: &str = "/persist/config/wing.toml";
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
    if matches!(a,A::New|A::Close(_)|A::Select(_)) {
        b.message = "Native engine supports one view";
        return;
    }
    b.act(a);
    if a == A::Tool(T::Reload) {
        if let Some(s) = load() {
            b.settings = s
        } else if fs::metadata(CONFIG).is_ok() {
            b.message = "Check wing.toml"
        }
    }
    if b.dirty {
        b.dirty = false;
        if !save(&b.settings) {
            b.message = "Changes apply until you quit"
        }
    }
}

static ATTEMPTED:AtomicBool=AtomicBool::new(false);

// The staged file is the existing serialized evdev-pc105-us keymap, not
// generated from cooked input. Only unambiguous base PC codes are forwarded.
const KEYMAP:&[u8]=include_bytes!("../native-keymap.xkb");
fn physical_key(sc:i32)->Option<u32> {
    match sc { 1..=0x1c | 0x1e..=0x29 | 0x2b..=0x35 | 0x39 => Some(sc as u32+8), _=>None }
}
// Only explicit browser commands take keyboard focus away from a page.
fn chrome_shortcut(code:i32, modifiers:u32)->bool {
    let ctrl=modifiers & KEYMOD_CTRL as u32 != 0;
    let alt=modifiers & KEYMOD_ALT as u32 != 0;
    code==0x3f || (ctrl && matches!(code,0x14|0x11|0x26|0x23|0x30|0x20|0x0f|0x13)) ||
        (alt && matches!(code,0x4b|0x4d|0x47))
}
fn now()->dunit::Result<u32> { Ok(kernel_uptime()?.as_millis() as u32) }
fn require(ok:bool)->dunit::Result<()> { if ok {Ok(())} else {Err(dunit::Error(dunit::errno::EIO))} }

fn event_loop(s:&mut Session)->dunit::Result<()> {
    let mut requested=String::new();
    let mut refresh=false;
    let mut reload=false;
    let mut dirty=true;
    let mut focused=false;
    let mut inside=false;
    let mut buttons=[false;3];
    let mut keys=[false;128];
    loop {
        let url=s.owner(|o|String::from(o.browser.tab().url()));
        // Apply only explicit native navigation. Never call BrowserClient.
        if url!=requested {
            requested=url;
            s.owner(|o| {o.viewport=Default::default();});
            require(s.stop())?;
            require(s.visible(!requested.is_empty()))?;
            // Invalid user/profile addresses are a recoverable navigation
            // error, not a fatal engine/SDK failure. Keep the strict C URI
            // validator; never display an old page under an invalid address.
            if !requested.is_empty() && !s.navigate(&requested) {
                require(s.visible(false))?;
                require(s.focus(false))?;
                focused=false; inside=false; buttons.fill(false); keys.fill(false);
                s.owner(|o| {
                    o.viewport.failed=true;
                    o.browser.message="Unable to open this address";
                });
            } else if requested.is_empty() {
                require(s.focus(false))?;
                focused=false; inside=false; buttons.fill(false); keys.fill(false);
            }
            dirty=true;
        }
        if reload {
            reload=false;
            if !requested.is_empty() && !s.owner(|o|o.viewport.failed) { require(s.reload())?; }
        }
        // Outside a Rust frame borrow: the synchronous C present callback
        // alone accesses owner while dispatch is active.
        require(s.pump())?;
        if let Some((_state,uri,title))=s.state() {
            // No speculative redirect synchronization before upstream
            // load-changed signal integration; only matching current URI.
            if uri==requested && !requested.is_empty() {
                dirty|=s.owner(|o| {
                    let b=&mut o.browser;
                    if b.tab().page_title==title {false} else {b.tabs[b.current].page_title=title;true}
                });
            }
        }
        if dirty {
            s.owner(|o| {
                let b=&mut o.browser;
                if o.style.mode!=b.settings.theme || refresh {
                    if let Some(new)=Appearance::load(b.settings.theme){ o.style=new; }
                    else { b.settings.theme=o.style.mode;b.message="Unable to load the DunitOS theme"; }
                    refresh=false;
                }
            });
            require(s.resize())?;
            s.owner(|o|o.paint())?;
            dirty=false;
        }

        let event=s.owner(|o|o.win.as_mut().ok_or(dunit::Error(dunit::errno::EPIPE))?.next_event(Duration::from_millis(10)))?;
        let Some(event)=event else {continue;};
        let t=now()?;
        match event {
            WindowEvent::CloseRequested=>break,
            WindowEvent::Resized{..}=>{dirty=true;},
            WindowEvent::Input(i)=>match i.kind {
                IN_QUIT=>break,
                IN_MOVE|IN_LEAVE=>{
                    let (hover,hit,top)=s.owner(|o|(
                        if i.kind==IN_LEAVE {A::Idle}else{target(&o.hits,i.x,i.y)},
                        i.kind!=IN_LEAVE&&o.content_hit(i.x,i.y),view::content_top(&o.browser)));
                    let m=i.pointer_modifiers() as u32;
                    if hit {require(s.pointer(i.x,i.y-top,m,t))?;inside=true;}
                    else if inside {require(s.leave(m,t))?;inside=false;}
                    dirty|=s.owner(|o| {
                        if o.browser.hover==hover {false}else{o.browser.hover=hover;true}
                    });
                }
                IN_DOWN=>{
                    let (a,hit,top)=s.owner(|o|(target(&o.hits,i.x,i.y),o.content_hit(i.x,i.y),view::content_top(&o.browser)));
                    let b=i.pointer_button() as usize;
                    let m=i.pointer_modifiers() as u32;
                    if hit && b<3 {
                        s.owner(|o|o.browser.dismiss());dirty=true;
                        require(s.focus(true))?;focused=true;
                        require(s.pointer(i.x,i.y-top,m,t))?;inside=true;
                        require(s.button(b as u32,true,m,t))?;buttons[b]=true;
                    } else if b==0 {
                        if focused {require(s.focus(false))?;focused=false;buttons.fill(false);keys.fill(false);}
                        refresh=a==A::Tool(T::Reload);reload=refresh;
                        s.owner(|o|{apply(&mut o.browser,a);o.browser.hover=A::Idle;});
                        dirty=true;
                    }
                }
                IN_UP=>{
                    let b=i.pointer_button() as usize;
                    if b<3 && buttons[b] {
                        require(s.button(b as u32,false,i.pointer_modifiers() as u32,t))?;
                        buttons[b]=false;
                    }
                }
                IN_KEY=>{
                    let native=s.owner(|o| focused && o.browser.focus.is_none() && o.browser.panel.is_none() &&
                        !o.browser.tab().url().is_empty());
                    let m=i.y as u32;
                    let is_reload=i.x==0x3f || (i.x==0x13 && m&KEYMOD_CTRL as u32!=0);
                    if native && !chrome_shortcut(i.x,m) {
                        if let Some(k)=physical_key(i.x) {require(s.key(k,true,m,t))?;keys[i.x as usize]=true;}
                    } else {
                        if focused {require(s.focus(false))?;focused=false;buttons.fill(false);keys.fill(false);}
                        refresh=is_reload;reload=is_reload;
                        dirty|=s.owner(|o|key(&mut o.browser,i));
                    }
                }
                IN_KEY_UP=>{
                    if let Some(k)=physical_key(i.x) {
                        if keys[i.x as usize] {
                            require(s.key(k,false,i.y as u32,t))?;
                            keys[i.x as usize]=false;
                        }
                    }
                }
                IN_FOCUS_OUT=>{
                    require(s.focus(false))?;focused=false;buttons.fill(false);keys.fill(false);inside=false;
                    s.owner(|o|{o.browser.dismiss();o.browser.hover=A::Idle;});
                    dirty=true;
                }
                IN_FOCUS_IN=>{
                    refresh=s.owner(|o|o.browser.settings.theme==ThemeMode::System);
                    dirty|=refresh;
                }
                IN_SCROLL=>{
                    let panel=s.owner(|o|o.browser.panel);
                    if matches!(panel,Some(Panel::History|Panel::Bookmarks|Panel::Tabs)){
                        s.owner(|o|{
                            let b=&mut o.browser;
                            let len=if b.panel==Some(Panel::Tabs){b.tabs.len()}else{b.list().len()};
                            b.act(A::Scroll(i.x.signum()));b.offset=b.offset.min(len.saturating_sub(1));
                        });dirty=true;
                    }else if panel.is_none()&&inside&&!requested.is_empty(){
                        require(s.scroll(i.x,i.pointer_modifiers() as u32,t))?;
                    }
                }
                _=>{}
            },
            _=>{}
        }
    }
    Ok(())
}
fn run()->dunit::Result<()> {
    let connection=Window::connect(PixelFormat::Argb8888)?;
    let (w,h)=connection.screen_info().map(|s|(
        (s.work_area.w*79/100).clamp(580,1440),(s.work_area.h*80/100).clamp(360,920)
    )).unwrap_or((960,560));
    let win=connection.create(w,h)?;
    let browser=Browser::new(load().unwrap_or_else(||Settings::parse(DEFAULTS).unwrap()));
    let style=Appearance::load(browser.settings.theme).or_else(||Appearance::load(ThemeMode::Dark))
        .ok_or(dunit::Error(dunit::errno::EINVAL))?;
    let mut owner=Owner{win:Some(win),browser,style,viewport:Default::default(),icons:Icons::default(),hits:Vec::new()};
    owner.paint()?;
    let mut session=Session::new(owner,KEYMAP)?;
    let result=require(session.visible(false)).and_then(|_|event_loop(&mut session));
    let close=session.close();
    result.and(close)
}
#[no_mangle]
pub extern "C" fn wing_sdk_native_run()->i32 {
    if ATTEMPTED.swap(true,Ordering::AcqRel){return dunit::errno::EPIPE as i32;}
    match run(){Ok(())=>0,Err(e)=>{let _=dunit::println!("wing: native SDK failed {}",e);e.raw_os_error() as i32}}
}
#[panic_handler]
fn panic(info:&core::panic::PanicInfo<'_>)->! {dunit::__private::panic(info)}
