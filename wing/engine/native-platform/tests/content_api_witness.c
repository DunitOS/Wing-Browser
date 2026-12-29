/* Future real WPEPlatform-linked acceptance fixture. The test owns one
 * ordinary native window, as production Wing will own its SDK Window.
 * It does not create any window through WPEPlatform or claim webpage content. */
#include "content.h"
#include "dunit_qpa_private.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHROME 20
typedef struct {
    uint64_t surface;dunit_qpa_size_t size;
    WPEDisplay *display;WPEView *view;GMainLoop *loop;
    unsigned rendered,released,key,resize;
    gboolean failed,closed;
} Owner;
static int present(void *opaque,const void *argb,size_t bytes,uint32_t w,uint32_t h,size_t stride) {
    Owner *o=opaque;
    if (w!=o->size.width || o->size.height<=CHROME || h!=o->size.height-CHROME) return 1;
    size_t words=(size_t)o->size.width*o->size.height;
    uint32_t *frame=malloc(words*4);
    if (!frame) return -1;
    for (size_t i=0;i<words;++i) frame[i]=0xff442288;
    int rc=wing_content_blit_argb(frame,words,o->size.width,o->size.height,0,CHROME,
                                  argb,bytes,w,h,stride);
    if (!rc) rc=dunit_qpa_multi_present(o->surface,frame,words*4,o->size.width,o->size.height,o->size.width*4);
    free(frame);return rc;
}
static void rendered(WPEView *v,WPEBuffer *b,gpointer data) {(void)v;(void)b;((Owner*)data)->rendered++;}
static void released(WPEView *v,WPEBuffer *b,gpointer data) {(void)v;(void)b;((Owner*)data)->released++;}
static gboolean event(WPEView *v,WPEEvent *e,gpointer data) {
    (void)v;Owner *o=data;
    if (wpe_event_get_event_type(e)==WPE_EVENT_KEYBOARD_KEY_DOWN
        && wpe_event_keyboard_get_keyval(e)==WPE_KEY_a) {o->key++;puts("WING_CONTENT_API_KEY_a");}
    return FALSE;
}
static gboolean render_fixture(Owner *o) {
    unsigned w=o->size.width,h=o->size.height-CHROME;
    size_t n=(size_t)w*h*4;
    unsigned char *pixels=g_try_malloc(n);
    if (!pixels) return FALSE;
    for (size_t i=0;i<n;i+=4) {pixels[i]=0x66;pixels[i+1]=0xcc;pixels[i+2]=0x33;pixels[i+3]=0xff;}
    GBytes *bytes=g_bytes_new_take(pixels,n);
    WPEBufferSHM *b=wpe_buffer_shm_new(o->display,w,h,WPE_PIXEL_FORMAT_ARGB8888,bytes,w*4);
    GError *err=NULL;
    unsigned before=o->rendered;
    gboolean ok=b&&wpe_view_render_buffer(o->view,WPE_BUFFER(b),NULL,0,&err);
    if (err) {fprintf(stderr,"WING_CONTENT_API_RENDER_ERROR %s\n",err->message);g_error_free(err);}
    if (b) g_object_unref(b);
    g_bytes_unref(bytes);
    if (ok&&o->rendered==before+1)
        printf("WING_CONTENT_API_PRESENT %ux%u in single native window\n",w,h);
    return ok&&o->rendered==before+1;
}
static gboolean events(gpointer data) {
    Owner *o=data;
    for (unsigned i=0;i<32;++i) {
        dunit_qpa_multi_event_t e={0};
        int rc=dunit_qpa_multi_next_event(&e);
        if (!rc) break;
        if (rc<0) {o->failed=TRUE;g_main_loop_quit(o->loop);return G_SOURCE_REMOVE;}
        if (e.surface!=o->surface) continue;
        if (e.kind==DUNIT_MULTI_RESIZE) {
            o->size=e.size;
            if (o->size.height<=CHROME ||
                !wing_content_resize(o->display,o->size.width,o->size.height-CHROME) ||
                !render_fixture(o)) {
                o->failed=TRUE;g_main_loop_quit(o->loop);return G_SOURCE_REMOVE;
            }
            o->resize++;
        } else if (e.kind==DUNIT_MULTI_KEY_ENTER) wing_content_focus(o->display,TRUE);
        else if (e.kind==DUNIT_MULTI_KEY_LEAVE) wing_content_focus(o->display,FALSE);
        else if (e.kind==DUNIT_MULTI_KEY && e.value==4)
            wing_content_key(o->display,38,e.flags&1,e.modifiers,(uint32_t)(e.time_ns/1000000));
        else if (e.kind==DUNIT_MULTI_CLOSE) {
            o->closed=TRUE;wing_content_focus(o->display,FALSE);
            g_main_loop_quit(o->loop);return G_SOURCE_REMOVE;
        }
    }
    return G_SOURCE_CONTINUE;
}
static gboolean timeout(gpointer data) {
    Owner *o=data;o->failed=TRUE;g_main_loop_quit(o->loop);return G_SOURCE_REMOVE;
}
int main(int argc,char **argv) {
    setvbuf(stdout,NULL,_IONBF,0);
    if (argc!=2) {fputs("Supply complete serialized XKB keymap file\n",stderr);return 1;}
    char *map=NULL;gsize len=0;GError *error=NULL;
    if (!g_file_get_contents(argv[1],&map,&len,&error)) {fprintf(stderr,"%s\n",error->message);g_error_free(error);return 2;}
    Owner o={.loop=g_main_loop_new(NULL,FALSE)};
    dunit_qpa_screen_t screen;
    if (dunit_qpa_multi_init() || dunit_qpa_multi_connect(&screen) ||
        dunit_qpa_multi_open(320,220,&o.surface,&o.size)) return 3;
    WingContentSink sink={&o,present};
    o.display=wing_content_display_new(&sink,map,len,o.size.width,o.size.height-CHROME,&error);
    g_free(map);
    if (!o.display || !wpe_display_connect(o.display,&error)) {
        fprintf(stderr,"WING_CONTENT_API_DISPLAY_ERROR %s\n",error?error->message:"no display");return 4;
    }
    o.view=wpe_view_new(o.display);
    if (!o.view || !wpe_view_get_toplevel(o.view)|| !wpe_view_get_mapped(o.view)) return 5;
    g_signal_connect(o.view,"buffer-rendered",G_CALLBACK(rendered),&o);
    g_signal_connect(o.view,"buffer-released",G_CALLBACK(released),&o);
    g_signal_connect(o.view,"event",G_CALLBACK(event),&o);
    if (!render_fixture(&o)) o.failed=TRUE;
    GSource *poll=g_timeout_source_new(16),*watch=g_timeout_source_new_seconds(90);
    g_source_set_callback(poll,events,&o,NULL);g_source_attach(poll,NULL);
    g_source_set_callback(watch,timeout,&o,NULL);g_source_attach(watch,NULL);
    if (!o.failed) g_main_loop_run(o.loop);
    g_source_destroy(poll);g_source_unref(poll);g_source_destroy(watch);g_source_unref(watch);
    g_object_unref(o.view);g_object_unref(o.display);g_main_loop_unref(o.loop);
    if (dunit_qpa_multi_destroy(o.surface)||dunit_qpa_multi_disconnect()) o.failed=TRUE;
    if (!o.failed&&o.closed&&o.key&&o.resize&&o.rendered>=2&&o.released>=2) {
        puts("WING_CONTENT_API_WITNESS_PASS");return 0;
    }
    return 6;
}
