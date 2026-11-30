import os
import re

from agents.base import Agent, norm
from agents.llm import chat_json, get_model
from agents import approvals

CHUNK_WORDS = 800

EXTRACT_SYSTEM = (
    "You help a political campaign turn a speech or voice memo into usable material. "
    "Read the transcript excerpt and answer with JSON only, in exactly this shape: "
    '{"key_points": ["..."], "quotes": ["..."]}. '
    "key_points: up to 6 short sentences summarising ideas the speaker actually stated. "
    "quotes: up to 4 sentences copied EXACTLY, word for word, from the excerpt (each under 30 words). "
    "Never add facts, numbers, names or promises that are not in the excerpt. "
    "Write in the language of the excerpt."
)


def writer_system(brand):
    return (
        "You write DRAFT social media material for a political campaign, in the candidate's voice, "
        "using ONLY the key points and quotes provided. Rules: "
        "(1) Do not add facts, numbers, names, promises or claims that are not in the provided material. "
        "(2) No attacks on other people, no jokes based on stereotypes, no personal data. "
        "(3) Plain, specific language that an ordinary voter understands. "
        "(4) If you are unsure about anything, write [CHECK] next to it. "
        "(5) Write in the language of the provided material. "
        "(6) Answer with JSON only.\n\nBRAND GUIDE:\n" + brand
    )


WRITER_SHAPE = (
    'Return JSON in exactly this shape:\n'
    '{"clips": [{"title": "...", "script": "spoken text, 60 to 110 words, one idea", '
    '"on_screen_text": "max 8 words", "source_quote": "copied exactly from the QUOTES"}], '
    '"posts": [{"text": "max 80 words", "source_quote": "copied exactly from the QUOTES"}], '
    '"whatsapp_note": {"script": "80 to 120 words, friendly, ends with one question for the listener", '
    '"source_quote": "copied exactly from the QUOTES"}}\n'
    'Include exactly 3 items in "clips" and exactly 3 items in "posts".'
)


def flat(text):
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", norm(text)).split())


def split_chunks(text, size=CHUNK_WORDS):
    words = text.split()
    return [" ".join(words[i:i + size]) for i in range(0, len(words), size)]


def read_brand():
    path = "agents/brand.md"
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def numbers_in(text):
    return {n.strip(".,") for n in re.findall(r"\d[\d.,]*", text)}


def check_piece(text, quote, transcript, transcript_flat, source):
    """Simple automatic checks. The Review agent will do more later."""
    flags = []
    if os.path.basename(source).lower().startswith("test"):
        flags.append("TEST SOURCE: do not publish")
    if "[CHECK]" in text:
        flags.append("the writer marked something as [CHECK]")
    known = numbers_in(transcript)
    for n in sorted(numbers_in(text) - known):
        flags.append("number '" + n + "' is not in the recording")
    if "http" in text.lower():
        flags.append("contains a link")
    if quote:
        if flat(quote) not in transcript_flat:
            flags.append("source quote was not found in the recording")
    else:
        flags.append("no source quote given")
    return flags


class Extractor(Agent):
    name = "extractor"
    role = "Reads the transcript in chunks and pulls out key points and exact quotes"

    def run(self, data):
        transcript = data["transcript"]
        tflat = flat(transcript)
        points, quotes = [], []
        chunks = split_chunks(transcript)
        for n, chunk in enumerate(chunks, start=1):
            print("  reading part", n, "of", len(chunks))
            out = chat_json("TRANSCRIPT EXCERPT:\n" + chunk, system=EXTRACT_SYSTEM, max_tokens=900)
            points += [p for p in out.get("key_points", []) if isinstance(p, str)]
            for q in out.get("quotes", []):
                if isinstance(q, str) and flat(q) and flat(q) in tflat:
                    quotes.append(q)
        return self.result({"key_points": points[:15], "quotes": quotes[:10], "chunks": len(chunks)})


class Writer(Agent):
    name = "writer"
    role = "Writes draft clips, posts and a WhatsApp note from the extracted material"
    needs_approval = True

    def run(self, data):
        material = data["material"]
        if not material["quotes"]:
            raise RuntimeError("No verified quotes were found in the recording, so nothing can be written safely.")
        prompt = (
            "KEY POINTS:\n" + "\n".join("- " + p for p in material["key_points"]) +
            "\n\nQUOTES:\n" + "\n".join("- " + q for q in material["quotes"]) +
            "\n\n" + WRITER_SHAPE
        )
        out = chat_json(prompt, system=writer_system(data["brand"]), max_tokens=2200, temperature=0.4)
        return self.result(out)


class CreateSupervisor(Agent):
    name = "create_supervisor"
    role = "Runs the Create team and puts every draft in the approval queue"
    needs_approval = True

    def run(self, data):
        transcript = data["transcript"]
        source = data["source"]
        brand = read_brand()
        if "[TO COMPLETE]" in brand:
            print("WARNING: agents/brand.md still has [TO COMPLETE] parts. Drafts will be generic.")
        tflat = flat(transcript)

        print("Step 1: reading the recording")
        extracted = Extractor().run({"transcript": transcript})["data"]
        print("  found", len(extracted["key_points"]), "key points and", len(extracted["quotes"]), "verified quotes")

        print("Step 2: writing drafts")
        written = Writer().run({"material": extracted, "brand": brand})["data"]

        model = get_model()
        items = []
        for c in written.get("clips", []):
            text = str(c.get("script", "")).strip()
            screen = str(c.get("on_screen_text", "")).strip()
            quote = str(c.get("source_quote", "")).strip()
            full = text + ("\n\nOn-screen text: " + screen if screen else "")
            flags = check_piece(full, quote, transcript, tflat, source)
            if len(text.split()) > 130:
                flags.append("script may be too long for 60 seconds")
            items.append({"kind": "clip", "title": str(c.get("title", "")), "text": full,
                          "source_quote": quote, "flags": flags, "source": source, "model": model})
        for p in written.get("posts", []):
            text = str(p.get("text", "")).strip()
            quote = str(p.get("source_quote", "")).strip()
            items.append({"kind": "post", "title": "", "text": text, "source_quote": quote,
                          "flags": check_piece(text, quote, transcript, tflat, source), "source": source, "model": model})
        w = written.get("whatsapp_note")
        if isinstance(w, dict):
            text = str(w.get("script", "")).strip()
            quote = str(w.get("source_quote", "")).strip()
            items.append({"kind": "whatsapp", "title": "", "text": text, "source_quote": quote,
                          "flags": check_piece(text, quote, transcript, tflat, source), "source": source, "model": model})
        items = [i for i in items if i["text"]]
        ids = approvals.add_items(items)
        return self.result({"ids": ids, "flagged": len([i for i in items if i["flags"]])})
