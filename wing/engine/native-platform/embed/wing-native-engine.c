#include "wing-native-engine.h"
#include "../content.h"
#include "native-load.h"

#include <glib.h>
#include <wpe/webkit.h>
#include <string.h>

struct WingNativeEngine {
    GThread *owner_thread;
    GMainContext *context;
    WPEDisplay *display;
    WebKitWebView *view;
    gboolean busy;
    WingLoad load;
    gchar *committed_uri;
};

/* The WPE UI process has singleton settings/screen managers. Do not create a
 * second active/native display or reopen the process's SDK owner. */
static gint claimed;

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
    wing_content_block_presentation(engine->display, !engine->committed_uri);
}

static void load_changed(WebKitWebView *view, WebKitLoadEvent event, gpointer data)
{
    WingNativeEngine *engine = data;
    if (view != engine->view)
        return;
    switch (event) {
    case WEBKIT_LOAD_STARTED:
        wing_content_block_presentation(engine->display, TRUE);
        g_clear_pointer(&engine->committed_uri, g_free);
        wing_load_start(&engine->load);
        break;
    case WEBKIT_LOAD_REDIRECTED: break; /* provisional URI, not a document */
    case WEBKIT_LOAD_COMMITTED:
        wing_load_commit(&engine->load);
        if (engine->load.phase == WING_LOAD_COMMITTED)
            capture_location(engine);
        break;
    case WEBKIT_LOAD_FINISHED:
        wing_load_finish(&engine->load);
        if (engine->load.phase == WING_LOAD_FINISHED)
            capture_location(engine);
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
    /* Public load-failed has no navigation ID, and URIs can repeat.
     * Conservatively fail an active load instead of trying to guess that
     * an asynchronous cancellation belonged to an older request. */
    wing_load_fail(&engine->load);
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
        engine->load.phase = WING_LOAD_TERMINATED;
        wing_content_block_presentation(engine->display, TRUE);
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

    /* Take the explicit native display only. Never use wpe_display_get_default
     * or construct a separate WPE-created GUI surface. */
    if (wpe_display_get_primary()) {
        set_error(error, error_capacity, "Another WPE primary display already exists");
        goto fail;
    }
    engine->display = wing_content_display_new(&sink, keymap, keymap_length,
        width, height, &detail);
    if (!engine->display || !wpe_display_connect(engine->display, &detail)) {
        set_error(error, error_capacity, detail ? detail->message : "Native WPE display connect failed");
        goto fail;
    }
    wing_content_block_presentation(engine->display, TRUE);
    wpe_display_set_primary(engine->display);

    /* Upstream WPE 2.0 WebKitWebView:display is construct-only. Its actual
     * ViewPlatform constructor creates the one WPEView from this display.
     * Creating a WPEView before this would consume the adapter's one-view slot. */
    engine->view = WEBKIT_WEB_VIEW(g_object_new(WEBKIT_TYPE_WEB_VIEW,
        "display", engine->display, NULL));
    if (!engine->view || webkit_web_view_get_display(engine->view) != engine->display) {
        set_error(error, error_capacity, "WebKit did not retain the explicit native display");
        goto fail;
    }
    WPEView *wpe_view = webkit_web_view_get_wpe_view(engine->view);
    if (!wpe_view || wpe_view_get_display(wpe_view) != engine->display ||
        !wpe_view_get_toplevel(wpe_view) || !wpe_view_get_mapped(wpe_view)) {
        set_error(error, error_capacity, "Native WebKit content viewport was not mapped");
        goto fail;
    }
    g_signal_connect(engine->view, "load-changed", G_CALLBACK(load_changed), engine);
    g_signal_connect(engine->view, "load-failed", G_CALLBACK(load_failed), engine);
    g_signal_connect(engine->view, "web-process-terminated", G_CALLBACK(web_process_terminated), engine);
    engine->busy = FALSE;
    g_clear_error(&detail);
    return engine;

fail:
    g_clear_error(&detail);
    g_clear_object(&engine->view);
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
    return leave(engine, wing_content_resize(engine->display, width, height) ? 0 : -1);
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
    wing_content_focus(engine->display, FALSE);
    wing_content_visible(engine->display, FALSE);
    wing_content_block_presentation(engine->display, TRUE);
    g_signal_handlers_disconnect_by_data(engine->view, engine);
    g_clear_pointer(&engine->committed_uri, g_free);
    webkit_web_view_stop_loading(engine->view);
    g_clear_object(&engine->view);
    g_clear_object(&engine->display);
    g_main_context_unref(engine->context);
    g_free(engine);
    /* Do not reset the one-process admission. */
    return 0;
}
