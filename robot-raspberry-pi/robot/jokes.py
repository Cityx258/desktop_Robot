"""The robot's joke repertoire, for "tell me a joke".

Jokes are dealt like a shuffled deck: none repeats until all of them have been told.
Add your own to JOKES (plain ASCII, short enough to read on the screen).

Test on a computer:
    python -m robot.jokes            # tells 3 jokes
"""

import random

JOKES = [
    "Why did the robot go on vacation? It needed to recharge its batteries.",
    "Why are robots never scared? They have nerves of steel.",
    "What is a robot's favourite snack? Computer chips!",
    "Why was the robot so tired? It had a hard drive.",
    "How does a robot shave? With a laser blade.",
    "Why did the robot cross the road? It was programmed by a chicken.",
    "What do you call a robot that always takes the long way? R2-Detour.",
    "Why did my edge sensor break up with the table? It needed some space.",
    "Why did the robot bring a pencil to the party? To draw a crowd.",
    "Why did the music teacher need a ladder? To reach the high notes.",
    "What has keys but can't open any locks? A piano.",
    "What kind of music do planets like? Neptunes.",
    "How do you throw a party in space? You planet.",
    "What is an astronaut's favourite key? The space bar.",
    "Why was the computer cold? It left its Windows open.",
    "Why did the computer go to the doctor? It caught a virus.",
    "Why did the math book look sad? It had too many problems.",
    "Why can't a bicycle stand up on its own? It's two tired.",
    "What did the ocean say to the beach? Nothing, it just waved.",
    "Why do bees hum? They don't know the words.",
    "What do you call a fish with no eyes? A fsh.",
    "Why don't skeletons fight each other? They don't have the guts.",
    "What do you call a sleeping bull? A bulldozer.",
    "What do you call a dinosaur that snores? A dino-snore.",
    "Why did the scarecrow win an award? He was outstanding in his field.",
    "Why did the cookie go to the doctor? It felt crummy.",
    "What did one wall say to the other wall? Meet you at the corner.",
    "What do you call a bear with no teeth? A gummy bear.",
    "Why did the student eat his homework? The teacher said it was a piece of cake.",
    "What did the left eye say to the right eye? Between you and me, something smells.",
]

_deck = []


def tell():
    """The next joke from the shuffled deck."""
    if not _deck:
        _deck.extend(random.sample(JOKES, len(JOKES)))
    return _deck.pop()


if __name__ == "__main__":
    for _ in range(3):
        print(tell())
