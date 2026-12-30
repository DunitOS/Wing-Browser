#pragma once
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>
#define PACKET_MAX 4096
/* One reader/writer per directional pipe. Blocking only. Closing the channel
 * after any failure is required; caller owns descriptors and handles SIGPIPE.
 * No socket or attachment semantics; zero indicates clean EOF only. */
int packet_send(int fd, const uint8_t *data, size_t count);
ssize_t packet_receive(int fd, uint8_t out[static PACKET_MAX]);
