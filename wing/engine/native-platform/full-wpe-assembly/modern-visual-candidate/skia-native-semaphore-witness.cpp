#include "include/private/SkSemaphore.h"
#include <atomic>
#include <cerrno>
#include <cstdio>
#include <pthread.h>
#include <time.h>

static SkSemaphore ready;
static SkSemaphore gate;
static std::atomic<unsigned> entered { 0 };
static std::atomic<unsigned> completed { 0 };

static void* worker(void*)
{
    entered.fetch_add(1, std::memory_order_release);
    ready.signal();
    gate.wait();
    completed.fetch_add(1, std::memory_order_release);
    return nullptr;
}

static int fail(const char* detail)
{
    std::printf("SKIA_SEMAPHORE_FAIL %s\n", detail);
    return 1;
}

int main()
{
    SkSemaphore immediate(1);
    if (!immediate.try_wait() || immediate.try_wait())
        return fail("try_wait initial count");
    immediate.signal(2);
    if (!immediate.try_wait() || !immediate.try_wait() || immediate.try_wait())
        return fail("try_wait signal count");
    if (gate.try_wait())
        return fail("zero gate count");
    pthread_t workers[2];
    for (auto& thread : workers) {
        if (pthread_create(&thread, nullptr, worker, nullptr))
            return fail("pthread_create");
    }
    ready.wait();
    ready.wait();
    if (entered.load(std::memory_order_acquire) != 2)
        return fail("worker ready count");
    // Give both threads a native scheduler opportunity to block on the real
    // SkSemaphore zero-count gate before posting two actual wakeups.
    timespec delay { 0, 100000000 };
    while (nanosleep(&delay, &delay) == -1) {
        if (errno != EINTR)
            return fail("nanosleep");
    }
    if (completed.load(std::memory_order_acquire) || gate.try_wait())
        return fail("gate opened before signal");
    gate.signal(2);
    for (auto thread : workers) {
        void* result = nullptr;
        if (pthread_join(thread, &result) || result)
            return fail("pthread_join");
    }
    if (completed.load(std::memory_order_acquire) != 2 || gate.try_wait())
        return fail("wake/join count");
    std::puts("SKIA_SEMAPHORE_NATIVE_PASS trywait=count workers=2 wakes=2 joined=2");
    return 0;
}
