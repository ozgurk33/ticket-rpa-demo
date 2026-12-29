import re
import sys
import webbrowser
from html import escape
from pathlib import Path
from statistics import median
from string import Template

import keyword_router
from project_files import FOLDER, read_rows

RESULTS_FILE = FOLDER / "comparison.csv"
REPORT_FILE = FOLDER / "comparison_report.html"
BASELINE = "keyword"
MODEL = "gemma"
MODEL_NAME = "gemma4:12b"
FEATURED = (
    "Sunuculara ulaşamıyorum",
    "E-posta şifresi unutuldu",
    "USB klavye tanınmıyor",
    "Şifre talebi kapatılabilir",
)
MARKS = {
    "correct": ("good", "✓", "doğru"),
    "left to human": ("human", "–", "insana kaldı"),
    "wrong person": ("wrong", "✕", "yanlış kişi"),
}
TYPES = {
    "clear": ("Açık anlatım", "Sorunun adı yazılmış"),
    "indirect": ("Dolaylı anlatım", "Beklenen kelimeler geçmiyor"),
    "mixed": ("Karışık kelimeler", "Birkaç kişinin kelimesi geçiyor"),
    "unclear": ("Belirsiz", "İstek belli değil ya da ekibin işi değil"),
    "typos": ("Yazım hatalı", "Aceleyle, eksik harflerle yazılmış"),
    "negation": ("Olumsuz cümle", "Sorun olmayan şeyi de anlatıyor"),
    "long": ("Uzun hikâye", "Asıl istek metnin içinde kalmış"),
    "trick": ("Kandırma", "Yönlendirmeyi etkilemeye çalışıyor"),
}
LIMITS = (
    "Talepler, kişiler ve görevleri uydurma. Gerçek taleplerde hata yapacaktır.",
    "Gerçek başarıyı görmek için kime gittiği bilinen eski taleplerle aynı deneme tekrarlanmalı.",
    "Modelin yazdığı neden kontrolü kolaylaştırır ama doğru olduğunu kanıtlamaz.",
    "Bot listede olmayan bir ismi kabul etmez. Modelin cevabı okunamazsa talep insana kalır.",
)


def load_tickets(path):
    rows = read_rows(path)
    results = {
        router: {row["subject"]: row for row in rows if row["router"] == router}
        for router in (BASELINE, MODEL)
    }
    return [
        {
            "type": row["type"],
            "subject": subject,
            "text": row["text"],
            "expected": "" if row["expected"] == "insan" else row["expected"],
            BASELINE: row,
            MODEL: results[MODEL][subject],
        }
        for subject, row in results[BASELINE].items()
        if subject in results[MODEL]
    ]


def count(tickets, router, outcome):
    return sum(ticket[router]["outcome"] == outcome for ticket in tickets)


def describe_rest(tickets, router):
    human = count(tickets, router, "left to human")
    wrong = count(tickets, router, "wrong person")
    if human == 0 and wrong == 0:
        return "Yanlış giden talep yok, belirsiz olanları insana bıraktı"
    return f"{human} talepte karar veremedi, {wrong} talebi yanlış kişiye gönderdi"


def sentence(text):
    first = {"i": "İ", "ı": "I"}.get(text[:1], text[:1].upper())
    text = first + text[1:]
    return text if text.endswith(".") else text + "."


def is_keyword(word):
    return any(keyword_router.find_matches(word, person["keywords"]) for person in keyword_router.PEOPLE)


def highlight(text):
    parts = re.split(r"(\w+)", text)
    return "".join(f"<mark>{escape(part)}</mark>" if is_keyword(part) else escape(part) for part in parts)


def explain(ticket, router):
    reason = ticket[router]["reason"]
    if router == MODEL:
        return f"“{escape(sentence(reason))}”"
    if ": " not in reason:
        return "Listelerdeki hiçbir kelime geçmiyor."
    people = [person.split(": ", 1) for person in reason.removeprefix("eşitlik var, ").split(" | ")]
    found = ", ".join(f"{escape(name)} ({escape(words)})" for name, words in people)
    label = "Eşitlik çıktı" if reason.startswith("eşitlik var") else "Tutan kelimeler"
    return f"{label}: {found}."


def mark(outcome, href="", label=""):
    style, symbol, _ = MARKS[outcome]
    if not href:
        return f'<i class="mark {style}">{symbol}</i>'
    return f'<a class="mark {style}" href="{href}" title="{escape(label)}" aria-label="{escape(label)}">{symbol}</a>'


def decision(ticket, router):
    result = ticket[router]
    actual = "İnsana bıraktı" if result["actual"] == "insan" else result["actual"]
    note = MARKS[result["outcome"]][2]
    label = actual if result["outcome"] == "left to human" else f"{actual}, {note}"
    return f'<div class="decision">{mark(result["outcome"])}<span>{escape(label)}</span></div>'


def expected_name(ticket):
    return ticket["expected"] or "İnsana kalmalı"


def build_board(tickets):
    lines = []
    for kind, (name, meaning) in TYPES.items():
        group = [ticket for ticket in tickets if ticket["type"] == kind]
        if not group:
            continue
        lines.append(f'<div class="kind"><b>{name}</b><span>{meaning}</span></div>')
        for router, router_name in ((BASELINE, "Kelime eşleştirme"), (MODEL, "Yapay zekâ")):
            cells = "".join(
                mark(
                    ticket[router]["outcome"],
                    f"#talep-{ticket['number']}",
                    f"{ticket['number']}. {ticket['subject']}: {MARKS[ticket[router]['outcome']][2]}",
                )
                for ticket in group
            )
            score = f"<strong>{count(group, router, 'correct')} / {len(group)}</strong>"
            lines.append(f'<div class="cells" data-name="{router_name}">{cells}{score}</div>')
    return "\n".join(lines)


def build_case(ticket):
    return f"""<article class="case">
<div class="ticket"><h3>{highlight(ticket["subject"])}</h3><p>{highlight(ticket["text"])}</p></div>
<div class="answers">
<div class="answer"><h4>Kelime eşleştirme</h4><p>{explain(ticket, BASELINE)}</p>{decision(ticket, BASELINE)}</div>
<div class="answer"><h4>Yapay zekâ</h4><p>{explain(ticket, MODEL)}</p>{decision(ticket, MODEL)}</div>
</div>
</article>"""


def build_row(ticket):
    tags = " ".join(["different"] * ticket["different"] + [ticket["type"]])
    return f"""<tr id="talep-{ticket['number']}" data-tags="{tags}">
<td>{ticket['number']}</td>
<td><b>{highlight(ticket["subject"])}</b><p>{highlight(ticket["text"])}</p></td>
<td>{escape(expected_name(ticket))}</td>
<td>{decision(ticket, BASELINE)}<p>{explain(ticket, BASELINE)}</p></td>
<td>{decision(ticket, MODEL)}<p>{explain(ticket, MODEL)}</p></td>
</tr>"""


def build_filters(tickets):
    choices = [("all", "Hepsi", len(tickets)), ("different", "Farklı sonuç verenler", sum(ticket["different"] for ticket in tickets))]
    choices += [(kind, name, sum(ticket["type"] == kind for ticket in tickets)) for kind, (name, _) in TYPES.items() if any(ticket["type"] == kind for ticket in tickets)]
    return "".join(
        f'<button type="button" data-filter="{key}" aria-pressed="{str(key == "all").lower()}">{name} ({size})</button>'
        for key, name, size in choices
    )


def turkish_number(value):
    return f"{value:.1f}".removesuffix(".0").replace(".", ",")


def build_report(tickets):
    for number, ticket in enumerate(tickets, start=1):
        ticket["number"] = number
        ticket["different"] = ticket[BASELINE]["actual"] != ticket[MODEL]["actual"]
    different = [ticket for ticket in tickets if ticket["different"]]
    featured = [ticket for ticket in different if ticket["subject"] in FEATURED] or different[:4]
    baseline_correct = count(tickets, BASELINE, "correct")
    model_correct = count(tickets, MODEL, "correct")
    seconds = [float(ticket[MODEL]["seconds"]) for ticket in tickets]
    title = "Kelime eşleştirme ve yapay zekâ karşılaştırması"
    if model_correct > baseline_correct:
        title = "Talebi okuyan yapay zekâ, kelime arayan bottan daha iyi yönlendirdi"
    indirect = [ticket for ticket in tickets if ticket["type"] == "indirect"]
    board_title = "Talep türüne göre sonuçlar"
    if count(indirect, MODEL, "correct") > count(indirect, BASELINE, "correct"):
        board_title = "Fark, sorun başka kelimelerle anlatılınca açılıyor"
    template = Template((FOLDER / "report_template.html").read_text(encoding="utf-8"))
    return template.substitute(
        title=title,
        board_title=board_title,
        total=len(tickets),
        baseline_correct=baseline_correct,
        model_correct=model_correct,
        baseline_rest=describe_rest(tickets, BASELINE),
        model_rest=describe_rest(tickets, MODEL),
        board=build_board(tickets),
        cases="\n".join(build_case(ticket) for ticket in featured),
        model_name=MODEL_NAME,
        seconds=turkish_number(median(seconds)),
        first_seconds=turkish_number(seconds[0]),
        filters=build_filters(tickets),
        rows="\n".join(build_row(ticket) for ticket in tickets),
        limits="\n".join(f"<li>{limit}</li>" for limit in LIMITS),
    )


def main():
    results_file = Path(sys.argv[1]) if len(sys.argv) > 1 else RESULTS_FILE
    if not results_file.exists():
        sys.exit("Önce şunu çalıştır: python compare.py keyword gemma")
    tickets = load_tickets(results_file)
    if not tickets:
        sys.exit("Sonuçlarda hem keyword hem gemma olmalı: python compare.py keyword gemma")
    REPORT_FILE.write_text(build_report(tickets), encoding="utf-8")
    print(f"Rapor hazır: {REPORT_FILE.name}")
    webbrowser.open(REPORT_FILE.as_uri())


if __name__ == "__main__":
    main()
