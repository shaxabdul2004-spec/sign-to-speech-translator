"""Fast checks of the Python side: the shared model file, the camera-shape fix, the open dataset, the J/Z rules and the word list."""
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
import import_contributions  # noqa: E402  (camera-shape estimate)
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
        chances = signmodel.predict_proba(net, signmodel.true_shape(np.array(r[1:], float).reshape(21, 3), signmodel.OWNER_ASPECT))
        assert abs(chances.sum() - 1) < 1e-9
        right += net["letters"][chances.argmax()] == r[0]
    assert right / len(rows) > 0.95  # these samples were in the training data, so nearly all must be right


def test_mirrored_hand_reads_the_same(net):
    rows = list(csv.reader(open(os.path.join(ROOT, "data.csv"))))[::211]
    same = 0
    for r in rows:
        hand = signmodel.true_shape(np.array(r[1:], float).reshape(21, 3), signmodel.OWNER_ASPECT)
        same += signmodel.predict_proba(net, hand).argmax() == signmodel.predict_proba(net, signmodel.mirror(hand)).argmax()
    assert same / len(rows) > 0.9


def test_normalize_ignores_position_and_size():
    hand = np.random.default_rng(1).random((21, 2))
    moved = hand * 0.5 + [0.2, 0.1]
    assert np.allclose(signmodel.normalize_xy(hand), signmodel.normalize_xy(moved))


def test_true_shape_is_the_same_in_wide_and_tall_pictures():
    """One hand, filmed by a wide 640 x 480 camera and by a phone held upright (480 x 640), must give the same numbers."""
    pixels = np.random.default_rng(2).random((21, 2)) * 300 + 80  # the hand in pixels
    wide = np.c_[pixels[:, 0] / 640, pixels[:, 1] / 480]
    tall = np.c_[pixels[:, 0] / 480, pixels[:, 1] / 640]
    assert not np.allclose(signmodel.normalize_xy(wide), signmodel.normalize_xy(tall))  # the bug: squashed without the fix
    assert np.allclose(signmodel.normalize_xy(signmodel.true_shape(wide, 640 / 480)),
                       signmodel.normalize_xy(signmodel.true_shape(tall, 480 / 640)))


def test_open_dataset_matches_the_paper_trail():
    people = signmodel.load_people(correct_shape=False)
    info = json.load(open(os.path.join(ROOT, "data", "participants.json")))
    assert set(people) == set(info) and len(people) >= 4
    for name, p in people.items():
        assert len(p["labels"]) == len(p["takes"]) == len(p["hands"])
        assert info[name]["rounds"] and all(r["aspect"] > 0 for r in info[name]["rounds"])
        assert len(p["aspects"]) == len(p["labels"])
        for take in set(p["takes"]):  # every take is one letter
            assert len({L for L, t in zip(p["labels"], p["takes"]) if t == take}) == 1


def test_camera_shape_estimate_finds_the_known_cameras():
    """The bone-length method must recognise the two recordings made with a known 640 x 480 camera."""
    people = signmodel.load_people(correct_shape=False)
    for name in ("P-OWNER", "P-N39D"):
        raw, shape, value = import_contributions.estimate_aspect(people[name]["hands"][::5])
        assert shape == "4:3", (name, raw)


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
