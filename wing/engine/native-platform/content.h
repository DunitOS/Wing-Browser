#ifndef WING_WPE_CONTENT_H
#define WING_WPE_CONTENT_H
#include <wpe/wpe-platform.h>
#include <stddef.h>
#include <stdint.h>
G_BEGIN_DECLS
/* Private same-process Wing engine boundary. Owner must already hold its
 * single native SDK Window. No compositor connection is opened here. */
typedef int (*WingContentPresent)(void *owner,const void *argb,size_t bytes,
                                  uint32_t width,uint32_t height,size_t stride);
typedef struct {
    void *owner;
    /* Borrowed source valid only until callback returns. Return 0 ONLY after
     * Wing's SDK draw callback copied this exact content into its existing
     * Window and actual FRAME_DONE was received. Nonzero refuses the frame. */
    WingContentPresent present;
} WingContentSink;
WPEDisplay *wing_content_display_new(const WingContentSink *sink,const char *keymap,
                                     gsize length,uint32_t width,uint32_t height,GError **error);
/* Owner supplies current web content dimensions, excluding native chrome. */
gboolean wing_content_resize(WPEDisplay *display,uint32_t width,uint32_t height);
void wing_content_visible(WPEDisplay *display,gboolean visible);
void wing_content_block_presentation(WPEDisplay *display,gboolean blocked);
#ifdef WING_ACCEPTANCE_TRACE
/* Test-only observation of the genuine committed navigation gate. It cannot
 * enable presentation or assert pixel freshness for an unrelated frame. */
void wing_content_trace_commit(WPEDisplay *display,uint64_t serial,uint32_t phase);
#endif
void wing_content_focus(WPEDisplay *display,gboolean focused);
/* Coordinates relative to the web content rectangle. Owner performs hit test.
 * Timestamp is monotonic milliseconds; modifiers are Dunit SHIFT=1 CTRL=2 ALT=4 SUPER=8. */
void wing_content_pointer(WPEDisplay *display,int32_t x,int32_t y,uint32_t modifiers,uint32_t time);
void wing_content_pointer_leave(WPEDisplay *display,uint32_t modifiers,uint32_t time);
void wing_content_button(WPEDisplay *display,uint32_t native_button,gboolean pressed,uint32_t modifiers,uint32_t time);
void wing_content_scroll(WPEDisplay *display,int32_t native_notches,uint32_t modifiers,uint32_t time);
/* Native owner maps its actual physical PC scancode to XKB keycode (no Unicode
 * fabricated into a physical key). XKB map performs the actual translation. */
void wing_content_key(WPEDisplay *display,uint32_t xkb_keycode,gboolean pressed,uint32_t modifiers,uint32_t time);
/* Called by native Wing Window::draw callback while Frame pixels are borrowed;
 * only the content rectangle is overwritten. No destination/source retained. */
int wing_content_blit_argb(uint32_t *frame,size_t frame_words,uint32_t frame_width,
                       uint32_t frame_height,uint32_t left,uint32_t top,
                       const void *argb,size_t bytes,uint32_t content_width,
                       uint32_t content_height,size_t stride);
G_END_DECLS
#endif
