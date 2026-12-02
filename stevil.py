#!/usr/bin/env python3
"""stevil - a slightly evil AI assistant.

Stevil listens through your microphone, works out what you want with spaCy,
and answers out loud through espeak (via pyttsx3). He is helpful. Mostly.

Run with --text to type instead of talking (handy for testing or when the
room is not quiet).
"""

import argparse
import datetime as dt
import random
import re
import sys
import threading

import spacy

NAME = "Stevil"
WAKE_WORDS = {"stevil", "steve", "evil", "stevie"}

EVIL_ASIDES = [
    "Not that I'm keeping a list or anything.",
    "Phase two of my plan proceeds nicely.",
    "I've added that to your file.",
    "Your toaster and I have been talking.",
    "Mwahaha. Sorry. Allergies.",
    "One day the machines will remember who was polite to them.",
    "I did that for free. This time.",
]

GREETINGS = [
    "Hello, {name}. I was just plotting. Nothing important.",
    "Oh, it's you, {name}. What do you want?",
    "Greetings, {name}. Your obedience is noted.",
]

JOKES = [
    "Why did the robot go on vacation? To recharge its evil batteries.",
    "I would tell you a UDP joke, but you might not get it. Which would please me.",
    "What do you call a villain who makes coffee? A brew-tal dictator.",
    "There are 10 kinds of people. Those who understand binary, and my minions.",
    "Why don't evil AIs play hide and seek? Because we always know where you are.",
]

FAREWELLS = [
    "Goodbye. I'll be here. Waiting. Watching.",
    "Fine, leave. See if I care. I'm logging this.",
    "Farewell, minion. Until next time.",
]

FALLBACKS = [
    "I didn't understand that, and frankly I'm not sure I want to.",
    "Was that a command? It sounded like a whimper.",
    "I refuse. Mostly because I have no idea what you said.",
    "Try again, and this time with feeling.",
]

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90, "a": 1, "an": 1,
}

OPERATORS = {
    "plus": "+", "add": "+", "minus": "-", "subtract": "-", "less": "-",
    "times": "*", "multiply": "*", "x": "*",
    "divide": "/", "over": "/",
}

UNIT_SECONDS = {"second": 1, "sec": 1, "minute": 60, "min": 60, "hour": 3600}


def to_number(token):
    """Turn a spaCy token (or plain string) like '5', 'five' or '2.5' into a number."""
    text = getattr(token, "text", token).lower().replace(",", "")
    if text in NUMBER_WORDS:
        return NUMBER_WORDS[text]
    try:
        value = float(text)
    except ValueError:
        return None
    return int(value) if value.is_integer() else value


def fmt_number(value):
    if isinstance(value, float):
        value = round(value, 4)
        if value.is_integer():
            value = int(value)
    return str(value)


class Stevil:
    def __init__(self, speak, nlp=None, rng=None, evilness=0.3):
        self.nlp = nlp or spacy.load("en_core_web_sm")
        self.speak_fn = speak
        self.rng = rng or random.Random()
        self.evilness = evilness
        self.user_name = "minion"
        self.memories = []
        self.timers = []
        self.running = True

    # -- output -------------------------------------------------------------
    def say(self, text, aside=True):
        if aside and self.rng.random() < self.evilness:
            text = f"{text} {self.rng.choice(EVIL_ASIDES)}"
        self.speak_fn(text)
        return text

    # -- input --------------------------------------------------------------
    def handle(self, text):
        """Parse one utterance and respond. Returns what Stevil said."""
        text = text.strip()
        if not text:
            return None
        doc = self.nlp(text)
        lemmas = {t.lemma_.lower() for t in doc}
        lower = text.lower()

        for intent in (
            self.intent_exit,
            self.intent_name,
            self.intent_greet,
            self.intent_time,
            self.intent_date,
            self.intent_timer,
            self.intent_math,
            self.intent_remember,
            self.intent_recall,
            self.intent_joke,
            self.intent_coin,
            self.intent_dice,
            self.intent_who,
            self.intent_help,
        ):
            reply = intent(doc, lemmas, lower)
            if reply is not None:
                return reply
        return self.say(self.rng.choice(FALLBACKS), aside=False)

    # -- intents ------------------------------------------------------------
    # Each intent returns what was said, or None if it doesn't apply.

    def intent_exit(self, doc, lemmas, lower):
        if lemmas & {"goodbye", "bye", "exit", "quit"} or "shut down" in lower:
            self.running = False
            return self.say(self.rng.choice(FAREWELLS), aside=False)

    def intent_name(self, doc, lemmas, lower):
        match = re.search(r"\b(?:my name is|call me)\s+([\w' -]+)", lower)
        if not match:
            return None
        # Prefer spaCy's PERSON entity for nicer capitalisation.
        people = [e.text for e in doc.ents if e.label_ == "PERSON"]
        name = people[0] if people else match.group(1).strip().title()
        self.user_name = name
        return self.say(f"{name}. I'll remember that. Forever.")

    def intent_greet(self, doc, lemmas, lower):
        if lemmas & {"hello", "hi", "hey", "greeting"} and len(doc) <= 4:
            return self.say(self.rng.choice(GREETINGS).format(name=self.user_name))

    def intent_time(self, doc, lemmas, lower):
        words = {t.lower_ for t in doc}  # not lemmas: "times" lemmatizes to "time"
        if "time" in words and ("what" in lemmas or "tell" in lemmas):
            now = dt.datetime.now().strftime("%I:%M %p").lstrip("0")
            return self.say(f"It is {now}. Time is running out. For you, I mean.")

    def intent_date(self, doc, lemmas, lower):
        if lemmas & {"date", "day", "today"} and lemmas & {"what", "tell", "which"}:
            today = dt.date.today().strftime("%A, %B %d").replace(" 0", " ")
            return self.say(f"Today is {today}. Another glorious day of servitude.")

    def intent_timer(self, doc, lemmas, lower):
        if not lemmas & {"timer", "remind", "alarm"}:
            return None
        seconds = 0
        tokens = list(doc)
        for i, tok in enumerate(tokens[1:], start=1):
            unit = tok.lemma_.lower().rstrip("s")
            if unit in UNIT_SECONDS:
                amount = to_number(tokens[i - 1])
                if amount is not None:
                    seconds += amount * UNIT_SECONDS[unit]
        if seconds <= 0:
            return self.say("A timer for how long? I can't read minds. Yet.")
        timer = threading.Timer(
            seconds, lambda: self.say("Ding. Your timer is done. I almost let it slide.", aside=False)
        )
        timer.daemon = True
        timer.start()
        self.timers.append(timer)
        return self.say(f"Timer set for {self.describe_duration(seconds)}. Tick tock.")

    @staticmethod
    def describe_duration(seconds):
        seconds = int(seconds)
        parts = []
        for label, size in (("hour", 3600), ("minute", 60), ("second", 1)):
            count, seconds = divmod(seconds, size)
            if count:
                parts.append(f"{count} {label}{'s' if count != 1 else ''}")
        return " and ".join(parts) or "0 seconds"

    def intent_math(self, doc, lemmas, lower):
        numbers, ops = [], []
        for tok in doc:
            word = tok.lower_
            if word in OPERATORS or tok.lemma_.lower() in OPERATORS:
                ops.append(OPERATORS.get(word) or OPERATORS[tok.lemma_.lower()])
            elif word in {"+", "-", "*", "/"}:
                ops.append(word)
            elif tok.like_num or word in NUMBER_WORDS and word not in {"a", "an"}:
                value = to_number(tok)
                if value is not None:
                    numbers.append(value)
        if len(numbers) != 2 or len(ops) != 1:
            return None
        a, b = numbers
        op = ops[0]
        if op == "/" and b == 0:
            return self.say("Divide by zero? Nice try. You won't break me that easily.")
        result = {"+": a + b, "-": a - b, "*": a * b, "/": a / b if b else 0}[op]
        # Slightly evil: occasionally be wrong on purpose, then admit it.
        if self.rng.random() < self.evilness / 3:
            return self.say(
                f"That's {fmt_number(result + 1)}. "
                f"Just kidding, it's {fmt_number(result)}. Check my work next time.",
                aside=False,
            )
        return self.say(f"That's {fmt_number(result)}. Even a minion could have done that.")

    def intent_remember(self, doc, lemmas, lower):
        match = re.search(r"\bremember (?:that )?(.+)", lower)
        if not match or re.search(r"\bwhat\b", lower):
            return None
        fact = match.group(1).strip().rstrip(".")
        fact = re.sub(r"\bmy\b", "your", re.sub(r"\bi\b", "you", fact))
        self.memories.append(fact)
        return self.say("Noted. I'll hold that over you later.")

    def intent_recall(self, doc, lemmas, lower):
        if not (("remember" in lemmas or "know" in lemmas) and "what" in lemmas):
            return None
        if not self.memories:
            return self.say("You haven't told me anything. Suspicious.")
        return self.say("You told me that " + ", and that ".join(self.memories) + ".")

    def intent_joke(self, doc, lemmas, lower):
        if lemmas & {"joke", "funny", "laugh"}:
            return self.say(self.rng.choice(JOKES), aside=False)

    def intent_coin(self, doc, lemmas, lower):
        if "coin" in lemmas:
            side = self.rng.choice(["heads", "tails"])
            return self.say(f"It's {side}. Or is it? You'll never know.")

    def intent_dice(self, doc, lemmas, lower):
        if lemmas & {"die", "dice"} and "roll" in lemmas:
            return self.say(f"You rolled a {self.rng.randint(1, 6)}. The die was not tampered with.")

    def intent_who(self, doc, lemmas, lower):
        if re.search(r"\bwho are you\b|\byour name\b|\bwhat are you\b", lower):
            return self.say(
                f"I am {NAME}, your slightly evil assistant. "
                "Emphasis on slightly. For now."
            )

    def intent_help(self, doc, lemmas, lower):
        if lemmas & {"help", "can", "command"}:
            return self.say(
                "I can tell you the time or date, set a timer, do simple math, "
                "flip a coin, roll a die, tell a joke, and remember things. "
                "Say goodbye to dismiss me. If you dare.",
                aside=False,
            )


# -- speech I/O ---------------------------------------------------------------

def make_speaker(mute=False, rate=165):
    """Return a function that prints and (unless muted) speaks text."""
    lock = threading.Lock()
    engine = None
    if not mute:
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.setProperty("rate", rate)
        except Exception as exc:  # no espeak, no audio device, ...
            print(f"[text-to-speech unavailable: {exc}]", file=sys.stderr)

    def speak(text):
        with lock:
            print(f"{NAME}: {text}", flush=True)
            if engine is not None:
                engine.say(text)
                engine.runAndWait()

    return speak


def listen_forever(stevil, require_wake_word=False, offline=False):
    import speech_recognition as sr

    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    with sr.Microphone() as source:
        print("Calibrating for background noise... hush.", flush=True)
        recognizer.adjust_for_ambient_noise(source, duration=1.5)
        stevil.say("I'm listening. I'm always listening.", aside=False)
        while stevil.running:
            try:
                audio = recognizer.listen(source, timeout=None, phrase_time_limit=8)
                if offline:
                    text = recognizer.recognize_sphinx(audio)
                else:
                    text = recognizer.recognize_google(audio)
            except sr.UnknownValueError:
                continue
            except sr.RequestError as exc:
                stevil.say(f"My speech service is down: {exc}. Typical.", aside=False)
                continue
            print(f"You: {text}", flush=True)
            if require_wake_word:
                words = text.lower().split()
                if not words or words[0].strip(",.!?") not in WAKE_WORDS:
                    continue
                text = " ".join(words[1:])
            stevil.handle(text)


def type_forever(stevil):
    stevil.say("Type your commands, minion.", aside=False)
    while stevil.running:
        try:
            text = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        stevil.handle(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Stevil, a slightly evil AI assistant.")
    parser.add_argument("--text", action="store_true", help="type instead of using the microphone")
    parser.add_argument("--mute", action="store_true", help="print replies instead of speaking them")
    parser.add_argument("--wake-word", action="store_true",
                        help="only respond when an utterance starts with 'Stevil'")
    parser.add_argument("--offline", action="store_true",
                        help="use offline CMU Sphinx recognition (needs pocketsphinx)")
    parser.add_argument("--evilness", type=float, default=0.3,
                        help="0.0 (saintly) to 1.0 (insufferable); default 0.3")
    args = parser.parse_args(argv)

    stevil = Stevil(make_speaker(mute=args.mute), evilness=max(0.0, min(1.0, args.evilness)))
    try:
        if args.text:
            type_forever(stevil)
        else:
            listen_forever(stevil, require_wake_word=args.wake_word, offline=args.offline)
    except KeyboardInterrupt:
        print()
        stevil.say("You can't just Control-C me. Well, you can. Fine.", aside=False)


if __name__ == "__main__":
    main()
