# Change the disc. Keep the post.

Recreate two test clips, edit one color in each recovered Blood film and play the results side by side. The first disc passes behind a bar. The second moves across a panning background and passes behind two posts at 80% opacity. The output is an 18-second silent film at 1920 × 1080 and 24 fps. Each input image stays up for two film frames.

From a configured [Rea for Bloodshot](../../README.md) checkout, use fresh directories.

```sh
./rea setup-tools
./tests/corpus -o signals
./examples/layers/build signals crossing
```

Open `crossing/layers.mp4`. The left side is the verified lossless recovery and the right side is the modified Blood film. The diagram at the lower left shows visible and hidden samples from the recovered shape. Its center stays fixed as the sample grid changes phase. The graph shows the number of covered samples across time.

The scene reads all four lossless files on startup. It checks dimensions, timestamps and the position of each changed pixel against the recovered geometry. A changed post, a missing change inside the visible shape or an extra change elsewhere stops the render. This compares the support of the change. Independent tests in [surfaces.py](../../tests/surfaces.py) check the colors and geometry against the original signals.

## Try a different color

Edit `crossing/solid/film.blood`. Its original text is in `crossing/solid/original.txt`. Replace `0xd44126u32` with a different RGB fill. Leave the timing and the shape unchanged to keep using the same evidence. Then run the following.

```sh
./rea film crossing/solid --edit -o another.mov
./rea compare crossing/solid/master.mov another.mov -o changed
```

The translucent film is in `crossing/glaze/film.blood`. Change all three `p.recolor` calls for a consistent fill across cuts. The [layer guide](../../docs/production.md#edit-a-subject-behind-a-post) explains the blend, the estimates behind the posts and how to move the object. `solid-editor` and `glaze-editor` are independent Bloodshot timelines of the original scenes. Check their `proof.json` files before editing them. The translucent timeline uses a different blending space and needs a correction track for an exact replay.

To compile the study again, keep its six data files with `main.blood`.

```sh
./rea direct crossing/study -- --lint --json
./rea direct crossing/study --render ../second.mp4 --backend ffmpeg --crf 14
./rea audit crossing/second.mp4 --strict
```
