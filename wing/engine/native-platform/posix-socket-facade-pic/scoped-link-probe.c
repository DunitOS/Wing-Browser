#define _GNU_SOURCE
#include <dunit/posix-sockets.h>
#include <sys/socket.h>
#include <errno.h>
#include <string.h>
#include <unistd.h>
/* Link-only shared proof; can also be run as a separate native static fixture.
 * No discovery, grant request or privilege. Genuine facade grant==0. */
int dunit_scoped_link_probe(void)
{
    if (dunit_socket_use_grant(0)) return 1;
    if (socket(AF_INET, SOCK_STREAM, 0) != -1 || errno != EACCES) return 2;
    if (socket(AF_INET6, SOCK_STREAM, 0) != -1 || errno != EACCES) return 3;
    int pair[2];
    if (socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC | SOCK_NONBLOCK, 0, pair)) return 4;
    char data[] = "native-pic", received[sizeof data];
    struct iovec vec = { .iov_base = data, .iov_len = sizeof data };
    struct msghdr out = { .msg_iov = &vec, .msg_iovlen = 1 };
    if (sendmsg(pair[0], &out, 0) != sizeof data) return 5;
    vec.iov_base=received;
    struct msghdr in = { .msg_iov = &vec, .msg_iovlen = 1 };
    if (recvmsg(pair[1], &in, 0) != sizeof data || memcmp(received,data,sizeof data)) return 6;
    if (close(pair[0]) || close(pair[1])) return 7;
    return 0;
}
int main(void)
{
    int result = dunit_scoped_link_probe();
    if (result) return result;
    static const char mark[] = "DUNIT_POSIX_PIC_SCOPED_PASS no grant; real local packet vectors\n";
    return write(1,mark,sizeof mark-1)==sizeof mark-1 ? 0 : 8;
}
