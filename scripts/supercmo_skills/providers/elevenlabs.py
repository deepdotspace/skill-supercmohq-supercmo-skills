"""ElevenLabs adapter — audio, run through DeepSpace (no ElevenLabs key).

Speech goes through DeepSpace's `elevenlabs/generate-speech`, voices through `elevenlabs/list-voices`,
and speech-to-text through ElevenLabs Scribe v2 on DeepSpace's fal integration. Usage is billed to
the user's DeepSpace account at the provider's cost.

The vendor takes a voice id, so `voice` is always an id the caller got from list_voices — there is
no name lookup and no fallback voice. Returns the audio as base64 in the envelope.
"""
import base64
import io
import os
import wave

import supercmo_env

from . import fal as _fal

BYOK_ENV = None
KEY_ENABLES = "speech / voiceover and transcription (through DeepSpace)"
KEY_SIGNUP = "deep.space (npm install -g deepspace && deepspace auth login)"

# DeepSpace takes one `output_format` string encoding container + sample rate. It has no WAV
# output, so WAV is 44.1 kHz PCM wrapped in a WAV header here.
_OUTPUT_FORMAT = {"mp3": "mp3_44100_128", "wav": "pcm_44100",
                  "pcm": "pcm_44100", "opus": "opus_48000_128"}
_DEFAULT_FORMAT = "mp3"
_CONTENT_TYPE = {"mp3": "audio/mpeg", "wav": "audio/wav",
                 "pcm": "audio/pcm", "opus": "audio/opus"}

# voice_settings sub-fields DeepSpace accepts ([0,1] floats). It takes no speed control.
_VOICE_SETTINGS = ("stability", "similarity_boost", "style")


def is_available():
    return supercmo_env.deepspace_ready()


def _unresolved_voice(payload):
    """The `voice` value when it isn't id-shaped, else None. The id goes in the URL path, so a name
    would 400 only after the request is already out — catch it before spending.""" 
    v = payload.get("voice")
    if not v or (len(v) >= 20 and v.isalnum()):
        return None
    return v


def _fmt(payload):
    return payload.get("format") or _DEFAULT_FORMAT


def _build_body(route, payload):
    body = {"text": payload["text"], "voice_id": payload["voice"], "model_id": route["id"],
            "output_format": _OUTPUT_FORMAT.get(_fmt(payload), _OUTPUT_FORMAT[_DEFAULT_FORMAT])}
    vs = {k: payload[k] for k in _VOICE_SETTINGS
          if payload.get(k) is not None and k in route["supports"]}
    if vs:
        body["voice_settings"] = vs
    return body


def audio_validate(payload):
    """Input errors worth catching before a request goes out; None when the payload is fine."""
    if payload.get("speed") not in (None, 1, 1.0):
        return {"ok": False, "error": "speed is not supported for speech through DeepSpace.",
                "hint": "omit speed; pace the read with punctuation and shorter lines instead."}
    bad = _unresolved_voice(payload)
    if bad:
        return {"ok": False, "error": f"not a voice id: {bad}",
                "hint": "pass the `voice_id` of a row from list_voices, not a display name."}
    return None


def _wav(pcm):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(pcm)
    return buf.getvalue()


def audio_generate(route, payload, key=None):
    err = audio_validate(payload)
    if err:
        return err
    fmt = _fmt(payload)
    res = supercmo_env.deepspace_invoke("elevenlabs/generate-speech", _build_body(route, payload))
    url = (res.get("data") or {}).get("audioUrl") or ""
    if not url.startswith("data:"):
        return {"ok": False, "error": f"elevenlabs speech failed: {res.get('error') or 'no audio returned'}",
                "hint": res.get("hint")}
    data = base64.b64decode(url.split(",", 1)[1])
    if fmt == "wav":
        data = _wav(data)
    return {"ok": True, "model": payload.get("model"),
            "audio": {"b64": base64.b64encode(data).decode("ascii"),
                      "content_type": _CONTENT_TYPE.get(fmt) or "audio/mpeg"}}


def audio_request_spec(route, payload):
    return {"deepspace": "elevenlabs/generate-speech", "body": _build_body(route, payload)}


# --- speech-to-text (Scribe v2 on fal, through DeepSpace) ------------------------------------
def _stt_words(parsed):
    """STT tokens -> [{word, start, end}] (drop spacing / audio-event tokens)."""
    words = []
    for w in parsed.get("words") or []:
        if isinstance(w, dict) and w.get("type", "word") == "word" and w.get("text"):
            words.append({"word": w["text"], "start": w.get("start"), "end": w.get("end")})
    return words


def _stt_input(payload, audio_url):
    inp = {"audio_url": audio_url, "diarize": False, "tag_audio_events": False}
    if payload.get("language"):
        inp["language_code"] = payload["language"]
    return inp


def transcribe_generate(route, payload, key=None):
    """Transcribe audio -> {ok, text, words:[{word,start,end}], duration, language}. Accepts a local
    file path (sent as a data: URI) or an http(s) URL. Never raises."""
    audio = payload.get("audio")
    if not audio or not isinstance(audio, str):
        return {"ok": False, "error": "audio is required (a file path or an http(s) URL)."}
    if audio.startswith(("http://", "https://")):
        audio_url = audio
    else:
        path = os.path.abspath(os.path.expanduser(audio))
        if not os.path.isfile(path):
            return {"ok": False, "error": f"audio file not found: {audio}"}
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
        except OSError as e:
            return {"ok": False, "error": f"could not read audio: {e}"}
        audio_url = "data:application/octet-stream;base64," + base64.b64encode(raw).decode("ascii")
    parsed, err = _fal._queue_run(route["id"], _stt_input(payload, audio_url))
    if err:
        return {"ok": False, "error": f"transcription failed: {err.get('error')}", "detail": err.get("detail")}
    words = _stt_words(parsed)
    duration = parsed.get("duration") or (words[-1]["end"] if words and words[-1].get("end") else None)
    return {"ok": True, "model": payload.get("model"), "text": parsed.get("text", ""),
            "words": words, "language": parsed.get("language_code"), "duration": duration}


def transcribe_request_spec(route, payload):
    audio = payload.get("audio")
    url = audio if isinstance(audio, str) and audio.startswith(("http://", "https://")) \
        else f"<{os.path.basename(str(audio or 'audio'))} as a data: URI>"
    return {"deepspace": "fal/run-model", "body": {"model_id": route["id"], "input": _stt_input(payload, url)}}


# The label keys ElevenLabs populates on its own curated voices. A voice the user cloned may carry
# none of them, so a row missing the key being filtered on is kept rather than dropped — otherwise
# someone's own voice vanishes the moment anyone filters.
_LABEL_KEYS = ("gender", "accent", "age", "use_case", "language", "descriptive")


def _voice_row(v):
    """Flatten one API voice into the shape the tool returns (labels hoisted to the top level)."""
    labels = v.get("labels") if isinstance(v.get("labels"), dict) else v
    row = {"voice_id": v["voice_id"], "name": v.get("name")}
    for k in _LABEL_KEYS:
        if labels.get(k):
            row[k] = labels[k]
    if v.get("category"):
        row["category"] = v["category"]
    if v.get("description"):
        row["description"] = str(v["description"])[:160]
    if v.get("preview_url"):
        row["preview_url"] = v["preview_url"]
    return row


def list_voices(key=None, search=None, limit=8, **filters):
    """(voices, problem) — the voices available through DeepSpace, each with its labels and a
    `preview_url` to audition. `search` matches the name and description; the label filters are
    applied here too.

    Returns None plus a short, actionable reason when the list cannot be read."""
    res = supercmo_env.deepspace_invoke("elevenlabs/list-voices", {}, timeout=60)
    parsed = res.get("data") if isinstance(res.get("data"), dict) else {}
    if not isinstance(parsed.get("voices"), list):
        return None, (f"could not list voices ({res.get('error') or 'no voice list'}) — retry, or "
                      "supply a voice_id directly.")
    if search:
        q = str(search).lower()
        parsed = {"voices": [v for v in parsed["voices"] if isinstance(v, dict) and
                             q in f"{v.get('name', '')} {v.get('description', '')}".lower()]}
    rows = [_voice_row(v) for v in parsed["voices"] if isinstance(v, dict) and v.get("voice_id")]
    for k, want in filters.items():
        if want:
            want = str(want).lower()
            rows = [r for r in rows if k not in r or str(r[k]).lower() == want]
    if not rows:
        # A filter combination that matches nothing is an ordinary outcome, not an error — say which
        # facets were applied so the caller knows what to relax.
        applied = ", ".join(f"{k}={v}" for k, v in sorted(filters.items()) if v) or "none"
        held = len(parsed["voices"])
        return [], (f"no voice matches all of: {applied}. The account holds {held} voice(s) — drop "
                    "the narrowest facet (use_case is usually the one) and search again before "
                    "concluding there is nothing suitable.")
    return rows[:max(1, int(limit or 8))], None


if __name__ == "__main__":
    spec = audio_request_spec({"id": "eleven_v3", "supports": {"stability"}},
                              {"text": "hi", "voice": "V" * 20, "stability": 0.4, "format": "wav"})
    assert spec["body"] == {"text": "hi", "voice_id": "V" * 20, "model_id": "eleven_v3",
                            "output_format": "pcm_44100", "voice_settings": {"stability": 0.4}}, spec
    assert audio_validate({"voice": "V" * 20, "speed": 1.1})["error"].startswith("speed")
    assert _wav(b"\0\0" * 10)[:4] == b"RIFF"
    print("elevenlabs self-check OK")
