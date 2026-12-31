//! Single stable SDK owner with an engine outside its Rust borrow domain.
//! Every FFI call is made with no Owner reference alive.
use alloc::{boxed::Box,string::String};
use core::ffi::c_void;
use crate::{native_owner::{Owner,present},native_web as ffi};

pub struct Session {
    owner:*mut Owner,
    engine:*mut ffi::Engine,
    geometry:(u32,u32),
}
impl Session {
    pub fn new(owner:Owner,keymap:&[u8])->Result<Self,dunit::Error> {
        let geometry=owner.geometry().ok_or(dunit::Error(dunit::errno::EINVAL))?;
        let owner=Box::into_raw(Box::new(owner));
        let mut error=[0u8;512];
        let engine=unsafe { ffi::wing_native_engine_new(owner.cast::<c_void>(),present,keymap.as_ptr().cast(),keymap.len(),geometry.0,geometry.1,error.as_mut_ptr().cast(),error.len()) };
        if engine.is_null() {
            let end=error.iter().position(|&b|b==0).unwrap_or(error.len());
            if let Ok(msg)=core::str::from_utf8(&error[..end]) { let _=dunit::println!("wing: native WPE {}",msg); }
            // The one-shot C constructor may have registered process-global
            // WPE objects; retain Owner until process termination on failure.
            return Err(dunit::Error(dunit::errno::EIO));
        }
        Ok(Self { owner,engine,geometry })
    }
    // A closure cannot return a borrow of owner. No engine call is possible
    // inside it because the caller exclusively borrows Session.
    pub fn owner<R>(&mut self,f:impl FnOnce(&mut Owner)->R)->R {
        unsafe { f(&mut *self.owner) }
    }
    pub fn pump(&mut self)->bool { unsafe { ffi::wing_native_engine_pump(self.engine,32)>=0 } }
    pub fn resize(&mut self)->bool {
        let Some(g)=self.owner(|o|o.geometry()) else {return false;};
        if g==self.geometry {return true;}
        if unsafe { ffi::wing_native_engine_resize(self.engine,g.0,g.1) }!=0 {return false;}
        self.geometry=g;
        true
    }
    pub fn navigate(&mut self,url:&str)->bool { unsafe {ffi::wing_native_engine_load_uri(self.engine,url.as_ptr().cast(),url.len())==0} }
    pub fn reload(&mut self)->bool { unsafe {ffi::wing_native_engine_reload(self.engine)==0} }
    pub fn stop(&mut self)->bool { unsafe {ffi::wing_native_engine_stop(self.engine)==0} }
    pub fn visible(&mut self,v:bool)->bool { unsafe {ffi::wing_native_engine_visible(self.engine,v as i32)==0} }
    pub fn focus(&mut self,v:bool)->bool {unsafe {ffi::wing_native_engine_focus(self.engine,v as i32)==0}}
    pub fn state(&mut self)->Option<(ffi::State,Option<String>,String)> {unsafe{ffi::read_state(self.engine)}}
    pub fn pointer(&mut self,x:i32,y:i32,m:u32,t:u32)->bool {unsafe{ffi::wing_native_engine_pointer(self.engine,x,y,m,t)==0}}
    pub fn leave(&mut self,m:u32,t:u32)->bool {unsafe{ffi::wing_native_engine_pointer_leave(self.engine,m,t)==0}}
    pub fn button(&mut self,b:u32,down:bool,m:u32,t:u32)->bool {unsafe{ffi::wing_native_engine_button(self.engine,b,down as i32,m,t)==0}}
    pub fn key(&mut self,k:u32,down:bool,m:u32,t:u32)->bool {unsafe{ffi::wing_native_engine_key(self.engine,k,down as i32,m,t)==0}}
    pub fn scroll(&mut self,n:i32,m:u32,t:u32)->bool {unsafe{ffi::wing_native_engine_scroll(self.engine,n,m,t)==0}}
    /// Must be called by the sole main-thread owner; no engine calls after
    /// close. On failed close retain Owner until process exit.
    pub fn close(mut self)->dunit::Result<()> {
        if unsafe {ffi::wing_native_engine_close(self.engine)}!=0 {return Err(dunit::Error(dunit::errno::EIO));}
        self.engine=core::ptr::null_mut();
        // Keep the one callback target allocation alive through process
        // termination, even if a process-global WPE object still references
        // the display. Remove window ownership, so any later callback refuses.
        let win=unsafe { (&mut *self.owner).win.take() };
        self.owner=core::ptr::null_mut();
        match win {Some(w)=>w.close(),None=>Err(dunit::Error(dunit::errno::EPIPE))}
    }
}
