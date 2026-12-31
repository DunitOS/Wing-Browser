#include "wing-native-engine.h"
#include "../content.h"
#include "native-load.h"

#include <glib.h>
#include <wpe/webkit.h>
#include <string.h>
#ifdef WING_ACCEPTANCE_TRACE
#include <inttypes.h>
#include <stdio.h>
#endif

#if defined(WING_DUNIT_SELECTED_UI)
/* Private same-process selected static entry, no additional Rust ABI. */
extern WebKitNetworkSession *wing_dunit_selected_session_new(void);
extern int wing_dunit_selected_session_begin_close(WebKitNetworkSession *);
extern int wing_dunit_selected_session_poll_close(WebKitNetworkSession *);
extern int wing_dunit_selected_session_expected_web_close(WebKitNetworkSession *);
#endif

struct WingNativeEngine {
    GThread *owner_thread;
    GMainContext *context;
    WPEDisplay *display;
    WebKitWebView *view;
#if defined(WING_DUNIT_SELECTED_UI)
    WebKitNetworkSession *session;
#endif
    gboolean busy;
    WingLoad load;
    gchar *committed_uri;
};

/* The WPE UI process has singleton settings/screen managers. Do not create a
 * second active/native display or reopen the process's SDK owner. */
static gint claimed;

#ifdef WING_ACCEPTANCE_TRACE
/* Explicit test-build only. Hex framing prevents untrusted page title/URI
 * characters from injecting a success marker. Do not log browsing history in
 * the ordinary build; reject unrepresentably long trace fields in the test. */
#define WING_TRACE_FIELD 512u
static void trace_init(const char *stage)
{
    fputs(stage,stdout); fflush(stdout);
}
static void trace_hex(const gchar *text,char output[WING_TRACE_FIELD*2u+1u])
{
    static const char digits[]="0123456789abcdef";
    if (!text || !*text) { strcpy(output,"-"); return; }
    size_t n=strnlen(text,WING_TRACE_FIELD+1u);
    if (n>WING_TRACE_FIELD) { strcpy(output,"overflow"); return; }
    for (size_t i=0;i<n;++i) {
        unsigned char c=(unsigned char)text[i];
        output[2u*i]=digits[c>>4]; output[2u*i+1u]=digits[c&15u];
    }
    output[2u*n]='\0';
}
static void trace_title(WingNativeEngine *engine)
{
    if (!engine->committed_uri || (engine->load.phase!=WING_LOAD_COMMITTED && engine->load.phase!=WING_LOAD_FINISHED)) return;
    char uri[WING_TRACE_FIELD*2u+1u], title[WING_TRACE_FIELD*2u+1u];
    trace_hex(engine->committed_uri,uri);
    trace_hex(webkit_web_view_get_title(engine->view),title);
    fprintf(stdout,"WING-ACCEPT title value=%s uri=%s serial=%" PRIu64 "\n",title,uri,engine->load.serial);
    fflush(stdout);
}
static void trace_load(WingNativeEngine *engine,const char *phase)
{
    char uri[WING_TRACE_FIELD*2u+1u], title[WING_TRACE_FIELD*2u+1u];
    trace_hex(engine->committed_uri,uri);
    trace_hex(engine->committed_uri?webkit_web_view_get_title(engine->view):NULL,title);
    fprintf(stdout,"WING-ACCEPT load phase=%s uri=%s serial=%" PRIu64 " title=%s\n",
        phase,uri,engine->load.serial,title);
    fflush(stdout);
    trace_title(engine);
}
static void title_changed(GObject *view,GParamSpec *spec,gpointer data)
{
    (void)spec;
    WingNativeEngine *engine=data;
    if (view==G_OBJECT(engine->view)) trace_title(engine);
}
#endif

/* Capture the location only at an actual main-frame commit/finish. Reading
 * a later provisional URI from get_uri() must not rewrite chrome for the
 * last committed document. Empty means the address could not be displayed. */
static void capture_location(WingNativeEngine *engine)
{
    const gchar *uri = webkit_web_view_get_uri(engine->view);
    g_clear_pointer(&engine->committed_uri, g_free);
    if (uri && *uri && strlen(uri) <= 64 * 1024)
        engine->committed_uri = g_strdup(uri);
    /* GLib may dispatch a frame before Rust next polls state. Do not copy
     * a frame from an unrepresentable committed location into chrome. */
#ifdef WING_ACCEPTANCE_TRACE
    if (engine->committed_uri) wing_content_trace_commit(engine->display,engine->load.serial,engine->load.phase);
#endif
    wing_content_block_presentation(engine->display, !engine->committed_uri);
}

static void load_changed(WebKitWebView *view, WebKitLoadEvent event, gpointer data)
{
    WingNativeEngine *engine = data;
    if (view != engine->view)
        return;
#if defined(WING_DUNIT_SELECTED_UI)
    if (wing_dunit_selected_session_expected_web_close(engine->session))
        return; /* exact expected Web cleanup, not a loaded document */
#endif
    switch (event) {
    case WEBKIT_LOAD_STARTED:
        wing_content_block_presentation(engine->display, TRUE);
        g_clear_pointer(&engine->committed_uri, g_free);
        wing_load_start(&engine->load);
#ifdef WING_ACCEPTANCE_TRACE
        if (engine->load.phase==WING_LOAD_STARTED) trace_load(engine,"started");
#endif
        break;
    case WEBKIT_LOAD_REDIRECTED: break; /* provisional URI, not a document */
    case WEBKIT_LOAD_COMMITTED:
        wing_load_commit(&engine->load);
        if (engine->load.phase == WING_LOAD_COMMITTED) {
            capture_location(engine);
#ifdef WING_ACCEPTANCE_TRACE
            trace_load(engine,"committed");
#endif
        }
        break;
    case WEBKIT_LOAD_FINISHED:
        wing_load_finish(&engine->load);
        if (engine->load.phase == WING_LOAD_FINISHED) {
            capture_location(engine);
#ifdef WING_ACCEPTANCE_TRACE
            trace_load(engine,"finished");
#endif
        }
#ifdef WING_ACCEPTANCE_TRACE
        else if (engine->load.phase==WING_LOAD_FAILED) {
            fprintf(stdout,"WING-ACCEPT failure event=finished-without-commit serial=%" PRIu64 "\n",engine->load.serial);
            fflush(stdout);
        }
#endif
        break;
    }
}

static gboolean load_failed(WebKitWebView *view, WebKitLoadEvent event,
    const gchar *uri, GError *error, gpointer data)
{
    (void)event;
    (void)uri;
    (void)error;
    WingNativeEngine *engine = data;
    if (view != engine->view)
        return FALSE;
#if defined(WING_DUNIT_SELECTED_UI)
    if (wing_dunit_selected_session_expected_web_close(engine->session))
        return TRUE; /* only the actual expected Web cleanup callback */
#endif
    /* Public load-failed has no navigation ID, and URIs can repeat.
     * Conservatively fail an active load instead of trying to guess that
     * an asynchronous cancellation belonged to an older request. */
    wing_load_fail(&engine->load);
#ifdef WING_ACCEPTANCE_TRACE
    fprintf(stdout,"WING-ACCEPT failure event=load-failed serial=%" PRIu64 " code=%d\n",engine->load.serial,error?error->code:0);
    fflush(stdout);
#endif
    if (engine->load.phase == WING_LOAD_FAILED)
        wing_content_block_presentation(engine->display, TRUE);
    /* Native chrome supplies the error; don't load a substitute document.
     * TLS verification and WebKit's default TLS-error handler are unchanged. */
    return TRUE;
}

static void web_process_terminated(WebKitWebView *view,
    WebKitWebProcessTerminationReason reason, gpointer data)
{
    (void)reason;
    WingNativeEngine *engine = data;
    if (view == engine->view) {
#if defined(WING_DUNIT_SELECTED_UI)
        // Actual expected peer EOF during selected explicit close; no
        // success is reported here. PID1's genuine reaps are still pending.
        if (wing_dunit_selected_session_expected_web_close(engine->session))
            return;
#endif
        engine->load.phase = WING_LOAD_TERMINATED;
        wing_content_block_presentation(engine->display, TRUE);
#ifdef WING_ACCEPTANCE_TRACE
        fprintf(stdout,"WING-ACCEPT failure event=web-process-terminated serial=%" PRIu64 " reason=%d\n",engine->load.serial,(int)reason);
        fflush(stdout);
#endif
    }
}

static void set_error(char *out, size_t cap, const char *message)
{
    if (out && cap)
        g_strlcpy(out, message ? message : "Native WPE initialization failed", cap);
}

static gboolean enter(WingNativeEngine *engine)
{
    if (!engine || !engine->view || !engine->display ||
        engine->owner_thread != g_thread_self() || engine->busy)
        return FALSE;
    engine->busy = TRUE;
    return TRUE;
}

static int leave(WingNativeEngine *engine, int status)
{
    engine->busy = FALSE;
    return status;
}

WingNativeEngine *wing_native_engine_new(void *owner, WingNativePresent present,
    const char *keymap, size_t keymap_length, uint32_t width, uint32_t height,
    char *error, size_t error_capacity)
{
    if (error && error_capacity)
        error[0] = '\0';
    if (!owner || !present || !keymap || !keymap_length ||
        !width || !height || width > 4096 || height > 4096) {
        set_error(error, error_capacity, "Invalid native SDK content owner or geometry");
        return NULL;
    }
    if (!g_atomic_int_compare_and_exchange(&claimed, 0, 1)) {
        set_error(error, error_capacity, "The native WPE UI process was already admitted");
        return NULL;
    }

    WingNativeEngine *engine = g_new0(WingNativeEngine, 1);
    GError *detail = NULL;
    WingContentSink sink = { owner, present };
    engine->owner_thread = g_thread_self();
    engine->context = g_main_context_ref(g_main_context_default());
    engine->busy = TRUE;
#if defined(WING_DUNIT_SELECTED_UI)
#ifdef WING_ACCEPTANCE_TRACE
    trace_init("WING-INIT native-session begin\n");
#endif
    engine->session = wing_dunit_selected_session_new();
    if (!engine->session || !webkit_network_session_is_ephemeral(engine->session)
        || webkit_network_session_get_tls_errors_policy(engine->session) != WEBKIT_TLS_ERRORS_POLICY_FAIL) {
        set_error(error, error_capacity, "Selected ephemeral strict network session unavailable");
        goto fail;
    }
#ifdef WING_ACCEPTANCE_TRACE
    trace_init("WING-INIT native-session ready\n");
#endif
#endif

    /* Take the explicit native display only. Never use wpe_display_get_default
     * or construct a separate WPE-created GUI surface. */
    if (wpe_display_get_primary()) {
        set_error(error, error_capacity, "Another WPE primary display already exists");
        goto fail;
    }
#ifdef WING_ACCEPTANCE_TRACE
    trace_init("WING-INIT display-create begin\n");
#endif
    engine->display = wing_content_display_new(&sink, keymap, keymap_length,
        width, height, &detail);
    if (!engine->display || !wpe_display_connect(engine->display, &detail)) {
        set_error(error, error_capacity, detail ? detail->message : "Native WPE display connect failed");
        goto fail;
    }
#ifdef WING_ACCEPTANCE_TRACE
    trace_init("WING-INIT display-connect ready\n");
#endif
    wing_content_block_presentation(engine->display, TRUE);
    wpe_display_set_primary(engine->display);
#ifdef WING_ACCEPTANCE_TRACE
    trace_init("WING-INIT display-primary returned\n");
#endif

    /* Upstream WPE 2.0 WebKitWebView:display is construct-only. Its actual
     * ViewPlatform constructor creates the one WPEView from this display.
     * Creating a WPEView before this would consume the adapter's one-view slot. */
#ifdef WING_ACCEPTANCE_TRACE
    trace_init("WING-INIT webview-create begin\n");
#endif
    engine->view = WEBKIT_WEB_VIEW(g_object_new(WEBKIT_TYPE_WEB_VIEW,
#if defined(WING_DUNIT_SELECTED_UI)
        "network-session", engine->session,
#endif
        "display", engine->display, NULL));
    if (!engine->view || webkit_web_view_get_display(engine->view) != engine->display) {
        set_error(error, error_capacity, "WebKit did not retain the explicit native display");
        goto fail;
    }
#if defined(WING_DUNIT_SELECTED_UI)
    if (webkit_web_view_get_network_session(engine->view) != engine->session) {
        set_error(error, error_capacity, "WebKit did not retain the selected native session");
        goto fail;
    }
#endif
#ifdef WING_ACCEPTANCE_TRACE
    trace_init("WING-INIT webview-identity ready\n");
#endif
    WPEView *wpe_view = webkit_web_view_get_wpe_view(engine->view);
    if (!wpe_view || wpe_view_get_display(wpe_view) != engine->display ||
        !wpe_view_get_toplevel(wpe_view) || !wpe_view_get_mapped(wpe_view)) {
        set_error(error, error_capacity, "Native WebKit content viewport was not mapped");
        goto fail;
    }
    g_signal_connect(engine->view, "load-changed", G_CALLBACK(load_changed), engine);
    g_signal_connect(engine->view, "load-failed", G_CALLBACK(load_failed), engine);
    g_signal_connect(engine->view, "web-process-terminated", G_CALLBACK(web_process_terminated), engine);
#ifdef WING_ACCEPTANCE_TRACE
    g_signal_connect(engine->view,"notify::title",G_CALLBACK(title_changed),engine);
    fputs("WING-ACCEPT engine-mapped\n",stdout); fflush(stdout);
#endif
    engine->busy = FALSE;
    g_clear_error(&detail);
    return engine;

fail:
    g_clear_error(&detail);
    g_clear_object(&engine->view);
#if defined(WING_DUNIT_SELECTED_UI)
    g_clear_object(&engine->session);
#endif
    g_clear_object(&engine->display);
    g_main_context_unref(engine->context);
    g_free(engine);
    return NULL;
}

int wing_native_engine_pump(WingNativeEngine *engine, uint32_t budget)
{
    if (!budget || budget > 32 || !enter(engine))
        return -1;
    int count = 0;
    while ((uint32_t)count < budget && g_main_context_iteration(engine->context, FALSE))
        ++count;
    return leave(engine, count);
}

int wing_native_engine_resize(WingNativeEngine *engine, uint32_t width, uint32_t height)
{
    if (!enter(engine))
        return -1;
    gboolean resized=wing_content_resize(engine->display,width,height);
#ifdef WING_ACCEPTANCE_TRACE
    if (resized) {
        fprintf(stdout,"WING-ACCEPT resize width=%" PRIu32 " height=%" PRIu32 " serial=%" PRIu64 "\n",width,height,engine->load.serial);
        fflush(stdout);
    }
#endif
    return leave(engine,resized?0:-1);
}

int wing_native_engine_visible(WingNativeEngine *engine, int visible)
{
    if (!enter(engine))
        return -1;
    wing_content_visible(engine->display, !!visible);
    return leave(engine, 0);
}

int wing_native_engine_focus(WingNativeEngine *engine, int focused)
{
    if (!enter(engine))
        return -1;
    wing_content_focus(engine->display, !!focused);
    return leave(engine, 0);
}

int wing_native_engine_load_uri(WingNativeEngine *engine, const char *uri, size_t bytes)
{
    if (!uri || !bytes || bytes > 64 * 1024 || memchr(uri, '\0', bytes) ||
        !g_utf8_validate(uri, (gssize)bytes, NULL) || !enter(engine))
        return -1;
    char *value = g_strndup(uri, bytes);
    gboolean allowed = g_str_has_prefix(value, "https://") ||
                       g_str_has_prefix(value, "http://") ||
                       g_str_equal(value, "about:blank");
    for (size_t i = 0; i < bytes && allowed; ++i) {
        unsigned char c = (unsigned char)value[i];
        if (c <= 0x20 || c == 0x7f)
            allowed = FALSE;
    }
    if (engine->load.phase == WING_LOAD_TERMINATED)
        allowed = FALSE;
    if (allowed) {
        wing_content_block_presentation(engine->display, TRUE);
        wing_load_request(&engine->load);
        webkit_web_view_load_uri(engine->view, value);
    }
    g_free(value);
    return leave(engine, allowed ? 0 : -1);
}

int wing_native_engine_reload(WingNativeEngine *engine)
{
    if (!enter(engine))
        return -1;
    if (engine->load.phase == WING_LOAD_TERMINATED)
        return leave(engine, -1);
    wing_content_block_presentation(engine->display, TRUE);
    wing_load_request(&engine->load);
    webkit_web_view_reload(engine->view);
#ifdef WING_ACCEPTANCE_TRACE
    fprintf(stdout,"WING-ACCEPT reload-request serial=%" PRIu64 "\n",engine->load.serial);
    fflush(stdout);
#endif
    return leave(engine, 0);
}

int wing_native_engine_stop(WingNativeEngine *engine)
{
    if (!enter(engine))
        return -1;
    webkit_web_view_stop_loading(engine->view);
    return leave(engine, 0);
}

int wing_native_engine_go_back(WingNativeEngine *engine)
{
    if (!enter(engine))
        return -1;
    if (!webkit_web_view_can_go_back(engine->view))
        return leave(engine, -1);
    webkit_web_view_go_back(engine->view);
    return leave(engine, 0);
}

int wing_native_engine_go_forward(WingNativeEngine *engine)
{
    if (!enter(engine))
        return -1;
    if (!webkit_web_view_can_go_forward(engine->view))
        return leave(engine, -1);
    webkit_web_view_go_forward(engine->view);
    return leave(engine, 0);
}

int wing_native_engine_state(WingNativeEngine *engine, WingNativeState *state,
    char *uri, size_t uri_capacity, char *title, size_t title_capacity)
{
    if (!state || !enter(engine))
        return -1;
    const char *current_uri = engine->committed_uri;
    const char *current_title = webkit_web_view_get_title(engine->view);
    if (!current_uri)
        current_uri = "";
    if (!current_title)
        current_title = "";
    /* Omit oversized titles rather than losing the origin or lifecycle state. */
    if (strlen(current_title) > 64 * 1024)
        current_title = "";
    *state = (WingNativeState) {
        .loading = !!webkit_web_view_is_loading(engine->view),
        .phase = engine->load.phase,
        .serial = engine->load.serial,
        .can_go_back = !!webkit_web_view_can_go_back(engine->view),
        .can_go_forward = !!webkit_web_view_can_go_forward(engine->view),
        .progress = webkit_web_view_get_estimated_load_progress(engine->view),
        .uri_bytes = strlen(current_uri),
        .title_bytes = strlen(current_title),
    };
    if (!uri || !title || uri_capacity <= state->uri_bytes || title_capacity <= state->title_bytes)
        return leave(engine, -2);
    memcpy(uri, current_uri, state->uri_bytes + 1);
    memcpy(title, current_title, state->title_bytes + 1);
    return leave(engine, 0);
}

int wing_native_engine_pointer(WingNativeEngine *engine, int32_t x, int32_t y,
    uint32_t modifiers, uint32_t time)
{
    if (!enter(engine))
        return -1;
    wing_content_pointer(engine->display, x, y, modifiers, time);
    return leave(engine, 0);
}

int wing_native_engine_pointer_leave(WingNativeEngine *engine, uint32_t modifiers, uint32_t time)
{
    if (!enter(engine))
        return -1;
    wing_content_pointer_leave(engine->display, modifiers, time);
    return leave(engine, 0);
}

int wing_native_engine_button(WingNativeEngine *engine, uint32_t native_button,
    int pressed, uint32_t modifiers, uint32_t time)
{
    if (!enter(engine))
        return -1;
    wing_content_button(engine->display, native_button, !!pressed, modifiers, time);
    return leave(engine, 0);
}

int wing_native_engine_scroll(WingNativeEngine *engine, int32_t notches,
    uint32_t modifiers, uint32_t time)
{
    if (!enter(engine))
        return -1;
    wing_content_scroll(engine->display, notches, modifiers, time);
    return leave(engine, 0);
}

int wing_native_engine_key(WingNativeEngine *engine, uint32_t xkb_keycode,
    int pressed, uint32_t modifiers, uint32_t time)
{
    if (!enter(engine))
        return -1;
    wing_content_key(engine->display, xkb_keycode, !!pressed, modifiers, time);
    return leave(engine, 0);
}

int wing_native_engine_close(WingNativeEngine *engine)
{
    if (!enter(engine))
        return -1;
#if defined(WING_DUNIT_SELECTED_UI)
    /* This call is only made by the selected SDK's successful explicit
     * close path. Keep the actual view/session/display and SDK owner
     * alive while the exact typed replies, PID1 READY, real Shutdown and
     * both actual reaps complete. No second IPC reader or new FFI ABI. */
    if (wing_dunit_selected_session_begin_close(engine->session))
        return leave(engine, -1);
    for (;;) {
        int status = wing_dunit_selected_session_poll_close(engine->session);
        if (status < 0)
            return leave(engine, -1);
        if (status == 1)
            break;
        if (!g_main_context_iteration(engine->context, FALSE))
            g_usleep(1000);
    }
    // Both genuine auxiliary processes have been reaped. Dispose actual
    // objects locally, without another page/visibility/stop IPC request.
    g_signal_handlers_disconnect_by_data(engine->view, engine);
    wing_content_block_presentation(engine->display, TRUE);
    g_clear_pointer(&engine->committed_uri, g_free);
#else
    wing_content_focus(engine->display, FALSE);
    wing_content_visible(engine->display, FALSE);
    wing_content_block_presentation(engine->display, TRUE);
    g_signal_handlers_disconnect_by_data(engine->view, engine);
    g_clear_pointer(&engine->committed_uri, g_free);
    webkit_web_view_stop_loading(engine->view);
#endif
    g_clear_object(&engine->view);
#if defined(WING_DUNIT_SELECTED_UI)
    g_clear_object(&engine->session);
#endif
    g_clear_object(&engine->display);
    g_main_context_unref(engine->context);
    g_free(engine);
    /* Do not reset the one-process admission. */
    return 0;
}
