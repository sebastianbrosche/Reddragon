#!/usr/bin/env python3
"""Standalone ctypes bridge and smoke test for libreddragon_blood.so.

Run from this folder after building the shared library:
    python3 python_bridge.py
"""

import ctypes
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LIB_PATH = os.path.join(HERE, "libreddragon_blood.so")

U32_MAX = 2**32 - 1
U64_MAX = 2**64 - 1


class RebootModifiers(ctypes.Structure):
    _fields_ = [("hp_pct", ctypes.c_uint32), ("loot_pct", ctypes.c_uint32)]


def load(path=LIB_PATH):
    lib = ctypes.CDLL(path)
    lib.rd_xp_for_level.argtypes = [ctypes.c_uint32]
    lib.rd_xp_for_level.restype = ctypes.c_uint64
    lib.rd_respawn_scale_pct.argtypes = [ctypes.c_uint32]
    lib.rd_respawn_scale_pct.restype = ctypes.c_uint32
    lib.rd_reboot_modifiers.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
    lib.rd_reboot_modifiers.restype = RebootModifiers
    lib.blood_last_trap_code.argtypes = []
    lib.blood_last_trap_code.restype = ctypes.c_int32
    return lib


# Pure Python copies of the same rules, used as the reference.

def py_xp_for_level(level):
    if level == 0:
        return 0
    xp = 100
    for _ in range(1, level):
        scaled = xp * 5
        if scaled > U64_MAX:
            return U64_MAX
        xp = scaled // 4
        if xp == U64_MAX:
            return xp
    return xp


def py_respawn_scale_pct(k):
    return 100 + (200 * k) // (k + 20)


def py_reboot_modifiers(hours, cycle):
    if cycle == 0:
        return (100, 300)
    h = min(hours, cycle)
    return (50 + 50 * h // cycle, 100 + 200 * h // cycle)


def main():
    if not os.path.exists(LIB_PATH):
        print("missing", LIB_PATH, "(build it first)")
        return 1
    lib = load()
    failures = []
    checks = 0

    def check(label, got, want):
        nonlocal checks
        checks += 1
        if got != want:
            failures.append(f"{label}: got {got}, want {want}")

    xp_levels = [0, 1, 2, 3, 4, 5, 10, 50, 100, 150, 170, 180, 200, 400, 1000, U32_MAX]
    print("rd_xp_for_level")
    for lvl in xp_levels:
        got = lib.rd_xp_for_level(lvl)
        want = py_xp_for_level(lvl)
        check(f"xp level {lvl}", got, want)
        print(f"  level {lvl:>10}: {got}")

    kills = [0, 1, 5, 10, 20, 60, 100, 1000, 100000, U32_MAX]
    print("rd_respawn_scale_pct")
    for k in kills:
        got = lib.rd_respawn_scale_pct(k)
        want = py_respawn_scale_pct(k)
        check(f"respawn kills {k}", got, want)
        print(f"  kills {k:>10}: {got}%")

    points = [(0, 24), (6, 24), (12, 24), (18, 24), (24, 24), (48, 24), (5, 0), (0, 1), (U32_MAX, U32_MAX), (3, 7)]
    print("rd_reboot_modifiers")
    for h, c in points:
        m = lib.rd_reboot_modifiers(h, c)
        got = (m.hp_pct, m.loot_pct)
        want = py_reboot_modifiers(h, c)
        check(f"reboot hours {h} cycle {c}", got, want)
        print(f"  hours {h:>10} cycle {c:>10}: hp {got[0]}% loot {got[1]}%")

    # Sweep every level up to 500 and a spread of kill counts against Python.
    for lvl in range(0, 501):
        check(f"xp sweep {lvl}", lib.rd_xp_for_level(lvl), py_xp_for_level(lvl))
    for k in range(0, 2001):
        check(f"respawn sweep {k}", lib.rd_respawn_scale_pct(k), py_respawn_scale_pct(k))
    for c in range(0, 49):
        for h in range(0, 60):
            m = lib.rd_reboot_modifiers(h, c)
            check(f"reboot sweep {h}/{c}", (m.hp_pct, m.loot_pct), py_reboot_modifiers(h, c))

    trap = lib.blood_last_trap_code()
    check("blood_last_trap_code", trap, 0)

    # Speed comparison, Blood library call vs pure Python, same function.
    n = 20000
    t0 = time.perf_counter()
    for i in range(n):
        lib.rd_respawn_scale_pct(i % 5000)
    t_blood = time.perf_counter() - t0
    t0 = time.perf_counter()
    for i in range(n):
        py_respawn_scale_pct(i % 5000)
    t_py = time.perf_counter() - t0
    print(f"timing: {n} calls rd_respawn_scale_pct via ctypes {t_blood * 1000:.1f} ms, pure Python {t_py * 1000:.1f} ms")

    if failures:
        print(f"FAIL {len(failures)} of {checks} checks")
        for f in failures[:20]:
            print("  " + f)
        return 1
    print(f"PASS {checks} checks, trap code {trap}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
