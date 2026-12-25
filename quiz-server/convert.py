"""hazır-quizlər kanalının JSON-unu quiz-feed-ə yazır.

    python3 quiz-server/convert.py 2026-12-24 [2026-12-25 ...] < kanal.json

Bir neçə tarix verilsə, hər dilin quizləri sıra ilə bərabər bölünür. Həmin günün həmin dildəki köhnə quizləri əvəz olunur.
Quizin ümumi vaxtı (time_seconds) dəqiqəyə yuxarı yuvarlaqlaşdırılır; explanation, grade və subject saxlanılmır.
"""

import datetime
import html
import json
import math
import sys
from pathlib import Path

import quizfeed

FEED = Path(__file__).resolve().parent.parent / "quiz-feed"


def convert(src):
    questions = []
    for q in src["questions"]:
        options = [html.unescape(o) for o in q["options"]]
        right = q["correct_index"]
        if type(right) is not int or not 0 <= right < len(options):
            raise ValueError(f"{src['title']}: correct_index {right!r}")
        questions.append([html.unescape(q["question"]), options.pop(right), *options])
    return {
        "title": html.unescape(src["title"]),
        "language": src["language"],
        "level": src["difficulty"].lower(),
        "total_min": math.ceil(src["time_seconds"] / 60),
        "questions": questions,
    }


def main(days):
    for day in days:
        datetime.date.fromisoformat(day)
    by_lang = {}
    for src in json.load(sys.stdin):
        quiz = convert(src)
        problems = quizfeed.check(quiz)
        if problems:
            sys.exit(f"{quiz['title']}: {'; '.join(problems)}")
        by_lang.setdefault(quiz["language"], []).append(quiz)
    for lang, quizzes in by_lang.items():
        size, rest = divmod(len(quizzes), len(days))
        if rest:
            sys.exit(f"{lang}: {len(quizzes)} quiz {len(days)} günə bərabər bölünmür")
        for n, day in enumerate(days):
            path = FEED / f"{day}.json"
            old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
            rows = [q for q in old if q["language"] != lang] + quizzes[n * size:(n + 1) * size]
            rows.sort(key=lambda q: quizfeed.LANGS.index(q["language"]))
            path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or sys.exit(__doc__))
