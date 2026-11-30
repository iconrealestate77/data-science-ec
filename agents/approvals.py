import json
import os
from datetime import datetime, timezone

PATH = "queue/items.json"


def load_items():
    if not os.path.exists(PATH):
        return []
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)


def save_items(items):
    os.makedirs("queue", exist_ok=True)
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def add_items(new_items):
    """Adds draft items to the approval queue. Every new item starts as 'pending'."""
    items = load_items()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    count = len([i for i in items if i["id"].startswith(today)])
    ids = []
    for item in new_items:
        count += 1
        item["id"] = today + "-" + str(count).zfill(3)
        item["created"] = datetime.now(timezone.utc).isoformat()
        item["status"] = "pending"
        item["needs_approval"] = True
        items.append(item)
        ids.append(item["id"])
    save_items(items)
    return ids


def set_status(item_id, status, force=False):
    items = load_items()
    for item in items:
        if item["id"] == item_id:
            if status == "approved" and item["flags"] and not force:
                return False, "This item has flags. Read them with 'show', fix the problem, or approve with --force."
            item["status"] = status
            item["decided"] = datetime.now(timezone.utc).isoformat()
            save_items(items)
            return True, "Item " + item_id + " is now " + status + "."
    return False, "No item with id " + item_id
