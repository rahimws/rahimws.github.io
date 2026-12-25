#!/usr/bin/env bash
# VPS-də root kimi bir dəfə: bash quiz-server/install.sh   (təkrar işlətmək təhlükəsizdir)
set -euo pipefail
umask 022
SRC="$(cd "$(dirname "$0")" && pwd)"
[ "$(id -u)" = 0 ] || { echo "root lazımdır"; exit 1; }
[ -d /opt/junto/quizzes/explore ] || { echo "Backend köhnədir: əvvəl quizzes/explore/ olan versiyanı quraşdır"; exit 1; }

install -d /opt/junto-quiz
install -m 644 "$SRC"/quizfeed.py "$SRC"/import_quizzes.py "$SRC"/sync.sh /opt/junto-quiz/
install -m 644 "$SRC"/junto-quiz.service "$SRC"/junto-quiz.timer /etc/systemd/system/
if [ ! -f /etc/junto-quiz.env ]; then
  cat > /etc/junto-quiz.env <<ENV
QUIZ_REPO=https://github.com/rahimws/rahimws.github.io.git
QUIZ_BRANCH=claude/quirky-rubin-t70wfg
# boş qalsa: mövcud hazır quizlərin sahibi
QUIZ_OWNER_EMAIL=
ENV
fi
systemctl daemon-reload
systemctl enable --now junto-quiz.timer
if systemctl start junto-quiz.service; then echo "HAZIRDIR"; else echo "İLK YOXLAMA ALINMADI"; fi
journalctl -u junto-quiz.service -n 30 --no-pager -o cat
