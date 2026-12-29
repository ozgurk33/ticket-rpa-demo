import csv
from pathlib import Path

FOLDER = Path(__file__).parent
LOCAL_FOLDER = FOLDER / "local"
FORMULA_STARTS = ("=", "+", "-", "@")


def data_path(name):
    local_path = LOCAL_FOLDER / name
    return local_path if local_path.exists() else FOLDER / name


def safe_cell(value):
    if isinstance(value, str) and value.startswith(FORMULA_STARTS):
        return f"'{value}"
    return value


def write_rows(path, rows, append=False):
    is_new = not (append and path.exists())
    with path.open("w" if is_new else "a", encoding="utf-8-sig" if is_new else "utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), delimiter=";")
        if is_new:
            writer.writeheader()
        writer.writerows({key: safe_cell(value) for key, value in row.items()} for row in rows)


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file, delimiter=";"))
