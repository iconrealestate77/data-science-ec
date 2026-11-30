import json
import os
from datetime import datetime, timezone

from agents.config import CANDIDATE
from agents.listen import ListenSupervisor, load_data


def render(briefing):
    d = briefing["data"]
    agents = d["agents"]
    L = []
    L.append("# Weekly briefing - " + briefing["date"])
    L.append("")
    L.append("*Built automatically from the news data. It shows what the media talks about, not what voters think. Confirm big decisions with polls and surveys.*")
    L.append("")
    L.append("## This week's question")
    L.append("")
    L.append(d["weekly_question"] or "No data yet.")
    L.append("")
    L.append("## What to do this week")
    L.append("")
    for a in d["actions"]:
        L.append("- " + a)
    L.append("")

    news = agents.get("news_monitor", {})
    if news.get("ok"):
        n = news["data"]
        L.append("## What people are hearing")
        L.append("")
        L.append("- Headlines analysed: " + str(n["headlines"]))
        L.append("- Overall tone: " + str(n["overall_tone"]) + " (scale from -1 to +1)")
        L.append("- " + n["trend_note"])
        L.append("")
        L.append("### Biggest worries")
        L.append("")
        for w in n["worries"]:
            L.append("- **" + w["topic"] + "**: " + str(w["negative"]) + " of " + str(w["total"]) + " headlines are negative (" + str(round(100 * w["share_negative"])) + "%). Voters ask: " + w["question"])
        if n["movers"]:
            L.append("")
            L.append("### Topics that moved")
            L.append("")
            for m in n["movers"]:
                direction = "more positive" if m["change"] > 0 else "more negative"
                L.append("- **" + m["topic"] + "**: " + direction + " by " + str(abs(m["change"])))
        L.append("")

    watch = agents.get("candidate_watch", {})
    if watch.get("ok"):
        w = watch["data"]
        L.append("## Who is in the news")
        L.append("")
        L.append("| Person | Headlines | Share | Average tone |")
        L.append("| --- | --- | --- | --- |")
        for p in w["people"]:
            tone = "-" if p["avg_tone"] is None else str(p["avg_tone"])
            name = "**" + p["name"] + "**" if p["ours"] else p["name"]
            L.append("| " + name + " | " + str(p["headlines"]) + " | " + str(round(100 * p["share"], 1)) + "% | " + tone + " |")
        L.append("")
        if w["ours_latest"]:
            L.append("### Latest headlines mentioning " + CANDIDATE)
            L.append("")
            for h in w["ours_latest"]:
                title = h["title"]
                if h["link"].startswith("https://"):
                    title = "[" + title + "](" + h["link"] + ")"
                L.append("- " + h["label"] + " - " + title + " (" + h["source"] + ")")
            L.append("")

    poll = agents.get("poll_watch", {})
    if poll.get("ok"):
        L.append("## Polls")
        L.append("")
        latest = poll["data"].get("latest")
        if latest:
            L.append("Latest poll for " + poll["data"]["election"] + ": " + latest["pollster"] + ", " + latest["date"])
            L.append("")
            for r in latest["results"]:
                L.append("- " + r["candidate"] + ": " + str(r["percent"]) + "%")
        else:
            L.append("No polls for " + poll["data"]["election"] + " have been added yet.")
        L.append("")

    failed = [name for name, r in agents.items() if not r.get("ok")]
    if failed:
        L.append("## Problems")
        L.append("")
        for name in failed:
            L.append("- " + name + " failed: " + agents[name].get("error", "unknown error"))
        L.append("")
    return "\n".join(L)


def main():
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    result = ListenSupervisor().run(load_data())
    briefing = {"date": today, "generated": datetime.now(timezone.utc).isoformat(), "data": result["data"]}
    os.makedirs("briefings", exist_ok=True)
    with open("data/briefing.json", "w", encoding="utf-8") as f:
        json.dump(briefing, f, ensure_ascii=False, indent=2)
    path = "briefings/" + today + ".md"
    with open(path, "w", encoding="utf-8") as f:
        f.write(render(briefing))
    print("Briefing written:", path)
    print("Question of the week:", briefing["data"]["weekly_question"])
    print("Actions:", len(briefing["data"]["actions"]))


if __name__ == "__main__":
    main()
