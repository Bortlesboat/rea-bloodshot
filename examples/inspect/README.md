# Inspect a replacement

This Bloodshot film displays the input, matte and edited picture on one frame counter. The three MOVs must have the same width, height and presentation clock. Use a reviewed matte from the same path as the edit. A matte can protect foreground details and allow a new sprite outside the previous silhouette. It does not measure the actual changed pixels. Check the independent patch proof as well.

Make a fresh inspection directory. In this example, `take` is the unedited project, `key` holds a reviewed track and aligned mask, and `change` holds the output of `rea drive`. Use local absolute links so you can inspect several takes without copying large movies.

```sh
mkdir -m 700 inspection
cp examples/inspect/main.blood inspection/
ln -s "$PWD/take/master.mov" inspection/source.mov
ln -s "$PWD/key/mask.mov" inspection/mask.mov
ln -s "$PWD/change/master.mov" inspection/result.mov
./rea direct inspection --build-to "$PWD/inspection/inspect"
(cd inspection && ./inspect --lint --json && ./inspect --render proof.mp4 --backend ffmpeg)
./rea audit inspection/proof.mp4 --strict
./rea verify take/master.mov change/master.mov --patch change/patch.mov
```

The inspection movie is silent. It plays each source exposure once at 24 fps, including holds. Use the masters for sound and real-time playback. For a still, run `./inspect --still contact.png --at f12` from the inspection directory, choosing an index inside the shot. The test at `tests/inspect` covers the short-clip controls and a mismatched input clock.
