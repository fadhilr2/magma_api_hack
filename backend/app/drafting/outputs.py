"""Channel outputs (F5; docs/backend-phases.md Phase 8).

From the same locked and editable parts as the message body:

- ``whatsapp``: one text per selected village, ending with that village's link,
  plus a ``wa.me`` share URL;
- ``social``: one public caption, without village data;
- ``loudspeaker``: one script per village, the standard text of BNPB (2012) §3.2.2;
- ``print_html``: an A4 page.

PVMBG's text (level label, recommendation) is quoted as stored, never reworded
(C3). Every output carries the source, issue time, next update and disclaimer
(C4), and SIMULASI whenever the draft is simulated. Outputs are previewed while
drafting and frozen at approval (``outputs_json["outputs"]``). Village links
exist only after send, so the WhatsApp texts carry ``LINK_PLACEHOLDER`` until
``with_links`` fills it in.
"""

from pathlib import Path
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from app.drafting.builder import DraftBuilder

TEMPLATES = Path(__file__).resolve().parent / "templates"
LINK_PLACEHOLDER = "[[TAUTAN_DESA]]"
LINK_PENDING = "(tautan desa dibuat saat pesan dikirim)"
WA_PREFIX = "https://wa.me/?text="

# keep_trailing_newline: an included part (the footer) ends with its newline, so the
# blank line after an include survives; _tidy collapses any extra.
_text_env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=False, trim_blocks=True,
                        lstrip_blocks=True, keep_trailing_newline=True, undefined=StrictUndefined)
_html_env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html", "j2"]),
                        trim_blocks=True, lstrip_blocks=True, undefined=StrictUndefined)


def _tidy(text: str) -> str:
    """Collapse runs of blank lines left by optional parts; strip trailing spaces."""
    lines, blank = [], False
    for line in text.splitlines():
        if not line.strip():
            if not blank:
                lines.append("")
            blank = True
        else:
            lines.append(line.rstrip())
            blank = False
    return "\n".join(lines).strip() + "\n"


def _selected(locked: dict, editable: dict) -> list[dict]:
    chosen = set(editable.get("selected_village_ids") or [])
    return [v for v in locked.get("villages") or [] if v["id"] in chosen]


def _village_response(locked: dict, v: dict) -> str | None:
    """The village's per-KRB response; outside any KRB, BNPB 2012's response for the level."""
    if v.get("response"):
        return v["response"]["terjemahan"]
    overall = (locked.get("response_by_zone") or {}).get("overall") or {}
    return overall.get("respon_masyarakat")


def _ctx(locked: dict, editable: dict) -> dict:
    return {"locked": locked, "editable": editable, "issuer": locked.get("issuer") or "BPBD"}


def render_outputs(locked: dict, editable: dict) -> dict:
    ctx = _ctx(locked, editable)
    notes = editable.get("village_notes") or {}
    villages = _selected(locked, editable)
    whatsapp, loudspeaker = [], []
    for v in villages:
        vctx = {**ctx, "v": v, "village_note": notes.get(str(v["id"])), "response": _village_response(locked, v)}
        whatsapp.append({"village_id": v["id"], "name": v["name"],
                         "text": _tidy(_text_env.get_template("outputs/whatsapp.txt.j2")
                                       .render(**vctx, link=LINK_PLACEHOLDER))})
        loudspeaker.append({"village_id": v["id"], "name": v["name"],
                            "text": _tidy(_text_env.get_template("outputs/loudspeaker.txt.j2").render(**vctx))})
    return {
        "whatsapp": whatsapp,
        "social": _tidy(_text_env.get_template("outputs/social.txt.j2").render(**ctx)),
        "loudspeaker": loudspeaker,
        "print_html": _html_env.get_template("outputs/print.html.j2").render(
            **ctx, body=DraftBuilder.render_body(locked, editable), villages=villages),
    }


def wa_url(text: str) -> str:
    """WhatsApp share link: the whole text percent-encoded (newlines, &, + and spaces included)."""
    return WA_PREFIX + quote(text, safe="")


def with_links(outputs: dict, links: dict[int, str] | None) -> dict:
    """Fill each WhatsApp text with its village link (or the pending note) and add its share URL."""
    out = dict(outputs)
    items = []
    for w in outputs.get("whatsapp") or []:
        link = (links or {}).get(w["village_id"]) or LINK_PENDING
        text = w["text"].replace(LINK_PLACEHOLDER, link)
        items.append({**w, "text": text, "link": (links or {}).get(w["village_id"]), "wa_url": wa_url(text)})
    out["whatsapp"] = items
    return out
