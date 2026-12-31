//! Exact SDK paint and callback owner contract. The engine handle lives in
//! the outer event loop, not in this object, so painting cannot re-enter it.
use alloc::vec::Vec;
use core::{ffi::{c_void,c_int},mem};
use dunit::{canvas::Surface,window::Window};
use crate::{model::{Browser,Action},paint::{Paint,Icons,Hit,target},theme::Appearance,native_web::Viewport,view};

pub struct Owner {
    pub win: Option<Window>,
    pub browser: Browser,
    pub style: Appearance,
    pub viewport: Viewport,
    pub icons: Icons,
    pub hits: Vec<Hit>,
}
impl Owner {
    pub fn geometry(&self)->Option<(u32,u32)> {
        let (w,h)=self.win.as_ref()?.size();
        let top=view::content_top(&self.browser);
        let height=(h as i32).checked_sub(top)?;
        if w==0 || height<=0 { return None; }
        Some((w,height as u32))
    }
    pub fn paint(&mut self)->dunit::Result<bool> {
        let mut copied=false;
        let b=&self.browser;
        let style=&self.style;
        let web=&self.viewport;
        let icons=&mut self.icons;
        let hits=&mut self.hits;
        self.win.as_mut().ok_or(dunit::Error(dunit::errno::EPIPE))?.draw(|frame| {
            let (w,h)=frame.size();
            hits.clear();
            // The closure can retry after resize. Retain only final status.
            let mut p=Paint { s:Surface::new(frame.pixels_mut(),w as usize,h as usize),
                font:&style.font,icons:&mut *icons,hits:&mut *hits,hover:b.hover,palette:style.palette,
                width:w as i32,height:h as i32 };
            copied=view::draw(&mut p,b,web);
        })?;
        Ok(copied)
    }
    pub fn content_hit(&self,x:i32,y:i32)->bool {
        let Some(win)=self.win.as_ref() else { return false; };
        let (w,h)=win.size();
        !self.viewport.failed && !self.browser.tab().url().is_empty() && self.browser.panel.is_none() &&
            x>=0 && x<w as i32 && y>=view::content_top(&self.browser) && y<h as i32 &&
            target(&self.hits,x,y)==Action::Idle
    }
}
/// Owner is a stable heap allocation exclusively borrowed for the synchronous
/// callback. Outer loop must not hold any reference into Owner when entering
/// C; it must retain the allocation through engine close. No engine call here.
pub unsafe extern "C" fn present(ctx:*mut c_void,argb:*const c_void,bytes:usize,w:u32,h:u32,stride:usize)->c_int {
    if ctx.is_null() { return -1; }
    let owner=unsafe { &mut *ctx.cast::<Owner>() };
    if owner.viewport.failed || owner.browser.tab().url().is_empty() || owner.geometry()!=Some((w,h)) { return -1; }
    let Some(next)= (unsafe { Viewport::from_frame(argb,bytes,w,h,stride) }) else { return -1; };
    let previous=mem::replace(&mut owner.viewport,next);
    match owner.paint() {
        Ok(true) => { // actual matching SDK frame and FRAME_DONE
            #[cfg(feature="acceptance-trace")]
            let _=dunit::println!("WING-ACCEPT sdk-draw-ok pid={} width={} height={}",dunit::process::id(),w,h);
            0
        }
        _ => { owner.viewport=previous; -1 }
    }
}
