"""Songs for "sing": the robot has no speaker, so it dances and sings on its screen
while the web remote (open on the laptop) plays the song's official YouTube video.

Every video here is the official upload (the creator's or the Hatsune Miku channel)
and allows embedding. seconds = the video's length: the robot sings that long, even
if no remote is open.

Test on a computer:
    python -m robot.songs mesmerizer
"""

import random

SONGS = [
    {"title": "Mesmerizer", "by": "32ki (Satsuki)", "youtube": "19y8YTbvri8", "seconds": 157},
    {"title": "World is Mine", "by": "ryo (supercell)", "youtube": "jhl5afLEKdo", "seconds": 177},
    {"title": "Tell Your World", "by": "livetune", "youtube": "PqJNc9KVIZE", "seconds": 272},
    {"title": "Rolling Girl", "by": "wowaka", "youtube": "vnw8zURAxkU", "seconds": 196},
    {"title": "Dune", "by": "Hachi", "youtube": "AS4q9yaWJkI", "seconds": 239},
]

# Other ways speech recognition may write a title.
ALIASES = {
    "Mesmerizer": ("mesmerizer", "mesmeriser", "mesmerize"),
    "World is Mine": ("world is mine",),
    "Tell Your World": ("tell your world",),
    "Rolling Girl": ("rolling girl", "rollin girl", "rolling", "rollin"),
    "Dune": ("dune", "sand planet"),
}

_deck = []


def find(text):
    """The song named in text, or None."""
    text = text.lower()
    for song in SONGS:
        if any(alias in text for alias in ALIASES.get(song["title"], (song["title"].lower(),))):
            return song
    return None


def pick(text=""):
    """The song named in text, else the next one from a shuffled deck (no repeats
    until all have been sung)."""
    song = find(text) if text else None
    if song:
        return song
    if not _deck:
        _deck.extend(random.sample(SONGS, len(SONGS)))
    return _deck.pop()


if __name__ == "__main__":
    import sys

    print(pick(" ".join(sys.argv[1:])))
