# Two renders · Shot notes

Use the [HD edit](hd.json) with its matching finished MP4. It has ten reviewed keys. Page one names the two repositories. Page six lines up the playbacks. Page seven holds the hardest frame for Rea for Bloodshot. The [frame viewer](../README.md#compare-every-frame) can instead go to Rea Video’s hardest frame.

The [checksums](SHA256SUMS) identify the finished HD movie, the private evidence package and the director’s copy. They exclude unpublished trials. The pictures, original artwork, room tone and recordings stay outside Git.

The optional [effects captions](effects.en.srt) describe the keyboard, spinning rings, impacts and room sounds programmed in [Blood](../source/sound.blood). Use the subtitle track separately so the pictures remain unobstructed by default. The film has no dialogue or music.

## Reproduce a director’s copy

Use the [root setup](../../../README.md#first-render) and install `jq`. Copy the delivered movie into your working directory. Start at the repository root with unused output names. This reads all 2,280 frames and can take several minutes per shot on a CPU. It needs no reference checkout.

```sh
movie=Two-Renders-HD.mp4
keys=hd
dpi=288
notes=films/two-renders/notes
(
set -eu
test "$(sha256sum < "$movie" | cut -d' ' -f1)" = "$(jq -r .source_sha256 "$notes/$keys.json")"
./rea decompose "$movie" --bgra --measure-only --shot-map "$notes/shot-map.json" -o "take-$keys"
./rea apply-review "take-$keys" "$notes/$keys.json" --source "$movie" --by 'Bloop Labs' -o "notes-$keys"
./rea pdf "take-$keys" --reviewed "notes-$keys" --source "$movie" \
    --title 'Two renders  /  Shot notes' --story --dpi "$dpi" -o "${movie%.mp4}-Shot-Book.pdf"
)
```

The DPI limits allow the entire chosen picture to be embedded in the page. Zoom in to read the figures. Small ticks mark reviewed cues and blue marks the chosen exposure. The first frame is zero. Timing uses the 60 fps edit. The inner movies use 24 fps.

The [shot map](shot-map.json) follows the cuts in the [Bloodshot timeline](../source/main.blood). The review includes the source hash, clock digest and a revision for each shot. If an edit, timing number or source picture changes, use [a new review](../../../docs/production.md#change-a-key-without-storing-a-recovery-stream). Preserve the original notes with the film they describe.

## Verify the files

From the repository root, set `downloads` to the folder containing the HD MP4, the private evidence ZIP and the shot book. The full check fails if even one of the three files is missing or changed.

```sh
downloads="$HOME/Downloads"
list="$PWD/films/two-renders/notes/SHA256SUMS"
(cd "$downloads" && sha256sum --check --strict "$list")
```

When reviewing a subset, add `--ignore-missing` to check only the files on hand. A different font or PDF runtime can produce different PDF bytes. Review the rendered pages and compare the embedded images with the take before accepting a new copy. Read the [results](../results.md) for what the two timed programs did.
