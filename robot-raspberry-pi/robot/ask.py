"""Answers to spoken questions, looked up online. Free services, no account or key:

    Wikipedia    "what is a black hole", "who is Marie Curie", "tell me about Mars"
    Open-Meteo   "what's the weather", "what's the weather in Paris"
    (offline)    "what time is it", "what can you do", "tell me a joke" (robot/jokes.py)

Answers are short plain ASCII, so they fit the OLED's font.

Test on a computer (needs internet):
    python -m robot.ask wiki "black hole"
    python -m robot.ask weather Paris
"""

import json
import logging
import re
import time
import unicodedata
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from robot import config, jokes

log = logging.getLogger(__name__)

TIMEOUT = 8                       # s per web request
MAX_ANSWER = 220                  # characters: about 10 screen lines, scrolled
HEADERS = {"User-Agent": "desktop-robot/1.0 (school project)"}   # Wikipedia asks for one

HELP = ("I can: roam, stop, spin, dance, sing, turn the light on/off, "
        "tell you what something is, the weather, the time, and jokes.")

# Open-Meteo weather codes -> a few words.
WEATHER_CODES = {
    0: "clear sky", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy",
    45: "fog", 48: "fog", 51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    56: "freezing drizzle", 57: "freezing drizzle", 61: "light rain", 63: "rain",
    65: "heavy rain", 66: "freezing rain", 67: "freezing rain", 71: "light snow",
    73: "snow", 75: "heavy snow", 77: "snow grains", 80: "rain showers",
    81: "rain showers", 82: "heavy showers", 85: "snow showers", 86: "snow showers",
    95: "thunderstorm", 96: "thunderstorm", 99: "thunderstorm",
}


def _get_json(url):
    with urlopen(Request(url, headers=HEADERS), timeout=TIMEOUT) as r:
        return json.load(r)


# Letters that don't break down into a plain letter + accent.
_LETTERS = str.maketrans({"ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "đ": "d", "Đ": "D",
                          "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE",
                          "–": "-", "—": "-", "’": "'", "“": '"', "”": '"'})


def plain(text):
    """ASCII only (the OLED font has no accents), single spaces."""
    text = unicodedata.normalize("NFKD", text.translate(_LETTERS)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip()


def shorten(text, limit=MAX_ANSWER):
    """Keep whole sentences up to limit characters (at least the first one, cut if needed)."""
    out = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if out and len(out) + 1 + len(sentence) > limit:
            break
        out = f"{out} {sentence}".strip()
    return out if len(out) <= limit else out[:limit - 3].rstrip() + "..."


def wikipedia(query):
    lang = config.SPEECH_LANGUAGE.split("-")[0] or "en"
    api = f"https://{lang}.wikipedia.org"
    found = _get_json(f"{api}/w/api.php?" + urlencode(
        {"action": "query", "list": "search", "srsearch": query, "srlimit": 1, "format": "json"}))
    hits = found.get("query", {}).get("search", [])
    if not hits:
        return f"I found nothing about {query}."
    title = hits[0]["title"]
    summary = _get_json(f"{api}/api/rest_v1/page/summary/{quote(title.replace(' ', '_'))}")
    extract = summary.get("extract") or ""
    return shorten(plain(extract)) or f"{title}: no summary found."


def weather(city=None):
    city = city or config.WEATHER_CITY
    # The geocoder wants a bare name: "quebec city" fails but "quebec" works,
    # so drop words from the end until something is found.
    words = city.split()
    for n in range(len(words), 0, -1):
        places = _get_json("https://geocoding-api.open-meteo.com/v1/search?" +
                           urlencode({"name": " ".join(words[:n]), "count": 1}))
        if places.get("results"):
            break
    else:
        return f"I don't know where {city} is."
    p = places["results"][0]
    now = _get_json("https://api.open-meteo.com/v1/forecast?" + urlencode({
        "latitude": p["latitude"], "longitude": p["longitude"],
        "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
        "timezone": "auto"}))["current"]
    sky = WEATHER_CODES.get(now["weather_code"], "")
    return plain(f"{p['name']}: {now['temperature_2m']:.0f} C, {sky}. "
                 f"Feels like {now['apparent_temperature']:.0f} C, "
                 f"wind {now['wind_speed_10m']:.0f} km/h.")


def answer(kind, query=None):
    """Return the answer text. Raises ConnectionError if the internet can't be reached."""
    if kind == "time":
        return time.strftime("It's %H:%M.")
    if kind == "help":
        return HELP
    if kind == "joke":
        return jokes.tell()
    try:
        if kind == "weather":
            return weather(query)
        if kind == "wiki":
            return wikipedia(query)
    except (OSError, ValueError, KeyError) as e:   # URLError, timeouts, bad JSON
        raise ConnectionError(f"Lookup failed: {e}") from e
    raise ValueError(f"Unknown question kind {kind!r}")


if __name__ == "__main__":
    import sys

    args = sys.argv[1:] or ["wiki", "black hole"]
    print(answer(args[0], " ".join(args[1:]) or None))
