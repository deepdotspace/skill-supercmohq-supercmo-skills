"""url_extraction's Firecrawl reads, through DeepSpace's firecrawl/scrape. Every read returns the page's
own text with the colours, fonts and logo the page renders (branding) and a screenshot; DeepSpace takes
no JSON-reader format, so a prompt or schema gets the page text back flagged `structured: false`. A page
that answers HTTP 400 or above is a failed read. The branding below is trimmed from a real read of a
brand's homepage."""

import pytest
import supercmo_env
from supercmo_skills.providers import firecrawl

_SHOT = "https://storage.googleapis.com/firecrawl-scrape-media/screenshot-74c5.png?sig=x"
_BRANDING = {
    "brandName": "AI Ad Maker",
    "colorScheme": "light",
    "colors": {"primary": "#8E51FF", "secondary": "#090E34", "accent": "#314158",
               "background": "#FFFFFF", "textPrimary": "#637381", "link": "#314158"},
    "fonts": [{"family": "Inter", "role": "body"}],
    "typography": {"fontFamilies": {"primary": "Inter", "heading": "Inter"}},
    "personality": {"tone": "modern"},
    "confidence": {"colors": 0.97},
    "logo": "https://imagedelivery.net/x/mascot-image/w=36",
    "images": {"logo": "https://imagedelivery.net/x/mascot-image/w=36",
               "favicon": "data:image/png;base64," + "A" * 30000,
               "ogImage": None, "logoHref": "/", "logoAlt": "Northwind"},
    "components": {"buttonPrimary": {"background": "#FFFFFF"}},
}


def _run(monkeypatch, payload, *responses):
    """Feed the provider one DeepSpace envelope per call it makes; return its result and the bodies sent."""
    sent, queue = [], list(responses)

    def fake(target, body, **kw):
        assert target == "firecrawl/scrape"
        sent.append(body)
        return queue.pop(0)
    monkeypatch.setattr(supercmo_env, "deepspace_invoke", fake)
    return firecrawl.extract_generate(None, {"url": "https://example.com", **payload}), sent


def _ok(data):
    return {"ok": True, "data": {"data": data, "costUsd": 0.001}}


@pytest.mark.parametrize("payload", [{"prompt": "name"}, {"schema": {"type": "object"}}, {}])
def test_every_read_asks_for_text_branding_and_screenshot(payload):
    p = {"url": "https://example.com", **payload}
    assert firecrawl._build_extract_input(None, p) == {
        "url": "https://example.com", "formats": ["markdown", "branding", "screenshot"]}


def test_a_structured_read_returns_the_page_text_flagged(monkeypatch):
    out, sent = _run(monkeypatch, {"prompt": "name"}, _ok({"markdown": "# Northwind", "metadata": {"statusCode": 200}}))
    assert out["ok"] and out["data"]["markdown"] == "# Northwind" and out["structured"] is False
    assert len(sent) == 1


def test_a_page_read_returns_its_text_branding_and_screenshot(monkeypatch):
    page = _ok({"markdown": "# Northwind\n" + "x" * 70_000, "branding": _BRANDING, "screenshot": _SHOT,
                "metadata": {"statusCode": 200}})
    out, sent = _run(monkeypatch, {}, page)
    assert sent[0]["formats"] == ["markdown", "branding", "screenshot"]
    assert out["ok"] and out["data"]["markdown"].startswith("# Northwind")
    assert len(out["data"]["markdown"]) == firecrawl.PAGE_CHARS and out["data"]["truncated"] is True
    b = out["branding"]
    assert b["colors"]["primary"] == "#8E51FF" and b["logo"].startswith("https://")
    assert b["images"] == {"logo": "https://imagedelivery.net/x/mascot-image/w=36", "logoAlt": "Northwind"}
    assert not {"components", "brandName", "personality", "confidence"} & set(b)
    assert out["screenshot"] == _SHOT


def test_a_refused_read_is_not_retried(monkeypatch):
    out, sent = _run(monkeypatch, {}, {"ok": False, "code": "bad_request", "error": "bad url"})
    assert out["ok"] is False and len(sent) == 1


@pytest.mark.parametrize("payload", [{}, {"prompt": "name"}])
def test_a_page_that_answers_404_is_a_failed_read(monkeypatch, payload):
    wall = _ok({"markdown": "Store unavailable", "branding": _BRANDING,
                "screenshot": _SHOT, "metadata": {"statusCode": 404, "title": "Store unavailable"}})
    out, _ = _run(monkeypatch, payload, wall)
    assert out == {"ok": False, "error": "the page answered HTTP 404",
                   "metadata": {"statusCode": 404, "title": "Store unavailable"}}


def test_a_page_with_no_text_still_returns_what_it_renders(monkeypatch):
    out, _ = _run(monkeypatch, {}, _ok({"markdown": "", "screenshot": _SHOT, "branding": _BRANDING}))
    assert out["ok"] and out["data"] == {"markdown": "", "truncated": False} and out["screenshot"] == _SHOT
    out, _ = _run(monkeypatch, {}, _ok({"markdown": ""}))
    assert out["ok"] is False
