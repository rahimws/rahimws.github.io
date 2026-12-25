# rahimws.github.io

## Junto: gündəlik quizlər

`quiz-feed/YYYY-MM-DD.json` → VPS-də `junto-quiz.timer` (saatda bir) → Junto-nun Kəşf et bölməsi.

Bir günün faylı quizlərin siyahısıdır:

```json
[
  {
    "title": "Günəş sistemi",
    "language": "az",
    "level": "asan",
    "sec_per_q": 20,
    "questions": [
      ["Ən böyük planet hansıdır?", "Yupiter", "Mars", "Venera", "Saturn"],
      ["Ay planetdir", false],
      ["Bizə ən yaxın ulduz?", ["Günəş"]]
    ]
  }
]
```

- Dil: `az en fr ru de tr`. Səviyyə: `asan orta çətin`. Vaxt: `sec_per_q` (sual başına saniyə) və ya `total_min` (bütün quiz, dəqiqə).
- Sual: düzgün cavab birinci, sonra 3 səhv variant; və ya `true`/`false`; və ya açıq sual üçün `["cavab"]`.
- Kanalın JSON-unu çevir: `python3 quiz-server/convert.py YYYY-MM-DD < kanal.json`
- Göndərməzdən əvvəl yoxla: `python3 quiz-server/quizfeed.py --full`
- Bu repo açıqdır: feed-dəki suallar və cavablar hamıya görünür.

VPS-də bir dəfə quraşdırma (root):

```bash
git clone -b claude/quirky-rubin-t70wfg https://github.com/rahimws/rahimws.github.io.git /root/junto-quiz && bash /root/junto-quiz/quiz-server/install.sh
```

- Nəticəyə bax: `journalctl -u junto-quiz -n 40`. Dərhal yoxla: `systemctl start junto-quiz`. Dayandır: `systemctl disable --now junto-quiz.timer`.
- Branch və ya sahib hesab `/etc/junto-quiz.env` faylında dəyişir.
- Server repo-dan yalnız JSON oxuyur. Skriptlər dəyişsə, `git -C /root/junto-quiz pull` və `install.sh` yenidən işlədilməlidir.
