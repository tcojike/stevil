import random
import sys
from pathlib import Path

import pytest
import spacy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stevil import Stevil  # noqa: E402


@pytest.fixture(scope="module")
def nlp():
    return spacy.load("en_core_web_sm")


@pytest.fixture
def stevil(nlp):
    said = []
    bot = Stevil(said.append, nlp=nlp, rng=random.Random(0), evilness=0.0)
    bot.said = said
    return bot


def test_math(stevil):
    assert "12" in stevil.handle("what is 7 plus 5")
    assert "21" in stevil.handle("what is three times seven")
    assert "Nice try" in stevil.handle("what is 4 divided by 0")


def test_name_and_greeting(stevil):
    stevil.handle("my name is Alice")
    assert stevil.user_name == "Alice"
    assert "Alice" in stevil.handle("hello")


def test_remember_and_recall(stevil):
    stevil.handle("remember that my keys are in the fridge")
    assert "your keys are in the fridge" in stevil.handle("what do you remember")


def test_timer(stevil):
    reply = stevil.handle("set a timer for 2 minutes and 30 seconds")
    assert "2 minutes and 30 seconds" in reply
    for t in stevil.timers:
        t.cancel()


def test_time_and_exit(stevil):
    assert "It is" in stevil.handle("what time is it")
    stevil.handle("goodbye")
    assert not stevil.running


def test_fallback(stevil):
    assert stevil.handle("purple monkey dishwasher")
