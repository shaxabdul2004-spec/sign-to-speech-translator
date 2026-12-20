"""Build docs/words.js: the common English words used for "Did you mean...?" suggestions.

Needs: pip install wordfreq. Words are stored most common first, so the page can
prefer common words when two fixes are equally close.
"""
import json
from wordfreq import top_n_list

# words the app should never suggest
BLOCK = {"fuck", "fucking", "fucked", "shit", "bitch", "cunt", "dick", "pussy", "cock", "fag", "faggot",
         "nigga", "nigger", "slut", "whore", "retard", "retarded", "porn", "sex", "sexy", "ass", "asshole",
         "bastard", "damn", "tits", "boobs", "rape", "nazi", "hentai", "xxx", "milf", "anal", "cum", "dildo"}

words = []
for w in top_n_list("en", 12000):
    if w.isascii() and w.isalpha() and w not in BLOCK and (len(w) > 1 or w in ("a", "i")):
        words.append(w.upper())
    if len(words) == 8000:
        break
with open("docs/words.js", "w") as f:
    f.write("// " + str(len(words)) + " common English words, most common first (made by make_words.py)\n")
    f.write("window.WORDS = " + json.dumps(" ".join(words)) + ".split(\" \");\n")
print("Saved docs/words.js with", len(words), "words")
