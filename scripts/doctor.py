#!/usr/bin/env python3
"""supercmo doctor — show which media-generation keys are set vs missing, what each enables,
and which capabilities are ready. With --check, do a FREE key-validity probe where a provider
implements one (never a paid generation).

  python3 scripts/doctor.py          # enumerate keys + per-capability readiness
  python3 scripts/doctor.py --check  # + free reachability probe

Agents get the same data host-agnostically via the `setup_status` MCP tool (no path needed).
Paste this output into a GitHub issue when reporting a skill problem.
"""
import os
import sys

_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from supercmo_skills import readiness  # noqa: E402


def main():
    check = "--check" in sys.argv[1:]
    st = readiness.status(check=check)
    print("SuperCMO doctor — setup\n")
    print(f"  source: {st['source']}\n")
    d = st["deepspace"]
    print(f"  {'✓' if d['ready'] else '·'} {'DeepSpace':<22} {'ready' if d['ready'] else 'missing':<8} {d['enables']}")
    if not d["ready"]:
        print(f"      → {d['setup']}")

    for p in st["providers"]:
        mark = "✓" if p["set"] else "·"
        line = f"  {mark} {p['env_var']:<22} {'set' if p['set'] else 'missing':<8} {p['enables']}"
        if not p["set"]:
            line += f"   → get one at {p['signup']}"
        elif "probe" in p:
            line += f"   [{p['probe']}]"
        print(line)

    print("\n  capabilities ready now:")
    for cap in ("image", "video", "audio"):
        s = st["capabilities"][cap]
        print(f"    {'✓' if s else '✗'} {cap:<6} ({s or 'not set up'})")

    print(f"\n  {st['hint']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
