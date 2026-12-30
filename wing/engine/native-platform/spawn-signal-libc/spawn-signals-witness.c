/* Native Dunit POSIX spawn signal-attribute behavior. No network or new rights. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <errno.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>

static void caught(int signum) { (void)signum; }

static int disposition(int sig, void (*expected)(int))
{
    struct sigaction action;
    return sigaction(sig, NULL, &action) == 0 && action.sa_handler == expected;
}

static int mask_is(int inherited, int explicit_mask)
{
    sigset_t mask;
    if (sigprocmask(SIG_SETMASK, NULL, &mask)) return 0;
    for (int sig = 1; sig <= SIGRTMAX; ++sig) {
        if (sig == 32 || sig == 33 || sig == 34) continue;
        int expected = inherited ? (sig == SIGUSR1 || sig == SIGRTMAX) :
                      explicit_mask ? (sig == SIGTERM || sig == SIGRTMAX) : 0;
        if (sigismember(&mask, sig) != expected) return 0;
    }
    return 1;
}

static int child(const char *mode)
{
    int legacy = !strcmp(mode, "legacy");
    int defaults = !strcmp(mode, "defaults") || !strcmp(mode, "both");
    int mask = !strcmp(mode, "mask") || !strcmp(mode, "both");
    if (!legacy && !defaults && !mask) return 10;
    if (!disposition(SIGPIPE, (legacy || defaults) ? SIG_DFL : SIG_IGN) ||
        !disposition(SIGRTMAX, (legacy || defaults) ? SIG_DFL : SIG_IGN) ||
        !disposition(SIGUSR1, legacy ? SIG_DFL : SIG_IGN) ||
        !disposition(SIGUSR2, SIG_DFL) ||
        !mask_is(!legacy && !mask, mask)) return 11;
    if (legacy) puts("SPAWN_SIGNALS_CHILD_legacy_PASS");
    else if (defaults && mask) puts("SPAWN_SIGNALS_CHILD_both_PASS");
    else if (defaults) puts("SPAWN_SIGNALS_CHILD_defaults_PASS");
    else puts("SPAWN_SIGNALS_CHILD_mask_PASS");
    return 0;
}

static int launch(const char *mode, int flags, const sigset_t *defaults,
                  const sigset_t *mask)
{
    char *argv[] = {"/app/spawn-signals-witness", "child", (char *)mode, NULL};
    char *envp[] = {NULL};
    posix_spawnattr_t attr;
    if (posix_spawnattr_init(&attr) || posix_spawnattr_setflags(&attr, flags)) return 20;
    if (defaults && posix_spawnattr_setsigdefault(&attr, defaults)) return 21;
    if (mask && posix_spawnattr_setsigmask(&attr, mask)) return 22;
    pid_t pid = -123;
    int err = posix_spawn(&pid, argv[0], NULL, flags ? &attr : NULL, argv, envp);
    posix_spawnattr_destroy(&attr);
    if (err || pid <= 0) { printf("SPAWN_SIGNALS_ERROR %s %d\n", mode, err); return 23; }
    int status;
    if (waitpid(pid, &status, 0) != pid || !WIFEXITED(status) || WEXITSTATUS(status)) return 24;
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 3 && !strcmp(argv[1], "child")) return child(argv[2]);
    if (argc != 1 || SIGRTMAX != 64) return 1;
    struct sigaction ignored = {.sa_handler = SIG_IGN}, handler = {.sa_handler = caught};
    sigemptyset(&ignored.sa_mask);
    sigemptyset(&handler.sa_mask);
    if (sigaction(SIGPIPE, &ignored, NULL) || sigaction(SIGUSR1, &ignored, NULL) ||
        sigaction(SIGRTMAX, &ignored, NULL) || sigaction(SIGUSR2, &handler, NULL)) return 2;

    sigset_t parent, defaults, mask;
    /* Musl does not specify padding outside the valid 64-signal domain. */
    memset(&parent, 0xa5, sizeof(parent));
    memset(&defaults, 0xa5, sizeof(defaults));
    memset(&mask, 0xa5, sizeof(mask));
    if (sigemptyset(&parent) || sigaddset(&parent, SIGUSR1) || sigaddset(&parent, SIGRTMAX) ||
        sigprocmask(SIG_SETMASK, &parent, NULL)) return 3;
    if (sigemptyset(&defaults) || sigaddset(&defaults, SIGPIPE) || sigaddset(&defaults, SIGRTMAX)) return 4;
    if (sigemptyset(&mask) || sigaddset(&mask, SIGTERM) || sigaddset(&mask, SIGRTMAX) ||
        sigaddset(&mask, SIGKILL) || sigaddset(&mask, SIGSTOP)) return 5;

    if (launch("legacy", 0, NULL, NULL) ||
        launch("defaults", POSIX_SPAWN_SETSIGDEF, &defaults, NULL) ||
        launch("mask", POSIX_SPAWN_SETSIGMASK, NULL, &mask) ||
        launch("both", POSIX_SPAWN_SETSIGDEF | POSIX_SPAWN_SETSIGMASK, &defaults, &mask)) return 6;
    if (!disposition(SIGPIPE, SIG_IGN) || !disposition(SIGUSR1, SIG_IGN) ||
        !disposition(SIGRTMAX, SIG_IGN) || !disposition(SIGUSR2, caught) || !mask_is(1, 0)) return 7;
    puts("SPAWN_SIGNALS_PARENT_UNCHANGED_PASS");

    char *child_argv[] = {"/app/spawn-signals-witness", "child", "legacy", NULL};
    char *child_env[] = {NULL};
    posix_spawnattr_t attr;
    if (posix_spawnattr_init(&attr) || posix_spawnattr_setflags(&attr, POSIX_SPAWN_RESETIDS)) return 8;
    pid_t untouched = -123;
    if (posix_spawn(&untouched, child_argv[0], NULL, &attr, child_argv, child_env) != ENOSYS || untouched != -123)
        return 9;
    if (posix_spawnattr_setflags(&attr, POSIX_SPAWN_SETSIGDEF) ||
        posix_spawnattr_setsigdefault(&attr, &defaults)) return 12;
    posix_spawn_file_actions_t actions;
    if (posix_spawn_file_actions_init(&actions)) return 13;
    for (int i = 0; i < 64; ++i) if (posix_spawn_file_actions_addclose(&actions, 0)) return 14;
    if (posix_spawn(&untouched, child_argv[0], &actions, &attr, child_argv, child_env) != E2BIG || untouched != -123)
        return 15;
    posix_spawn_file_actions_destroy(&actions);
    posix_spawnattr_destroy(&attr);
    int status;
    if (waitpid(-1, &status, WNOHANG) != -1 || errno != ECHILD) return 16;
    puts("SPAWN_SIGNALS_UNSUPPORTED_AND_BUDGET_FAIL_CLOSED_PASS");
    return 0;
}
