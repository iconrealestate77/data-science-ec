import json
import feedparser
from urllib.parse import quote
from datetime import datetime, timezone

# Topics Ecuadorians talk about. We can change this list anytime.
TOPICS = [
    "inseguridad Ecuador",
    "economía Ecuador",
    "empleo Ecuador",
    "corrupción Ecuador",
    "salud Ecuador",
    "educación Ecuador",
    "energía apagones Ecuador",
    "elecciones Ecuador",
]

def fetch(topic):
    url = (
        "https://news.google.com/rss/search?q=" + quote(topic)
        + "&hl=es-419&gl=EC&ceid=EC:es-419"
    )
    feed = feedparser.parse(url)
    items = []
    for e in feed.entries:
        items.append({
            "topic": topic,
            "title": e.get("title", ""),
            "source": e.get("source", {}).get("title", ""),
            "published": e.get("published", ""),
            "link": e.get("link", ""),
        })
    return items

def main():
    all_items = []
    seen = set()
    for t in TOPICS:
        for item in fetch(t):
            if item["link"] not in seen:
                seen.add(item["link"])
                all_items.append(item)
    out = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "count": len(all_items),
        "items": all_items,
    }
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("Saved", len(all_items), "news items to data/news.json")

if __name__ == "__main__":
    main()
