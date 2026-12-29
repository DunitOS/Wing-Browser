//! Native musl C/C++ main -> sealed Rust SDK owner proof.
//! A C callback borrows only the current unpublished content frame. No C
//! allocation ownership, second SDK session, _start or foreign GUI API.
#![no_std]
use core::{ffi::c_void, sync::atomic::{AtomicBool, Ordering}, time::Duration};
use dunit::window::{PixelFormat, Window, WindowEvent, IN_KEY};

const CHROME: u32 = 20;
const HEADER: u32 = 0xff442288;
const BODY: u32 = 0xff101020;
static ATTEMPTED: AtomicBool = AtomicBool::new(false);

// Function never stores the frame pointer. The C callback cannot unwind and
// must return 0 after writing the content rectangle, or negative status.
type PaintContent = extern "C" fn(*mut c_void, *mut u32, usize, u32, u32, u32) -> i32;

fn paint(win: &mut Window, ctx: *mut c_void, callback: PaintContent) -> dunit::Result<()> {
    let mut result = libdunit::EINVAL as i32;
    let mut actual = (0, 0);
    // SDK owns the unpublished backing and may retry this closure if a new
    // configure arrives. Only report the final successful native draw.
    win.draw(|frame| {
        let (w,h) = frame.size();
        actual = (w,h);
        let pixels = frame.pixels_mut();
        pixels.fill(BODY);
        result = libdunit::EINVAL as i32;
        if h <= CHROME || w == 0 { return; }
        let header_words = w as usize * CHROME as usize;
        pixels[..header_words].fill(HEADER);
        result = callback(ctx,pixels.as_mut_ptr(),pixels.len(),w,h,CHROME);
        if result == 0 && !pixels[..header_words].iter().all(|&p|p == HEADER) {
            result = libdunit::EIO as i32;
        }
    })?;
    if result != 0 { return Err(dunit::Error(libdunit::EIO)); }
    dunit::println!("WING_MIXED_NATIVE_DRAW_PASS {}x{} chrome={}",actual.0,actual.1,CHROME)?;
    Ok(())
}

fn run(ctx: *mut c_void, callback: PaintContent) -> dunit::Result<()> {
    // Exactly one native SDK connection and one window.
    let connection = Window::connect(PixelFormat::Argb8888)?;
    let mut win = connection.create(320,220)?;
    paint(&mut win,ctx,callback)?;
    let mut key = false;
    let mut resized = false;
    for _ in 0..6000 {
        match win.next_event(Duration::from_millis(10))? {
            Some(WindowEvent::Input(i)) if i.kind == IN_KEY && i.x == 0x1e => {
                if !key { dunit::println!("WING_MIXED_NATIVE_KEY_PASS scancode=30")?; }
                key = true;
            }
            Some(WindowEvent::Resized { width,height }) => {
                paint(&mut win,ctx,callback)?;
                if (width,height)!=(320,220) {
                    resized=true;
                    dunit::println!("WING_MIXED_NATIVE_RESIZE_PASS {}x{}",width,height)?;
                }
            }
            Some(WindowEvent::CloseRequested) => {
                if !key || !resized {return Err(dunit::Error(libdunit::EIO));}
                win.close()?;
                dunit::println!("WING_MIXED_RUST_SDK_CLOSE_PASS")?;
                return Ok(());
            }
            _ => {}
        }
    }
    Err(dunit::Error(libdunit::EAGAIN))
}

#[no_mangle]
pub extern "C" fn wing_sdk_witness_run(ctx:*mut c_void, callback:Option<PaintContent>)->i32 {
    let Some(callback)=callback else {return libdunit::EINVAL as i32;};
    if ctx.is_null() {return libdunit::EINVAL as i32;}
    // SDK's process inbox cannot be reopened/reentered, even after failure.
    if ATTEMPTED.swap(true,Ordering::AcqRel) {return libdunit::EPIPE as i32;}
    match run(ctx,callback) {
        Ok(())=>0,
        Err(e)=>{let _=dunit::println!("WING_MIXED_RUST_FAIL {}",e);e.raw_os_error() as i32}
    }
}
#[panic_handler]
fn panic(info:&core::panic::PanicInfo<'_>)->! {dunit::__private::panic(info)}
