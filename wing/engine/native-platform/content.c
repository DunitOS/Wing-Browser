#include "content.h"
#include "keymap.h"
#ifdef WING_ACCEPTANCE_TRACE
#include "embed/native-load.h"
#include <inttypes.h>
#include <stdio.h>
#endif

typedef struct {
    WPEDisplay parent;
    WingContentSink sink;
    GThread *owner_thread;
    WPEKeymap *keymap;
    WPEView *view; /* weak */
    WPEToplevel *toplevel; /* weak */
    uint32_t width,height;
    gboolean connected,visible,focused,in_present,inside,presentation_blocked;
    double x,y;
    WPEModifiers key_mods,buttons;
#ifdef WING_ACCEPTANCE_TRACE
    uint64_t trace_serial, trace_frame;
    uint32_t trace_phase;
#endif
} WingDisplay;
typedef struct {WPEDisplayClass parent;} WingDisplayClass;
typedef struct {WPEToplevel parent;} WingToplevel;
typedef struct {WPEToplevelClass parent;} WingToplevelClass;
typedef struct {WPEView parent;WPEBuffer *committed;} WingView;
typedef struct {WPEViewClass parent;} WingViewClass;
G_DEFINE_TYPE(WingDisplay,wing_display,WPE_TYPE_DISPLAY)
G_DEFINE_TYPE(WingToplevel,wing_toplevel,WPE_TYPE_TOPLEVEL)
G_DEFINE_TYPE(WingView,wing_view,WPE_TYPE_VIEW)

static gboolean geometry(uint32_t w,uint32_t h) {return w&&h&&w<=4096&&h<=4096;}
static WingDisplay *owner(WPEDisplay *d) {
    if (!d || !G_TYPE_CHECK_INSTANCE_TYPE(d,wing_display_get_type())) return NULL;
    WingDisplay *p=(WingDisplay*)d;
    return p->owner_thread==g_thread_self()?p:NULL;
}
static void release(WingView *v) {
    WPEBuffer *old=g_steal_pointer(&v->committed);
    if (old) {wpe_view_buffer_released(WPE_VIEW(v),old);g_object_unref(old);}
}
static gboolean can_map(WPEView *v) {
    WingDisplay *d=owner(wpe_view_get_display(v));
    return d&&d->connected&&d->visible&&wpe_view_get_toplevel(v)!=NULL;
}
static void changed(WPEView *v,GParamSpec *param,gpointer data) {
    (void)param;(void)data;
    WingDisplay *d=owner(wpe_view_get_display(v));
    if (!d || !can_map(v)) {
        wpe_view_focus_out(v);wpe_view_unmap(v);
        return;
    }
    wpe_view_resized(v,(int)d->width,(int)d->height);
    wpe_view_map(v);
    if (d->focused) wpe_view_focus_in(v);
}
static void view_constructed(GObject *o) {
    G_OBJECT_CLASS(wing_view_parent_class)->constructed(o);
    g_signal_connect(o,"notify::toplevel",G_CALLBACK(changed),NULL);
}
static void view_dispose(GObject *o) {
    g_signal_handlers_disconnect_by_func(o,G_CALLBACK(changed),NULL);
    release((WingView*)o);
    G_OBJECT_CLASS(wing_view_parent_class)->dispose(o);
}
static gboolean render(WPEView *v,WPEBuffer *b,const WPERectangle *damage,
                        guint n_damage,GError **error) {
    (void)damage;(void)n_damage;
    WingDisplay *d=owner(wpe_view_get_display(v));
    if (!d || d->presentation_blocked || d->in_present || !can_map(v) || !wpe_view_get_mapped(v)
        || wpe_buffer_get_display(b)!=WPE_DISPLAY(d)
        || !WPE_IS_BUFFER_SHM(b) || wpe_buffer_get_rendering_fence(b)>=0
        || wpe_buffer_shm_get_format(WPE_BUFFER_SHM(b))!=WPE_PIXEL_FORMAT_ARGB8888) {
        g_set_error_literal(error,WPE_VIEW_ERROR,WPE_VIEW_ERROR_RENDER_FAILED,
                            "Wing requires mapped unfenced ARGB8888 SHM on its SDK owner");
        return FALSE;
    }
    int w=wpe_buffer_get_width(b),h=wpe_buffer_get_height(b);
    if (w!=(int)d->width || h!=(int)d->height || !geometry(w,h)) {
        g_set_error_literal(error,WPE_VIEW_ERROR,WPE_VIEW_ERROR_RENDER_FAILED,
                            "Wing content geometry changed");
        return FALSE;
    }
    GBytes *bytes=wpe_buffer_shm_get_data(WPE_BUFFER_SHM(b));
    gsize length=0;
    const void *p=bytes?g_bytes_get_data(bytes,&length):NULL;
    size_t stride=wpe_buffer_shm_get_stride(WPE_BUFFER_SHM(b));
    if (!p || length>4096u*4096u*4u || stride<(size_t)w*4u || stride>4096u*4u
        || stride%4 || (size_t)(h-1)*stride+(size_t)w*4u>length) {
        g_set_error_literal(error,WPE_VIEW_ERROR,WPE_VIEW_ERROR_RENDER_FAILED,
                            "Wing content SHM bounds invalid");
        return FALSE;
    }
#ifdef WING_ACCEPTANCE_TRACE
    /* Hash exactly the visible incoming ARGB rows, not stride padding. This
     * is observation only, never a renderer or a substitute SDK frame. Compute
     * while WPEBuffer still owns its borrowed GBytes. */
    uint64_t trace_hash=UINT64_C(14695981039346656037);
    const uint8_t *trace_src=p;
    for (int y=0;y<h;++y) for (size_t x=0;x<(size_t)w*4u;++x) {
        trace_hash^=trace_src[(size_t)y*stride+x];
        trace_hash*=UINT64_C(1099511628211);
    }
#endif
    /* The only presentation path: actual existing Wing SDK Window owner.
     * Its callback may not recurse into WPE or retain these borrowed bytes. */
    d->in_present=TRUE;
    int rc=d->sink.present(d->sink.owner,p,length,w,h,stride);
    d->in_present=FALSE;
    if (rc) {
        g_set_error(error,WPE_VIEW_ERROR,WPE_VIEW_ERROR_RENDER_FAILED,
                    "Wing SDK frame not presented (%d)",rc);
        return FALSE;
    }
    WingView *view=(WingView*)v;
    if (view->committed!=b) {
        release(view);
        view->committed=g_object_ref(b);
    }
    /* Callback contract: actual FRAME_DONE for this exact web-content copy. */
#ifdef WING_ACCEPTANCE_TRACE
    uint64_t trace_serial=d->trace_serial,trace_frame=++d->trace_frame;
    uint32_t trace_phase=d->trace_phase;
#endif
    wpe_view_buffer_rendered(v,b);
#ifdef WING_ACCEPTANCE_TRACE
    if (!trace_serial || (trace_phase!=WING_LOAD_COMMITTED && trace_phase!=WING_LOAD_FINISHED))
        fprintf(stdout,"WING-ACCEPT failure event=present-without-commit\n");
    else
        fprintf(stdout,"WING-ACCEPT present serial=%" PRIu64 " frame=%" PRIu64
            " phase=%" PRIu32 " width=%d height=%d stride=%zu hash=%016" PRIx64 "\n",
            trace_serial,trace_frame,trace_phase,w,h,stride,trace_hash);
    fflush(stdout);
#endif
    return TRUE;
}
static void wing_view_class_init(WingViewClass *c) {
    G_OBJECT_CLASS(c)->constructed=view_constructed;
    G_OBJECT_CLASS(c)->dispose=view_dispose;
    WPE_VIEW_CLASS(c)->can_be_mapped=can_map;
    WPE_VIEW_CLASS(c)->render_buffer=render;
}
static void wing_view_init(WingView *v) {(void)v;}
static void wing_toplevel_class_init(WingToplevelClass *c) {(void)c;}
static void wing_toplevel_init(WingToplevel *t) {(void)t;}

static gboolean connect_display(WPEDisplay *d,GError **error) {
    WingDisplay *p=owner(d);
    if (!p || !p->sink.present || !p->keymap || !geometry(p->width,p->height)) {
        g_set_error_literal(error,WPE_DISPLAY_ERROR,WPE_DISPLAY_ERROR_NOT_SUPPORTED,
                           "Wing content owner, geometry and keyboard map required");
        return FALSE;
    }
    /* Logical WPE display attachment only; the native Window is already
     * connected by the caller. There is deliberately no compositor API here. */
    p->connected=TRUE;
    wpe_display_set_available_input_devices(d,WPE_AVAILABLE_INPUT_DEVICE_MOUSE|
                                              WPE_AVAILABLE_INPUT_DEVICE_KEYBOARD);
    return TRUE;
}
static WPEView *create_view(WPEDisplay *d) {
    WingDisplay *p=owner(d);
    if (!p || !p->connected || p->view) return NULL;
    p->view=WPE_VIEW(g_object_new(wing_view_get_type(),"display",d,NULL));
    g_object_add_weak_pointer(G_OBJECT(p->view),(gpointer*)&p->view);
    return p->view;
}
static WPEToplevel *create_toplevel(WPEDisplay *d,guint max_views) {
    WingDisplay *p=owner(d);
    if (!p || !p->connected || p->toplevel || max_views!=1) return NULL;
    p->toplevel=WPE_TOPLEVEL(g_object_new(wing_toplevel_get_type(),"display",d,"max-views",1u,NULL));
    g_object_add_weak_pointer(G_OBJECT(p->toplevel),(gpointer*)&p->toplevel);
    wpe_toplevel_resized(p->toplevel,(int)p->width,(int)p->height);
    return p->toplevel;
}
static WPEKeymap *get_keymap(WPEDisplay *d) {return ((WingDisplay*)d)->keymap;}
static void display_dispose(GObject *o) {
    WingDisplay *p=(WingDisplay*)o;
    p->connected=FALSE;
    if (p->view) {
        g_object_remove_weak_pointer(G_OBJECT(p->view),(gpointer*)&p->view);
        p->view=NULL;
    }
    if (p->toplevel) {
        g_object_remove_weak_pointer(G_OBJECT(p->toplevel),(gpointer*)&p->toplevel);
        p->toplevel=NULL;
    }
    g_clear_object(&p->keymap);
    G_OBJECT_CLASS(wing_display_parent_class)->dispose(o);
}
static void wing_display_class_init(WingDisplayClass *c) {
    G_OBJECT_CLASS(c)->dispose=display_dispose;
    WPEDisplayClass *d=WPE_DISPLAY_CLASS(c);
    d->connect=connect_display;d->create_view=create_view;d->create_toplevel=create_toplevel;d->get_keymap=get_keymap;
}
static void wing_display_init(WingDisplay *d) {(void)d;}
WPEDisplay *wing_content_display_new(const WingContentSink *sink,const char *map,gsize length,
                                     uint32_t w,uint32_t h,GError **error) {
    if (!sink || !sink->present || !geometry(w,h)) {
        g_set_error_literal(error,WPE_DISPLAY_ERROR,WPE_DISPLAY_ERROR_NOT_SUPPORTED,
                           "Wing content owner and geometry are required");
        return NULL;
    }
    WPEKeymap *keymap=wpe_dunit_keymap_new(map,length,error);
    if (!keymap) return NULL;
    WingDisplay *d=g_object_new(wing_display_get_type(),NULL);
    d->sink=*sink;d->owner_thread=g_thread_self();d->keymap=keymap;
    d->width=w;d->height=h;d->visible=TRUE;
    return WPE_DISPLAY(d);
}
gboolean wing_content_resize(WPEDisplay *display,uint32_t w,uint32_t h) {
    WingDisplay *d=owner(display);
    if (!d || !d->connected || d->in_present || !geometry(w,h)) return FALSE;
    d->width=w;d->height=h;
    if (d->toplevel) wpe_toplevel_resized(d->toplevel,(int)w,(int)h);
    if (d->view) wpe_view_resized(d->view,(int)w,(int)h);
    return TRUE;
}
/* Synchronous private UI-process gate. Unlike visibility, this never calls
 * into WebKit, starts a draw, or changes the lifetime of an input buffer. */
void wing_content_block_presentation(WPEDisplay *display,gboolean blocked) {
    WingDisplay *d=owner(display);
    if (d) {
        d->presentation_blocked=!!blocked;
#ifdef WING_ACCEPTANCE_TRACE
        if (blocked) { d->trace_serial=0; d->trace_phase=0; }
#endif
    }
}
#ifdef WING_ACCEPTANCE_TRACE
void wing_content_trace_commit(WPEDisplay *display,uint64_t serial,uint32_t phase) {
    WingDisplay *d=owner(display);
    if (d) { d->trace_serial=serial; d->trace_phase=phase; }
}
#endif
void wing_content_visible(WPEDisplay *display,gboolean visible) {
    WingDisplay *d=owner(display);
    if (!d || d->in_present) return;
    d->visible=!!visible;
    if (d->view) {
        wpe_view_set_visible(d->view,d->visible);
        if (!d->visible) {
            wpe_view_focus_out(d->view);wpe_view_unmap(d->view);
            d->focused=FALSE;d->inside=FALSE;d->buttons=0;d->key_mods=0;
            wpe_dunit_keymap_set_modifiers(d->keymap,0);
        }
    }
}
void wing_content_focus(WPEDisplay *display,gboolean focused) {
    WingDisplay *d=owner(display);
    if (!d || d->in_present) return;
    d->focused=!!focused&&d->visible;
    if (d->toplevel) wpe_toplevel_state_changed(d->toplevel,d->focused?
                                 WPE_TOPLEVEL_STATE_ACTIVE:WPE_TOPLEVEL_STATE_NONE);
    if (d->view) {
        if (d->focused) wpe_view_focus_in(d->view);
        else wpe_view_focus_out(d->view);
    }
    if (!d->focused) {
        d->key_mods=0;d->buttons=0;
        wpe_dunit_keymap_set_modifiers(d->keymap,0);
    }
}
static WPEModifiers mods(WingDisplay *d,uint32_t m) {
    WPEModifiers out=0;
    if (m&1) out|=WPE_MODIFIER_KEYBOARD_SHIFT;
    if (m&2) out|=WPE_MODIFIER_KEYBOARD_CONTROL;
    if (m&4) out|=WPE_MODIFIER_KEYBOARD_ALT;
    if (m&8) out|=WPE_MODIFIER_KEYBOARD_META;
    d->key_mods=out;
    wpe_dunit_keymap_set_modifiers(d->keymap,out);
    return out|d->buttons;
}
static WingDisplay *input(WPEDisplay *display) {
    WingDisplay *d=owner(display);
    return d&&d->view&&d->connected&&d->visible&&!d->in_present&&wpe_view_get_mapped(d->view)?d:NULL;
}
static void emit(WingDisplay *d,WPEEvent *e) {
    if (!e) return;
    wpe_view_event(d->view,e);
    wpe_event_unref(e);
}
void wing_content_pointer(WPEDisplay *display,int32_t x,int32_t y,uint32_t m,uint32_t time) {
    WingDisplay *d=input(display);
    if (!d) return;
    if (x<0 || y<0 || x>=(int32_t)d->width || y>=(int32_t)d->height) {
        wing_content_pointer_leave(display,m,time);
        return;
    }
    WPEEventType kind=d->inside?WPE_EVENT_POINTER_MOVE:WPE_EVENT_POINTER_ENTER;
    double dx=d->inside?x-d->x:0,dy=d->inside?y-d->y:0;
    d->inside=TRUE;d->x=x;d->y=y;
    emit(d,wpe_event_pointer_move_new(kind,d->view,WPE_INPUT_SOURCE_MOUSE,time,
                                    mods(d,m),x,y,dx,dy));
}
void wing_content_pointer_leave(WPEDisplay *display,uint32_t m,uint32_t time) {
    WingDisplay *d=input(display);
    if (!d || !d->inside) return;
    d->inside=FALSE;
    emit(d,wpe_event_pointer_move_new(WPE_EVENT_POINTER_LEAVE,d->view,WPE_INPUT_SOURCE_MOUSE,
                                    time,mods(d,m),d->x,d->y,0,0));
}
void wing_content_button(WPEDisplay *display,uint32_t b,gboolean pressed,uint32_t m,uint32_t time) {
    WingDisplay *d=input(display);
    if (!d) return;
    guint button;
    WPEModifiers mask;
    switch(b) {
    case 0:button=WPE_BUTTON_PRIMARY;mask=WPE_MODIFIER_POINTER_BUTTON1;break;
    case 1:button=WPE_BUTTON_SECONDARY;mask=WPE_MODIFIER_POINTER_BUTTON3;break;
    case 2:button=WPE_BUTTON_MIDDLE;mask=WPE_MODIFIER_POINTER_BUTTON2;break;
    default:return;
    }
    if ((!d->inside && pressed) || (!pressed && !(d->buttons&mask))) return;
    guint count=pressed?wpe_view_compute_press_count(d->view,d->x,d->y,button,time):0;
    if (pressed) d->buttons|=mask;else d->buttons&=~mask;
    emit(d,wpe_event_pointer_button_new(pressed?WPE_EVENT_POINTER_DOWN:WPE_EVENT_POINTER_UP,
             d->view,WPE_INPUT_SOURCE_MOUSE,time,mods(d,m),button,d->x,d->y,count));
}
void wing_content_scroll(WPEDisplay *display,int32_t notches,uint32_t m,uint32_t time) {
    WingDisplay *d=input(display);
    if (!d || !d->inside || !notches) return;
    /* Native Dunit positive=downward, WPE positive=upward. */
    emit(d,wpe_event_scroll_new(d->view,WPE_INPUT_SOURCE_MOUSE,time,mods(d,m),
                                0,-(double)notches,FALSE,FALSE,d->x,d->y));
}
void wing_content_key(WPEDisplay *display,uint32_t code,gboolean pressed,uint32_t m,uint32_t time) {
    WingDisplay *d=input(display);
    if (!d || !d->focused || !code) return;
    WPEModifiers flags=mods(d,m);
    guint sym;
    if (wpe_keymap_translate_keyboard_state(d->keymap,code,d->key_mods,0,&sym,NULL,NULL,NULL))
        emit(d,wpe_event_keyboard_new(pressed?WPE_EVENT_KEYBOARD_KEY_DOWN:WPE_EVENT_KEYBOARD_KEY_UP,
                                     d->view,WPE_INPUT_SOURCE_KEYBOARD,time,flags,code,sym));
}
