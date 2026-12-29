import argparse
import json
import time
from functools import partial

import hybrid_router
import keyword_router
import llm_router
from project_files import FOLDER, data_path, write_rows

RESULTS_FILE = FOLDER / "comparison.csv"
OUTCOMES = ("correct", "left to human", "wrong person")
ROUTERS = {
    "keyword": keyword_router.decide,
    "gemma": partial(llm_router.decide, model="gemma4:12b"),
    "qwen": partial(llm_router.decide, model="qwen3.5:9b"),
    "hybrid": hybrid_router.decide,
}


def outcome(expected, actual):
    if actual == expected:
        return "correct"
    if actual == "":
        return "left to human"
    return "wrong person"


def evaluate(name, decide, scenarios):
    rows = []
    for position, scenario in enumerate(scenarios, start=1):
        print(f"\r{name}: {position}/{len(scenarios)}", end="", flush=True)
        started = time.perf_counter()
        person, reason = decide(f"{scenario['subject']}. {scenario['text']}")
        rows.append({
            "router": name,
            "type": scenario["type"],
            "subject": scenario["subject"],
            "text": scenario["text"],
            "expected": scenario["expected"] or "insan",
            "actual": person or "insan",
            "outcome": outcome(scenario["expected"], person),
            "reason": reason,
            "seconds": round(time.perf_counter() - started, 1),
        })
    print()
    return rows


def count(rows, result):
    return sum(row["outcome"] == result for row in rows)


def print_line(label, rows):
    print(f"{label:<12}" + "".join(f"{count(rows, result):>16}" for result in OUTCOMES))


def print_report(name, rows):
    print(f"\n=== {name} ===")
    print(f"{'type':<12}" + "".join(f"{result:>16}" for result in OUTCOMES))
    for scenario_type in dict.fromkeys(row["type"] for row in rows):
        print_line(scenario_type, [row for row in rows if row["type"] == scenario_type])
    print_line("TOTAL", rows)
    print(f"average seconds: {sum(row['seconds'] for row in rows) / len(rows):.1f}")
    for row in rows:
        if row["outcome"] == "wrong person":
            print(f"  wrong: {row['subject']} -> {row['actual']} (expected {row['expected']})")


def main():
    parser = argparse.ArgumentParser(description="Yönlendirme yöntemlerini aynı taleplerle karşılaştırır.")
    parser.add_argument("routers", nargs="*", help=f"seçenekler: {', '.join(ROUTERS)}")
    parser.add_argument("--scenarios", default="scenarios.json", help="talep dosyası")
    options = parser.parse_args()
    unknown = [name for name in options.routers if name not in ROUTERS]
    if unknown:
        parser.error(f"bilinmeyen yöntem: {', '.join(unknown)}. Seçenekler: {', '.join(ROUTERS)}")
    scenarios = json.loads(data_path(options.scenarios).read_text(encoding="utf-8"))
    all_rows = []
    for name in options.routers or ["keyword", "gemma"]:
        try:
            rows = evaluate(name, ROUTERS[name], scenarios)
        except RuntimeError as error:
            print(f"\n{name} skipped: {error}")
            continue
        print_report(name, rows)
        all_rows += rows
    if not all_rows:
        raise SystemExit("No results")
    write_rows(RESULTS_FILE, all_rows)
    print(f"\nDetails: {RESULTS_FILE.name}")


if __name__ == "__main__":
    main()
