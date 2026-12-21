# Testing SignSpeak AI with real people

Automated tests (`tests/`) check that the code works. They cannot tell whether the app is useful.
This plan is for short sessions with real users. Run it with **Deaf or hard-of-hearing people who
know ASL fingerspelling** first, and with **ASL learners** second.

## Who to ask

- **Deaf and hard-of-hearing ASL users:** online ASL communities (for example r/asl and Deaf-led
  Discord servers), university Deaf clubs, and international students from the US or Canada.
  Offer to share the results with them, and thank them for their time.
- **ASL learners:** people taking ASL classes or learning from apps or videos.
- Note: in Uzbekistan most Deaf people use a sign language from the Russian family, with a
  different manual alphabet. They can give valuable feedback on the idea and the design, but
  they cannot test ASL letter recognition fairly. Record their answers separately.

## Step 0: a fluent signer checks the alphabet (do this first)

No volunteer so far knows sign language: they copied the app's pictures. If a picture or tip is wrong,
the data and the model learn the mistake. Before recording more people, ask one fluent ASL signer (a Deaf
signer or an ASL teacher) to go through the Sign Guide with you (about 15 minutes, can be a video call).

For every letter A–Z, write down: **picture correct? tip correct? how you would sign it instead.**
Questions to ask in particular:

- Should the guide show the hand **as another person sees it** or **as in a mirror** (the app shows a mirror)? Which hand?
- **G and H:** is the palm facing the signer? Does the G picture show the thumb correctly?
- **P and Q:** which way do the palm and fingers point?
- **J and Z:** which way does the movement go, as the signer sees it and as the viewer sees it? Are the arrows right?
- **M, N, T, E, S, A:** are the thumb positions right? (These are easy to get wrong from pictures.)
- Do any of the AI-made pictures look unnatural?

Then have them sign each letter in the app's Practice mode and note which letters fail for a fluent signer.
Fix the pictures and tips, write what changed in the README, and only then record more people.

## Recording plan for the next round of data

The current data is 4 people and about 110 separate takes: each volunteer held each letter once.
To measure how the model works for new people and on new days:

- **10 or more people**, including left-handed people, different ages and skin tones, and at least
  a few fluent signers.
- **3 separate takes per letter on different days:** after finishing, the volunteer page has a
  button *"Record another round on another day"*, which keeps the same anonymous code.
- A mix of laptops and phones, held upright and sideways (the camera shape is saved with every letter).
- Then run `import_contributions.py` and `evaluate.py`, and report results **per person and per letter**
  (the project page shows a red cell for every letter that fails for a person).

## Before the session

- Explain the app in one sentence: *"It reads the ASL fingerspelling alphabet from the camera,
  one letter at a time, and speaks the words."*
- Ask for consent. Nothing is recorded by the app itself; you only write down the answers below.
  Use a code (T01, T02…) instead of names. People can stop at any time. Under 18: a parent or
  guardian must agree too.
- Use the person's own phone or laptop if possible, in normal light, with Chrome or Edge.
- In the app, open Statistics and press **Reset**, so the numbers belong to this session only.

## The session (about 20 minutes)

1. **First look (2 min).** Open the app without explaining anything. Ask: *"What do you think this
   app does? What would you try first?"* Write down the answer.
2. **Practice (5 min).** Switch to Practice. The person signs the letters shown for 5 minutes.
   Write down which letters the app got wrong and whether the feedback made sense.
3. **Spelling words (5 min).** Switch to Spell. The person spells these 5 words, lowering their
   hand after each word: `NAME`, `HELP`, `WATER`, `THANK`, `FRIEND`.
   Afterwards, write down from Statistics: **signing speed (words per minute)**, **letters
   recognised**, **corrected by you**.
4. **Typing comparison (1 min).** The person types the same 5 words on their phone while you time
   it. Words per minute = (number of letters + 5 spaces) / 5 / minutes.
5. **Questions (5 min).**
   - What was the most frustrating moment?
   - Were any hand shapes in the Sign Guide wrong, unclear, or not how you sign them?
   - Would you use this? For what (learning, names, talking to someone, nothing)?
   - What would make it useful for you?
   - Is anything about the app wrong or disrespectful towards Deaf people or sign language?
6. **Rating.** On a scale of 1 to 5: *"The app understood my signing."* and *"I would recommend
   it to someone learning ASL fingerspelling."*

## Results table

Keep one row per person. Don't write names.

| Code | Deaf / HoH / learner | Sign language(s) | Device and browser | Letters wrong in Practice | Signing speed (wpm) | Typing speed (wpm) | Corrections | Rating: understood (1–5) | Rating: recommend (1–5) | Main feedback |
|---|---|---|---|---|---|---|---|---|---|---|
| T01 | | | | | | | | | | |

## Afterwards

- **Publish what failed, not only what worked.** Add a short section to the README with every problem
  the testers found, including the ones you could not fix.

- Add a summary to the README: how many people, who they were, average speed, the most
  common problems and what you changed because of them.
- Fix the most common problem first, and tell the testers what changed.
- If a tester also records the alphabet on the [volunteer page](https://shaxabdul2004-spec.github.io/sign-to-speech-translator/contribute.html),
  import the file and re-run `evaluate.py`. The new-person accuracy then includes them.

## Message you can send

> Hi! I'm a student building SignSpeak AI, a free app that recognises the ASL fingerspelling
> alphabet from a camera: https://shaxabdul2004-spec.github.io/sign-to-speech-translator/
> I'm looking for Deaf or hard-of-hearing people and ASL learners to try it for about 20 minutes
> (online is fine) and tell me honestly what works and what doesn't. No video is recorded.
> Would you be willing to help?
