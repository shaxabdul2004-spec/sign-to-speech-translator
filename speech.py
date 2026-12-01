import subprocess
import sys
from pathlib import Path

speaker_file = Path(__file__).with_name("speaker.py")
speaker = subprocess.Popen([sys.executable, str(speaker_file)], stdin=subprocess.PIPE, text=True)


def say(word, voice="Zira"):
    speaker.stdin.write(voice + "|" + word + "\n")
    speaker.stdin.flush()
