import json
import random
import re

from project_files import data_path

PEOPLE = json.loads(data_path("people.json").read_text(encoding="utf-8"))
TURKISH_LETTERS = str.maketrans("ıİşŞğĞüÜöÖçÇ", "iissgguuoocc")
SHORT_WORD = 3


def normalize(text):
    return text.translate(TURKISH_LETTERS).lower()


def fits(word, stem):
    if len(stem) <= SHORT_WORD:
        return normalize(word) == normalize(stem)
    return normalize(word).startswith(normalize(stem))


def find_matches(text, keywords):
    words = re.findall(r"\w+", text)
    found = {}
    for keyword in keywords:
        stems = keyword.split("/")
        for word in words:
            if any(fits(word, stem) for stem in stems):
                found[keyword] = word
                break
    return found


def describe(matches):
    ranked = sorted(matches.items(), key=lambda item: -len(item[1]))
    return " | ".join(f"{name}: {', '.join(found.values())}" for name, found in ranked if found)


def decide(text):
    matches = {person["name"]: find_matches(text, person["keywords"]) for person in PEOPLE}
    most = max(len(found) for found in matches.values())
    if most == 0:
        return "", "hiç kelime tutmadı"
    best = [name for name, found in matches.items() if len(found) == most]
    same_topic = all(matches[name].keys() == matches[best[0]].keys() for name in best)
    if not same_topic:
        return "", f"eşitlik var, {describe(matches)}"
    return random.choice(best), describe(matches)


def prepare():
    pass


def choose_person(text):
    return decide(text)[0]
