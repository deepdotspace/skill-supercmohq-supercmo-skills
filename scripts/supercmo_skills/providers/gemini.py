"""Gemini vision adapter — image and video analysis, run through DeepSpace (no Gemini key).

Backs image_analysis / video_analysis via OpenRouter's vision and video routers on DeepSpace's fal
integration, which serve Gemini Flash. Local media rides along as a data: URI. Usage is billed to
the user's DeepSpace account at the provider's cost.
"""
import supercmo_env

from . import fal as _fal

BYOK_ENV = None
KEY_ENABLES = "image · video analysis (vision, through DeepSpace)"
KEY_SIGNUP = "deep.space (npm install -g deepspace && deepspace auth login)"
_IMAGE_ROUTER = "openrouter/router/vision"
_VIDEO_ROUTER = "openrouter/router/video"


def is_available():
    return supercmo_env.deepspace_ready()


# ---------------------------------------------------------------------- vision
_DEFAULT_ANALYZE_PROMPT = "Describe this image in detail."
_DEFAULT_VIDEO_ANALYZE_PROMPT = (
    "Describe this video in detail — subject, setting, key actions, camera work and motion, "
    "pacing, and the gist of any audio.")


def _input(route, prompt, media_key, media):
    # Gemini 3.x Flash reasons by default and refuses requests that turn reasoning off.
    return {"model": route["id"], "prompt": prompt, media_key: [media], "reasoning": True}


def _analyze(router, inp, model):
    parsed, err = _fal._queue_run(router, inp)
    if err:
        return {"ok": False, "error": f"gemini analyze failed: {err.get('error')}", "detail": err.get("detail")}
    text = (parsed.get("output") or "").strip() if isinstance(parsed, dict) else ""
    if not text:
        return {"ok": False, "error": "gemini analyze: no text in response"}
    return {"ok": True, "model": model, "text": text, "usage": parsed.get("usage")}


def analyze_generate(route, payload, key=None):
    if not payload.get("image"):
        return {"ok": False, "error": "gemini analyze: image must be a data URI or an http(s) URL"}
    inp = _input(route, payload.get("prompt") or _DEFAULT_ANALYZE_PROMPT, "image_urls", payload["image"])
    return _analyze(_IMAGE_ROUTER, inp, payload.get("model"))


def analyze_request_spec(route, payload):
    # Mask the media (it can be megabytes of base64).
    return {"deepspace": "fal/run-model", "body": {"model_id": _IMAGE_ROUTER, "input": _input(
        route, payload.get("prompt") or _DEFAULT_ANALYZE_PROMPT, "image_urls", "<image>")}}


def analyze_video_generate(route, payload, key=None):
    if not payload.get("video"):
        return {"ok": False, "error": "gemini analyze: video must be a data URI or an http(s) URL"}
    inp = _input(route, payload.get("prompt") or _DEFAULT_VIDEO_ANALYZE_PROMPT, "video_urls", payload["video"])
    return _analyze(_VIDEO_ROUTER, inp, payload.get("model"))


def analyze_video_request_spec(route, payload):
    return {"deepspace": "fal/run-model", "body": {"model_id": _VIDEO_ROUTER, "input": _input(
        route, payload.get("prompt") or _DEFAULT_VIDEO_ANALYZE_PROMPT, "video_urls", "<video>")}}
