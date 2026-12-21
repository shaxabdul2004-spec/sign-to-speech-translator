"""The brain of the desktop app (app.py): finds hands, guesses letters, builds words and speaks them.

It uses the same letter model as the website (docs/model.json, through signmodel.py) and the same
J and Z movement rules (motion.py), so both apps behave the same way.
"""
import time
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
import motion
import signmodel
from speech import say
from ui import draw_hand, draw_hand_label

VOICES = ["Zira", "David"]
SURE_ENOUGH = 0.7    # how sure the AI must be before a letter counts
HOLD_FRAMES = 15     # frames a sign must be held (about half a second)
LOWER_FRAMES = 8     # frames a hand must be gone before the same letter can repeat
FINISH_FRAMES = 45   # frames with no hands before the word is spoken (about 2 seconds)


def new_slot():
    """Memory for one hand: what it showed, for how long, and what was already added."""
    return {"last": None, "count": 0, "added": None, "missing": 0, "trail": [], "cooldown_until": 0.0,
            "last_add_time": 0.0, "last_add_letter": None}


class SignTranslator:
    def __init__(self):
        self.model = signmodel.load()
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.6,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.letters = sorted(self.model["letters"] + ["J", "Z"])  # J and Z come from the movement rules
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

    def guess(self, hand, aspect=4 / 3):
        """Guess the letter for one hand. The model learned both hands (mirrored copies).
        aspect = the picture's width / height: x is multiplied by it so the hand has its real shape."""
        chances = signmodel.predict_proba(self.model, [[point.x * aspect, point.y] for point in hand])
        best = chances.argmax()
        return self.model["letters"][best], chances[best]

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
        now = time.monotonic() * 1000
        hands = self.detector.detect_for_video(image, int(now)).hand_landmarks
        aspect = frame.shape[1] / frame.shape[0]  # width / height of the picture
        assigned = self.assign_hands(hands)

        new_letters = []
        self.shown, sure_values, hold_values = [], [0.0], [0.0]
        for number, slot in enumerate(self.slots):
            hand = assigned.get(number)
            letter, sure = None, 0.0
            if hand:
                draw_hand(frame, hand)
                guessed, sure = self.guess(hand, aspect)
                if sure > SURE_ENOUGH:
                    letter = guessed
                slot["missing"] = 0
            else:
                slot["missing"] += 1
                slot["trail"] = []
                if slot["missing"] == LOWER_FRAMES:
                    slot["added"] = None

            moved = self.check_motion(slot, hand, now, aspect) if hand else None
            if moved:
                letter = moved
                # the still letter added at the start of the movement (e.g. I before J) is replaced
                if now - slot["last_add_time"] < motion.Z_WINDOW_MS + 300 and self.word.endswith(slot["last_add_letter"] or "-"):
                    self.word = self.word[:-1]
                slot["added"], slot["last"], slot["count"] = moved, moved, HOLD_FRAMES
                new_letters.append(moved)
            elif now < slot["cooldown_until"]:
                letter = slot["added"]

            if letter == slot["last"]:
                slot["count"] += 1
            else:
                slot["count"] = 0
                slot["last"] = letter
            if not moved and letter and slot["count"] == HOLD_FRAMES and letter != slot["added"]:
                slot["added"] = letter
                slot["last_add_time"], slot["last_add_letter"] = now, letter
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

    def check_motion(self, slot, hand, now, aspect=4 / 3):
        """J and Z: keep the last 3 seconds of this hand's movement and check the rules (motion.py)."""
        points = [[point.x * aspect, point.y] for point in hand]
        slot["trail"] = [f for f in slot["trail"] if now - f[0] <= motion.Z_WINDOW_MS]
        slot["trail"].append(motion.frame_info(now, points))
        if now < slot["cooldown_until"]:
            return None
        found = motion.check(slot["trail"], now)
        if found:
            slot["trail"] = []
            slot["cooldown_until"] = now + 1000
        return found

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
