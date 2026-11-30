import csv
import json
import os
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from agents.base import Agent, norm, short
from agents.config import CANDIDATE, MIN_TOPIC_HEADLINES, MOVER_THRESHOLD, PEOPLE, QUESTIONS, TARGET_ELECTION

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def question_for(topic):
    t = norm(topic)
    for key, question in QUESTIONS:
        if key in t:
            return question
    return "What exactly will you do about this, and by when?"


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_data():
    with open("data/sentiment.json", encoding="utf-8") as f:
        sentiment = json.load(f)
    return {
        "sentiment": sentiment,
        "history": read_csv("data/history.csv"),
        "polls": read_csv("data/polls.csv"),
    }


def when(item):
    try:
        d = parsedate_to_datetime(item.get("published", ""))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


class NewsMonitor(Agent):
    name = "news_monitor"
    role = "Reads the latest headlines and finds what people are hearing about"

    def run(self, data):
        topics = data["sentiment"]["topics"]
        total = sum(t["total"] for t in topics)
        overall = sum(t["avg_score"] * t["total"] for t in topics) / total if total else 0
        eligible = [t for t in topics if t["total"] >= MIN_TOPIC_HEADLINES]
        worst = sorted(eligible, key=lambda t: t["avg_score"])[:3]
        worries = [
            {
                "topic": short(t["topic"]),
                "negative": t["negative"],
                "total": t["total"],
                "share_negative": round(t["negative"] / t["total"], 2),
                "avg_score": t["avg_score"],
                "question": question_for(t["topic"]),
            }
            for t in worst
        ]
        movers = []
        trend_note = "First snapshot saved. Trends appear after the next refresh."
        dates = sorted({r["date"] for r in data["history"]})
        if len(dates) >= 2:
            prev, last = dates[-2], dates[-1]
            before = {r["topic"]: float(r["avg_score"]) for r in data["history"] if r["date"] == prev}
            after = {r["topic"]: float(r["avg_score"]) for r in data["history"] if r["date"] == last}
            for topic, score in after.items():
                if topic in before:
                    change = round(score - before[topic], 3)
                    if abs(change) >= MOVER_THRESHOLD:
                        movers.append({"topic": short(topic), "change": change})
            movers.sort(key=lambda m: m["change"])
            trend_note = "Compared with the snapshot of " + prev + "."
        return self.result({
            "headlines": total,
            "overall_tone": round(overall, 3),
            "worries": worries,
            "movers": movers,
            "trend_note": trend_note,
        })


class CandidateWatch(Agent):
    name = "candidate_watch"
    role = "Counts who is mentioned in the headlines and flags negative stories about our candidate"

    def run(self, data):
        items = data["sentiment"]["items"]
        total = len(items) or 1
        people = []
        ours_latest = []
        flags = []
        for p in PEOPLE:
            hits = [i for i in items if any(k in norm(i["title"]) for k in p["keys"])]
            avg = sum(i["score"] for i in hits) / len(hits) if hits else None
            people.append({
                "name": p["name"],
                "headlines": len(hits),
                "share": round(len(hits) / total, 4),
                "avg_tone": None if avg is None else round(avg, 3),
                "ours": bool(p.get("ours")),
            })
            if p.get("ours"):
                hits.sort(key=lambda i: when(i) or EPOCH, reverse=True)
                ours_latest = [
                    {
                        "title": i["title"],
                        "source": i.get("source", ""),
                        "published": i.get("published", ""),
                        "label": i["label"],
                        "link": i.get("link", ""),
                    }
                    for i in hits[:5]
                ]
                flags = [h for h in ours_latest if h["label"] == "NEG"]
        return self.result({"people": people, "ours_latest": ours_latest, "flags": flags})


class PollWatch(Agent):
    name = "poll_watch"
    role = "Reads the poll file and reports the latest numbers for the next election"

    def run(self, data):
        groups = {}
        for r in data["polls"]:
            if r.get("election") != TARGET_ELECTION or r.get("kind") != "poll":
                continue
            key = (r["date"], r["pollster"])
            groups.setdefault(key, []).append({
                "candidate": r["candidate"],
                "percent": float(r["percent"]),
                "source": r.get("source", ""),
            })
        if not groups:
            return self.result({"election": TARGET_ELECTION, "latest": None},
                               ["No polls for " + TARGET_ELECTION + " have been added yet."])
        date, pollster = sorted(groups)[-1]
        rows = sorted(groups[(date, pollster)], key=lambda x: -x["percent"])
        return self.result({"election": TARGET_ELECTION, "latest": {"date": date, "pollster": pollster, "results": rows}})


class ListenSupervisor(Agent):
    name = "listen_supervisor"
    role = "Runs the Listen team and turns the results into one weekly briefing"

    def __init__(self):
        self.team = [NewsMonitor(), CandidateWatch(), PollWatch()]

    def run(self, data):
        results = {}
        for agent in self.team:
            try:
                results[agent.name] = agent.run(data)
            except Exception as err:
                results[agent.name] = {"agent": agent.name, "ok": False, "error": str(err)}

        actions = []
        news = results.get("news_monitor", {})
        news_data = news.get("data") if news.get("ok") else None
        weekly_question = ""
        if news_data and news_data["worries"]:
            weekly_question = news_data["worries"][0]["question"]
            for w in news_data["worries"][:2]:
                actions.append("Record a 60-second answer to: " + w["question"] + " (topic: " + w["topic"] + ")")
        watch = results.get("candidate_watch", {})
        if watch.get("ok"):
            me = [p for p in watch["data"]["people"] if p["ours"]]
            if me and me[0]["headlines"] == 0:
                actions.append(CANDIDATE + " does not appear in any of the headlines analysed. Plan one earned-media move (a radio interview or an opinion piece) tied to the top worry.")
            if watch["data"]["flags"]:
                actions.append("Negative headlines mention " + CANDIDATE + ". Prepare a short, truthful response and have it approved before replying.")
        poll = results.get("poll_watch", {})
        if poll.get("ok") and not poll["data"].get("latest"):
            actions.append("No polls for " + TARGET_ELECTION + " yet. When one is published, add it with: python collectors/polls.py add")
        return self.result({"weekly_question": weekly_question, "actions": actions, "agents": results})
