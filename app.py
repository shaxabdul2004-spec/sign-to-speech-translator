"""Sign-to-Speech Translator: the friendly app window."""
import tkinter as tk
from tkinter import ttk
import cv2
from PIL import Image, ImageTk
from engine import SignTranslator, VOICES

try:  # sharp (not blurry) text on screens with display scaling
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except (AttributeError, OSError):
    pass

BG = "#16181f"
CARD = "#22252f"
TEXT = "#f2f3f5"
MUTED = "#9097a3"
GREEN = "#4cd47a"
YELLOW = "#ffd23f"
BLUE = "#4c8dff"
RED = "#ff5c5c"

TIPS = {
    "A": "Make a fist. Rest your thumb against the side of your index finger.",
    "B": "Flat hand, fingers together pointing up. Fold your thumb across your palm.",
    "C": "Curve your fingers and thumb into a C, as if holding a cup.",
    "D": "Index finger up. The other fingers touch your thumb in a small circle.",
    "F": "The OK sign: thumb and index finger touch, other 3 fingers up.",
    "I": "Make a fist with only your little finger (pinky) up.",
    "L": "Index finger up, thumb out to the side, like the letter L.",
    "O": "Touch all your fingertips to your thumb to make an O.",
    "U": "Index and middle fingers up and pressed together.",
    "V": "The peace sign: index and middle fingers up and apart.",
    "W": "Index, middle and ring fingers up and spread apart.",
    "Y": "Thumb and little finger out, other fingers curled.",
}


def card(parent, title):
    """A rounded-looking panel with a small grey title."""
    frame = tk.Frame(parent, bg=CARD, padx=14, pady=10)
    frame.pack(fill="x", pady=(0, 10))
    tk.Label(frame, text=title.upper(), bg=CARD, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w")
    return frame


def button(parent, text, color, command):
    return tk.Button(parent, text=text, command=command, bg=color, fg=BG, activebackground=TEXT,
                     relief="flat", bd=0, padx=10, pady=6, cursor="hand2", font=("Segoe UI", 10, "bold"))


class App:
    def __init__(self, root):
        self.root = root
        root.title("Sign-to-Speech Translator")
        root.configure(bg=BG, padx=16, pady=16)
        root.resizable(False, False)
        self.translator = SignTranslator()
        self.camera = cv2.VideoCapture(0)
        self.shown_history = None

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Hold.Horizontal.TProgressbar", troughcolor="#3a3e4a", background=YELLOW,
                        bordercolor=CARD, lightcolor=YELLOW, darkcolor=YELLOW, thickness=10)
        style.configure("TCombobox", fieldbackground="#3a3e4a", background="#3a3e4a", foreground=TEXT,
                        arrowcolor=TEXT, bordercolor=CARD, padding=4)
        style.map("TCombobox", fieldbackground=[("readonly", "#3a3e4a")], foreground=[("readonly", TEXT)],
                  selectbackground=[("readonly", "#3a3e4a")], selectforeground=[("readonly", TEXT)])
        root.option_add("*TCombobox*Listbox.background", CARD)
        root.option_add("*TCombobox*Listbox.foreground", TEXT)

        # Left side: the camera picture
        left = tk.Frame(root, bg=BG)
        left.pack(side="left", anchor="n")
        tk.Label(left, text="Sign-to-Speech Translator", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(left, text="Sign letters with one or both hands. Lower your hands to hear the word.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 10))
        self.video = tk.Label(left, bg="#000000", width=640, height=480)
        self.video.pack()

        guide = tk.Frame(left, bg=CARD, padx=14, pady=10)
        guide.pack(fill="x", pady=(10, 0))
        tk.Label(guide, text="SIGNS I KNOW - CLICK ONE FOR A TIP", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        row = tk.Frame(guide, bg=CARD)
        row.pack(anchor="w", pady=(6, 6))
        for letter in self.translator.letters:
            tk.Button(row, text=letter, width=3, bg="#3a3e4a", fg=TEXT, relief="flat", bd=0,
                      activebackground=BLUE, cursor="hand2", font=("Segoe UI", 10, "bold"),
                      command=lambda letter=letter: self.show_tip(letter)).pack(side="left", padx=2)
        self.tip_label = tk.Label(guide, text="Tip: hold each sign steady until the yellow bar fills up.",
                                  bg=CARD, fg=MUTED, font=("Segoe UI", 10), anchor="w")
        self.tip_label.pack(fill="x")

        # Right side: information and controls
        right = tk.Frame(root, bg=BG, width=340)
        right.pack(side="left", fill="y", padx=(16, 0))
        right.pack_propagate(False)

        now = card(right, "Seeing now")
        self.letter_label = tk.Label(now, text="-", bg=CARD, fg=GREEN, font=("Segoe UI", 40, "bold"))
        self.letter_label.pack(anchor="w")
        self.status_label = tk.Label(now, text="", bg=CARD, fg=TEXT, font=("Segoe UI", 10),
                                     wraplength=290, justify="left")
        self.status_label.pack(anchor="w", pady=(0, 6))
        self.hold_bar = ttk.Progressbar(now, style="Hold.Horizontal.TProgressbar", maximum=100)
        self.hold_bar.pack(fill="x")

        word = card(right, "Your word")
        self.word_label = tk.Label(word, text="_", bg=CARD, fg=YELLOW, font=("Consolas", 26, "bold"))
        self.word_label.pack(anchor="w")
        buttons = tk.Frame(word, bg=CARD)
        buttons.pack(fill="x", pady=(6, 0))
        button(buttons, "Speak", GREEN, self.translator.speak_word).pack(side="left")
        button(buttons, "Delete", YELLOW, self.translator.delete_letter).pack(side="left", padx=6)
        button(buttons, "Clear", RED, self.translator.clear).pack(side="left")
        tk.Label(word, text="Space = speak   Backspace = delete   Esc = quit", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 0))

        voice = card(right, "Voice")
        self.voice_choice = ttk.Combobox(voice, values=VOICES, state="readonly", font=("Segoe UI", 10))
        self.voice_choice.set(self.translator.voice)
        self.voice_choice.bind("<<ComboboxSelected>>", self.change_voice)
        self.voice_choice.pack(fill="x", pady=(4, 0))

        spoken = card(right, "Spoken words")
        self.history_list = tk.Listbox(spoken, height=5, bg=CARD, fg=TEXT, bd=0, highlightthickness=0,
                                       font=("Segoe UI", 11), activestyle="none", selectbackground=CARD)
        self.history_list.pack(fill="x")

        root.bind("<space>", lambda event: self.translator.speak_word())
        root.bind("<BackSpace>", lambda event: self.translator.delete_letter())
        root.bind("<Escape>", lambda event: self.close())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.update()

    def change_voice(self, event):
        self.translator.set_voice(self.voice_choice.get())
        self.root.focus_set()  # so Space and Backspace keep working

    def show_tip(self, letter):
        self.tip_label.config(text=f"{letter}: {TIPS.get(letter, 'No tip yet.')}", fg=TEXT)

    def update(self):
        success, frame = self.camera.read()
        if success:
            frame = cv2.flip(frame, 1)
            self.translator.process(frame)
            picture = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            self.photo = ImageTk.PhotoImage(picture)  # keep a reference so it is not deleted
            self.video.configure(image=self.photo, width=picture.width, height=picture.height)
        else:
            self.status_label.config(text="Cannot read the camera. Is another program using it?")

        t = self.translator
        self.letter_label.config(text="  ".join(t.shown) or "-", fg=GREEN if t.shown else MUTED)
        if success:
            self.status_label.config(text=t.status)
        self.hold_bar["value"] = t.hold * 100
        self.word_label.config(text=t.word + "_")
        if t.history != self.shown_history:
            self.history_list.delete(0, "end")
            for spoken_word in t.history[:20]:
                self.history_list.insert("end", spoken_word)
            self.shown_history = list(t.history)
        self.root.after(10, self.update)

    def close(self):
        self.camera.release()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
