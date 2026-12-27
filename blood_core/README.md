# Reddragon Blood core (prototype)

A small native plugin written in [Blood](https://github.com/anomalyco/blood) (compiler `v0.0.25`). It holds three pure math rules for Reddragon and exports them as a C library that Python loads with `ctypes`. Evennia stays the game server. Nothing in `game/` calls this library yet.

## What it computes

| C function | Rule |
|---|---|
| `rd_xp_for_level(level: u32) -> u64` | XP to reach the next level. Level 0 gives 0. Level 1 gives 100, and each later level costs 25% more (rounded down): 100, 125, 156, 195. No level cap. When the value would pass the largest `u64` (around level 180), it stays at that largest value, so it never wraps and never drops. |
| `rd_respawn_scale_pct(kill_count: u32) -> u32` | Respawn strength in percent after `k` kills: `100 + 200 * k / (k + 20)`. Starts at 100%, rises with fewer gains per kill, and stays below 300%. |
| `rd_reboot_modifiers(hours_since_reboot: u32, cycle_hours: u32)` | Returns a struct with `hp_pct` and `loot_pct`. Hour 0: HP 50%, loot 100%. End of cycle: HP 100%, loot 300%. Straight line in between. Hours past the cycle stay at the end values. A cycle of 0 hours counts as the end. |

The struct is returned by value (8 bytes: two `u32`). `reddragon_blood.h` is the generated C header.

## Requirements

* Blood `0.0.25` in `~/.blood` (`sh install.sh --version 0.0.25` from the Blood repo).
* Clang 16 or newer. This box had none, so Clang 19.1.7 was installed with apt.
* Linux x86-64 with AVX2 (x86-64-v3). Python 3 for the bridge.

## Commands

```sh
export PATH="$HOME/.blood/bin:$PATH"
cd blood_core
blood check
blood lint
blood test
BLOOD_NO_VERDICT_CACHE=1 blood test
blood build . --emit cdylib --emit-header reddragon_blood.h -o libreddragon_blood.so
python3 python_bridge.py
```

## Tests

`blood test` runs 9 tests, all passing:

* Exact values for all three functions, including edges (level 0, max `u32`, cycle 0, hours past the cycle).
* XP checked level by level from 0 to 400, plus the saturated top.
* Five property tests (`pkg/verify`, fixed seeds): XP never decreases and stays at least 100 from level 1; XP grows by 25% per level until it saturates; respawn strength is monotonic, at least 100 and below 300; respawn gains shrink as kills pile up; the reboot curve stays in bounds and rises with the hours.

`python_bridge.py` loads the `.so`, calls all three functions, and compares them with a pure Python copy of the same rules: 5479 checks, all passing, and Blood trap code 0.

## Measured on this box (27 Dec 2026, Linux x86_64)

| Step | Time |
|---|---|
| `blood check` (warm) | 9 to 11 ms |
| `blood lint` | 0 findings |
| `blood test` (no verdict cache, 9 tests) | about 400 ms |
| `blood test` (cached verdicts) | about 35 ms |
| `blood build` cdylib, first build | 2561 ms |
| `blood build` cdylib, rebuild | 35 to 36 ms |
| `blood build --release` cdylib | 191 ms |
| `libreddragon_blood.so` size | 88,160 bytes (about 86 KiB), same for default and release |

## Honest assessment

Blood works here and the plugin is real: compiled native code, a C header, and a working Python bridge.

For agent development speed and tokens, this prototype does not show a win over pure Python for Reddragon:

* The three rules are a few lines of Python each. The Blood version needed a package manifest, an `ffi` symbol list, a generated header, a `ctypes` bridge, and a Clang install. That is more files and more tokens per rule.
* The language is pre-alpha and changes often. Two first-try errors came from syntax that moved (`let mut` is gone) and from the `ffi` declaration the manifest must carry. Each fix costs a round trip.
* Runtime speed does not matter for these rules. 20,000 calls to `rd_respawn_scale_pct` took about 6 ms through `ctypes` and about 1.6 ms in pure Python, because the `ctypes` call overhead is larger than the math. A batched call would be needed before Blood is faster from Python.
* Compile and check times are short (tens of milliseconds when warm), so the edit loop itself is not the problem.

Where Blood could earn its place later: rules that run millions of times per tick, or properties that are hard to trust, where `pkg/verify` property tests and model checking give stronger proof than hand-written Python tests. For now it is a working side plugin, not a replacement for the Python game code.
