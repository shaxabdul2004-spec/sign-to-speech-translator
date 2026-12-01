import os
import sys
import tempfile
import winsound
import pyttsx3

sound_file = os.path.join(tempfile.gettempdir(), "sign_to_speech.wav")


def make_sound_file(word):
    engine = pyttsx3.init()
    for voice in engine.getProperty("voices"):
        if "English" in voice.name:
            engine.setProperty("voice", voice.id)
            break
    engine.save_to_file(word, sound_file)
    engine.runAndWait()
    del engine


for line in sys.stdin:
    word = line.strip()
    make_sound_file(word)
    winsound.PlaySound(sound_file, winsound.SND_FILENAME)
    print("Speaker: finished saying", word, flush=True)
