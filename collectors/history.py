import csv
import json
import os
from datetime import datetime, timezone

SRC = "data/sentiment.json"
OUT = "data/history.csv"
FIELDS = ["date", "topic", "total", "negative", "neutral", "positive", "avg_score"]


def main():
    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    new_file = not os.path.exists(OUT)
    existing = set()
    if not new_file:
        with open(OUT, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                existing.add((r["date"], r["topic"]))
    added = 0
    with open(OUT, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        for t in data["topics"]:
            if (today, t["topic"]) in existing:
                continue
            writer.writerow({
                "date": today,
                "topic": t["topic"],
                "total": t["total"],
                "negative": t["negative"],
                "neutral": t["neutral"],
                "positive": t["positive"],
                "avg_score": t["avg_score"],
            })
            added += 1
    print("History:", added, "rows added for", today)


if __name__ == "__main__":
    main()
