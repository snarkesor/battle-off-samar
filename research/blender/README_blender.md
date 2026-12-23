# Samar tracks in Blender

`samar_import.py` turns the track files in `../tracks/` into an animated Blender scene: one moving ship or group per track, on top of the SIB 22 p27 chart.

Tested on 23 Dec 2026 in Blender 5.3 and Blender 4.2 LTS, both run headless. In both, every ship lands on its CSV position and course at every minute, to the millimetre. It should work in any 4.2 or later; 3.x isn't supported.

## Files

| File | What |
|---|---|
| `samar_import.py` | The script |
| `samar_test_scene.blend` | The scene the script builds with its default settings, 0645-0900 |
| `test_render_overview_0700.png`, `_0800.png`, `_0850.png` | Top-down renders of the test scene |
| `test_render_closeup_0800.png` | Fanshaw Bay's true-size placeholder at 0800, with the "close" setting |

Keep this folder beside `tracks/` (both in the same Samar folder), because the script and the test scene find the tracks and the chart image at `../tracks/`.

## Running it

1. Open Blender, go to the **Scripting** tab, and open `samar_import.py` in the text editor (**Text > Open**).
2. If the folder layout is different, set `TRACKS_DIR` near the top to the folder that holds `Taffy3_formation.csv`.
3. Press **Run Script** (the triangle). It takes about a second.
4. Press Numpad 0 to look through the top-down camera, then play.

From a terminal:

```
blender -b -P samar_import.py -- --tracks /path/to/samar/tracks --save samar.blend --start 0645 --end 0900
```

**Running it again** after you change a setting updates the scene in place. Ship empties keep their names, and anything you've parented to them stays. Track lines, labels and the clock are rebuilt.

## What it builds

- **Collections:** `Samar US`, `Samar Japanese`, `Samar track lines`, `Samar labels`, and `Samar chart and camera`.
- **One empty per ship or group**, named for the ship, such as `Johnston` or `Heavy cruisers`. The empty carries all the animation: location from `x_east_m`/`y_north_m`, heading from `course_true` as radians(90 − course), one keyframe per minute with linear motion between. Its +X axis is the bow.
- **A placeholder hull** under each empty (`Johnston placeholder`), sized from the ship's class: Fletcher, John C. Butler, Casablanca, Yamato, Kongo, a cruiser and a destroyer.
- **Colour by confidence**, minute by minute from each row's `confidence`:
  - green: high
  - amber: medium
  - orange: medium-low
  - red: low
  - grey: assumed (the four carriers held on station)

  An "interpolated between 0710 (medium-low) and 0800 (high)" row takes the lower of the two. Set `COLOR_MODE = "side"` for US blue and Japanese red instead.
- **Custom properties** on each empty (Object properties > Custom Properties): the track file, how the track was made (logged, charted, modeled or assumed), the class, whether it's one track for a group, and `samar_confidence_tier`, keyframed from 3 for high down to −1 for assumed.
- **Visibility:** each ship appears when its track starts and vanishes when it ends or the ship sinks. This works by scaling the empty to zero, so a model you swap in hides with it. Sinkings are timeline markers.
- **Track lines** as flat ribbons just above the chart, blue for US and red for Japanese.
- **Name labels** that follow each ship.
- **A clock** in the top-left of the camera view, in Item (Tokyo) time.
- **The chart** as a ground plane, placed by its printed 11-30, 11-00 and 10-30N and 125-30, 126-00 and 126-30E lines, the same way `build_tracks.py` reads it. In the renders, the track lines fall on the chart's own drawn tracks.
- **A top-down orthographic camera** framing the whole action, and a low morning sun from the east.

## Settings (top of the script)

- **`METRES_PER_BU`** (default 1): metres per Blender unit. I kept true scale so a 115 m Fletcher model drops in without rescaling, and the camera lens and Ocean modifier behave as in reality. The action spans about 70 km, which Blender holds to about 5 mm. The scene's unit display follows this setting.
- **`START_TIME`, `END_TIME`** (0645, 0900): what to load.
- **`FRAMES_PER_MINUTE`** (24): at 24 fps, one minute of the battle plays per second, so 0645-0900 runs 2 min 15 s. Set it to 1440 for real time.
- **`BATTLESHIP_SOURCE`**: `"app94"` (default) loads Yamato, Kongo and Haruna one by one; `"p27"` loads the single main-body line; `"both"` loads all four.
- **`LOAD_APP94_CARRIER_CHECK`** (off): adds the App. 94 radar plot of the carriers as an extra marker, to compare with the p27 track.
- **`HOLD_CARRIERS_ON_STATION`** (on): adds St. Lo, Kalinin Bay, White Plains and Kitkun Bay on their stations.
- **`GAMBIER_BAY_STATION_MODE`**: see "Choices I made" below.
- **`VIEW_PRESET`**:
  - `"overview"` (default): placeholders drawn 20 times true size, wide lines and big labels, so the whole battle reads from the top-down camera.
  - `"close"`: true-size placeholders, thin lines and small labels, for shots near the ships.

  `PLACEHOLDER_EXAGGERATION`, `TRACK_LINE_WIDTH_M` and `LABEL_SIZE_M` override the preset one at a time.
- **`DRAW_TRACK_LINES`, `ADD_NAME_LABELS`, `ADD_CLOCK`, `ADD_CHART_PLANE`, `ADD_CAMERA_AND_LIGHT`, `HIDE_OUTSIDE_TRACK`**: switch the extras on or off.

## Putting in a real model

**By hand:**
1. Select the model, then Shift-select the ship's empty, such as `Johnston`.
2. Press Ctrl-P and pick **Object (Without Inverse)**.
3. Clear the model's location and rotation (Alt-G, Alt-R). Rotate the model about Z so its bow points along the empty's +X axis.
4. Hide or delete `Johnston placeholder`.

**With the script:** put the model in its own collection, such as `Fletcher`, and set:

```python
MODEL_SWAPS = {
    "Fletcher": {"ships": ["Johnston", "Hoel", "Heermann"], "forward_axis": "-Y", "scale": 1.0},
}
```

`forward_axis` is the axis the model's bow points along in its own file. Run the script again. Each named ship gets an instance of the collection, turned to face forward and parented to its empty. Its placeholder is hidden, and the source collection is excluded from the view layer so it doesn't show at the origin. I tested this with a stand-in mesh: the bow follows the logged course exactly.

Names to use in `ships`: Fanshaw Bay, Gambier Bay, St. Lo, Kalinin Bay, White Plains, Kitkun Bay, Heermann, Johnston, Hoel, Samuel B. Roberts, John C. Butler, Raymond, Dennis, Yamato, Kongo, Haruna, Heavy cruisers, Light forces, Second cruiser, Main body (p27).

## The clock and "Allow Execution"

The clock text is changed each frame by a small script that is saved in the .blend as `samar_clock.py`. It runs straight after the import. When you reopen the file, Blender only runs it if you allow scripts: click **Allow Execution** in the bar Blender shows on opening, or turn on Preferences > Save & Load > **Auto Run Python Scripts**. Otherwise the clock stays frozen; nothing else is affected. For renders, the script turns on Render > Lock Interface, which keeps the text change safe.

## Choices I made (worth a look)

- **The guide is Fanshaw Bay.** The tracks README calls `Taffy3_formation.csv` the formation guide, Fanshaw Bay, so that track is her.
  - Her 0647 station is 300° on the 2,500 yd circle, so the fleet centre goes 2,500 yd from her at 120°. The other carriers sit on that circle at their own 0647 bearings, kept as true bearings (fleet axis 000).
  - They hold those stations for the whole run, though the circle broke up under fire after about 0700. That's why they show grey.
- **Kalinin Bay goes on bearing 060.** Butler's report reads "000" for both her and St. Lo; one is a misread, and 060 is the only empty slot on a six-carrier circle.
- **Gambier Bay is moved off the guide.** Her CSV keeps her on the guide until 0820, which would put her placeholder inside Fanshaw Bay's. With `"station_fade"` (default), she sits on her own station, 5,000 yd from the guide at 120°, until her 0820 hit. That offset then fades out by 0845, so her track and sinking point from then on are exactly as in the file. The fade minutes show red. Set `"none"` to use the file as it is.
- **Headings come straight from `course_true`.** Where a modeled escort track reverses at a keyframe, the ship swings round within one minute. The sharpest is Samuel B. Roberts at 0750, from 003° to 191°. Blank courses keep the last course.
- **St. Lo's sinking (c.1125) isn't in the track files.** I added it as general knowledge, so she disappears if you load past 1125.
- **Groups are one placeholder each:** the cruiser column, the light forces and the p27 main body, as the track files have them.

## Not done

- **The App. 94 chart as a second ground plane.** Its grid is in `build_app94.py`, so it could be added the same way as the p27 chart.
- **A column of several placeholders for each group track.** The files give one track per group, so the spacing would be invented.
- **Rendering with EEVEE or Workbench.** The test machine has no GPU, so the test renders use Cycles on the CPU. Viewport colours use Object colour in Solid mode, which the script sets.
