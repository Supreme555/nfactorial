# Запрос к Wikidata по IMDb id: год (P577), длительность (P2047),
# страны (P495), язык оригинала (P364), жанры (P136), название на русском

import json
import urllib.parse
import urllib.request

ENDPOINT = "https://query.wikidata.org/sparql"
QUERY = """
SELECT ?imdb ?film ?ru ?date ?dur ?unit ?country ?lang ?genre WHERE {
  VALUES ?imdb { %s }
  ?film wdt:P345 ?imdb.
  OPTIONAL { ?film rdfs:label ?ru FILTER(LANG(?ru) = "ru") }
  OPTIONAL { ?film wdt:P577 ?date }
  OPTIONAL { ?film p:P2047/psv:P2047 [wikibase:quantityAmount ?dur;
                                      wikibase:quantityUnit ?unit] }
  OPTIONAL { ?film wdt:P495/rdfs:label ?country FILTER(LANG(?country) = "ru") }
  OPTIONAL { ?film wdt:P364/rdfs:label ?lang FILTER(LANG(?lang) = "ru") }
  OPTIONAL { ?film wdt:P136/rdfs:label ?genre FILTER(LANG(?genre) = "ru") }
}
"""
MINUTE = "http://www.wikidata.org/entity/Q7727"
HOUR = "http://www.wikidata.org/entity/Q25235"


def value(row, key):
    return row.get(key, {}).get("value")


def fetch(imdb_ids):
    values = " ".join(f'"{i}"' for i in imdb_ids)
    data = urllib.parse.urlencode({"query": QUERY % values}).encode()
    request = urllib.request.Request(ENDPOINT, data=data, headers={
        "Accept": "application/sparql-results+json",
        "User-Agent": "kino-catalog/0.1"})
    with urllib.request.urlopen(request, timeout=120) as answer:
        rows = json.load(answer)["results"]["bindings"]
    films = {}
    for row in rows:
        film = films.setdefault(value(row, "imdb"), {
            "qid": value(row, "film").rsplit("/", 1)[-1], "title": value(row, "ru"),
            "years": set(), "minutes": set(), "countries": set(),
            "languages": set(), "genres": set()})
        if value(row, "date"):
            film["years"].add(int(value(row, "date")[:4]))
        if value(row, "dur"):
            amount = float(value(row, "dur"))
            if value(row, "unit") == HOUR:
                amount *= 60
            if value(row, "unit") in (MINUTE, HOUR):
                film["minutes"].add(round(amount))
        for key, field in [("country", "countries"), ("lang", "languages"),
                           ("genre", "genres")]:
            if value(row, key):
                film[field].add(value(row, key))
    return films
