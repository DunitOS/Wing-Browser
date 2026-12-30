#include "config.h"
#include "IPCUtilities.h"
#include <sys/socket.h>
#include <fcntl.h>
extern "C" int native_wpe_pair(int fd[2]) {
    auto endpoints=IPC::createPlatformConnection(SOCK_SEQPACKET);
    if (!endpoints.client || !endpoints.server) return -1;
    fd[0]=endpoints.client.release(); fd[1]=endpoints.server.release();
    return 0;
}
