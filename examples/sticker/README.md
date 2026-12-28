# Make a sticker from a transparent cutout

A single [Blood scene](main.blood) reads a transparent PNG, builds a three-effect Bloodshot layer, and exports a new PNG with a clean white edge and a soft shadow. The original stays intact. The same effects can be attached to the animated layer in a film.

From the Rea checkout, choose a cutout with a clear margin. The example below uses [Bloop from Bloop Clips](https://github.com/blooplabs-ai/bloop-clips/tree/main/character) in a sibling checkout. You can substitute a different absolute input path.

```sh
./rea setup
./rea direct examples/sticker --test
./rea direct examples/sticker -- "$PWD/../bloop-clips/character/Bloop-Hello.png" "$PWD/target/sticker.png"
```

For a self-contained test with generated input, run `./tests/sticker`. Output paths must be new. The CLI resolves relative paths from the example directory. A blank image or a completely opaque image is rejected.

## Change the look

Open `style()` in `main.blood`. First `choke_px` trims half a pixel to remove a thin fringe. Next the white shadow has zero offset and blur, so its `spread_px` draws the outline. The final navy shadow uses the outlined silhouette, including holes. Reduce `dy_px` to bring the sticker closer to its background. All distances are measured in pixels on the original canvas. Leave room for the shadow at the edges.

The decoder and PNG encoder use straight alpha. The compositor needs premultiplied BGRA. Multiplying color by coverage in linear light preserves the hue of partially transparent edges. The JSON value `composite_ns` measures the layer call alone. File I/O, image preparation, PNG encoding and compilation are outside the timer.
