"""Опыт с памятью модели: спрашиваем год и длительность 10 фильмов без каталога
и сравниваем ответы с films.json.

uv run memory.py
"""

import json
import random
import sys

import openai
import pydantic
from pydantic import BaseModel

import kino

N = 10
SEED = 7  # чтобы каждый раз были те же фильмы


class Fact(BaseModel):
    title: str
    year: int
    minutes: int


class Facts(BaseModel):
    films: list[Fact]


def main():
    client, model = kino.make_client()
    films = random.Random(SEED).sample(kino.load_films(), N)
    prompt = ("Для каждого фильма назови год выхода и длительность в минутах. "
              "Отвечай по памяти, в том же порядке, название пиши как в списке.\n")
    prompt += "\n".join("- " + f["title"] for f in films)

    try:
        completion = client.chat.completions.parse(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            response_format=Facts,
            **kino.extra_params(),
        )
    except (openai.OpenAIError, pydantic.ValidationError) as e:
        print("Вызов не удался:", repr(e))
        return 1
    answer = completion.choices[0].message.parsed
    if answer is None:
        print("Модель не вернула ответ по схеме")
        return 1

    print(f"Модель: {model}\n")
    print(f"{'Фильм':<40} {'год кат.':>8} {'модель':>7} {'мин кат.':>9} {'модель':>7}")
    rows = []
    bad_year = bad_min = 0
    for film, fact in zip(films, answer.films):
        year_ok = fact.year == film["year"]
        min_ok = abs(fact.minutes - film["minutes"]) <= 2  # допуск 2 минуты
        bad_year += not year_ok
        bad_min += not min_ok
        rows.append({"id": film["id"], "title": film["title"],
                     "year": film["year"], "model_year": fact.year,
                     "minutes": film["minutes"], "model_minutes": fact.minutes,
                     "year_ok": year_ok, "minutes_ok": min_ok})
        print(f"{film['title'][:40]:<40} {film['year']:>8} "
              f"{fact.year:>6}{'' if year_ok else '!'} {film['minutes']:>9} "
              f"{fact.minutes:>6}{'' if min_ok else '!'}")

    missing = max(N - len(answer.films), 0)
    total = bad_year + bad_min + 2 * missing
    print(f"\nРасхождений: год {bad_year}, длительность {bad_min} "
          f"(допуск ±2 мин), пропущено фильмов {missing}. Всего {total} из {2 * N}.")

    result = {"model": model, "usage": kino.get_usage(completion), "rows": rows,
              "wrong_year": bad_year, "wrong_minutes": bad_min,
              "missing": missing, "total": total}
    with open("memory_result.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
