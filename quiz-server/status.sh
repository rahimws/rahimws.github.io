#!/usr/bin/env bash
# VPS-də root kimi: quiz axınının vəziyyəti. Heç nəyi dəyişmir.
echo "taymer: $(systemctl is-active junto-quiz.timer 2>&1), son nəticə: $(systemctl show junto-quiz.service -p Result --value 2>&1)"
echo "klon: $([ -d /root/junto-quiz ] && echo var || echo yoxdur), skript: $([ -f /opt/junto-quiz/import_quizzes.py ] && echo var || echo yoxdur), backend explore: $([ -d /opt/junto/quizzes/explore ] && echo var || echo yoxdur)"
echo "yazılmış quiz qeydi: $(grep -c '|' /var/lib/junto-quiz/imported.json 2>/dev/null || true)"
cd /opt/junto && runuser -u junto -- .venv/bin/python - <<'PY' 2>&1 | tail -4
import os, sys
sys.path.insert(0, "/opt/junto")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.conf import settings
from quizzes.models import Quiz
print("baza:", settings.DATABASES["default"]["NAME"])
print("təsdiqli quiz:", Quiz.objects.filter(share_status="approved").count(), "| ümumi:", Quiz.objects.count())
PY
echo "--- son qeydlər:"
journalctl -u junto-quiz.service -n 12 --no-pager -o cat 2>&1 | cut -c1-200
