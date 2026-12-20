import re
from datetime import datetime, timezone, timedelta
from html import unescape

import feedparser
import requests

from .game import safe_url
from .storage import read_json


def clean_text(value):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]*>", " ", value or ""))).strip()


def parse_feed(content, source_name, now=None):
    settings = read_json("data/settings.json")
    cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=settings["news_max_age_days"])
    items = []
    for entry in feedparser.parse(content).entries:
        stamp = entry.get("published_parsed") or entry.get("updated_parsed")
        if not stamp:
            continue  # 不把沒有日期的項目宣稱為近期新聞。
        date = datetime(*stamp[:6], tzinfo=timezone.utc)
        if date < cutoff or date > (now or datetime.now(timezone.utc)) + timedelta(days=1):
            continue
        title = clean_text(entry.get("title"))[:500]
        url = entry.get("link", "")
        if not title or not safe_url(url):
            continue
        items.append({"title": title, "summary": clean_text(entry.get("summary"))[:3500],
                      "url": url, "date": date.date().isoformat(), "publisher": source_name})
    return items


def fetch_news():
    settings = read_json("data/settings.json")
    items, failures, seen = [], [], set()
    for feed in settings["feeds"]:
        try:
            with requests.get(feed["url"], timeout=(10, 20), stream=True) as response:
                response.raise_for_status()
                content = bytearray()
                for chunk in response.iter_content(65536):
                    content.extend(chunk)
                    if len(content) > 2_000_000:
                        raise ValueError("feed too large")
            for item in parse_feed(bytes(content), feed["name"]):
                if item["url"] not in seen:
                    items.append(item)
                    seen.add(item["url"])
        except (requests.RequestException, ValueError):
            failures.append(feed["name"])
    items.sort(key=lambda x: x["date"], reverse=True)
    return items[:settings["news_limit"]], failures
