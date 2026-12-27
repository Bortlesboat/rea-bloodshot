# How does an LLM work?

An editable Bloop Labs AI short made in [Bloodshot](https://github.com/anomalyco/bloodshot/tree/d3585dc2473cb2bb86b89c405bec1aa82001fc01). A baseball bat is trying to win a crown. Change one word in the prompt and see how far it gets.

| Cut | Clock | Last line | English cues |
| --- | --- | --- | ---: |
| X | 4,693 frames at 60 fps · 78.217 s | “Was.” | 98 |
| YouTube | 4,896 frames at 60 fps · 81.600 s | Subscribe for more science you can see. | 100 |
| Instagram | 4,896 frames at 60 fps · 81.600 s | Follow for more science you can see. | 100 |

The three cuts share the same 28 beats. Start with the clean film here. Then use the [invitation instructions](endings/README.md) for the two platform endings. The source package includes the original artwork, measured values and audio stems needed to rebuild the video.

## Render the clean film

Use the companion **Rea for Bloodshot** checkout. The tested build host is Ubuntu 24.04 x86-64 with software Vulkan. Set up Rea following its README. Use a current Astral uv and Python 3.12 or newer for the small project checks. After setup, rendering uses the supplied files offline. No text model or speech service is needed.

```sh
export REA=/absolute/path/to/rea-bloodshot/rea
"$REA" setup
sha256sum -c source.sha256
uv run --no-project python check.py
./render check controls
./render pair gpu-test 2224 2228
./cover/render new-cover.png
./render preview full-preview
./render pair final
```

Each call needs a fresh output directory. Use `bash render` if an unzip tool removes execute permissions. The script copies the editable files to that directory, compiles them, remixes the ten input WAVs and inspects the entire scene. It leaves the packaged files unchanged. The optional two integers select a zero-based frame interval with an exclusive end. The short GPU test writes frames 2,224 through 2,227 at both sizes. The untrimmed preview and pair include picture, loop and audio audits.

| Mode | Files in the new directory |
| --- | --- |
| `check` | `scene.json`, `mix.json`, regenerated WAVs and the working source |
| `preview` | Adds `preview.mp4` at 432 × 768 for timing |
| `pair` | Adds `4K.mp4` at 2160 × 3840 and `1080p.mp4` at 1080 × 1920 |

A paired render uses four large Vulkan views per frame. Expect hours on a software renderer. Use a short frame interval to check changes. For an ordinary single-view 1080p print, the following uses the packaged mix. All output paths for `direct` are relative to `source`.

```sh
"$REA" direct source --render ../native.mp4 --preset print --size 1080x1920 --crf 12 --no-dither --shutter-samples 1 --shutter-deg 0 --backend ffmpeg
"$REA" direct source --stills inspection --size 2160x3840 --at f126,f1634,f2225,f4672
```

## Edit the film

| Start here | What it controls |
| --- | --- |
| `source/main.blood`, `source/story.blood` | The frame clock, sequence, cuts and shot dispatch |
| `source/hook.blood`, `lab.blood`, `game.blood`, `finish.blood` | The question, desk, first result and podium |
| `source/hardware.blood` | The GPU assembly, two rotors, die and arithmetic |
| `source/measured.blood`, `compare.blood`, `vectors.blood`, `lens.blood` | Data, the two prompts, embedding and attention |
| `source/type.blood`, `subtitles.blood` | Font outlines and caption boundaries |
| `source/mix.blood`, `audio/` | Narration, isolated effects, mix and timing |
| `source/proof.blood` | View checks, linear-light resolve and paired encoders |
| `cover/plate.blood`, `cover/render` | Standalone title artwork at 2160 × 3840 |
| `endings/` | Two additional voice takes, the kinetic invitations and their packaging and checks |
| `design/beats.json` | One key frame and a short editorial note for each beat |

The film is made from geometry and type. The companion videos supply no layers or sound. The artwork, type, camera and mixer remain in Blood. The `experiment` directory holds the numeric observations used for the lesson. The renderer reads the engraved constants. More detail is in [the production notes](design/production.md). Keep the two font licenses with their fonts.

## Check the reviewed files

The two reviewed HD invitations were rebuilt from an extracted copy of these source files and matched the original MP4s byte for byte. The two clean files are the single-view HD and 4K renders. To check the edited versions use the commands in [endings/README.md](endings/README.md).

```sh
uv run --no-project python check.py /path/to/Bloop-LLM-Sharp-1080p60.mp4
uv run --no-project python check.py /path/to/Bloop-LLM-Sharp-4K60.mp4
```

The editable scene and voice recordings are the starting point for changes. To make a separate, lossless preservation copy of the clean HD movie, set `FILM` to its absolute path and run the following.

```sh
"$REA" remake "$FILM" --review design/film-native.review.json --srt How-Does-an-LLM-Work.en.srt --native --sound -o take
"$REA" verify "$FILM" take/master.mov --native --sound
```

The preservation take uses stored corrections to reproduce decoded images. Keep it private. The on-screen English text is already drawn in Bloodshot. Use the SRT for separate closed captions or editing.
