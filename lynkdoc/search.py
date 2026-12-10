"""Local search index generation.

The index is a plain JSON file consumed by ``app.js``.  It is split by ``h2``
and ``h3`` headings so results can point at a specific section.
"""

import html as html_module
import json
import os
import re

from .site import output_href

_HEADING_RE = re.compile(r"<h([23])\b[^>]*>(.*?)</h\1>", re.IGNORECASE | re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_RE = re.compile(r"<(script|style)\b[\s\S]*?</\1>", re.IGNORECASE)
_SPACE_RE = re.compile(r"\s+")
_ANCHOR_RE = re.compile(
    r'<a\b[^>]*class="[^"]*header-anchor[^"]*"[^>]*>[\s\S]*?</a>', re.IGNORECASE
)


def to_text(fragment):
    text = _SCRIPT_RE.sub(" ", fragment or "")
    text = _ANCHOR_RE.sub(" ", text)
    text = _TAG_RE.sub(" ", text)
    text = html_module.unescape(text)
    return _SPACE_RE.sub(" ", text).strip()


def _page_url(site, page):
    href = output_href("", page.out_file, site.cfg["navSuffixHtml"])
    if href.startswith("./"):
        href = href[2:]
    return href


def _sections(content, title):
    """Split rendered HTML into ``(heading, text)`` pairs."""
    matches = list(_HEADING_RE.finditer(content or ""))
    sections = []
    if not matches:
        text = to_text(content)
        if text:
            sections.append(("", text))
        return sections

    intro = to_text(content[: matches[0].start()])
    if intro:
        sections.append(("", intro))

    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(content)
        heading = to_text(match.group(2))
        text = to_text(content[start:end])
        if heading or text:
            sections.append((heading or title, text))
    return sections


def write_index(site):
    entries = []
    for page in site.pages:
        url = _page_url(site, page)
        locale_title = page.title
        for heading, text in _sections(page.content_html, locale_title):
            entries.append(
                {
                    "t": locale_title,
                    "h": heading if heading != locale_title else "",
                    "u": url,
                    "x": text[:1400],
                }
            )

    target = os.path.join(site.out, "assets", "search-index.json")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(entries, handle, ensure_ascii=False, separators=(",", ":"))
    if hasattr(site, "_emit"):
        site._emit("assets/search-index.json")
    return len(entries)
