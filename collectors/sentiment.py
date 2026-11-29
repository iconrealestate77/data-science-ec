import json
from collections import defaultdict
from datetime import datetime, timezone
from transformers import pipeline

MODEL = "pysentimiento/robertuito-sentiment-analysis"

def clean_title(title):
    # Google News adds " - Newspaper name" at the end, remove it
    if " - " in title:
        title = title.rsplit(" - ", 1)[0]
    return title

def main():
    with open("data/news.json", encoding="utf-8") as f:
        news = json.load(f)

    print("Loading model (first time downloads it, please wait)...")
    clf = pipeline("text-classification", model=MODEL, top_k=None, truncation=True, max_length=128)

    titles = [clean_title(i["title"]) for i in news["items"]]
    results = clf(titles, batch_size=16)

    by_topic = defaultdict(lambda: {"POS": 0, "NEU": 0, "NEG": 0, "total": 0, "score_sum": 0.0})
    scored = []
    for item, title, res in zip(news["items"], titles, results):
        probs = {r["label"]: r["score"] for r in res}
        label = max(probs, key=probs.get)
        score = probs.get("POS", 0) - probs.get("NEG", 0)  # -1 very negative, +1 very positive
        scored.append({**item, "title": title, "label": label, "score": round(score, 3)})
        t = by_topic[item["topic"]]
        t[label] += 1
        t["total"] += 1
        t["score_sum"] += score

    topics = []
    for name, t in by_topic.items():
        topics.append({
            "topic": name,
            "total": t["total"],
            "positive": t["POS"],
            "neutral": t["NEU"],
            "negative": t["NEG"],
            "avg_score": round(t["score_sum"] / t["total"], 3),
        })
    topics.sort(key=lambda x: x["avg_score"])

    out = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "topics": topics,
        "items": scored,
    }
    with open("data/sentiment.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("\nSentiment by topic (most negative first):")
    for t in topics:
        print(f'{t["topic"]:30} total={t["total"]:4} neg={t["negative"]:4} neu={t["neutral"]:4} pos={t["positive"]:4} avg={t["avg_score"]}')

if __name__ == "__main__":
    main()
