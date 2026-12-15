/* prof_counters.h: exact runtime call counts for bench/profile.sh.
 *
 * `bench/profile.sh build --counters` compiles a copy of the m31 runtime's
 * rt.c with `-include` of this file and a PROF_HIT/PROF_ALLOC call added at
 * the top of rt_alloc, rc_inc, rc_dec and rt_stack_check. Nothing in the m31
 * repository changes; the copy lives next to the binary it builds.
 *
 * The counters are in a file mapped MAP_SHARED ($M3_PROF_COUNTERS), so the
 * harness reads them from outside while the editor runs, before and after a
 * scenario, and they survive any way the process ends. Layout (all uint64):
 *   [0] magic 0x6d3370726f66 ("m3prof")
 *   [1] rc_inc calls   [2] rc_dec calls   [3] rt_stack_check calls
 *   [4] rt_alloc calls [5] rt_alloc bytes
 *   [8 + 3*i]  TypeInfo address, allocations, bytes   for i < PROF_TYPES
 * A TypeInfo address is turned into a name with `nm` on the binary.
 */
#ifndef M3_PROF_COUNTERS_H
#define M3_PROF_COUNTERS_H
#include <fcntl.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

#define PROF_TYPES 8192
#define PROF_WORDS (8 + 3 * PROF_TYPES)

static uint64_t *prof_words;
static int prof_state; /* 0 not tried, 1 on, -1 off */

static uint64_t *prof_map(void) {
    if (prof_state > 0) return prof_words;
    if (prof_state < 0) return NULL;
    int expected = 0;
    /* first caller maps; others spin until it is done */
    static int busy;
    if (__atomic_compare_exchange_n(&busy, &expected, 1, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) {
        const char *path = getenv("M3_PROF_COUNTERS");
        uint64_t *w = NULL;
        if (path != NULL && *path != 0) {
            int fd = open(path, O_RDWR | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
            if (fd >= 0 && ftruncate(fd, (off_t)(PROF_WORDS * sizeof(uint64_t))) == 0) {
                void *m = mmap(NULL, PROF_WORDS * sizeof(uint64_t), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
                if (m != MAP_FAILED) w = m;
            }
            if (fd >= 0) close(fd);
        }
        if (w != NULL) w[0] = 0x6d3370726f66ull;
        prof_words = w;
        __atomic_store_n(&prof_state, w != NULL ? 1 : -1, __ATOMIC_RELEASE);
    } else {
        while (__atomic_load_n(&prof_state, __ATOMIC_ACQUIRE) == 0) {
        }
    }
    return prof_state > 0 ? prof_words : NULL;
}

static inline void PROF_HIT(int slot) {
    uint64_t *w = prof_map();
    if (w != NULL) __atomic_fetch_add(&w[slot], 1, __ATOMIC_RELAXED);
}

static inline void PROF_ALLOC(const void *ty, uint64_t size) {
    uint64_t *w = prof_map();
    if (w == NULL) return;
    __atomic_fetch_add(&w[4], 1, __ATOMIC_RELAXED);
    __atomic_fetch_add(&w[5], size, __ATOMIC_RELAXED);
    uint64_t key = (uint64_t)(uintptr_t)ty;
    uint64_t h = (key >> 3) * 0x9e3779b97f4a7c15ull;
    for (uint64_t probe = 0; probe < PROF_TYPES; probe++) {
        uint64_t *slot = &w[8 + 3 * ((h + probe) % PROF_TYPES)];
        uint64_t cur = __atomic_load_n(&slot[0], __ATOMIC_ACQUIRE);
        if (cur == 0) {
            uint64_t zero = 0;
            if (__atomic_compare_exchange_n(&slot[0], &zero, key, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) cur = key;
            else cur = zero;
        }
        if (cur == key) {
            __atomic_fetch_add(&slot[1], 1, __ATOMIC_RELAXED);
            __atomic_fetch_add(&slot[2], size, __ATOMIC_RELAXED);
            return;
        }
    }
}
#endif
