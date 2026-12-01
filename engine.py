"""The brain of the translator: finds hands, guesses letters, builds words and speaks them.

Both app.py (the friendly app window) and translator.py (the simple OpenCV window) use this.
"""
import pickle
import time
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from features import normalize
from speech import say
from ui import draw_hand, draw_hand_label

VOICES = ["Zira", "David"]
SURE_ENOUGH = 0.7    # how sure the AI must be before a letter counts
HOLD_FRAMES = 15     # frames a sign must be held (about half a second)
LOWER_FRAMES = 8     # frames a hand must be gone before the same letter can repeat
FINISH_FRAMES = 45   # frames with no hands before the word is spoken (about 2 seconds)


def new_slot():
    """Memory for one hand: what it showed, for how long, and what was already added."""
    return {"last": None, "count": 0, "added": None, "missing": 0}


class SignTranslator:
    def __init__(self):
        with open("model.pkl", "rb") as file:
            self.model = pickle.load(file)
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.3,
            min_hand_presence_confidence=0.3,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.letters = [str(letter) for letter in self.model.classes_]
        self.slots = [new_slot(), new_slot()]  # slot 0 = left of the screen, slot 1 = right
        self.voice = VOICES[0]
        self.word = ""
        self.said = ""
        self.history = []        # words spoken so far, newest first
        self.shown = []          # letters visible right now
        self.sure = 0.0
        self.hold = 0.0
        self.status = "Show your hand to the camera"
        self.no_hand_count = 0

    def guess(self, hand):
        """Guess the letter for one hand, as-is and mirrored, so either hand works."""
        numbers = []
        for point in hand:
            numbers += [point.x, point.y, point.z]
        mirrored = numbers.copy()
        mirrored[0::3] = [1 - x for x in numbers[0::3]]
        chances = self.model.predict_proba([normalize(numbers), normalize(mirrored)])
        row = chances.max(axis=1).argmax()
        best = chances[row].argmax()
        return str(self.model.classes_[best]), chances[row][best]

    def assign_hands(self, hands):
        """Decide which hand goes into which slot."""
        if len(hands) == 2:
            left, right = sorted(hands, key=lambda hand: hand[0].x)
            return {0: left, 1: right}
        if len(hands) == 1:
            if self.slots[1]["missing"] == 0 and self.slots[0]["missing"] > 0:
                return {1: hands[0]}  # keep a single hand in the slot it was already in
            if self.slots[0]["missing"] == 0:
                return {0: hands[0]}
            return {0 if hands[0][0].x < 0.5 else 1: hands[0]}
        return {}

    def process(self, frame):
        """Handle one camera frame (BGR, already mirrored). Draws the hands onto it."""
        rgb = frame[:, :, ::-1].copy()
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        hands = self.detector.detect_for_video(image, int(time.monotonic() * 1000)).hand_landmarks
        assigned = self.assign_hands(hands)

        new_letters = []
        self.shown, sure_values, hold_values = [], [0.0], [0.0]
        for number, slot in enumerate(self.slots):
            hand = assigned.get(number)
            letter, sure = None, 0.0
            if hand:
                draw_hand(frame, hand)
                guessed, sure = self.guess(hand)
                if sure > SURE_ENOUGH:
                    letter = guessed
                slot["missing"] = 0
            else:
                slot["missing"] += 1
                if slot["missing"] == LOWER_FRAMES:
                    slot["added"] = None

            if letter == slot["last"]:
                slot["count"] += 1
            else:
                slot["count"] = 0
                slot["last"] = letter
            if letter and slot["count"] == HOLD_FRAMES and letter != slot["added"]:
                slot["added"] = letter
                new_letters.append(letter)

            hold = 1.0 if letter and letter == slot["added"] else (slot["count"] / HOLD_FRAMES if letter else 0.0)
            if hand:
                draw_hand_label(frame, hand, letter, hold)
            if letter:
                self.shown.append(letter)
            sure_values.append(sure)
            hold_values.append(hold)
        self.sure, self.hold = max(sure_values), max(hold_values)

        for letter in new_letters:  # left hand's letter first, then right hand's
            self.word += letter
            say(letter, self.voice)

        self.no_hand_count = 0 if hands else self.no_hand_count + 1
        if self.no_hand_count == FINISH_FRAMES:
            self.speak_word()
        self.status = self.make_status(hands)

    def make_status(self, hands):
        """A short hint telling the user what to do next."""
        if not hands:
            if self.word:
                return "Keep your hands away to finish the word..."
            return "Show your hand to the camera"
        if not self.shown:
            return "Not sure - try adjusting your hand"
        if self.hold < 1:
            return "Hold steady..."
        return "Added! Lower your hand for the next letter"

    def speak_word(self):
        if self.word:
            self.said = self.word.lower()
            self.history.insert(0, self.said)
            say(self.said, self.voice)
            self.word = ""

    def delete_letter(self):
        self.word = self.word[:-1]
        for slot in self.slots:
            slot["added"] = None

    def clear(self):
        self.word = ""
        for slot in self.slots:
            slot["added"] = None

    def set_voice(self, voice):
        self.voice = voice
        say(f"Hi, I am {voice}", voice)

    def next_voice(self):
        self.set_voice(VOICES[(VOICES.index(self.voice) + 1) % len(VOICES)])
