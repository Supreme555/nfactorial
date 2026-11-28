"""Прогон queries.json через pick().

uv run check.py [--runs N] [--model ИМЯ] [--verbose]
"""

import argparse
import contextlib
import io
import json
import sys
import time
from collections import Counter
from datetime import datetime

import kino


def judge(expect, outcome, ids):
    ids = {str(i) for i in ids}
    if expect.get("no_match"):
        return outcome == "no_match"
    if outcome != "ok":
        return False
    must = {str(i) for i in expect.get("must", [])}
    forbid = {str(i) for i in expect.get("forbid", [])}
    return (not must or bool(must & ids)) and not (forbid & ids)


def new_log_rows(offset):
    if not kino.LOG_PATH.exists():
        return []
    with open(kino.LOG_PATH, encoding="utf-8") as f:
        f.seek(offset)
        return [json.loads(line) for line in f if line.strip()]


def run(client, model, queries, films, verbose=False):
    titles = {str(f["id"]): f["title"] for f in films}
    outcomes = Counter()
    rejected = []
    results = []
    for n, item in enumerate(queries, 1):
        offset = kino.LOG_PATH.stat().st_size if kino.LOG_PATH.exists() else 0
        start = time.time()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            outcome, ids = kino.pick(client, model, item["query"], films)
        sec = time.time() - start

        for row in new_log_rows(offset):
            rejected += row.get("rejected") or []
        outcomes[outcome] += 1
        passed = judge(item["expect"], outcome, ids) if item.get("expect") else None
        results.append(passed)

        mark = {True: "PASS", False: "FAIL", None: "    "}[passed]
        print(f"{n:2}. {mark} {outcome:<13} {sec:5.1f} с  {item['query']}")
        if ids:
            print("           → " + "; ".join(titles[str(i)] for i in ids))
        if verbose:
            print(buf.getvalue())
    return outcomes, rejected, results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--model")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    client, model = kino.make_client()
    model = args.model or model
    films = kino.load_films()
    with open("queries.json", encoding="utf-8") as f:
        queries = json.load(f)

    for r in range(args.runs):
        kino.RUN_TAG = f"check-{datetime.now():%Y%m%d-%H%M%S}"
        print(f"\nМодель: {model}, прогон {r + 1}/{args.runs} ({kino.RUN_TAG}), "
              f"запросов {len(queries)}")
        start = time.time()
        outcomes, rejected, results = run(client, model, queries, films, args.verbose)
        judged = [x for x in results if x is not None]
        print(f"\nИсходы: {dict(outcomes)}")
        print(f"Чужих id поймано проверкой: {len(rejected)}" + (f" {rejected}" if rejected else ""))
        print(f"Пройдено: {sum(judged)} из {len(judged)} запросов с ожиданием")
        print(f"Время прогона: {time.time() - start:.0f} с")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
