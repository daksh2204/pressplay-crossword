"""Collect public articles. Keep full text in a local, untracked cache."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urljoin

from bs4 import BeautifulSoup

TOPICS = {
    "sports": ["sport", "football"],
    "entertainment": ["film", "music", "tv-and-radio", "culture"],
    "current_affairs": ["business", "technology", "politics", "world"],
}
ROOT = "https://www.theguardian.com"
CACHE = Path(".news")


def page(url):
    with urlopen(url, timeout=22) as response:
        return BeautifulSoup(response.read(), "html.parser", from_encoding="utf-8")


def collect(day):
    path = CACHE / (day + ".json")
    if path.exists():
        return json.loads(path.read_text(encoding="utf8"))
    stamp = date.fromisoformat(day).strftime("/%Y/%b/%d/").lower()

    def archive(section):
        try:
            soup = page(ROOT + "/" + section + stamp + "all")
            urls = [urljoin(ROOT, a["href"]) for a in soup.select("a[href]")]
            return list(dict.fromkeys(url for url in urls if url.startswith(ROOT + "/")
                        and stamp in url and not re.search(r"/(audio|live|video|gallery|all|pictures)(/|$)|[?#]", url)))
        except OSError as exc:
            print(section, exc)
            return []

    def article(item):
        topic, url = item
        try:
            soup = page(url)
            published = soup.find("meta", property="article:published_time")
            if not published or published["content"][:10] != day or not soup.h1:
                return
            title = " ".join(soup.h1.stripped_strings).strip()
            body = "\n".join(" ".join(p.stripped_strings) for p in soup.select("#maincontent p"))
            if len(body) >= 450 and 18 < len(title) < 155:
                return dict(title=title, published_date=day, url=url, body=body, topic=topic)
        except (OSError, ValueError) as exc:
            print(url, exc)

    with ThreadPoolExecutor(6) as pool:
        sections = [s for group in TOPICS.values() for s in group]
        listings = dict(zip(sections, pool.map(archive, sections)))
        articles = []
        for topic, group in TOPICS.items():
            links = list(dict.fromkeys(url for i in range(12) for sec in group
                                       for url in listings[sec][i:i+1]))
            rows = list(filter(None, pool.map(article, [(topic, u) for u in links[:9]])))
            if len(rows) < 4:
                rows.extend(filter(None, pool.map(article, [(topic, u) for u in links[9:17]])))
            print(day, topic, len(rows), flush=True)
            if len(rows) < 2:
                raise RuntimeError(f"Insufficient {topic} articles on {day}. Retry or supply a local snapshot.")
            articles.extend(rows)
    CACHE.mkdir(exist_ok=True)
    path.write_text(json.dumps(articles, ensure_ascii=False), encoding="utf8")
    return articles


if __name__ == "__main__":
    import sys
    for d in sys.argv[1:]:
        collect(d)
