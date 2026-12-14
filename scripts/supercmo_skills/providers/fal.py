"""FAL provider — fal media models, run through DeepSpace.

Uniform provider contract:
  BYOK_ENV                            None: no fal key, calls run through the `deepspace` CLI
  is_available()                      True when the DeepSpace CLI is installed and logged in
  <cap>_generate(route, payload, key) run a generation; payload = semantic input (key unused)
  <cap>_request_spec(route, payload)  dry-run shape

`route` carries this provider's per-model config (id / edit_id / sizes / supports / queued / …)
from the catalog, so the provider owns its own ids + constraints (e.g. max_refs).

Every job goes through DeepSpace's fal integration: `fal/run-model` submits and returns a jobId,
`fal/get-result` polls it. Usage is billed to the user's DeepSpace account at fal's cost. Local
media rides along as data: URIs.
"""
import json
import re
import time

import supercmo_env

BYOK_ENV = None
KEY_ENABLES = "image · video (through DeepSpace)"
KEY_SIGNUP = "deep.space (npm install -g deepspace && deepspace auth login)"
MAX_PARALLEL = 8         # how wide a batch of generations may fan out on this provider
_POLL_INTERVAL = 3       # seconds between status polls
_MAX_POLLS = 150         # ceiling ≈ 450s sleep + per-poll network (~500-520s wall clock), kept UNDER the
                         # MCP client's 600s per-call timeout so the tool returns its own clean "timed
                         # out" instead of being hard-killed by the caller. Slower jobs are handed back
                         # as a pending job handle and rejoined via job_status.


def is_available():
    return supercmo_env.deepspace_ready()


# --------------------------------------------------------------------- image (sync)
def _build_input(route, payload):
    p = dict(route.get("defaults", {}))
    p["prompt"] = payload["prompt"]
    aspect = payload.get("aspect_ratio")
    size = route["sizes"].get(aspect) or next(iter(route["sizes"].values()))
    if route["size_style"] == "aspect_ratio":
        p["aspect_ratio"] = size
    else:
        p["image_size"] = size
    res = payload.get("resolution")
    if res:                                    # match the route's tested casing (nano "1K" / grok "1k")
        d = (route.get("defaults") or {}).get("resolution") or ""
        p["resolution"] = res.upper() if d and d[-1] == "K" else res.lower()
    refs = payload.get("reference_images") or []
    if refs:
        p["image_urls"] = refs
    return {k: v for k, v in p.items() if k in route["supports"]}


def _endpoint(route, payload):
    return route["edit_id"] if payload.get("reference_images") else route["id"]


def _images(parsed):
    out = []
    for img in (parsed or {}).get("images", []) or []:
        if isinstance(img, dict) and img.get("url"):
            out.append({k: img[k] for k in ("url", "width", "height", "content_type") if img.get(k) is not None})
    return out


def image_generate(route, payload, key):
    """fal image call (submit + wait). Returns {ok, model, images, seed} | {ok: False, ...}."""
    refs = payload.get("reference_images") or []
    if len(refs) > route["max_refs"]:
        return {"ok": False, "error": f"{payload.get('model')} accepts at most {route['max_refs']} reference image(s); got {len(refs)}."}
    parsed, err = _queue_run(_endpoint(route, payload), _build_input(route, payload), key)
    if err:
        return err
    images = _images(parsed)
    if not images:
        return {"ok": False, "error": "no images returned", "detail": json.dumps(parsed)[:500]}
    return {"ok": True, "model": payload.get("model"), "images": images, "seed": parsed.get("seed")}


def image_submit(route, payload, key):
    """Submit a fal image job on the async queue (same model id, queued so a slow model / 4k / large
    batch can outrun one call and be rejoined). Returns {ok, request_id, status_url, response_url} |
    {ok: False, ...}. Fast images still complete on the first poll."""
    refs = payload.get("reference_images") or []
    if len(refs) > route["max_refs"]:
        return {"ok": False, "error": f"{payload.get('model')} accepts at most {route['max_refs']} reference image(s); got {len(refs)}."}
    return queue_submit(_endpoint(route, payload), _build_input(route, payload), key)


def image_status(status_url, response_url=None, key=None):
    """Check a submitted image job. Pending → {ok: True, done: False, state}; completed →
    {ok: True, done: True, images, seed}; else {ok: False, ...}. Model is added by the client."""
    st = queue_status(status_url, response_url, key)
    if not st.get("ok") or not st.get("done"):
        return st
    images = _images(st["result"])
    if not images:
        return {"ok": False, "error": "no images returned", "detail": json.dumps(st["result"])[:500]}
    return {"ok": True, "done": True, "images": images, "seed": st["result"].get("seed")}


def _mask(value):
    if isinstance(value, str) and value.startswith("data:"):
        return f"{value[:32]}...<{len(value)} chars>"
    return value


def image_request_spec(route, payload):
    body = dict(_build_input(route, payload))
    if isinstance(body.get("image_urls"), list):
        body["image_urls"] = [_mask(v) for v in body["image_urls"]]
    return {"deepspace": "fal/run-model", "body": {"model_id": _endpoint(route, payload), "input": body}}


# ----------------------------------------------------------------- async queue (DeepSpace)
# Submit and poll are split so a caller can submit in one tool call and rejoin the SAME job in a
# later call. The DeepSpace jobId fully identifies the job, so no state is kept here; it travels in
# the handle's `status_url` slot (the slot the client passes back to <cap>_status).
_PENDING_STATES = ("IN_QUEUE", "IN_PROGRESS")


def _reason(raw):
    """The readable reason out of a fal error body — a content-checker rejection, a rejected input.
    fal answers `{"detail": "..."}` or `{"detail": [{"msg": ..., "type": ...}]}`. None if neither."""
    try:
        body = json.loads(raw)
    except (TypeError, ValueError):
        return None
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list) and detail and isinstance(detail[0], dict):
        msg, typ = detail[0].get("msg"), detail[0].get("type")
        return f"{msg} ({typ})" if msg and typ else msg or typ
    return None


def queue_submit(endpoint, fal_input, key=None):
    """Submit one job through DeepSpace's fal/run-model. Returns
    {ok, request_id, status_url, response_url} | {ok: False, error, detail}. A model billed by
    compute time needs an explicit cost hold; DeepSpace names the minimum, so resubmit with it."""
    body = {"model_id": endpoint, "input": fal_input}
    res = supercmo_env.deepspace_invoke("fal/run-model", body)
    hold = re.search(r"at least \$([0-9.]+)", str(res.get("error") or ""))
    if res.get("code") == "max_cost_too_low" and hold:
        body["maxCostUsd"] = float(hold.group(1))
        res = supercmo_env.deepspace_invoke("fal/run-model", body)
    jid = (res.get("data") or {}).get("jobId")
    if not jid:
        return {"ok": False, "error": _reason(res.get("error")) or str(res.get("error") or "submit failed"),
                "hint": res.get("hint"), "detail": json.dumps(res)[:500]}
    supercmo_env.dbg(f"deepspace fal submit {endpoint} -> jobId={jid}")
    return {"ok": True, "request_id": jid, "status_url": jid, "response_url": None}


def queue_status(request_id, response_url=None, key=None):
    """One status check on a submitted job. While the job runs → {ok: True, done: False, state}.
    On completion → {ok: True, done: True, result: <fal output>, cost_usd}. A rate limit or timeout
    → {ok: False, transient: True, ...} (keep polling). A failed job → {ok: False, terminal: True}."""
    res = supercmo_env.deepspace_invoke("fal/get-result", {"request_id": request_id},
                                        timeout=60, retries=2)
    if res.get("ok") is False:
        kind = "transient" if res.get("transient") or supercmo_env._rate_limited(res) else "terminal"
        return {"ok": False, kind: True, "error": str(res.get("error") or "status check failed"),
                "detail": json.dumps(res)[:500]}
    d = res.get("data") or {}
    state = d.get("status")
    out = d.get("output") or d.get("result")
    if state == "COMPLETED" or (out and state not in _PENDING_STATES):
        return {"ok": True, "done": True, "result": out or {}, "cost_usd": d.get("costUsd")}
    if state in ("FAILED", "ERROR", "CANCELLED"):
        err = d.get("error")
        return {"ok": False, "terminal": True,
                "error": _reason(err) or str(err or f"fal job state: {state}")[:300]}
    return {"ok": True, "done": False, "state": state or "IN_QUEUE"}


def _queue_run(endpoint, fal_input, key=None):
    """Submit + blocking poll to COMPLETED (stdlib sleep, `_MAX_POLLS` bound). Retained for the sync
    path and tests. Returns (parsed_result, None) | (None, error_dict)."""
    sub = queue_submit(endpoint, fal_input, key)
    if not sub.get("ok"):
        return None, sub
    t0 = time.time()
    for _ in range(_MAX_POLLS):
        st = queue_status(sub["status_url"], sub["response_url"], key)
        if not st.get("ok"):
            return None, st
        if st.get("done"):
            return st["result"], None
        time.sleep(_POLL_INTERVAL)
    supercmo_env.dbg(f"queue TIMED OUT after {time.time() - t0:.0f}s / {_MAX_POLLS} polls")
    return None, {"ok": False, "error": "fal queue timed out"}


# --------------------------------------------------------------------- video (queue)
# The client resolves which endpoint to hit and hands us a route carrying that endpoint's `id`, its
# `media` map (tool field -> fal param), and its aspect/duration/resolution value sets. We only emit
# params this endpoint accepts, so there's no cross-mode leakage to 422 on.
def _build_video_input(route, payload):
    """Build the fal input from the resolved endpoint. Media map by fal-name convention: a `*_urls`
    param takes a list, a `*_url` param a single value; duration renders with the model's unit (veo `"8s"`)."""
    p = dict(route.get("defaults", {}))
    p["prompt"] = payload["prompt"]
    elements = []                                             # Kling: images + videos merge into one list
    for kind, fal_param in route.get("media", {}).items():
        val = payload.get(kind)
        if not val:
            continue
        vals = val if isinstance(val, list) else [val]
        if fal_param == "elements":
            # Kling elements: a video element is {video_url}; an image element requires BOTH
            # frontal_image_url AND a non-empty reference_image_urls — so mirror the frame into the refs.
            elements += ([{"video_url": u} for u in vals] if kind == "reference_videos"
                         else [{"frontal_image_url": u, "reference_image_urls": [u]} for u in vals])
        elif fal_param.endswith("_urls"):                     # list param
            p[fal_param] = vals
        else:                                                 # single-value param
            p[fal_param] = vals[0]
    if elements:
        p["elements"] = elements
    if payload.get("aspect_ratio") and route.get("aspects"):
        p["aspect_ratio"] = payload["aspect_ratio"]
    if payload.get("duration") is not None and route.get("durations"):
        unit = route.get("duration_unit")
        p["duration"] = f"{int(payload['duration'])}{unit}" if unit else payload["duration"]
    if payload.get("resolution") and route.get("resolutions"):
        p["resolution"] = payload["resolution"]
    ap = route.get("audio_param")
    if ap and payload.get("generate_audio") is not None:
        p[ap] = payload["generate_audio"]
    return p


def _video(parsed):
    v = (parsed or {}).get("video")     # veo3.1 result path: result["video"]["url"]
    if isinstance(v, dict) and v.get("url"):
        return {k: v[k] for k in ("url", "content_type", "file_size", "duration") if v.get(k) is not None}
    if isinstance(v, str) and v:        # a bare-string video URL is also accepted
        return {"url": v}
    return None


def video_generate(route, payload, key):
    """fal video call (queued, blocking). Returns {ok, model, video:{url}, duration} | {ok: False, ...}."""
    parsed, err = _queue_run(route["id"], _build_video_input(route, payload), key)
    if err:
        return err
    vid = _video(parsed)
    if not vid:
        return {"ok": False, "error": "no video returned", "detail": json.dumps(parsed)[:500]}
    return {"ok": True, "model": payload.get("model"), "video": vid,
            "duration": vid.get("duration") or payload.get("duration")}


def video_submit(route, payload, key):
    """Submit a fal video job without waiting. Returns
    {ok, request_id, status_url, response_url} | {ok: False, ...}. The client waits/rejoins."""
    return queue_submit(route["id"], _build_video_input(route, payload), key)


def video_status(status_url, response_url=None, key=None):
    """Check a submitted video job. Pending → {ok: True, done: False, state}; completed →
    {ok: True, done: True, video:{url}, duration}; else {ok: False, ...}. Model is added by the client."""
    st = queue_status(status_url, response_url, key)
    if not st.get("ok") or not st.get("done"):
        return st
    vid = _video(st["result"])
    if not vid:
        return {"ok": False, "error": "no video returned", "detail": json.dumps(st["result"])[:500]}
    return {"ok": True, "done": True, "video": vid, "duration": vid.get("duration")}


def video_request_spec(route, payload):
    return {"deepspace": "fal/run-model",
            "body": {"model_id": route["id"], "input": _build_video_input(route, payload)}}


if __name__ == "__main__":
    # resolved veo first-last-frame endpoint: scalar frame params, "8s" duration
    flf = {"provider": "fal", "id": "fal-ai/veo3.1/first-last-frame-to-video", "duration_unit": "s",
           "defaults": {}, "audio_param": "generate_audio",
           "media": {"start_frame_image": "first_frame_url", "end_frame_image": "last_frame_url"},
           "aspects": ["16:9"], "durations": [4, 6, 8], "resolutions": ["720p"]}
    vspec = video_request_spec(flf, {"prompt": "a cat", "start_frame_image": "http://x/a.png",
                                     "end_frame_image": "http://x/b.png", "aspect_ratio": "16:9", "duration": 8})
    vin = vspec["body"]["input"]
    assert vspec["body"]["model_id"].endswith("/first-last-frame-to-video"), vspec
    assert vin["first_frame_url"] == "http://x/a.png" and vin["last_frame_url"] == "http://x/b.png", vspec
    assert vin["duration"] == "8s" and vin["aspect_ratio"] == "16:9", vspec
    # resolved seedance reference-to-video endpoint: list `*_urls` params
    r2v = {"provider": "fal", "id": "bytedance/seedance-2.0/reference-to-video", "duration_unit": None,
           "defaults": {}, "audio_param": "generate_audio",
           "media": {"reference_images": "image_urls", "reference_audios": "audio_urls"},
           "aspects": [], "durations": [4], "resolutions": []}
    rspec = video_request_spec(r2v, {"prompt": "x", "reference_images": ["u1", "u2"], "reference_audios": ["a1"]})
    assert rspec["body"]["input"]["image_urls"] == ["u1", "u2"] and rspec["body"]["input"]["audio_urls"] == ["a1"], rspec
    iroute = {"provider": "fal", "id": "fal-ai/nano-banana", "edit_id": "fal-ai/nano-banana/edit",
              "max_refs": 4, "size_style": "aspect_ratio", "sizes": {"1:1": "1:1"},
              "defaults": {}, "supports": {"prompt", "aspect_ratio"}}
    ispec = image_request_spec(iroute, {"prompt": "x", "aspect_ratio": "1:1"})
    assert ispec["body"]["model_id"] == "fal-ai/nano-banana", ispec

    # queue submit/status split — stub deepspace_invoke so the transitions are exercised offline.
    _real_invoke = supercmo_env.deepspace_invoke
    _script = []  # queue of CLI envelopes, consumed per deepspace_invoke call
    supercmo_env.deepspace_invoke = lambda target, body, **kw: _script.pop(0)
    try:
        _script[:] = [{"ok": True, "data": {"jobId": "r1"}}]
        sub = queue_submit("bytedance/seedance-2.0/fast/text-to-video", {"prompt": "x"})
        assert sub["ok"] and sub["request_id"] == "r1" and sub["status_url"] == "r1", sub
        # a compute-priced model asks for a hold → resubmitted with the stated minimum
        _script[:] = [{"ok": False, "code": "max_cost_too_low", "error": "requires maxCostUsd of at least $2 because"},
                      {"ok": True, "data": {"jobId": "r2"}}]
        assert queue_submit("fal-ai/wizper", {"audio_url": "u"})["request_id"] == "r2"
        _script[:] = [{"ok": True, "data": {"status": "IN_PROGRESS"}}]
        st = queue_status("r1")
        assert st["ok"] and st["done"] is False and st["state"] == "IN_PROGRESS", st
        _script[:] = [{"ok": True, "data": {"status": "COMPLETED", "output": {"video": {"url": "https://cdn/v.mp4", "duration": 8}}}}]
        vst = video_status("r1")
        assert vst["ok"] and vst["done"] and vst["video"]["url"] == "https://cdn/v.mp4" and vst["duration"] == 8, vst
        _script[:] = [{"ok": True, "data": {"status": "COMPLETED", "output": {"images": [{"url": "https://cdn/i.png"}], "seed": 7}}}]
        ist = image_status("r1")
        assert ist["ok"] and ist["done"] and ist["images"][0]["url"] == "https://cdn/i.png" and ist["seed"] == 7, ist
        _script[:] = [{"ok": True, "data": {"status": "FAILED", "error": '{"detail": "content policy"}'}}]
        bad = queue_status("r1")
        assert not bad["ok"] and bad["terminal"] and bad["error"] == "content policy", bad
        _script[:] = [{"ok": False, "code": "upstream_provider_error", "error": "fal API error 429"}]
        assert queue_status("r1").get("transient"), "a rate-limited poll must keep the job alive"
        _script[:] = [{"ok": False, "error": "boom"}]
        bad = queue_submit("x", {"prompt": "y"})
        assert not bad["ok"] and bad["error"] == "boom", bad
    finally:
        supercmo_env.deepspace_invoke = _real_invoke

    print("fal OK:", vspec["body"]["model_id"], "|", ispec["body"]["model_id"], "| DeepSpace submit/status split")
