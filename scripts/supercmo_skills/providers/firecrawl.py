"""Firecrawl adapter — reads a web page, run through DeepSpace (no Firecrawl key).

DeepSpace's `firecrawl/scrape` returns the page's own text with the colours, fonts and logo the page
renders (branding) and a screenshot of it as a visitor first sees it:
  {url, formats:["markdown", "branding", "screenshot"]}
  -> {data:{markdown, branding:{colors, fonts, typography, ...}, screenshot, metadata:{...}}, costUsd}
DeepSpace's scrape takes no JSON-extraction format, so a call with a prompt or schema also gets the
page text back, flagged `structured: false`; the caller's model reads the fields from it, which
captures as much as the JSON reader.
Of branding, only what a brand profile uses is passed on, and its image fields only as URLs: an inline
logo can be 20 KB+. A page that answers HTTP 400 or above is a failed read, whatever came back with it.

Same uniform contract as the media providers (BYOK_ENV / is_available / <cap>_generate /
<cap>_request_spec) so the router treats it like any other route. Returns structured data, not
media — no local persistence downstream.
"""
import json

import supercmo_env

BYOK_ENV = None
KEY_ENABLES = "url extraction (product / web pages, through DeepSpace)"
KEY_SIGNUP = "deep.space (npm install -g deepspace && deepspace auth login)"
_BRANDING_KEYS = ("colorScheme", "colors", "fonts", "typography", "logo", "images")
_PAGE_FORMATS = ["markdown", "branding", "screenshot"]
PAGE_CHARS = 60_000  # ponytail: a homepage's main content is ~30K; past this, the rest is cut and flagged


def is_available():
    return supercmo_env.deepspace_ready()


def is_structured(payload):
    """A prompt or schema asks for the JSON reader; without either the page's own text comes back."""
    return bool(payload.get("prompt") or payload.get("schema"))


def _build_extract_input(route, payload):
    """firecrawl/scrape body: the page's text with its branding and a screenshot."""
    return {"url": payload["url"], "formats": list(_PAGE_FORMATS)}


def _url_only(v):
    return v if isinstance(v, str) and v.startswith(("http://", "https://")) else None


def _branding(b):
    """The parts of Firecrawl's branding a brand profile uses, with image fields kept only as URLs."""
    if not isinstance(b, dict):
        return None
    out = {k: b[k] for k in _BRANDING_KEYS if b.get(k) not in (None, "", {}, [])}
    if "logo" in out:
        out["logo"] = _url_only(out["logo"])
    if isinstance(out.get("images"), dict):
        kept = {k: (v if k == "logoAlt" else _url_only(v)) for k, v in out["images"].items()}
        out["images"] = {k: v for k, v in kept.items() if v}
    out = {k: v for k, v in out.items() if v not in (None, {}, [])}
    return out or None


def extract_generate(route, payload, key=None):
    try:
        res = supercmo_env.deepspace_invoke("firecrawl/scrape", _build_extract_input(route, payload))
        if res.get("ok") is False:
            return {"ok": False, "error": f"firecrawl extract failed: {res.get('error')}", "hint": res.get("hint")}
        parsed = res.get("data") or {}
        data = parsed.get("data") or {}
        metadata = data.get("metadata")
        page_status = (metadata or {}).get("statusCode")
        if isinstance(page_status, int) and page_status >= 400:
            return {"ok": False, "error": f"the page answered HTTP {page_status}", "metadata": metadata}
        branding, shot = _branding(data.get("branding")), _url_only(data.get("screenshot"))
        md = data.get("markdown") or ""
        if not (md or branding or shot):
            return {"ok": False, "error": "firecrawl returned no page text", "detail": json.dumps(parsed)[:300]}
        # A page with no text (a single-page app) still hands back what it renders.
        out = {"ok": True, "model": payload.get("model"),
               "data": {"markdown": md[:PAGE_CHARS], "truncated": len(md) > PAGE_CHARS},
               "branding": branding, "screenshot": shot, "metadata": metadata}
        if is_structured(payload):
            out["structured"] = False
            out["hint"] = "this is the page text; read the fields the prompt or schema asked for from it."
        return out
    except Exception as e:  # never raise out of *_generate
        return {"ok": False, "error": "firecrawl extract error", "detail": f"{type(e).__name__}: {e}"[:500]}


def extract_request_spec(route, payload):
    return {"deepspace": "firecrawl/scrape", "body": _build_extract_input(route, payload)}
