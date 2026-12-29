import math
import re
from collections import Counter

from keyword_router import normalize
from project_files import data_path

STEM_LENGTH = 5
TITLE_WEIGHT = 3
FILE_TITLE_WEIGHT = 1
COMMON_WORDS = {
    "acaba", "ama", "ancak", "bana", "bazi", "ben", "beni", "bir", "bu", "bunu", "cok", "da", "daha",
    "de", "diye", "ederim", "edilmesini", "en", "gibi", "gore", "hala", "hem", "her", "hic", "icin",
    "ile", "ise", "istiyorum", "ki", "kontrol", "mi", "mu", "ne", "olan", "olarak", "oldugu", "rica",
    "sonra", "sorun", "su", "talebi", "talep", "var", "ve", "veya", "ya", "yeni", "yok",
}


def stems(text):
    words = re.findall(r"\w+", normalize(text))
    return [word[:STEM_LENGTH] for word in words if word not in COMMON_WORDS and len(word) > 1]


def load_sections():
    sections = []
    for path in sorted(data_path("knowledge").glob("*.md")):
        document, *parts = path.read_text(encoding="utf-8").split("\n## ")
        document_title = document.strip().removeprefix("# ")
        for part in parts:
            title, _, body = part.partition("\n")
            weighted = f"{title} " * TITLE_WEIGHT + f"{document_title} " * FILE_TITLE_WEIGHT + body
            sections.append({
                "file": path.name,
                "title": title.strip(),
                "body": body.strip(),
                "stems": Counter(stems(weighted)),
            })
    return sections


def score(query, section, sections, average_length):
    total = 0
    length = sum(section["stems"].values())
    for stem in set(query):
        frequency = section["stems"][stem]
        if frequency:
            containing = sum(stem in other["stems"] for other in sections)
            rarity = math.log(1 + (len(sections) - containing + 0.5) / (containing + 0.5))
            total += rarity * frequency * 2.2 / (frequency + 1.2 * (0.25 + 0.75 * length / average_length))
    return total


def find_sections(text, limit=3):
    sections = load_sections()
    if not sections:
        return []
    query = stems(text)
    average_length = sum(sum(section["stems"].values()) for section in sections) / len(sections)
    scored = [(score(query, section, sections, average_length), section) for section in sections]
    scored.sort(key=lambda item: item[0], reverse=True)
    return [section for points, section in scored[:limit] if points > 0]
