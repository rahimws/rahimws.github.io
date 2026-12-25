"""quiz-feed-dəki yeni quizləri Junto-nun Kəşf et bölməsinə yazır. VPS-də taymer işlədir.

    /opt/junto/.venv/bin/python import_quizzes.py <quiz-feed qovluğu> <vəziyyət faylı> [--dry-run]

Saxlama formatı backend-in öz seed_explore əmrindən götürülür. Hər quiz bir dəfə yazılır: admin sonra onu
silsə və ya dəyişsə, geri qaytarılmır. Feed-də quizin məzmunu dəyişəndə isə yenilənir.
"""

import hashlib
import json
import os
import sys
import uuid
from pathlib import Path

import quizfeed

APP = os.environ.get("JUNTO_APP", "/opt/junto")
os.chdir(APP)
sys.path.insert(0, APP)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.db import transaction  # noqa: E402

from accounts.models import User  # noqa: E402
from quizzes.models import Quiz  # noqa: E402

try:
    from quizzes.explore import QUIZZES, TF_BY_LANG
    from quizzes.management.commands.seed_explore import NS, build
except ImportError as exc:
    sys.exit(f"Backend köhnədir (quizzes/explore/ paketi lazımdır), əvvəl onu yenilə: {exc}")


def find_owner():
    email = os.environ.get("QUIZ_OWNER_EMAIL", "").strip().lower()
    if email:
        owner = User.objects.filter(email=email).first()
        return owner or sys.exit("QUIZ_OWNER_EMAIL ilə hesab tapılmadı")
    # hazır quizlər artıq kimin adındadırsa, yenilər də onun adında olsun
    ids = [d.get("id") or uuid.uuid5(NS, d["title"]) for d in QUIZZES]
    seeded = Quiz.objects.filter(id__in=ids).select_related("owner").first()
    owner = seeded.owner if seeded else User.objects.filter(is_superuser=True).order_by("id").first()
    return owner or sys.exit("Sahib hesab tapılmadı: QUIZ_OWNER_EMAIL təyin et")


def main():
    feed, state_file = Path(sys.argv[1]), Path(sys.argv[2])
    dry = "--dry-run" in sys.argv
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    quizzes, errors = quizfeed.load(feed)
    levels = {d["level"].casefold(): d["level"] for d in QUIZZES}
    builtin = {d["title"] for d in QUIZZES}
    owner = find_owner()

    todo = []
    for key, quiz in quizzes:
        digest = hashlib.sha256(json.dumps(quiz, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        if state.get(key) == digest:
            continue
        if quiz["title"] in builtin:
            errors.append(f"{key}: «{quiz['title']}» hazır quizlərdə var")
        elif quiz["level"] not in levels or quiz["language"] not in TF_BY_LANG:
            errors.append(f"{key}: backend bu dili və ya səviyyəni tanımır")
        else:
            data = {"sec_per_q": 20, **quiz, "level": levels[quiz["level"]]}
            todo.append((key, digest, build(data)))

    if not dry:
        with transaction.atomic():
            for key, _, fields in todo:
                Quiz.objects.update_or_create(id=uuid.uuid5(NS, f"feed|{key}"), defaults={"owner": owner, **fields})
        if todo:
            state.update({key: digest for key, digest, _ in todo})
            tmp = state_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(state_file)
    for key, _, fields in todo:
        print(("sınaq: " if dry else "+ ") + f"{key} {fields['title']}")
    for error in errors:
        print("SƏHV:", error, file=sys.stderr)
    print(f"{len(todo)} quiz {'yazılacaqdı' if dry else 'yazıldı'}, {len(errors)} səhv")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
