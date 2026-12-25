"""Saxta Junto layihəsi üzərində tam yol: git feed -> sync -> verilənlər bazası.

    python3 quiz-server/tests/test_import.py    (Django 5+ lazımdır)

seed_explore.build burada sadələşdirilmiş surətdir, real backend deyil.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parent.parent
FILES = {
    "config/__init__.py": "",
    "config/settings.py": """
import os
SECRET_KEY = "x"
INSTALLED_APPS = ["django.contrib.contenttypes", "accounts", "quizzes"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": os.path.join(os.path.dirname(__file__), "db")}}
USE_TZ = True
""",
    "accounts/__init__.py": "",
    "accounts/models.py": """
from django.db import models
class User(models.Model):
    email = models.CharField(max_length=99)
    is_superuser = models.BooleanField(default=False)
""",
    "quizzes/__init__.py": "",
    "quizzes/models.py": """
from django.db import models
class Quiz(models.Model):
    id = models.UUIDField(primary_key=True)
    owner = models.ForeignKey("accounts.User", models.CASCADE)
    title = models.TextField()
    level = models.TextField()
    sec_per_q = models.IntegerField()
    questions = models.JSONField()
    share_status = models.TextField()
    play_count = models.IntegerField(default=0)
""",
    "quizzes/explore.py": """
TF_BY_LANG = {k: ["+", "-"] for k in ("az", "en", "fr", "ru", "de", "tr")}
QUIZZES = [{"title": t, "level": t} for t in ("asan", "orta", "çətin", "ekstrem")]
""",
    "quizzes/management/__init__.py": "",
    "quizzes/management/commands/__init__.py": "",
    "quizzes/management/commands/seed_explore.py": """
import uuid
NS = uuid.UUID("6f1c2b8e-5a0d-4e7b-9a43-2f8d1c0e7b51")
def build(d):
    return {"title": d["title"], "level": d["level"], "sec_per_q": d["sec_per_q"], "questions": d["questions"], "share_status": "approved"}
""",
}


def day(date):
    return [
        {"title": f"{date} {lang} {level}", "language": lang, "level": level, "sec_per_q": 30,
         "questions": [["2+2?", "4", "3", "5", "6"], ["Yer yumrudur", True], ["Paytaxt?", ["Bakı"]]]}
        for lang in ("az", "en", "fr", "ru", "de", "tr") for level in ("asan", "orta", "çətin")
    ]


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.app, self.origin, self.state = (self.tmp / n for n in ("app", "origin", "state"))
        for name, body in FILES.items():
            (self.app / name).parent.mkdir(parents=True, exist_ok=True)
            (self.app / name).write_text(body)
        self.state.mkdir()
        (self.app / ".venv/bin").mkdir(parents=True)
        py = self.app / ".venv/bin/python"
        py.write_text(f'#!/bin/sh\nexec {sys.executable} "$@"\n')
        py.chmod(0o755)
        self.dj("from django.db import connection as c\nfrom quizzes.models import Quiz\nfrom accounts.models import User\n"
                "with c.schema_editor() as s:\n s.create_model(User); s.create_model(Quiz)\n"
                "User.objects.create(email='x'); User.objects.create(email='admin', is_superuser=True)")
        subprocess.run(["git", "init", "-q", "-b", "feed", self.origin], check=True)
        self.push("2026-12-26", day("2026-12-26"))

    def dj(self, code):
        head = "import django; django.setup()\n"
        env = {**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings"}
        return subprocess.run([sys.executable, "-c", head + code], cwd=self.app, env=env, check=True, capture_output=True, text=True).stdout

    def q(self, expr):
        return json.loads(self.dj(f"import json\nfrom quizzes.models import Quiz\nprint(json.dumps({expr}))"))

    def push(self, date, rows):
        path = self.origin / "quiz-feed" / f"{date}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(rows, ensure_ascii=False))
        git = ["git", "-C", self.origin, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "x"], check=True)

    def sync(self):
        script = (SERVER / "sync.sh").read_text().replace("/opt/junto-quiz", str(SERVER))
        env = {**os.environ, "STATE_DIRECTORY": str(self.state), "JUNTO_APP": str(self.app),
               "QUIZ_REPO": str(self.origin), "QUIZ_BRANCH": "feed", "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)

    def test_daily_flow(self):
        r = self.sync()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.q("Quiz.objects.filter(share_status='approved', owner__email='admin').count()"), 18)

        # təkrar işləmə heç nə yazmır; adminin sildiyi quiz geri qayıtmır
        self.dj("from quizzes.models import Quiz\nQuiz.objects.filter(title__contains='fr orta').delete()")
        self.assertIn("0 quiz yazıldı", self.sync().stdout)
        self.assertEqual(self.q("Quiz.objects.count()"), 17)

        # ertəsi gün 18 yenisi gəlir; düzəliş isə həmin quizi yeniləyir, oyun sayı qalır
        self.dj("from quizzes.models import Quiz\nQuiz.objects.update(play_count=5)")
        fixed = day("2026-12-26")
        fixed[0]["title"] = "Yeni ad"
        self.push("2026-12-26", fixed)
        self.push("2026-12-27", day("2026-12-27"))
        self.assertIn("19 quiz yazıldı", self.sync().stdout)
        self.assertEqual(self.q("Quiz.objects.count()"), 35)
        self.assertEqual(self.q("Quiz.objects.get(title='Yeni ad').play_count"), 5)

    def test_bad_quiz_is_skipped_and_reported(self):
        rows = day("2026-12-27")
        rows[0]["questions"][0] = ["2+2?", "4", "4", "5", "6"]
        rows[1]["title"] = "orta"  # hazır quizin başlığı
        rows[2]["title"] = "2026-12-26 az asan"  # əvvəlki günün başlığı
        self.push("2026-12-27", rows)
        r = self.sync()
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stderr.count("SƏHV"), 3, r.stderr)
        self.assertEqual(self.q("Quiz.objects.count()"), 18 + 15)


if __name__ == "__main__":
    unittest.main()
