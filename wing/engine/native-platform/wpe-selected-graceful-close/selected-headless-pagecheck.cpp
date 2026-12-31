// Actual WPEPlatform headless local HTML/JS/CPU buffer probe only.
// NOT Wing GUI, DWM, a public website, screenshot or production role.
#include "config.h"
#include "DunitPrivateSupervisorClient.h"
#include "WebKitInitialize.h"
#include "WebKitNetworkSessionPrivate.h"
#include "dunit-wing-fonts.h"
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <dunit/posix-sockets.h>
#include <gio/gio.h>
#include <jsc/jsc.h>
#include <memory>
#include <span>
#include <string_view>
#include <sys/socket.h>
#include <unistd.h>
#include <wpe/headless/wpe-headless.h>
#include <wpe/webkit.h>
#include <wtf/StdLibExtras.h>

namespace {
using Owner = Wing::NativeIPC::DunitPrivateSupervisorClient;
constexpr auto expectedTitle = std::string_view { "Wing local native" };
constexpr auto expectedDOM = std::string_view { "42:Wing local native" };
constexpr uint32_t expectedBackground = 0xff123456;
constexpr uint32_t expectedBlock = 0xffd12a37;
constexpr size_t maxFrameBytes = 64 * 1024 * 1024;
constexpr char html[] = R"HTML(<!doctype html><meta charset="utf-8"><title>initial</title>
<style>html,body{margin:0;width:100%;height:100%;background:#123456}#probe{position:absolute;left:32px;top:32px;width:96px;height:96px;background:#d12a37}</style>
<div id="probe"></div><script>document.getElementById('probe').dataset.value=6*7;document.title='Wing local native';</script>)HTML";

struct Probe {
    GCancellable* cancellable { nullptr };
    bool started { false };
    bool committed { false };
    bool finished { false };
    bool failed { false };
    bool jsDone { false };
    bool jsPass { false };
    bool pixels { false };
    unsigned frames { 0 };
    int width { 0 };
    int height { 0 };
    uint64_t digest { 0 };
};

static void javascriptDone(GObject* object, GAsyncResult* result, gpointer data)
{
    auto& probe = *static_cast<Probe*>(data);
    GError* error = nullptr;
    JSCValue* value = webkit_web_view_evaluate_javascript_finish(WEBKIT_WEB_VIEW(object), result, &error);
    if (!error && value && jsc_value_is_string(value)) {
        char* text = jsc_value_to_string(value);
        probe.jsPass = text && std::string_view(text) == expectedDOM;
        g_free(text);
    }
    if (error)
        std::fprintf(stderr, "WING_HEADLESS_REAL_JS_ERROR %s\n", error->message);
    g_clear_error(&error);
    g_clear_object(&value);
    probe.jsDone = true;
}

static void loadChanged(WebKitWebView* view, WebKitLoadEvent event, gpointer data)
{
    auto& probe = *static_cast<Probe*>(data);
    switch (event) {
    case WEBKIT_LOAD_STARTED:
        if (probe.started)
            probe.failed = true;
        probe.started = true;
        probe.pixels = false;
        break;
    case WEBKIT_LOAD_REDIRECTED:
        probe.failed = true; // fixture has no redirect
        break;
    case WEBKIT_LOAD_COMMITTED:
        probe.committed = probe.started;
        break;
    case WEBKIT_LOAD_FINISHED:
        if (!probe.committed || probe.finished) {
            probe.failed = true;
            break;
        }
        probe.finished = true;
        webkit_web_view_evaluate_javascript(view,
            "document.getElementById('probe').dataset.value+':'+document.title",
            -1, nullptr, nullptr, probe.cancellable, javascriptDone, &probe);
        break;
    }
}

static gboolean loadFailed(WebKitWebView*, WebKitLoadEvent, const gchar*, GError* error, gpointer data)
{
    static_cast<Probe*>(data)->failed = true;
    if (error)
        std::fprintf(stderr, "WING_HEADLESS_REAL_LOAD_ERROR %s\n", error->message);
    return TRUE;
}

static void webTerminated(WebKitWebView*, WebKitWebProcessTerminationReason, gpointer data)
{
    static_cast<Probe*>(data)->failed = true;
}

static uint32_t pixelAt(std::span<const uint8_t> bytes, size_t stride, size_t x, size_t y)
{
    size_t i = y * stride + x * 4;
    if (i > bytes.size() || bytes.size() - i < 4)
        return 0;
    return static_cast<uint32_t>(bytes[i]) | (static_cast<uint32_t>(bytes[i+1]) << 8)
        | (static_cast<uint32_t>(bytes[i+2]) << 16) | (static_cast<uint32_t>(bytes[i+3]) << 24);
}

static void bufferRendered(WPEView* view, WPEBuffer* buffer, gpointer data)
{
    auto& probe = *static_cast<Probe*>(data);
    if (!probe.committed || probe.failed || probe.pixels || !WPE_IS_BUFFER_SHM(buffer))
        return;
    ++probe.frames;
    auto* shm = WPE_BUFFER_SHM(buffer);
    int width = wpe_buffer_get_width(buffer), height = wpe_buffer_get_height(buffer);
    size_t stride = wpe_buffer_shm_get_stride(shm);
    if (wpe_view_get_scale(view) != 1 || width < 140 || height < 140 || width > 4096 || height > 4096
        || stride < static_cast<size_t>(width) * 4 || stride > 4096 * 4
        || wpe_buffer_shm_get_format(shm) != WPE_PIXEL_FORMAT_ARGB8888)
        return;
    GBytes* dataBytes = wpe_buffer_shm_get_data(shm);
    if (!dataBytes)
        return;
    gsize length = 0;
    auto* raw = static_cast<const uint8_t*>(g_bytes_get_data(dataBytes, &length));
    if (!raw || length != stride * static_cast<size_t>(height) || length > maxFrameBytes)
        return;
    // The buffer is borrowed for this actual rendered callback only.
    auto bytes = unsafeMakeSpan(raw, length);
    if (pixelAt(bytes, stride, 8, 8) != expectedBackground || pixelAt(bytes, stride, 64, 64) != expectedBlock)
        return;
    uint64_t digest = 14695981039346656037ULL;
    for (auto value : bytes) {
        digest ^= value;
        digest *= 1099511628211ULL;
    }
    probe.pixels = true;
    probe.width = width;
    probe.height = height;
    probe.digest = digest;
}

static bool noNetworkAuthority()
{
    const char* root = std::getenv("DUNIT_NET_ROOT");
    const char* supervisor = std::getenv("DUNIT_NET_SUPERVISOR");
    const char* count = std::getenv("DUNIT_NET_COUNT");
    if (!root || *root || !supervisor || *supervisor || !count || *count || dunit_socket_use_grant(0))
        return false;
    for (int family : { AF_INET, AF_INET6 }) {
        int fd = socket(family, SOCK_STREAM, 0);
        if (fd >= 0) {
            close(fd);
            return false;
        }
        if (errno != EACCES)
            return false;
    }
    return true;
}
}

int main(int argc, char** argv)
{
    if (argc != 2 || std::string_view(unsafeMakeSpan(argv, argc)[1]) != "--dunit-private-cohort" || !noNetworkAuthority())
        return EXIT_FAILURE;
    auto owner = std::make_shared<Owner>();
    if (!owner->adoptInitialEndpoints())
        return EXIT_FAILURE;
    if (!dunit_wing_fonts_install()) {
        owner->retire();
        return EXIT_FAILURE;
    }
    WebKit::webkitInitialize();
    auto* session = webkitNetworkSessionNewDunitPrivate(owner);
    if (!session)
        return EXIT_FAILURE;
    Probe probe;
    probe.cancellable = g_cancellable_new();
    GError* error = nullptr;
    WPEDisplay* display = wpe_display_headless_new();
    WebKitWebView* webView = nullptr;
    WPEView* view = nullptr;
    bool passed = false;
    if (!display || !wpe_display_connect(display, &error) || wpe_display_get_primary())
        goto done;
    wpe_display_set_primary(display);
    webView = WEBKIT_WEB_VIEW(g_object_new(WEBKIT_TYPE_WEB_VIEW,
        "display", display, "network-session", session, nullptr));
    if (!webView || webkit_web_view_get_display(webView) != display
        || webkit_web_view_get_network_session(webView) != session)
        goto done;
    view = webkit_web_view_get_wpe_view(webView);
    if (!view || !wpe_view_get_toplevel(view) || !wpe_view_get_mapped(view))
        goto done;
    g_signal_connect(webView, "load-changed", G_CALLBACK(loadChanged), &probe);
    g_signal_connect(webView, "load-failed", G_CALLBACK(loadFailed), &probe);
    g_signal_connect(webView, "web-process-terminated", G_CALLBACK(webTerminated), &probe);
    g_signal_connect(view, "buffer-rendered", G_CALLBACK(bufferRendered), &probe);
    webkit_web_view_load_html(webView, html, nullptr);
    {
        const gint64 deadline = g_get_monotonic_time() + 90 * G_TIME_SPAN_SECOND;
        while (!probe.failed && g_get_monotonic_time() < deadline) {
            unsigned budget = 32;
            while (budget-- && g_main_context_iteration(g_main_context_default(), FALSE)) { }
            const char* title = webkit_web_view_get_title(webView);
            if (probe.finished && probe.jsDone && probe.jsPass && probe.pixels
                && title && std::string_view(title) == expectedTitle) {
                passed = true;
                break;
            }
            if (probe.jsDone && !probe.jsPass)
                break;
            g_usleep(1000);
        }
    }
done:
    if (error)
        std::fprintf(stderr, "WING_HEADLESS_REAL_DISPLAY_ERROR %s\n", error->message);
    g_clear_error(&error);
    g_cancellable_cancel(probe.cancellable);
    if (view)
        g_signal_handlers_disconnect_by_data(view, &probe);
    if (webView)
        g_signal_handlers_disconnect_by_data(webView, &probe);
    g_clear_object(&webView);
    g_clear_object(&session);
    g_clear_object(&display);
    g_clear_object(&probe.cancellable);
    owner->retire(); // existing selected PID1 owns both real children
    if (!passed) {
        std::fprintf(stderr, "WING_SELECTED_HEADLESS_LOCAL_FAIL started=%d committed=%d finished=%d js=%d pixels=%d frames=%u\n",
            probe.started, probe.committed, probe.finished, probe.jsDone && probe.jsPass, probe.pixels, probe.frames);
        return EXIT_FAILURE;
    }
    std::printf("WING_SELECTED_HEADLESS_LOCAL_PASS actual DOM/JS/FINISHED/ARGB pixels %dx%d frame_digest=%016llx\n",
        probe.width, probe.height, static_cast<unsigned long long>(probe.digest));
    return EXIT_SUCCESS;
}
