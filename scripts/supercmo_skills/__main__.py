"""Self-check: `python -m supercmo_skills` — asserts the gateway resolver routes correctly.

The smallest thing that fails if routing breaks. No network (dry_run).
"""
import os

import supercmo_env
import supercmo_skills as core


def _route_of(deepspace=False, **env):
    # Every credential the resolver looks at, so a real ~/.supercmo/.env or DeepSpace login on the
    # machine running this check can't decide the route instead of the case under test.
    for k in ("WAVESPEED_API_KEY", "SUPERCMO_API_KEY", "SUPERCMO_MEDIA_PROVIDER"):
        os.environ.pop(k, None)
    os.environ.update(env)
    supercmo_env._DEEPSPACE_READY = deepspace
    r = core.image_generate("a red bicycle", model="nano-banana-2", dry_run=True)
    return r.get("route") or r.get("error")


def main():
    real_reload_keys = supercmo_env.reload_keys
    supercmo_env.reload_keys = lambda: None
    try:
        assert _route_of(deepspace=True) == "fal", "DeepSpace fal route should win"
        assert _route_of(WAVESPEED_API_KEY="x") == "wavespeed", "BYO wavespeed route without DeepSpace"
        assert _route_of(deepspace=True, WAVESPEED_API_KEY="y") == "fal", "DeepSpace leads by default"
        assert _route_of(deepspace=True, WAVESPEED_API_KEY="y", SUPERCMO_MEDIA_PROVIDER="wavespeed") \
            == "wavespeed", "a pinned lane goes first"
        assert _route_of(SUPERCMO_API_KEY="x") == "no_provider_configured", "no SuperCMO proxy lane"
        assert _route_of() == "no_provider_configured", "neither set -> actionable error"
        bad = core.image_generate("x", model="does-not-exist", dry_run=True)
        assert bad.get("error", "").startswith("unknown image model"), bad
    finally:
        supercmo_env.reload_keys = real_reload_keys
    print("supercmo_skills self-check OK")


if __name__ == "__main__":
    main()
