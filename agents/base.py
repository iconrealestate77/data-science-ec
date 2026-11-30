import unicodedata


def norm(text):
    text = unicodedata.normalize("NFD", text)
    return "".join(c for c in text if unicodedata.category(c) != "Mn").lower().strip()


def short(topic):
    return topic.replace(" Ecuador", "")


class Agent:
    """Base class. Every agent has a name, a role and a run() method that returns a plain dictionary."""

    name = "agent"
    role = ""
    needs_approval = False  # True for any agent that produces public content

    def run(self, data):
        raise NotImplementedError

    def result(self, payload, notes=None):
        return {
            "agent": self.name,
            "role": self.role,
            "ok": True,
            "needs_approval": self.needs_approval,
            "notes": notes or [],
            "data": payload,
        }
