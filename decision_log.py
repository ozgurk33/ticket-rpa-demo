from datetime import datetime

from project_files import FOLDER, write_rows

LOG_FILE = FOLDER / "decisions.csv"


def check_decision_log():
    try:
        with LOG_FILE.open("a", encoding="utf-8"):
            pass
    except PermissionError:
        raise RuntimeError(f"{LOG_FILE.name} başka programda açık. Excel'de açıksa kapat.") from None
    if LOG_FILE.stat().st_size == 0:
        LOG_FILE.unlink()


def save_decision(number, person, reason, router, applied):
    row = {
        "time": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
        "ticket": number,
        "decision": person or "insan",
        "applied": applied,
        "router": router,
        "reason": reason,
    }
    write_rows(LOG_FILE, [row], append=True)
