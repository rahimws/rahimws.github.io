#!/usr/bin/env bash
# junto-quiz.service işlədir (junto istifadəçisi). Repo-dan yalnız quiz-feed/*.json oxunur, kod işlədilmir.
set -euo pipefail
STATE="${STATE_DIRECTORY:?}"
REPO="$STATE/repo"
[ -d "$REPO/.git" ] || git init -q "$REPO"
git -C "$REPO" fetch -q --depth 1 "$QUIZ_REPO" "$QUIZ_BRANCH"
git -C "$REPO" -c advice.detachedHead=false checkout -q --force FETCH_HEAD
exec "${JUNTO_APP:-/opt/junto}/.venv/bin/python" /opt/junto-quiz/import_quizzes.py "$REPO/quiz-feed" "$STATE/imported.json" "$@"
