#!/usr/bin/env bash
# Latency attribution for m3 (docs/PERF-ATTRIBUTION.md): sampling profiles with
# symbol buckets, exact runtime call counts, and the emitted C kept for reading.
#
#   bash bench/profile.sh build [-o OUT] [--counters] [--from-c FILE]
#       A profiling build of this tree: the same emitted C and -O2 as
#       scripts/build.sh, plus -g -fno-omit-frame-pointer (call chains,
#       inline frames). The emitted C is kept as OUT.c. --counters also
#       compiles a copy of the runtime that counts rt_alloc (by TypeInfo),
#       rc_inc, rc_dec and rt_stack_check (bench/prof_counters.h); use that
#       binary for counts, never for times. --from-c reuses an emitted C file.
#       Default OUT: tmp/prof/m3-prof (tmp/prof/m3-count with --counters).
#   bash bench/profile.sh anatomy FUNC[,FUNC]|summary [--c FILE]
#       Static counts in the emitted C (default tmp/prof/m3-prof.c): lines,
#       linkage, stack checks, rc_inc/rc_dec, allocations (boxed enums apart),
#       overflow, bounds and frozen checks, interface and direct calls.
#   bash bench/profile.sh list
#       The scenarios.
#   bash bench/profile.sh SCENARIO[,SCENARIO...] [--m3d BIN] [--counters BIN]
#                         [--out DIR] [--runs N] [--hz HZ] [--rows R --cols C]
#       Run the scenarios in a pty under bench/perf_sampler (perf_event_open,
#       user space only, no perf binary needed) and print, per scenario, the
#       top symbols, the bucket shares (m3 code, rt_alloc+free, rc_inc+dec,
#       rt_stack_check, enum boxing, bounds+overflow, syscalls) and, with
#       --counters BIN, the allocation counts split into enum boxes and other
#       objects. Raw samples and JSON go to --out (default tmp/prof/run).
#
# Needs M31_ROOT and LANGC for `build` (eval "$(./dev env)"), cc, nm and
# addr2line. kernel.perf_event_paranoid must be 2 or lower. Measure on a quiet
# machine; ./dev profile runs this through `heavy`.
set -euo pipefail
cd "$(dirname "$0")/.."
here=$PWD

die() { echo "profile: $*" >&2; exit 1; }

sampler() {  # build bench/perf_sampler.c into tmp/prof/ when it changed
    mkdir -p tmp/prof
    local bin=tmp/prof/perf_sampler
    if [ ! -x "$bin" ] || [ bench/perf_sampler.c -nt "$bin" ]; then
        ${CC:-cc} -O2 -Wall -Wextra -o "$bin" bench/perf_sampler.c
    fi
    echo "$here/$bin"
}

cmd_build() {
    local out="" counters=0 from_c=""
    while [ $# -gt 0 ]; do
        case "$1" in
            -o) out=${2:?-o needs a name}; shift 2 ;;
            --counters) counters=1; shift ;;
            --from-c) from_c=${2:?--from-c needs a file}; shift 2 ;;
            *) die "unknown build argument: $1" ;;
        esac
    done
    if [ -z "${M31_ROOT:-}" ] || [ -z "${LANGC:-}" ]; then
        eval "$(./dev env)"
    fi
    . "$M31_ROOT/config.sh"
    . "$M31_ROOT/runtime/arch.sh"
    [ -n "$out" ] || { [ "$counters" = 1 ] && out=tmp/prof/m3-count || out=tmp/prof/m3-prof; }
    mkdir -p "$(dirname "$out")"
    if [ -n "$from_c" ]; then
        [ "$(realpath "$from_c")" = "$(realpath -m "$out.c")" ] || cp "$from_c" "$out.c"
    else
        # the default plugin profile is what the checked-in registry holds (scripts/build.sh)
        "$LANGC" -emit-c m3.m31 --out "$out.c"
    fi
    local rt="$M31_ROOT/runtime"
    if [ "$counters" = 1 ]; then
        rt="$out.runtime"
        rm -rf "$rt"
        cp -r "$M31_ROOT/runtime" "$rt"
        # one counting call at the top of each function; fail if a definition moved
        local pat
        for pat in 's/^Obj \*rt_alloc(size_t size, const TypeInfo \*ty) {$/& PROF_ALLOC(ty, size);/' \
                   's/^void rc_inc(Obj \*o) {$/& PROF_HIT(1);/' \
                   's/^void rc_dec(Obj \*o) {$/& PROF_HIT(2);/' \
                   's/^__attribute__((noinline)) void rt_stack_check(void) {$/& PROF_HIT(3);/'; do
            sed -i "$pat" "$rt/rt.c"
        done
        [ "$(grep -c -e 'PROF_ALLOC(ty' -e 'PROF_HIT(' "$rt/rt.c")" = 4 ] ||
            die "runtime layout changed: expected 4 counting points in $rt/rt.c"
        sed -i "1i #include \"$here/bench/prof_counters.h\"" "$rt/rt.c"
    fi
    "${CC:-cc}" -O2 -ffp-contract=off -g -fno-omit-frame-pointer -pthread -I "$rt" -o "$out" "$out.c" \
        "$rt/rt.c" "$rt/scheduler.c" \
        "$M31_ROOT/$RT_REACTOR_C" "$M31_ROOT/$RT_CTX_ASM"
    echo "$out"
}

case "${1:-help}" in
    -h|--help|help) sed -n '2,30p' "$0" | sed 's/^# \{0,1\}//' ;;
    build) shift; cmd_build "$@" ;;
    list) python3 bench/profile.py --list ;;
    anatomy) shift; what=${1:?anatomy needs FUNC[,FUNC] or summary}; shift
             exec python3 bench/profile.py --anatomy "$what" --c tmp/prof/m3-prof.c "$@" ;;
    *) scen=$1; shift; exec python3 bench/profile.py --sampler "$(sampler)" --scenarios "$scen" "$@" ;;
esac
