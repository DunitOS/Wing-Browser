#pragma once
#include "MessageInfo.h"
#include <gio/gio.h>
#include <sys/socket.h>
#include <span>
#include <cstring>

namespace IPC {

static constexpr size_t dunitInlineMessageMaxSize = 4096;

inline gssize dunitInlineFailure(GError** error, GIOErrorEnum code, const char* reason)
{
    g_set_error_literal(error, G_IO_ERROR, code, reason);
    return -1;
}

// This profile permits only a single inline message with no attachments.
inline gssize sendDunitInlineMessage(GSocket* socket, const MessageInfo& info,
    std::span<const uint8_t> body, GCancellable* cancellable, GError** error)
{
    if (info.attachmentCount() || info.isBodyOutOfLine() || info.bodySize() != body.size()
        || body.size() > dunitInlineMessageMaxSize - sizeof(MessageInfo))
        return dunitInlineFailure(error, G_IO_ERROR_NOT_SUPPORTED, "Only bounded inline IPC is supported on Dunit");
    MessageInfo canonical(body.size(), 0);
    GOutputVector vectors[2] = { { &canonical, sizeof canonical }, { body.data(), body.size() } };
    auto written = g_socket_send_message(socket, nullptr, vectors, body.empty() ? 1 : 2,
        nullptr, 0, 0, cancellable, error);
    if (written >= 0 && static_cast<size_t>(written) != sizeof canonical + body.size())
        return dunitInlineFailure(error, G_IO_ERROR_FAILED, "Non-atomic local IPC send");
    return written;
}

inline gssize receiveDunitInlineMessage(GSocket* socket, std::span<uint8_t> buffer,
    GCancellable* cancellable, GError** error)
{
    if (buffer.size() < dunitInlineMessageMaxSize)
        return dunitInlineFailure(error, G_IO_ERROR_INVALID_ARGUMENT, "Inline IPC receive buffer too small");
    GSocketControlMessage** messages = nullptr;
    gint count = 0, flags = 0;
    GInputVector input = { buffer.data(), dunitInlineMessageMaxSize };
    auto read = g_socket_receive_message(socket, nullptr, &input, 1, &messages, &count,
        &flags, cancellable, error);
    for (int i = 0; i < count; ++i)
        g_object_unref(messages[i]);
    g_free(messages);
    if (read <= 0)
        return read;
    if (count || (flags & (MSG_CTRUNC | MSG_TRUNC)) || static_cast<size_t>(read) < sizeof(MessageInfo)
        || static_cast<size_t>(read) > dunitInlineMessageMaxSize)
        return dunitInlineFailure(error, G_IO_ERROR_INVALID_DATA, "Unsupported inline IPC packet");
    // Never interpret unvalidated bytes as a C++ bool or size field.
    MessageInfo canonical(static_cast<size_t>(read) - sizeof(MessageInfo), 0);
    if (std::memcmp(buffer.data(), &canonical, sizeof canonical))
        return dunitInlineFailure(error, G_IO_ERROR_INVALID_DATA, "Invalid inline IPC header");
    return read;
}

} // namespace IPC
