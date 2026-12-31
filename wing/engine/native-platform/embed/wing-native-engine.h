#ifndef WING_NATIVE_ENGINE_H
#define WING_NATIVE_ENGINE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Native WPE UI process, owned by the one existing Rust SDK window owner.
 * This interface does not create another native window or expose GLib/WPE
 * object pointers to Rust. All calls belong to the same owner thread.
 * Source-only integration candidate: full Dunit WPE build required. */
typedef struct WingNativeEngine WingNativeEngine;
typedef int (*WingNativePresent)(void *owner, const void *argb, size_t bytes,
                                uint32_t width, uint32_t height, size_t stride);

typedef struct {
    uint32_t loading;
    uint32_t can_go_back;
    uint32_t can_go_forward;
    uint32_t phase; /* WingLoadPhase in native-load.h */
    double progress;
    size_t uri_bytes; /* UTF-8 length excluding NUL */
    size_t title_bytes; /* display title, omitted above 64 KiB */
    uint64_t serial; /* increments on a genuine top-level LOAD_STARTED */
} WingNativeState;

/* owner is already a live SDK owner. present is synchronous and must return
 * 0 only after the actual matching SDK Window::draw frame completes. No
 * callback may re-enter this engine. A process creates at most one engine,
 * even after a failure or close. error receives a bounded diagnostic. */
WingNativeEngine *wing_native_engine_new(
    void *owner, WingNativePresent present,
    const char *keymap, size_t keymap_length,
    uint32_t width, uint32_t height,
    char *error, size_t error_capacity);

/* Run at most budget GLib dispatch iterations nonblocking (1..32).
 * Call only outside any active SDK frame/owner borrow. No nested main loop. */
int wing_native_engine_pump(WingNativeEngine *, uint32_t budget);
int wing_native_engine_resize(WingNativeEngine *, uint32_t width, uint32_t height);
int wing_native_engine_visible(WingNativeEngine *, int visible);
int wing_native_engine_focus(WingNativeEngine *, int focused);

/* Only explicit HTTP(S) navigation or the internal blank page; no external
 * transport, host process, or added network authority. Byte span is borrowed
 * for the duration of the call. */
int wing_native_engine_load_uri(WingNativeEngine *, const char *uri, size_t bytes);
int wing_native_engine_reload(WingNativeEngine *);
int wing_native_engine_stop(WingNativeEngine *);
int wing_native_engine_go_back(WingNativeEngine *);
int wing_native_engine_go_forward(WingNativeEngine *);

/* Return 0 after copying both complete NUL-terminated strings. Return -2
 * with required lengths in state if either capacity is insufficient (no
 * partial string copies). Other errors return -1. No borrowed text escapes. */
int wing_native_engine_state(WingNativeEngine *, WingNativeState *state,
                             char *uri, size_t uri_capacity,
                             char *title, size_t title_capacity);

/* Input coordinates are content-local. Native owner hit-tests, retains
 * matching press/release ownership, and provides real physical XKB keycodes;
 * a successful call means forwarded to the content adapter, not proof that
 * a page consumed the input. */
int wing_native_engine_pointer(WingNativeEngine *, int32_t x, int32_t y, uint32_t modifiers, uint32_t time);
int wing_native_engine_pointer_leave(WingNativeEngine *, uint32_t modifiers, uint32_t time);
int wing_native_engine_button(WingNativeEngine *, uint32_t native_button, int pressed, uint32_t modifiers, uint32_t time);
int wing_native_engine_scroll(WingNativeEngine *, int32_t notches, uint32_t modifiers, uint32_t time);
int wing_native_engine_key(WingNativeEngine *, uint32_t xkb_keycode, int pressed, uint32_t modifiers, uint32_t time);

/* Closes WebKit before releasing its display. The Rust owner must stay live
 * until this returns. A nonzero return means the engine was not destroyed. */
int wing_native_engine_close(WingNativeEngine *);

#ifdef __cplusplus
}
#endif
#endif
