import sys

from agents import approvals


def show(item):
    print("ID:", item["id"], "| kind:", item["kind"], "| status:", item["status"])
    print("Title:", item.get("title", ""))
    print("Source file:", item.get("source", ""), "| model:", item.get("model", ""))
    print()
    print(item["text"])
    print()
    if item.get("source_quote"):
        print("Quote from the recording:", item["source_quote"])
    if item["flags"]:
        print("FLAGS:")
        for f in item["flags"]:
            print("  -", f)
    else:
        print("No flags.")


def main():
    args = sys.argv[1:]
    if not args:
        print("Usage:")
        print("  python -m agents.approve list [pending|approved|rejected]")
        print("  python -m agents.approve show ID")
        print("  python -m agents.approve approve ID [--force]")
        print("  python -m agents.approve reject ID")
        return
    cmd = args[0]
    items = approvals.load_items()
    if cmd == "list":
        status = args[1] if len(args) > 1 else None
        shown = [i for i in items if status is None or i["status"] == status]
        if not shown:
            print("Nothing to show.")
        for i in shown:
            first = i["text"].replace("\n", " ")[:70]
            print(i["id"], "|", i["status"], "|", i["kind"], "| flags:", len(i["flags"]), "|", first)
    elif cmd == "show" and len(args) > 1:
        found = [i for i in items if i["id"] == args[1]]
        if found:
            show(found[0])
        else:
            print("No item with id", args[1])
    elif cmd in ("approve", "reject") and len(args) > 1:
        status = "approved" if cmd == "approve" else "rejected"
        ok, message = approvals.set_status(args[1], status, force="--force" in args)
        print(message)
    else:
        print("Command not understood. Run without arguments to see the usage.")


if __name__ == "__main__":
    main()
