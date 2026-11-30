import os
import sys

from agents.create import CreateSupervisor


def main():
    if len(sys.argv) < 2:
        print("Usage: python -m agents.run_create inbox/your_transcript.txt")
        return
    path = sys.argv[1]
    with open(path, encoding="utf-8") as f:
        transcript = f.read()
    if len(transcript.split()) < 60:
        print("The transcript is very short (under 60 words). Add more text and try again.")
        return
    result = CreateSupervisor().run({"transcript": transcript, "source": os.path.basename(path)})
    d = result["data"]
    print()
    print("Done.", len(d["ids"]), "drafts are waiting for your approval (", d["flagged"], "have flags ).")
    print("Review them with:  python -m agents.approve list")
    print("Nothing is published automatically.")


if __name__ == "__main__":
    main()
