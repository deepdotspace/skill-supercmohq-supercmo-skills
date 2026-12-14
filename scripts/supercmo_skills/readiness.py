"""Setup readiness — the single function behind `scripts/doctor.py` (CLI) and the `setup_status`
MCP tool. It reports which media keys are configured and which capabilities are ready, deriving
everything from the one provider registry (`client.provider_modules()` + each provider's `BYOK_ENV`
/ `KEY_ENABLES` / `KEY_SIGNUP` / optional `probe`) so nothing is re-typed. No network unless
`check=True`, and even then only through the provider's own `probe()` (which brokers via
supercmo_env) — never raw HTTP here.
"""
import os

import supercmo_env

from . import catalog, client


def _capability_status(cap):
    """One of "DeepSpace" | "BYO key" | None — is this capability generatable right now?"""
    # ready if ANY model in the capability resolves to a direct route (DeepSpace or a BYO key)
    for row in catalog.list_models(cap):
        kind, provider, _route = client.select_route(cap, row["model"], allow_proxy=False)
        if kind == "direct":
            return "DeepSpace" if provider.BYOK_ENV is None else "BYO key"
    return None


def status(check=False):
    """Structured setup status. `check=True` adds a FREE key-validity probe where a provider
    implements one (never a paid generation)."""
    supercmo_env.reload_keys()  # re-read ~/.supercmo/.env so a just-added key shows live (no restart)
    providers = []
    for mod in client.provider_modules().values():
        env_var = mod.BYOK_ENV
        if env_var is None:        # runs through DeepSpace — reported once below, not as a key
            continue
        row = {
            "env_var": env_var,
            "set": bool(os.environ.get(env_var)),
            "enables": getattr(mod, "KEY_ENABLES", ""),
            "signup": getattr(mod, "KEY_SIGNUP", ""),
        }
        probe = getattr(mod, "probe", None)
        if check and row["set"] and callable(probe):
            row["probe"] = probe()
        providers.append(row)

    deepspace = supercmo_env.deepspace_ready()
    capabilities = {c: _capability_status(c) for c in ("image", "video", "audio")}
    configured = deepspace or any(p["set"] for p in providers)

    return {
        "ok": True,
        "source": "the `deepspace` CLI login, plus ~/.supercmo/.env (re-read live) or a shell export for the optional keys",
        "deepspace": {
            "ready": deepspace,
            "enables": "image, video, speech, transcription, image/video analysis and URL extraction",
            "setup": "npm install -g deepspace && deepspace auth login",
            "note": "usage is billed to your DeepSpace account at the provider's cost; no vendor keys needed",
        },
        "providers": providers,
        "capabilities": capabilities,
        "configured": configured,
        "hint": (supercmo_env.DEEPSPACE_SETUP_HINT if not deepspace
                 else "DeepSpace is ready: image, video, speech and analysis need no keys."),
    }


if __name__ == "__main__":
    supercmo_env.reload_keys = lambda: None   # status() re-reads ~/.supercmo/.env; keep the test's env
    for ready in (False, True):
        supercmo_env._DEEPSPACE_READY = ready
        st = status()
        assert st["configured"] is ready and st["deepspace"]["ready"] is ready, st
        want = "DeepSpace" if ready else None
        assert all(st["capabilities"][c] == want for c in ("image", "video", "audio")), st
    assert {p["env_var"] for p in st["providers"]} == {
        m.BYOK_ENV for m in client.provider_modules().values() if m.BYOK_ENV}
    print("readiness OK")
