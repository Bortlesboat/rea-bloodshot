# Giving a baseball bat wings

The question at the beginning has two answers. Changing one word makes “flew” much more likely. The ending asks the harder question. Was that enough for first place?

## The measurement

We scored two prompts with [HuggingFaceTB/SmolLM2-360M](https://huggingface.co/HuggingFaceTB/SmolLM2-360M/tree/f8027fd0eaeea54caa13c31d31b9fdc459c38b49). The capitalization and punctuation matter. Neither prompt ends with a space.

```text
I walked into the stadium and saw a bat. The bat
I walked into the cave and saw a bat. The bat
```

| Context | Probability of the token ` flew` | Rank |
| --- | ---: | ---: |
| stadium | 0.595410% | 17 |
| cave | 9.906815% | 2 |

The probability ratio is **16.6386**. The spoken “almost seventeen” and the visual 16.6× both use the unrounded probabilities. The gauges use the same 0–10% scale. The favorite in the cave is ` was`, with a leading space, at 26.6765%. The example is specific to this checkpoint, tokenizer and pair of prompts. Another model can give different answers.

The run used CPU float32, eager attention, the base model without a chat template or special tokens, and an unfiltered softmax at temperature 1. All 49,152 scores were included. The ranking comes from a single forward pass per prompt. No repeated sampling was needed.

* Each prompt has twelve tokens. At position five, stadium changes to cave. The final bat starts with the same 960 entries in both runs.
* The display uses snapshots at 0, 1, 4, 8, 16, 24, 31 and 32. The last snapshot is the returned final hidden state. Colors quantize activations for legibility. The original floating-point values are in `experiment/result.json`.
* The close-up shows a deliberately selected example. We looked for the largest attention weight from the last position to the place word in the cave prompt. The result is layer 8, head 1, counting from one. This illustrates a possible route for information. It cannot establish causation or explain the full probability shift.
* The ice, fire and knob sequence illustrates what training does. It does not document a training run. The subsequent candidate scores for “Ice is” and probabilities for “Ice is a” were measured on the same checkpoint. The selection of “solid” is an illustrative possible choice.
* The two fans, the die and its arithmetic describe parallel work. The recorded model test ran on a CPU.

### Repeat the experiment

The render needs none of these downloads. To rerun the measurement from the project root, use the following. The model script specifies its dependencies and checkpoint. It also accepts a local snapshot directory as a positional argument.

```sh
uv run --script experiment/bat.py > rerun.json
cmp experiment/result.json rerun.json
uv run --no-project python experiment/engrave.py
sha256sum -c source.sha256
```

The last script writes `source/measured.blood` from the original result. To test a different checkpoint, work in a copy. Review the numbers, narration, labels, prompts and caption timing together. Floating-point values can vary across software or hardware.

## Staging and sound

The editorial study in [references.json](references.json) tracks three Shorts and 62 reviewed beats. Priority went to the computer’s expressive role and the return to the opening question in [Are You a Machine?](https://www.youtube.com/shorts/UyUm3KEnZxE). The change of scale takes a cue from [How to Bottle a Star](https://www.youtube.com/shorts/mxG0ts7qmq0). The single-variable premise and runtime were informed by [What If We Cool Down the Sun?](https://www.youtube.com/shorts/35No369rmq0). Each review contains time marks and observations. All shot drawings, dialogue and audio were made for this lesson.

The narrator is Miles, a synthetic male voice. The Sound plugin supplied isolated speech and effects. Bloodshot’s MixGraph combines the voice takes with 91 individual effects cues from five banks. Each one-shot has its own trim, position, level and pitch. There is no music. The sound effects drop away before the last question.

The read is 201 words at 154.19 words per minute over 78.217 seconds. Bloop’s cow lesson is 134 words in 51.03 seconds, about 158 per minute. Jazz or Pop is 173 words in 67.77 seconds, about 153 per minute. The last uncertain “was” has a 38-frame caption gap before the answer.

## Sharpness

The artwork is drawn at one instant per frame. A 0° shutter and one time sample prevent a second pose from entering an edge. The four physical 2160 × 3840 views span a 4320 × 7680 sampling grid. Each 2 × 2 group is averaged in linear light for the 4K print. A second 2 × 2 pass produces the HD print. The GPU fans, confetti and captions share the same clock. Colored light around the CRT, lens and fans is painted into the scene.

The paired encoders use Bloodshot’s H.264 print settings, CRF 10 for UHD and CRF 12 for HD, with BT.709 video and 48 kHz stereo AAC at a 320 kb/s target. The source soundtrack remains in stereo PCM24.

## Release notes

On 27 December 2026 Bloop Labs AI confirmed one release on YouTube, Instagram and X. The CMO owns review and publication. Earlier viewing copies are excluded. The pictures are stylized programmatic animation. The male narration and effects are synthetic. The captions are already visible in the picture.

The lossless title art and a compressed copy are in `cover/`. For an in-film title frame, use frame 1290 at 21.5 seconds.
