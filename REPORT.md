# From 99% to an honest 90%: building and testing an ASL fingerspelling tutor

*Technical write-up for SignSpeak AI, December 2026. Code, data and every number: this repository.*

## 1. The problem

SignSpeak AI is a browser app that reads the 26 letters of the American Sign Language (ASL) manual
alphabet from a webcam, gives feedback in a Practice mode and speaks spelled words aloud. Google
MediaPipe finds 21 points on the hand; a small neural network (42 inputs → 96 → 24 letters) reads
the 24 static letters, and hand-written movement rules catch J and Z. The model is a list of numbers that
runs in the browser, so the video never leaves the device.

The interesting part was not building the model but **finding out how good it really is**, with data from
only four people.

## 2. The first number was wrong

The first evaluation split the recorded frames at random and reported **99%**. The camera records about 30
frames a second, so one 4-second hold of a letter (a *take*) gives about 100 nearly identical frames.
A random split puts near-copies of every test frame into the training data: the test measured memory,
not recognition. 5,703 of the 9,934 frames are within 0.01 of the frame before.

The honest test is **leave-one-person-out**: train on three people, test on the fourth. It gives **90.2%**.
A second attempt, cutting each take into time blocks, still scored 98%; an outside reviewer showed that
the blocks of one continuous hold still leak. The evaluation now never puts frames of the same take in
both training and testing, and counts **takes (109), not frames**, as the size of the dataset.

## 3. An average can hide total failures

"90% of frames right" sounds like one mistake in ten, spread evenly. It is not. Seven person–letter pairs
fail completely (below 50%): the owner's G, P, U and X, one volunteer's P and Q, another's D. A new user
does not get random errors; some letters simply never work for them. The project page now shows a
person × letter table with these failures in red, and holding out whole takes of a person the model knows
found one take of U that is read right only 23.5% of the time.

## 4. A bug hidden in the coordinates

MediaPipe gives x as a share of the picture's **width** and y as a share of its **height**. On a phone held
upright, the picture is tall, so the same hand gets a smaller x and looks squashed. Two of the three
volunteers recorded on upright phones, and their files had saved the camera size as "0x0".

The fix is to multiply x by width / height before anything else. To recover the missing camera shapes I
used a physical constraint: **bones do not change length**, so the right width / height is the one that keeps
the 3D bone lengths most constant across all frames. On the two recordings with a known 640 × 480 camera
the method gives 1.56–1.57 (true 1.33, a consistent bias), and on the phones 0.84–0.89, so both were clearly
upright. After the fix, a test confirms that the same photo is read the same way in a wide and a tall picture
(before, a reviewer had seen D read as D in one and X in the other). On the four recorded people the
average did not change (90.2% → 90.2%): the fix matters for live use on phones, not for this dataset.

## 5. What actually matters (`compare_models.py`)

I compared 4 kinds of features × 5 models, plus the training tricks, all with the new-person test and with
95% intervals from a bootstrap over takes:

- **Mirrored training copies are essential.** Without them, accuracy falls by 7 points, and the left-handed
  volunteer falls from 96% to 84%.
- **Depth (z) hurts every model**, because the owner's and the volunteers' MediaPipe versions measure it
  differently. Data from two pipelines can quietly disagree.
- **Rotated and stretched copies probably help** (+3 points, but within the noise).
- **"Geometry" features** (distances between points, finger bend angles, hand direction) were better for all
  four people and cut complete failures from 11 to 4, but the interval (−0.5 to +6.9 points) still includes no
  difference. With four people that is a lead, not a result, so the app keeps its simpler features for now.
- Logistic regression and random forests did worse on raw coordinates; a support vector machine was no
  better than the small neural network.

## 6. Why letters fail (`analyze_failures.py`)

Comparing each failing person's average hand with everyone else's showed a pattern: five of the seven
failures are **G, P, Q and X**, letters defined by which way the hand points or how a finger bends. The
owner's G points up where the volunteers' points sideways; one volunteer's P points sideways where the
others' points up. Nobody who recorded is fluent in ASL, and G, P and Q are exactly the letters whose
pictures or tips a reviewer found wrong. The people disagree about the hand shapes themselves, so the
bottleneck is **the labels, not the model**.

## 7. What I learned

1. Decide what "a new example" means before measuring. Here it is a new person, and at least a new take.
2. Report the worst case next to the average.
3. Check the assumptions hidden in the input (camera shape, depth from different pipelines).
4. When a model fails, look at the data first. Better features helped a little; correct labels would help more.
5. Outside reviewers found the two biggest problems. Publishing the data and code made that possible.

## 8. Limits and next steps

Four people, about 110 takes, nobody fluent, and no tests with Deaf users yet: these results say how the app
works for these people, not for everyone. In order, next: a fluent ASL signer checks all 26 letters;
10 or more people record 3 takes per letter on different days; five real users, including Deaf people,
test the app and their problems are published; then the Russian/Uzbek manual alphabet, used where this
project was made. Plans: [TESTING.md](TESTING.md). Details: [MODEL_CARD.md](MODEL_CARD.md),
[DATASHEET.md](DATASHEET.md), [README](README.md).
