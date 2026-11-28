"""Сводка по calls.jsonl: исходы, токены, цена.

uv run show.py          - весь журнал
uv run show.py --last   - последний прогон check.py
"""

import json
import sys
from collections import Counter, defaultdict

import kino


def load():
    rows = []
    if kino.LOG_PATH.exists():
        with open(kino.LOG_PATH, encoding="utf-8") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return rows


def summary(rows, title):
    print(f"\n== {title}: {len(rows)} вызовов")
    outcomes = Counter(r.get("outcome") for r in rows)
    print("Исходы:", ", ".join(f"{k} {v}" for k, v in outcomes.most_common()))

    usages = [r["usage"] for r in rows if r.get("usage")]
    n = len(usages) or 1
    t_in = sum(u["prompt_tokens"] for u in usages)
    t_out = sum(u["completion_tokens"] for u in usages)
    t_think = sum(u.get("reasoning_tokens", 0) for u in usages)
    print(f"Токены: вход {t_in}, выход {t_out}, рассуждения {t_think}; "
          f"в среднем на вызов {t_in // n} + {t_out // n} + {t_think // n}")

    usd = sum(r.get("usd") or 0 for r in rows)
    print(f"Цена: всего ${usd:.4f}, на запрос ${usd / max(len(rows), 1):.5f}")

    secs = [r["seconds"] for r in rows if "seconds" in r]
    if secs:
        print(f"Время: в среднем {sum(secs) / len(secs):.1f} с, максимум {max(secs):.1f} с")

    rejected = [i for r in rows for i in r.get("rejected") or []]
    print(f"Отклонённых чужих id: {len(rejected)}" + (f" {rejected}" if rejected else ""))


def main():
    rows = load()
    if not rows:
        print("Журнал пуст")
        return
    if "--last" in sys.argv:
        runs = [r["run"] for r in rows if r.get("run")]
        if runs:
            rows = [r for r in rows if r.get("run") == runs[-1]]
            print("Прогон", runs[-1])
    summary(rows, "Всего")

    by_model = defaultdict(list)
    for r in rows:
        by_model[r.get("model")].append(r)
    if len(by_model) > 1:
        for model, part in by_model.items():
            summary(part, f"Модель {model}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
