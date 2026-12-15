/* perf_sampler: a minimal sampling profiler for bench/profile.sh.
 *
 *   perf_sampler OUT.samples [-f HZ] -- PROGRAM ARGS...
 *
 * Runs PROGRAM (in the caller's terminal, so a pty driver can talk to it)
 * and samples every thread it has with perf_event_open(2): the user-space
 * instruction pointer and the frame-pointer call chain, a CLOCK_MONOTONIC
 * time stamp and the thread id, at HZ samples per second of CPU time
 * (default 4000). Only user space is sampled, so it works with
 * kernel.perf_event_paranoid=2 and needs no perf binary; time spent in the
 * kernel is not sampled (bench/profile.py reads it from /proc as stime).
 *
 * The output is a text file the Python side parses:
 *   M <the /proc/PID/maps lines, once the program has exec'd>
 *   S <time_ns> <pid> <tid> <ip> [<caller ip> ...]
 * (children the program starts are sampled too, under their own pid; the
 * maps are the program's only)
 *   L <lost record count>
 * The exit status is PROGRAM's.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/perf_event.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define PAGES 256 /* data pages per CPU buffer: 1 MiB */
#define MAX_CPUS 256

static long page_size;

struct ring {
    int fd;
    struct perf_event_mmap_page *meta;
    char *data;
    uint64_t size;
};

static void drain(struct ring *r, FILE *out, uint64_t *lost) {
    uint64_t head = __atomic_load_n(&r->meta->data_head, __ATOMIC_ACQUIRE);
    uint64_t tail = r->meta->data_tail;
    char buf[8192];
    while (tail < head) {
        struct perf_event_header h;
        uint64_t off = tail % r->size;
        for (size_t i = 0; i < sizeof h; i++) ((char *)&h)[i] = r->data[(off + i) % r->size];
        if (h.size == 0 || h.size > sizeof buf) break;
        for (size_t i = 0; i < h.size; i++) buf[i] = r->data[(off + i) % r->size];
        if (h.type == PERF_RECORD_SAMPLE) {
            /* IP, TID (pid, tid), TIME, CALLCHAIN (nr, ips) */
            uint64_t *p = (uint64_t *)(buf + sizeof h);
            uint64_t ip = p[0];
            uint32_t spid = (uint32_t)(p[1] & 0xffffffffu);
            uint32_t tid = (uint32_t)(p[1] >> 32);
            uint64_t t = p[2];
            uint64_t nr = p[3];
            fprintf(out, "S %llu %u %u %llx", (unsigned long long)t, spid, tid, (unsigned long long)ip);
            /* the chain repeats ip first, after a PERF_CONTEXT_USER marker */
            for (uint64_t i = 0; i < nr && (4 + i) * 8 < h.size; i++) {
                uint64_t a = p[4 + i];
                if (a >= (uint64_t)-4095) continue; /* PERF_CONTEXT_* markers */
                fprintf(out, " %llx", (unsigned long long)a);
            }
            fputc('\n', out);
        } else if (h.type == PERF_RECORD_LOST) {
            uint64_t *p = (uint64_t *)(buf + sizeof h);
            *lost += p[1];
        }
        tail += h.size;
    }
    __atomic_store_n(&r->meta->data_tail, tail, __ATOMIC_RELEASE);
}

static void copy_maps(pid_t pid, FILE *out) {
    char path[64], line[1024];
    snprintf(path, sizeof path, "/proc/%d/maps", (int)pid);
    FILE *m = fopen(path, "r");
    if (m == NULL) return;
    while (fgets(line, sizeof line, m) != NULL) fprintf(out, "M %s", line);
    fclose(m);
}

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "usage: perf_sampler OUT [-f HZ] -- PROGRAM ARGS...\n");
        return 2;
    }
    const char *outpath = argv[1];
    long hz = 4000;
    int i = 2;
    for (; i < argc && strcmp(argv[i], "--") != 0; i++) {
        if (strcmp(argv[i], "-f") == 0 && i + 1 < argc) hz = atol(argv[++i]);
    }
    if (i >= argc - 1) {
        fprintf(stderr, "perf_sampler: no program after --\n");
        return 2;
    }
    char **prog = argv + i + 1;
    page_size = sysconf(_SC_PAGESIZE);

    /* The child waits on a pipe until its events exist, then execs. */
    int go[2];
    if (pipe2(go, O_CLOEXEC) != 0) return 2;
    pid_t pid = fork();
    if (pid < 0) return 2;
    if (pid == 0) {
        char c;
        close(go[1]);
        if (read(go[0], &c, 1) != 1) _exit(127);
        execvp(prog[0], prog);
        fprintf(stderr, "perf_sampler: exec %s: %s\n", prog[0], strerror(errno));
        _exit(127);
    }
    close(go[0]);

    long ncpu = sysconf(_SC_NPROCESSORS_CONF);
    if (ncpu > MAX_CPUS) ncpu = MAX_CPUS;
    struct ring rings[MAX_CPUS];
    struct pollfd pfd[MAX_CPUS];
    int nr = 0;
    for (long cpu = 0; cpu < ncpu; cpu++) {
        struct perf_event_attr a;
        memset(&a, 0, sizeof a);
        a.size = sizeof a;
        a.type = PERF_TYPE_SOFTWARE;
        a.config = PERF_COUNT_SW_TASK_CLOCK;
        a.freq = 0;
        a.sample_period = (uint64_t)(1000000000L / (hz > 0 ? hz : 4000));
        a.sample_type = PERF_SAMPLE_IP | PERF_SAMPLE_TID | PERF_SAMPLE_TIME | PERF_SAMPLE_CALLCHAIN;
        a.exclude_kernel = 1;
        a.exclude_hv = 1;
        a.exclude_callchain_kernel = 1;
        a.inherit = 1;
        a.enable_on_exec = 1;
        a.disabled = 1;
        a.use_clockid = 1;
        a.clockid = CLOCK_MONOTONIC;
        a.sample_max_stack = 64;
        a.wakeup_events = 64;
        int fd = (int)syscall(SYS_perf_event_open, &a, pid, (int)cpu, -1, PERF_FLAG_FD_CLOEXEC);
        if (fd < 0) {
            if (errno == ENODEV || errno == EINVAL) continue; /* offline CPU */
            fprintf(stderr, "perf_sampler: perf_event_open: %s (kernel.perf_event_paranoid?)\n", strerror(errno));
            kill(pid, SIGKILL);
            return 2;
        }
        size_t len = (size_t)(PAGES + 1) * (size_t)page_size;
        void *m = mmap(NULL, len, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        if (m == MAP_FAILED) {
            fprintf(stderr, "perf_sampler: mmap: %s\n", strerror(errno));
            kill(pid, SIGKILL);
            return 2;
        }
        rings[nr].fd = fd;
        rings[nr].meta = m;
        rings[nr].data = (char *)m + page_size;
        rings[nr].size = (uint64_t)PAGES * (uint64_t)page_size;
        pfd[nr].fd = fd;
        pfd[nr].events = POLLIN;
        nr++;
    }
    FILE *out = fopen(outpath, "w");
    if (out == NULL) {
        fprintf(stderr, "perf_sampler: %s: %s\n", outpath, strerror(errno));
        kill(pid, SIGKILL);
        return 2;
    }
    /* The program's terminal signals belong to it, not to us. */
    signal(SIGINT, SIG_IGN);
    signal(SIGQUIT, SIG_IGN);
    signal(SIGTSTP, SIG_IGN);
    signal(SIGHUP, SIG_IGN);
    if (write(go[1], "x", 1) != 1) return 2;
    close(go[1]);

    uint64_t lost = 0;
    int have_maps = 0, status = 0;
    for (;;) {
        poll(pfd, (nfds_t)nr, 10);
        if (!have_maps) {
            char exe[64], target[512];
            snprintf(exe, sizeof exe, "/proc/%d/exe", (int)pid);
            ssize_t n = readlink(exe, target, sizeof target - 1);
            /* after exec the exe is the program, not this sampler */
            if (n > 0) {
                target[n] = 0;
                char self[512];
                ssize_t s = readlink("/proc/self/exe", self, sizeof self - 1);
                if (s > 0) self[s] = 0;
                if (s <= 0 || strcmp(self, target) != 0) {
                    usleep(20000); /* let the dynamic loader map the libraries */
                    copy_maps(pid, out);
                    have_maps = 1;
                }
            }
        }
        for (int k = 0; k < nr; k++) drain(&rings[k], out, &lost);
        fflush(out); /* a killed sampler still leaves whole lines */
        pid_t w = waitpid(pid, &status, WNOHANG);
        if (w == pid) break;
    }
    for (int k = 0; k < nr; k++) drain(&rings[k], out, &lost);
    fprintf(out, "L %llu\n", (unsigned long long)lost);
    fclose(out);
    if (WIFEXITED(status)) return WEXITSTATUS(status);
    return 128 + (WIFSIGNALED(status) ? WTERMSIG(status) : 0);
}
