# Settings for the agent team. Edit this file to change names, questions and thresholds.

CANDIDATE = "Luis Felipe Tillería"
TARGET_ELECTION = "2029"
MIN_TOPIC_HEADLINES = 30   # ignore topics with fewer headlines than this
MOVER_THRESHOLD = 0.10     # a topic "moved" if its tone changed by at least this much

PEOPLE = [
    {"name": "Daniel Noboa", "keys": ["noboa"]},
    {"name": "Luisa González", "keys": ["luisa gonzalez"]},
    {"name": "Leonidas Iza", "keys": ["leonidas iza"]},
    {"name": "Jan Topic", "keys": ["jan topic"]},
    {"name": "Luis Felipe Tillería", "keys": ["tilleria"], "ours": True},
]

QUESTIONS = [
    ("inseguridad", "How will you make my street safer, and how will I know it worked?"),
    ("energia", "How will you keep the lights on, and who pays for it?"),
    ("corrupcion", "What will you do so public money is not stolen, and how can citizens check?"),
    ("empleo", "Where will the new jobs come from, and when?"),
    ("economia", "What happens to my prices, my wages and my business?"),
    ("salud", "Will there be a doctor and medicine for my family when we need them?"),
    ("educacion", "Will my children's school really get better, and how?"),
    ("elecciones", "Why should I trust you, and what makes you different?"),
]
