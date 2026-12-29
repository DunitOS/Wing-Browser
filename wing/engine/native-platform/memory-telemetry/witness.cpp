#define _GNU_SOURCE 1
#include <dunit/syscall.h>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <sys/mman.h>
#include <unistd.h>
namespace WTF { size_t availableMemory(); size_t memoryFootprint(); }
#define CHECK(x) do { if (!(x)) { std::printf("[WTF-MEM] FAIL line=%d\n", __LINE__); return 1; } } while (0)
int main() {
    uint64_t stats[29] { };
    CHECK(syscall(SYS_GET_SYSTEM_STATS, stats, 0L, 0L, 0L, 0L, 0L) == 0);
    CHECK(stats[7] > 0 && WTF::availableMemory() == stats[7]);
    const size_t before = WTF::memoryFootprint();
    CHECK(before > 0);
    volatile auto* p = static_cast<volatile unsigned char*>(mmap(nullptr, 8192, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0));
    CHECK(p != MAP_FAILED);
    p[0] = 4; p[4096] = 6;
    CHECK(WTF::memoryFootprint() == before + 8192);
    CHECK(munmap(const_cast<unsigned char*>(p), 8192) == 0);
    CHECK(WTF::memoryFootprint() == before);
    std::puts("[WTF-MEM] real upstream availableMemory and memoryFootprint native delta=8192 release=0 PASS");
    return 0;
}
