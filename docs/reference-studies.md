# Learning from a set of shorts

A useful comparison answers a production question. Why can we read the premise in a second? Which prop makes the later reversal fair? Where should the audience be allowed to solve it? Compare the examples on those terms before trying to match their camera speeds.

## What to measure

1. Give each permitted local movie an immutable identity, rate, frame count and time base. Record why that example belongs in the set. Look for an exception to the supposed rule.
2. Run `./rea survey VIDEO -o UNIQUE_DIRECTORY`. Watch the first and last frames, then inspect every suggested cut. A push into a nearly solid color can trip a cut detector. A reaction on an unchanged background can evade one. Mark the real story beats separately.
3. Make a private working script from available captions. For burned words record their start, hold and replacement frames. Check short words, numbers and the last word of each phrase by eye. A successful OCR read says nothing about pronunciation or pauses. Without authorized audio, limit the analysis to what the pictures and words establish.
4. Draw separate tracks for desire, rule, witness, failed attempt, corrective action, proof and exit. A story may skip a beat. Match equivalent jobs in each film and note when a comparison is coarse. Treat a large step from an establishing shot to a hand as a camera choice. Treat a different result after the hand moves as a narrative choice.
5. Compare scale, gaze, silhouettes, object contact, foreground crossings, apparent depth, light changes, lettering, caption coverage and how long a viewer has to make a prediction. Look at sustained motion over the same **time** interval at both rates. Exclude the caption strip for an action estimate. Inspect the full picture separately for type, cuts and safety checks.
6. Keep a dated table of observations and decisions. Preserve negative findings. Neither a median nor view count proves the cause of retention.

## The making pass

The [animation process walkthrough](https://www.youtube.com/watch?v=BmPheKM-Jgc) suggested several exercises. These are the working adaptations in this project. The tutorial's code, skill, sound and captions are excluded.

| Part of the walkthrough | Exercise to use here |
| --- | --- |
| 00:00 to 01:54 | Study several finished pieces side by side. Separate actor style, depth, camera, palette, text, narration and sound design before drafting. |
| 01:55 to 02:44 | Test what each convention accomplishes. An unusual decision, a witness and a visible consequence can carry an explanation. A sign inside the scene can establish a rule. |
| 02:45 to 03:52 | Make a cheap, original proof of a difficult action. Look for disappearing small objects, abrupt scale jumps, excess cutting and loss of highlight detail. |
| 03:53 to 05:47 | Implement depth as geometry when the camera needs to travel. Fix the most damaging error first. Check parallax, seams, texture scale, cloth and individual reactions to a shared event. |
| 05:48 to 07:45 | Rank failures by what they prevent a viewer from understanding. Time the performance and listen again after edits. Protect emphasis, pitch, breaths and intentional quiet. Listen on a small speaker and in mono. |
| 07:46 to 09:15 | Separate measuring the examples from making the film. Develop a new protagonist, question, world and resolution. Preserve only the useful storytelling principles. |
| 09:16 to 10:26 | Compare each corresponding beat again in the actual export. Give the measurement and rendering tools separate responsibilities. |
| 10:27 to the end | Explain each remaining creative departure. Choose the film that makes the idea legible, including on a second viewing. |

## Build the test into the story

In [The Last Light](https://github.com/blooplabs-ai/bloop-clips), a courier buys a map and turns it over. The apparent mistake predicts the learning strategy. Two pilots demonstrate familiarity. The courier commits to a wrong answer, consults the map, then corrects the drawing. Fog turns the same puzzle into a choice for the audience. The fork holds both options steady until the decision. A final question removes both cues. That extra time comes out of exposition.

Use `./rea direct DIRECTORY --check`, compiler and scene lint, tests, an out-of-order still pass, a sound draft and a production-scale proof of the hardest scene. Keep geometry deterministic at arbitrary sample times. Build with `--build-to FILE` for long jobs. Keep the inputs with the run. Use a clean export directory and preserve failed attempts for diagnosis.

## Verify on both clocks

For fixed-rate films, order matched landmark pairs by native frame. Pin the opening and last frame. Between anchors, interpolate and round to the nearest destination frame. Repeat in reverse so a lower-rate or shorter source never loses coverage. Save the direction, both indexes, timestamps and feature deltas. For variable timing, use presentation timestamps and account for held frames. Sample every native frame for measurements. Keep the spatial resolution of each diagnostic explicit.

Use overlapping windows to look for things a single image misses. Check anticipation, contact, recoil, gaze transfer and whether an answer is shown too soon. Inspect the two sides of every cut and the loop separately. Document which passes were automated, which were visually sampled and which played straight through. A directed pair can recur in reverse. A count of windows is never a count of separate edits.

Run `./rea audit FILE --strict --sound --loop` for a looping sound film. Check the actual encoded picture, all notices, audible joins, caption timing, file digest and decoded audio. When comparing deliveries of the same artwork also check packet clocks, every presentation frame and the audio payload. For genuinely lossless reconstruction use `./rea verify` on the authorized source and render. An artistic comparison cannot establish pixel identity.
