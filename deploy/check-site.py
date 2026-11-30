#!/usr/bin/env python3
"""Ссылки сайта ведут на файлы, которые действительно выкладываются.

    python3 deploy/check-site.py [корень]     # по умолчанию — корень репозитория

Проверяются атрибуты href, src, srcset, poster и content у <meta> (og:image и
подобные) во всех выкладываемых .html, а также <loc> в sitemap.xml. Своя ссылка —
относительная, от корня (/...) или на https://avgrebenkin.com/...; внешние,
mailto:, tel:, data:, javascript: и якоря не проверяются. Ссылка на каталог —
это его index.html.

Выкладываемое — всё, кроме того же, что исключает deploy/avgrebenkin-release при
rsync (EXCLUDE ниже): ссылка на исходник исследования или на .md — тоже ошибка,
на сайте этих файлов нет.

Код возврата 1 и список «файл → ссылка», если хоть одна ссылка битая.
"""

from __future__ import annotations

import re
import sys
from fnmatch import fnmatch
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

SITE = "avgrebenkin.com"
# Синхронно с RSYNC_EXCLUDE в deploy/avgrebenkin-release.
EXCLUDE = [".git*", ".github/", ".claude/", "deploy/", ".DS_Store", "__pycache__/", "research/*/src/", "*.py", "*.md"]
ATTRS = {"href", "src", "poster"}
SKIP_SCHEMES = {"mailto", "tel", "data", "javascript", "blob"}


def excluded(rel: str) -> bool:
    parts = PurePosixPath(rel).parts
    for pat in EXCLUDE:
        if pat.endswith("/"):
            pat = pat.rstrip("/")
            # каталог на любом уровне, как у rsync: шаблон сверяется с каждым префиксом пути
            if any(fnmatch("/".join(parts[: i + 1]), pat) or fnmatch(p, pat) for i, p in enumerate(parts[:-1])):
                return True
        elif "/" in pat:
            if fnmatch(rel, pat):
                return True
        elif fnmatch(parts[-1], pat):
            return True
    return False


class Refs(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[int, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line = self.getpos()[0]
        d = {k: v for k, v in attrs if v is not None}
        for k, v in d.items():
            if k in ATTRS:
                self.refs.append((line, v))
            elif k == "srcset":
                self.refs += [(line, c.strip().split()[0]) for c in v.split(",") if c.strip()]
        if tag == "meta" and "content" in d and (d.get("property", "") + d.get("name", "")).endswith(":image"):
            self.refs.append((line, d["content"]))


def target(root: Path, page: Path, ref: str) -> Path | None:
    """Файл, на который ведёт ссылка, или None, если ссылка не своя."""
    ref = ref.strip()
    if not ref or ref.startswith("#") or "{{" in ref or "${" in ref:
        return None
    u = urlsplit(ref)
    if u.scheme in SKIP_SCHEMES:
        return None
    if u.scheme or u.netloc:
        if u.netloc.lower().removeprefix("www.") != SITE:
            return None
    path = unquote(u.path)
    if not path:
        return None
    base = root if path.startswith("/") else page.parent
    return (base / path.lstrip("/")).resolve()


def exists(root: Path, p: Path) -> bool:
    try:
        rel = p.relative_to(root).as_posix()
    except ValueError:
        return False  # выше корня сайта
    if p.is_dir():
        p = p / "index.html"
        rel = "index.html" if rel == "." else rel + "/index.html"
    return p.is_file() and not excluded(rel)


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]).resolve()
    pages = [p for p in sorted(root.rglob("*.html")) if not excluded(p.relative_to(root).as_posix())]
    bad: list[str] = []
    checked = 0
    for page in pages:
        parser = Refs()
        parser.feed(page.read_text(encoding="utf-8", errors="replace"))
        for line, ref in parser.refs:
            t = target(root, page, ref)
            if t is None:
                continue
            checked += 1
            if not exists(root, t):
                bad.append(f"{page.relative_to(root)}:{line}: {ref}")
    sitemap = root / "sitemap.xml"
    if sitemap.is_file():
        for n, line in enumerate(sitemap.read_text(encoding="utf-8").splitlines(), 1):
            for loc in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", line):
                t = target(root, root / "index.html", loc)
                checked += 1
                if t is not None and not exists(root, t):
                    bad.append(f"sitemap.xml:{n}: {loc}")
    for b in bad:
        print(b)
    print(f"страниц: {len(pages)}, своих ссылок: {checked}, битых: {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
