import os
import sys
import tempfile
import winsound
import pyttsx3

sound_file = os.path.join(tempfile.gettempdir(), "sign_to_speech.wav")


def make_sound_file(word, voice_name):
    engine = pyttsx3.init()
    voices = engine.getProperty("voices")
    chosen = [v for v in voices if voice_name in v.name] or [v for v in voices if "English" in v.name]
    if chosen:
        engine.setProperty("voice", chosen[0].id)
    engine.save_to_file(word, sound_file)
    engine.runAndWait()
    del engine


for line in sys.stdin:
    voice_name, _, word = line.strip().partition("|")
    make_sound_file(word, voice_name)
    winsound.PlaySound(sound_file, winsound.SND_FILENAME)
    print("Speaker: finished saying", word, "in voice", voice_name, flush=True)
