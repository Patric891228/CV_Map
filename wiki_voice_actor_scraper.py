#!/usr/bin/env python3
"""Scrape voice actor appearances from Wikipedia HTML without using the API."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import OrderedDict
from typing import Iterable
from urllib.parse import quote


WIKIPEDIA_BASE_URLS = {
    "ja": "https://ja.wikipedia.org/wiki/",
    "zh": "https://zh.wikipedia.org/wiki/",
}
DEFAULT_TIMEOUT = 20
REQUIRED_PACKAGES = (
    "beautifulsoup4>=4.12.0",
    "requests>=2.31.0",
)
YEAR_HEADING_RE = re.compile(r"^(?:\d{4}年|\d{4}年代|[0-9]+世紀|時期未定)$")
APPEARANCE_HEADINGS = {
    "出演",
    "演出",
    "演出作品",
    "配音作品",
    "主要作品",
}

try:
    import requests
    from bs4 import BeautifulSoup
    from bs4.element import Tag
except ImportError as exc:
    packages = " ".join(REQUIRED_PACKAGES)
    print(
        "缺少必要套件，請先執行：\n"
        f"python -m pip install {packages}",
        file=sys.stderr,
    )
    raise SystemExit(1) from exc


class ScrapeError(RuntimeError):
    """Raised when the requested Wikipedia page cannot be fetched or parsed."""


def build_wikipedia_url(name: str, lang: str = "ja") -> str:
    """Build a Wikipedia article URL from an exact page title."""
    if lang not in WIKIPEDIA_BASE_URLS:
        supported = ", ".join(sorted(WIKIPEDIA_BASE_URLS))
        raise ScrapeError(f"不支援的語言：{lang}。可用語言：{supported}")
    return WIKIPEDIA_BASE_URLS[lang] + quote(name.strip().replace(" ", "_"), safe="")


def fetch_html(name: str, lang: str = "ja", timeout: int = DEFAULT_TIMEOUT) -> str:
    """Fetch the raw HTML for a Wikipedia article."""
    url = build_wikipedia_url(name, lang=lang)
    headers = {
        "User-Agent": (
            "wiki-voice-actor-scraper/1.0 "
            "(HTML scraper; contact: local CLI user)"
        )
    }
    response = requests.get(url, headers=headers, timeout=timeout)
    if response.status_code == 404:
        raise ScrapeError(f"找不到條目：{name}")
    response.raise_for_status()
    return response.text


def parse_appearances(html: str) -> OrderedDict[str, list[str]]:
    """Parse the appearances section and group list items by subsection heading."""
    soup = BeautifulSoup(html, "html.parser")
    content = (
        soup.select_one("#mw-content-text .mw-parser-output")
        or soup.select_one(".mw-parser-output")
        or soup.select_one("#mw-content-text")
        or soup
    )
    nodes = content.find_all(["h2", "h3", "h4", "h5", "h6", "ul", "ol"], recursive=True)

    start_index = _find_appearances_heading(nodes)
    if start_index is None:
        raise ScrapeError("找不到出演/演出作品章節。請確認條目格式、語言或姓名是否正確。")

    results: OrderedDict[str, list[str]] = OrderedDict()
    current_category: str | None = None

    for node in nodes[start_index + 1 :]:
        heading = _heading_info(node)
        if heading:
            level, text = heading
            if level <= 2:
                break
            if _is_category_heading(text, current_category):
                current_category = text
                results.setdefault(current_category, [])
            continue

        if node.name not in {"ul", "ol"} or node.find_parent("li"):
            continue

        category = current_category or "その他"
        items = [_format_work_and_roles(_clean_item_text(li)) for li in node.find_all("li", recursive=False)]
        items = [item for item in items if item]
        if items:
            results.setdefault(category, []).extend(items)

    return _dedupe_results(results)


def format_text(results: dict[str, list[str]]) -> str:
    """Return a readable text report."""
    lines: list[str] = []
    for category, items in results.items():
        lines.append(f"## {category}")
        lines.extend(f"- {item}" for item in items)
        lines.append("")
    return "\n".join(lines).strip()


def build_voice_actor_json(
    voice_actor_name: str,
    language: str,
    results: dict[str, list[str]],
) -> dict[str, object]:
    """Convert parsed appearance results into storage-friendly JSON data."""
    works: list[dict[str, str]] = []
    for category, items in results.items():
        for item in items:
            work_name, role_names = _split_formatted_work_item(item)
            work_id = _stable_id("work", language, work_name)
            for role_name in role_names:
                works.append(
                    {
                        "category": category,
                        "work_name": work_name,
                        "work_id": work_id,
                        "role_name": role_name,
                    }
                )

    return {
        "voice_actor_id": _stable_id("va", language, voice_actor_name),
        "voice_actor_name": voice_actor_name,
        "language": language,
        "works": works,
    }


def main(argv: Iterable[str] | None = None) -> int:
    _prefer_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="抓取 Wikipedia 聲優條目的出演/演出作品章節，依作品分類輸出。"
    )
    parser.add_argument(
        "name",
        nargs="?",
        help="聲優姓名，必須與所選 Wikipedia 條目名稱完全一致。",
    )
    parser.add_argument(
        "--lang",
        choices=sorted(WIKIPEDIA_BASE_URLS),
        default="ja",
        help="Wikipedia 語言版本：ja=日文，zh=中文。預設 ja。",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 格式輸出。",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP 逾時秒數，預設 {DEFAULT_TIMEOUT}。",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    name = args.name or input("聲優姓名（需完全符合所選 Wikipedia 條目名稱）：").strip()
    if not name:
        print("請輸入聲優姓名。", file=sys.stderr)
        return 2

    try:
        html = fetch_html(name, lang=args.lang, timeout=args.timeout)
        results = parse_appearances(html)
    except requests.RequestException as exc:
        print(f"抓取 Wikipedia 失敗：{exc}", file=sys.stderr)
        return 1
    except ScrapeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.json:
        data = build_voice_actor_json(name, args.lang, results)
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_text(results))
    return 0


def _find_appearances_heading(children: list[Tag]) -> int | None:
    for index, node in enumerate(children):
        heading = _heading_info(node)
        if not heading:
            continue
        level, text = heading
        if level == 2 and _normalize_heading_text(text) in APPEARANCE_HEADINGS:
            return index
    return None


def _heading_info(node: Tag) -> tuple[int, str] | None:
    heading = node if node.name in {"h2", "h3", "h4", "h5", "h6"} else None
    if heading is None and "mw-heading" in node.get("class", []):
        heading = node.find(["h2", "h3", "h4", "h5", "h6"], recursive=False)
    if not isinstance(heading, Tag) or not heading.name:
        return None

    level = int(heading.name[1])
    span = heading.find(class_="mw-headline")
    text_source = span if isinstance(span, Tag) else heading
    return level, _normalize_heading_text(text_source.get_text(" ", strip=True))


def _normalize_heading_text(text: str) -> str:
    return re.sub(r"\s*\[編集\]\s*$", "", text).strip()


def _is_category_heading(text: str, current_category: str | None) -> bool:
    if not text or text in {"一覧", "その他"}:
        return False
    if current_category and YEAR_HEADING_RE.match(text):
        return False
    return True


def _clean_item_text(item: Tag) -> str:
    copied = BeautifulSoup(str(item), "html.parser")
    li = copied.find("li")
    if li is None:
        return ""
    for unwanted in li.select("sup.reference, span.reference, style, script"):
        unwanted.decompose()
    text = li.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([、。，．）])", r"\1", text)
    text = re.sub(r"([（])\s+", r"\1", text)
    return text.strip()


def _format_work_and_roles(text: str) -> str:
    match = re.search(r"[（(]([^）)]*)[）)]", text)
    if not match:
        return text

    work_name = text[: match.start()].strip()
    roles = []
    for role in match.group(1).split("、"):
        role = role.strip()
        if not role or any(separator in role for separator in ("-", "–", "—", "〜", "~")):
            continue
        roles.append(role)

    if not work_name or not roles:
        return work_name or text
    return f"{work_name}：{'、'.join(roles)}"


def _split_formatted_work_item(item: str) -> tuple[str, list[str]]:
    if "：" not in item:
        return item.strip(), [""]
    work_name, role_text = item.split("：", 1)
    role_names = [role.strip() for role in role_text.split("、") if role.strip()]
    return work_name.strip(), role_names or [""]


def _stable_id(prefix: str, language: str, value: str) -> str:
    digest = hashlib.sha1(f"{language}:{value}".encode("utf-8")).hexdigest()[:12]
    return f"{prefix}_{digest}"


def _dedupe_results(results: OrderedDict[str, list[str]]) -> OrderedDict[str, list[str]]:
    deduped: OrderedDict[str, list[str]] = OrderedDict()
    for category, items in results.items():
        seen: set[str] = set()
        clean_items: list[str] = []
        for item in items:
            if item not in seen:
                seen.add(item)
                clean_items.append(item)
        if clean_items:
            deduped[category] = clean_items
    return deduped


def _prefer_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
