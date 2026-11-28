# Сборка films.json: uv run python tools/build_films.py
# Факты из Wikidata, описания из descriptions.json,
# kz-01..kz-05 из films_kz_example.json без изменений.

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from wikidata import fetch

ROOT = Path(__file__).resolve().parent.parent

# (id в каталоге, IMDb id)
FILMS = [
    ("f-01", "tt0816692"), ("f-02", "tt0111161"), ("f-03", "tt0068646"),
    ("f-04", "tt0110912"), ("f-05", "tt0109830"), ("f-06", "tt1375666"),
    ("f-07", "tt0133093"), ("f-08", "tt0245429"), ("f-09", "tt0088763"),
    ("f-10", "tt1675434"), ("f-11", "tt0211915"), ("f-12", "tt6751668"),
    ("f-13", "tt3783958"), ("f-14", "tt0120338"), ("f-15", "tt0110357"),
    ("f-16", "tt0114709"), ("f-17", "tt1049413"), ("f-18", "tt0910970"),
    ("f-19", "tt2380307"), ("f-20", "tt0118767"), ("f-21", "tt0079579"),
    ("f-22", "tt0070233"), ("f-23", "tt0073179"), ("f-24", "tt0172495"),
    ("f-25", "tt0468569"), ("f-26", "tt0114369"), ("f-27", "tt0102926"),
    ("f-28", "tt0081505"), ("f-29", "tt2543164"), ("f-30", "tt3659388"),
    ("f-31", "tt0107048"), ("f-32", "tt0099785"), ("f-33", "tt4468740"),
    ("f-34", "tt2582802"), ("f-35", "tt0119217"), ("f-36", "tt0120382"),
    ("f-37", "tt0108052"), ("f-38", "tt0120815"), ("f-39", "tt6966692"),
    ("f-40", "tt1028532"), ("f-41", "tt0060196"), ("f-42", "tt8946378"),
    ("f-43", "tt0096283"), ("f-44", "tt2948356"), ("f-45", "tt0414387"),
    ("f-46", "tt5052448"),
    ("kz-06", "tt0374089"), ("kz-07", "tt0436854"), ("kz-08", "tt4564526"),
    ("kz-09", "tt4470016"), ("kz-10", "tt6851214"), ("kz-11", "tt8269378"),
    ("kz-12", "tt0416044"),
]

# мультфильм в Wikidata это тип (P31), а не жанр, поэтому вручную
ANIMATED = {"tt0245429", "tt0110357", "tt0114709", "tt1049413", "tt0910970",
            "tt2380307", "tt0096283", "tt2948356"}

# у этих фильмов в Wikidata нет жанров
GENRES_MANUAL = {"tt4470016": ["драма", "исторический", "военный"],
                 "tt4564526": ["драма", "исторический", "биография"]}

# кусок названия жанра в Wikidata -> жанр в каталоге
GENRE_RULES = [
    ("мелодрам", "мелодрама"), ("романтическ", "мелодрама"),
    ("драм", "драма"),
    ("комеди", "комедия"), ("трагикомедия", "комедия"),
    ("чёрный юмор", "комедия"),
    ("боевик", "боевик"), ("экшн", "боевик"),
    ("триллер", "триллер"),
    ("ужас", "ужасы"),
    ("научно-фантаст", "фантастика"), ("кинофантастика", "фантастика"),
    ("антиутоп", "фантастика"), ("киберпанк", "фантастика"),
    ("фэнтез", "фэнтези"), ("сказка", "фэнтези"),
    ("приключен", "приключения"),
    ("криминал", "криминал"), ("гангстер", "криминал"),
    ("детектив", "детектив"), ("фильм-тайна", "детектив"),
    ("военн", "военный"),
    ("историч", "исторический"), ("пеплум", "исторический"),
    ("биограф", "биография"),
    ("семейн", "семейный"), ("детский", "семейный"),
    ("музыкальн", "музыкальный"), ("танцевальн", "музыкальный"),
    ("вестерн", "вестерн"),
]
GENRE_ORDER = ["мультфильм", "драма", "комедия", "мелодрама", "боевик",
               "триллер", "ужасы", "фантастика", "фэнтези", "приключения",
               "криминал", "детектив", "военный", "исторический", "биография",
               "семейный", "музыкальный", "вестерн"]
LANGUAGES = {"путунхуа": "китайский", "севернокитайский": "китайский"}


def genres(imdb, raw):
    if imdb in GENRES_MANUAL:
        return GENRES_MANUAL[imdb]
    found = {target for label in raw for part, target in GENRE_RULES
             if part in label.lower()}
    if imdb in ANIMATED:
        found |= {"мультфильм", "семейный"}
    return [g for g in GENRE_ORDER if g in found]


def language(label):
    word = re.sub(r"\s+язык$", "", label)
    return LANGUAGES.get(word, word)


def build():
    data = fetch([imdb for _, imdb in FILMS])
    descriptions = json.loads((ROOT / "tools" / "descriptions.json")
                              .read_text(encoding="utf-8"))
    films = json.loads((ROOT / "films_kz_example.json")
                       .read_text(encoding="utf-8"))
    for film_id, imdb in FILMS:
        item = data.get(imdb)
        if item is None or not item["years"] or not item["minutes"]:
            raise SystemExit(f"{film_id} {imdb}: нет данных в Wikidata")
        films.append({
            "id": film_id,
            "title": item["title"],
            "year": min(item["years"]),          # первая дата выхода
            "minutes": max(item["minutes"]),     # если версий несколько, берём полную
            "genres": genres(imdb, item["genres"]),
            "countries": sorted(item["countries"]),
            "languages": sorted({language(x) for x in item["languages"]}),
            "description": descriptions[imdb],
            "source": f"https://www.wikidata.org/wiki/{item['qid']}",
            "imdb": f"https://www.imdb.com/title/{imdb}/",
        })
    films.sort(key=lambda f: (f["id"].split("-")[0] != "f", f["id"]))
    return films


if __name__ == "__main__":
    films = build()
    (ROOT / "films.json").write_text(
        json.dumps(films, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    kz = sum("Казахстан" in f["countries"] for f in films)
    print(f"films.json: {len(films)} фильмов, казахстанских {kz}")
