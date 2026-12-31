//! Native WPE ABI, pinned to embed/wing-native-engine.h. Source-only.
use alloc::{vec, vec::Vec, string::String};
use core::ffi::{c_char,c_int,c_void};
#[repr(C)] pub struct Engine { _opaque: [u8; 0] }
pub type Present = unsafe extern "C" fn(*mut c_void,*const c_void,usize,u32,u32,usize)->c_int;
#[repr(C)] #[derive(Default)]
pub struct State {
    pub loading:u32, pub can_go_back:u32, pub can_go_forward:u32, pub phase:u32,
    pub progress:f64, pub uri_bytes:usize, pub title_bytes:usize, pub serial:u64,
}
// Mirror the private phase tags in native-load.h, not upstream WebKit enum values.
pub const COMMITTED:u32=2;
pub const FINISHED:u32=3;
pub const FAILED:u32=4;
pub const TERMINATED:u32=5;
const _: () = {
    assert!(core::mem::size_of::<State>() == 48);
    assert!(core::mem::offset_of!(State,phase) == 12);
    assert!(core::mem::offset_of!(State,progress) == 16);
    assert!(core::mem::offset_of!(State,serial) == 40);
};
extern "C" {
    pub fn wing_native_engine_new(owner:*mut c_void,present:Present,keymap:*const c_char,keymap_length:usize,width:u32,height:u32,error:*mut c_char,error_capacity:usize)->*mut Engine;
    pub fn wing_native_engine_pump(engine:*mut Engine,budget:u32)->c_int;
    pub fn wing_native_engine_resize(engine:*mut Engine,width:u32,height:u32)->c_int;
    pub fn wing_native_engine_visible(engine:*mut Engine,visible:c_int)->c_int;
    pub fn wing_native_engine_focus(engine:*mut Engine,focused:c_int)->c_int;
    pub fn wing_native_engine_load_uri(engine:*mut Engine,uri:*const c_char,bytes:usize)->c_int;
    pub fn wing_native_engine_reload(engine:*mut Engine)->c_int;
    pub fn wing_native_engine_stop(engine:*mut Engine)->c_int;
    pub fn wing_native_engine_state(engine:*mut Engine,state:*mut State,uri:*mut c_char,uri_capacity:usize,title:*mut c_char,title_capacity:usize)->c_int;
    pub fn wing_native_engine_pointer(engine:*mut Engine,x:i32,y:i32,modifiers:u32,time:u32)->c_int;
    pub fn wing_native_engine_pointer_leave(engine:*mut Engine,modifiers:u32,time:u32)->c_int;
    pub fn wing_native_engine_button(engine:*mut Engine,button:u32,pressed:c_int,modifiers:u32,time:u32)->c_int;
    pub fn wing_native_engine_scroll(engine:*mut Engine,notches:i32,modifiers:u32,time:u32)->c_int;
    pub fn wing_native_engine_key(engine:*mut Engine,keycode:u32,pressed:c_int,modifiers:u32,time:u32)->c_int;
    pub fn wing_native_engine_close(engine:*mut Engine)->c_int;
    fn wing_content_blit_argb(frame:*mut u32,words:usize,width:u32,height:u32,left:u32,top:u32,argb:*const c_void,bytes:usize,content_width:u32,content_height:u32,stride:usize)->c_int;
}

// A bounded owned copy solely for chrome-only redraws. Does not publish a
// frame until the owner completes the matching Window::draw.
#[derive(Default)]
pub struct Viewport {
    pixels:Vec<u8>, width:u32, height:u32, stride:usize,
    pub failed:bool,
}
impl Viewport {
    /// Caller is the synchronous WPE present callback. The input must remain
    /// valid for this call; no borrowed pointer is retained.
    pub unsafe fn from_frame(argb:*const c_void,bytes:usize,width:u32,height:u32,stride:usize)->Option<Self> {
        if argb.is_null() || width==0 || height==0 || width>4096 || height>4096 { return None; }
        let row=(width as usize).checked_mul(4)?;
        let needed=(height as usize-1).checked_mul(stride)?.checked_add(row)?;
        if stride<row || needed>bytes || needed>64*1024*1024 { return None; }
        let mut pixels=Vec::new();
        pixels.try_reserve_exact(needed).ok()?;
        pixels.extend_from_slice(unsafe { core::slice::from_raw_parts(argb.cast::<u8>(),needed) });
        Some(Self { pixels,width,height,stride,failed:false })
    }
    pub fn draw(&self,dst:&mut [u32],w:i32,h:i32,top:i32)->bool {
        if self.pixels.is_empty() || w<=0 || top<0 || h<=top ||
           self.width!=w as u32 || self.height!=(h-top) as u32 { return false; }
        unsafe { wing_content_blit_argb(dst.as_mut_ptr(),dst.len(),w as u32,h as u32,0,top as u32,self.pixels.as_ptr().cast(),self.pixels.len(),self.width,self.height,self.stride)==0 }
    }
}

/// Caller holds no mutable Rust owner reference during FFI; callbacks may
/// borrow it synchronously. Two-pass bounded state copy, no borrowed C text.
pub unsafe fn read_state(engine:*mut Engine)->Option<(State,Option<String>,String)> {
    let mut state=State::default();
    if unsafe { wing_native_engine_state(engine,&mut state,core::ptr::null_mut(),0,core::ptr::null_mut(),0) } != -2 { return None; }
    if state.uri_bytes>64*1024 || state.title_bytes>64*1024 { return Some((state,None,String::new())); }
    let mut uri=vec![0;state.uri_bytes+1];
    let mut title=vec![0;state.title_bytes+1];
    if unsafe { wing_native_engine_state(engine,&mut state,uri.as_mut_ptr().cast(),uri.len(),title.as_mut_ptr().cast(),title.len()) }!=0 { return None; }
    uri.truncate(state.uri_bytes); title.truncate(state.title_bytes);
    Some((state,String::from_utf8(uri).ok(),String::from_utf8(title).unwrap_or_default()))
}
