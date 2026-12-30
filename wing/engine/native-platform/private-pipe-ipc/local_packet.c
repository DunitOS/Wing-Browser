/* Bounded local-only packet framing over caller-owned pipe endpoints. */
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <unistd.h>
#include "local_packet.h"

static int transfer(int fd, void *data, size_t count, int writing) {
    unsigned char *p = data; size_t off = 0;
    while (off != count) {
        ssize_t n = writing ? write(fd, p + off, count - off) : read(fd, p + off, count - off);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (!n) {
            if (!off && !writing) return 0;
            errno = EIO; return -1;
        }
        off += (size_t)n;
    }
    return 1;
}
int packet_send(int fd, const uint8_t *data, size_t count) {
    if (!data || !count || count > PACKET_MAX) { errno=EINVAL; return -1; }
    uint8_t h[2] = {(uint8_t)count, (uint8_t)(count >> 8)};
    if (transfer(fd,h,sizeof h,1) != 1) return -1;
    return transfer(fd,(void *)data,count,1) == 1 ? 0 : -1;
}
ssize_t packet_receive(int fd, uint8_t out[static PACKET_MAX]) {
    uint8_t h[2];
    int r = transfer(fd,h,sizeof h,0);
    if (r <= 0) return r;
    unsigned n = (unsigned)h[0] | ((unsigned)h[1] << 8);
    if (!n || n > PACKET_MAX) { errno=EMSGSIZE; return -1; }
    if (transfer(fd,out,n,0) != 1) { errno=EIO; return -1; }
    return n;
}
