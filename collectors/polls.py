import csv
import json
import os
import sys
from datetime import datetime, timezone

CSV_PATH = "data/polls.csv"
OUT_PATH = "dashboard/polls.json"
FIELDS = ["kind", "election", "date", "pollster", "sample", "basis", "candidate", "percent", "source", "note"]


def valid_date(text):
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def read_rows():
    if not os.path.exists(CSV_PATH):
        return []
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def build():
    groups = {}
    skipped = 0
    rows = read_rows()
    for line_no, r in enumerate(rows, start=2):
        kind = (r.get("kind") or "").strip().lower()
        election = (r.get("election") or "").strip()
        date = (r.get("date") or "").strip()
        pollster = (r.get("pollster") or "").strip()
        candidate = (r.get("candidate") or "").strip()
        source = (r.get("source") or "").strip()
        try:
            percent = float(r.get("percent") or "")
        except ValueError:
            print("Line", line_no, "skipped: percent is not a number")
            skipped += 1
            continue
        if kind not in ("poll", "result") or not valid_date(date) or not candidate or not pollster or not election or not 0 <= percent <= 100:
            print("Line", line_no, "skipped: check kind, date (YYYY-MM-DD), pollster, candidate and percent")
            skipped += 1
            continue
        if source and not source.startswith("https://"):
            print("Line", line_no, "warning: source link ignored, it must start with https://")
            source = ""
        key = (kind, election, date, pollster)
        if key not in groups:
            groups[key] = {
                "kind": kind,
                "election": election,
                "date": date,
                "pollster": pollster,
                "sample": (r.get("sample") or "").strip(),
                "basis": (r.get("basis") or "").strip(),
                "note": (r.get("note") or "").strip(),
                "results": [],
            }
        groups[key]["results"].append({"candidate": candidate, "percent": percent, "source": source})
    polls = sorted(groups.values(), key=lambda g: (g["election"], g["date"]))
    out = {"updated": datetime.now(timezone.utc).isoformat(), "polls": polls}
    os.makedirs("dashboard", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("Built", OUT_PATH, "-", len(polls), "polls/results,", len(rows) - skipped, "rows,", skipped, "skipped")


def ask(prompt, required=True, default=""):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        if default:
            return default
        if not required:
            return ""
        print("Please type something.")


def add():
    print("Add a poll or an official result. Use only published numbers and keep the source link.")
    kind = ask("Type poll or result [poll]: ", default="poll").lower()
    while kind not in ("poll", "result"):
        kind = ask("Please type poll or result: ").lower()
    election = ask("Election, for example 2029: ")
    date = ask("Date (last day of fieldwork) as YYYY-MM-DD: ")
    while not valid_date(date):
        date = ask("Please use YYYY-MM-DD, for example 2027-03-15: ")
    pollster = ask("Pollster name: ")
    sample = ask("Sample size (Enter to skip): ", required=False)
    basis = ask("Basis, such as valid votes or all respondents (Enter to skip): ", required=False)
    source = ask("Source link starting with https://: ")
    while not source.startswith("https://"):
        source = ask("The link must start with https://: ")
    note = ask("Note (Enter to skip): ", required=False)
    rows = []
    while True:
        name = input("Candidate name (press Enter when finished): ").strip()
        if not name:
            break
        while True:
            try:
                pct = float(input("  Percent for " + name + ": ").strip().replace(",", "."))
                if 0 <= pct <= 100:
                    break
            except ValueError:
                pass
            print("  Please type a number between 0 and 100.")
        rows.append({
            "kind": kind, "election": election, "date": date, "pollster": pollster,
            "sample": sample, "basis": basis, "candidate": name, "percent": pct,
            "source": source, "note": note,
        })
    if not rows:
        print("Nothing added.")
        return
    new_file = not os.path.exists(CSV_PATH) or os.path.getsize(CSV_PATH) == 0
    with open(CSV_PATH, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)
    print("Added", len(rows), "rows to", CSV_PATH)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "add":
        add()
    build()
