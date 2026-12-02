# stevil

A slightly evil AI assistant

Stevil listens through your microphone, figures out what you want with
[spaCy](https://spacy.io/), and answers out loud with espeak. He's helpful.
Mostly. He'll tell you the time, set timers, do simple math (he's honest
most of the time), flip coins, roll dice, tell jokes, and remember things
so he can bring them up later.

## dependencies

- python3
- pip3

Note: On Mac (and maybe linux?) Homebrew may be required

### linux dependencies

- python3-pyaudio
- espeak

On Debian/Ubuntu:

```
sudo apt install python3-pyaudio portaudio19-dev espeak
```

On Mac:

```
brew install portaudio espeak
```

### python dependencies

To install python dependencies, you can run:

```
pip3 install -r requirements.txt
```

Then install the language model with:

```
python3 -m spacy download en_core_web_sm
```

## usage

To start stevil, run:

```
python3 stevil.py
```

Make sure you are in a reasonably quiet environment for the best results.

Voice recognition uses Google's free web speech API by default, so it needs
an internet connection. Use `--offline` for CMU Sphinx instead
(`pip3 install pocketsphinx`; less accurate).

### options

| flag | what it does |
| --- | --- |
| `--text` | type commands instead of speaking them |
| `--mute` | print replies instead of saying them out loud |
| `--wake-word` | only respond when you start with "Stevil, ..." |
| `--offline` | use offline speech recognition (pocketsphinx) |
| `--evilness N` | 0.0 (saintly) to 1.0 (insufferable), default 0.3 |

### things to say

- "What time is it?" / "What's the date today?"
- "Set a timer for 2 minutes and 30 seconds"
- "What is seven times six?"
- "My name is Alice"
- "Remember that my keys are in the fridge" / "What do you remember?"
- "Tell me a joke" / "Flip a coin" / "Roll a die"
- "Help"
- "Goodbye"

## tests

```
pip3 install pytest
python3 -m pytest tests
```

The tests use text mode and don't need a microphone or speakers.

## license

MIT
