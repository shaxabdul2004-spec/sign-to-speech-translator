"""Fast checks of the Python side: the shared model file, the J/Z rules and the word list."""
import csv
import json
import os
import re
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import evaluate_motion  # noqa: E402  (fake J/Z movements for the self-test)
import motion  # noqa: E402
import signmodel  # noqa: E402


@pytest.fixture(scope="module")
def net():
    return signmodel.load()


def test_model_file_shape(net):
    assert net["features"] == "xy"
    assert len(net["letters"]) == 24 and "J" not in net["letters"] and "Z" not in net["letters"]
    (w1, b1), (w2, b2) = net["arrays"]
    assert w1.shape == (42, signmodel.HIDDEN) and b1.shape == (signmodel.HIDDEN,)
    assert w2.shape == (signmodel.HIDDEN, 24) and b2.shape == (24,)


def test_model_reads_recorded_letters(net):
    rows = list(csv.reader(open(os.path.join(ROOT, "data.csv"))))[::97]
    right = 0
    for r in rows:
        chances = signmodel.predict_proba(net, np.array(r[1:], float).reshape(21, 3))
        assert abs(chances.sum() - 1) < 1e-9
        right += net["letters"][chances.argmax()] == r[0]
    assert right / len(rows) > 0.95  # these samples were in the training data, so nearly all must be right


def test_mirrored_hand_reads_the_same(net):
    rows = list(csv.reader(open(os.path.join(ROOT, "data.csv"))))[::211]
    same = 0
    for r in rows:
        hand = np.array(r[1:], float).reshape(21, 3)
        same += signmodel.predict_proba(net, hand).argmax() == signmodel.predict_proba(net, signmodel.mirror(hand)).argmax()
    assert same / len(rows) > 0.9


def test_normalize_ignores_position_and_size():
    hand = np.random.default_rng(1).random((21, 2))
    moved = hand * 0.5 + [0.2, 0.1]
    assert np.allclose(signmodel.normalize_xy(hand), signmodel.normalize_xy(moved))


@pytest.mark.parametrize("letter", ["J", "Z"])
def test_movement_letters_are_caught(letter):
    for scale in (1.0, 0.8):
        assert motion.detect(evaluate_motion.fake_try(letter, scale=scale)["frames"]) == letter


def test_still_hands_are_not_movement_letters():
    for shape in ("index", "pinky", None):
        frames = [{"t": i * 33, "pts": evaluate_motion.fake_hand(shape)} for i in range(90)]
        assert motion.detect(frames) is None


def test_word_list():
    text = open(os.path.join(ROOT, "docs", "words.js"), encoding="utf-8").read()
    words = json.loads(re.search(r"window\.WORDS = (\".*\")\.split", text).group(1)).split(" ")
    assert len(words) == 8000 and len(set(words)) == 8000
    assert all(w.isalpha() and w.isupper() for w in words)
    assert {"HELLO", "HELP", "THANK", "YOU", "PLEASE"} <= set(words)
    assert not {"FUCK", "SHIT", "BITCH"} & set(words)
