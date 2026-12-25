"""quiz-feed/*.json fayllarının oxunması və yoxlanması (Django lazım deyil).

    python3 quiz-server/quizfeed.py          # bütün feed-i yoxla
    python3 quiz-server/quizfeed.py --full   # üstəlik hər gündə 6 dil x 3 səviyyə = 18 quiz tələb et
"""

import datetime
import json
import sys
from pathlib import Path

LANGS = ("az", "en", "fr", "ru", "de", "tr")
LEVELS = ("asan", "orta", "çətin")
KEYS = {"title", "language", "level", "sec_per_q", "total_min", "questions"}


def _text(value, limit):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= limit


def _seconds(value, low, high):
    return type(value) is int and low <= value <= high


def check(quiz):
    """Quizin səhvləri (boş siyahı = düzgündür)."""
    if not isinstance(quiz, dict):
        return ["quiz obyekt deyil"]
    errors = []
    if set(quiz) - KEYS:
        errors.append(f"naməlum sahə: {', '.join(sorted(set(quiz) - KEYS))}")
    if not _text(quiz.get("title"), 120):
        errors.append("başlıq boşdur və ya 120 simvoldan uzundur")
    if quiz.get("language") not in LANGS:
        errors.append(f"dil: {quiz.get('language')!r}")
    if quiz.get("level") not in LEVELS:
        errors.append(f"səviyyə: {quiz.get('level')!r}")
    if ("sec_per_q" in quiz) == ("total_min" in quiz):
        errors.append("vaxt: ya sec_per_q, ya da total_min olmalıdır (yalnız biri)")
    elif "sec_per_q" in quiz and not _seconds(quiz["sec_per_q"], 5, 300):
        errors.append("sec_per_q 5-300 arası tam ədəd olmalıdır")
    elif "total_min" in quiz and not _seconds(quiz["total_min"], 1, 180):
        errors.append("total_min 1-180 arası tam ədəd olmalıdır")
    questions = quiz.get("questions")
    if not isinstance(questions, list) or not 1 <= len(questions) <= 100:
        return errors + ["sual sayı 1-100 arası olmalıdır"]
    seen = set()
    for n, q in enumerate(questions, 1):
        if not isinstance(q, list) or len(q) < 2 or not _text(q[0], 1000):
            errors.append(f"sual {n}: [mətn, cavab, ...] formatında deyil")
            continue
        text, answer, *wrong = q
        if text.strip() in seen:
            errors.append(f"sual {n}: təkrar sual")
        seen.add(text.strip())
        if isinstance(answer, bool):
            ok = not wrong  # doğru / yanlış
        elif isinstance(answer, list):
            ok = not wrong and len(answer) == 1 and _text(answer[0], 300)  # açıq sual
        else:
            options = [answer, *wrong]
            ok = len(options) == 4 and all(_text(o, 300) for o in options)
            ok = ok and len({o.strip() for o in options}) == 4
        if not ok:
            errors.append(f"sual {n}: cavab variantları düzgün deyil")
    return errors


def load(folder):
    """(quizlər, səhvlər). Quiz: (açar, məlumat). Açar tarix|dil|səviyyə|nömrədir və id ondan çıxır."""
    quizzes, errors, titles = [], [], {}
    for path in sorted(Path(folder).glob("*.json")):
        try:
            datetime.date.fromisoformat(path.stem)
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            errors.append(f"{path.name}: {exc}")
            continue
        if not isinstance(rows, list):
            errors.append(f"{path.name}: siyahı olmalıdır")
            continue
        count = {}
        for i, quiz in enumerate(rows, 1):
            problems = check(quiz)
            if problems:
                errors += [f"{path.name} #{i}: {p}" for p in problems]
                continue
            slot = f"{path.stem}|{quiz['language']}|{quiz['level']}"
            count[slot] = count.get(slot, 0) + 1
            title = quiz["title"].strip()
            if title in titles:
                errors.append(f"{path.name} #{i}: «{title}» başlığı {titles[title]} faylında var")
                continue
            titles[title] = path.name
            quizzes.append((f"{slot}|{count[slot]}", quiz))
    return quizzes, errors


def missing(quizzes):
    """Hər gün üçün çatışmayan dil/səviyyə cütləri."""
    days = {}
    for key, _ in quizzes:
        day, lang, level, _n = key.split("|")
        days.setdefault(day, set()).add((lang, level))
    every = [(lang, level) for lang in LANGS for level in LEVELS]
    return [f"{d}: {lang}/{level} yoxdur" for d, got in days.items() for lang, level in every if (lang, level) not in got]


if __name__ == "__main__":
    found, problems = load(Path(__file__).resolve().parent.parent / "quiz-feed")
    if "--full" in sys.argv:
        problems += missing(found)
    print("\n".join([*problems, f"{len(found)} düzgün quiz, {len(problems)} səhv"]))
    sys.exit(bool(problems))
