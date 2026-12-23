# Battle off Samar: reconstructed tracks for Blender

22 December 2026. These tracks are digitized from the **"T.U. 77.4.3 Track Chart, Battle East of Samar, 25 October 1944"** in COMINCH Secret Information Bulletin No. 22 (page 27): https://ibiblio.org/hyperwar/USN/rep/Leyte/BatExp/img/Leyte-BE-p27.jpg. A copy of the image is in this folder.

## Files

| File | What |
|---|---|
| `Taffy3_formation.csv` | Formation guide (Fanshaw Bay), 0545-1258, one row a minute |
| `Gambier_Bay.csv` | Modeled from the formation track (see Method), 0545-0907 |
| `JPN_main_body.csv` | Japanese battleships as drawn on the chart. Only 0650 is timed; the end time 0830 is assumed |
| `JPN_heavy_cruisers_port_flank.csv` | Japanese cruiser column on Taffy 3's port flank, 0705-1000. Timed ticks on the chart, except 0800-0900, which is re-timed to an even speed (see "Cruiser re-time") |
| `JPN_second_cruiser.csv` | Second of the "Two Enemy CAs", 0901-0950. Low confidence |
| `JPN_destroyers.csv` | Japanese light forces, 0715-1000, including the 0907-0925 torpedo run |
| `Samar_fix_check.csv` | Every logged fix laid against the tracks, with offset in nm and bearing |
| `Samar_tracks_plot.png` | Left: digitized tracks over the chart, as a check. Right: tracks and fixes |
| `build_tracks.py` | The script that makes all of the above: chart pixel coordinates, georeference, interpolation |
| `Heermann.csv` | **From Heermann's own track diagram** (her action report, Enclosure G), 0554-1133 |
| `Johnston.csv`, `Hoel.csv`, `Samuel_B_Roberts.csv`, `John_C_Butler.csv`, `Raymond.csv`, `Dennis.csv` | **Modeled** from report times, ranges and relative positions; see "Escorts" below |
| `Samar_escorts_plot.png` | All tracks with the escorts. Left: whole morning. Right: 0645-0935 close up |
| `Heermann_EnclG_track_sheet1.png`, `_sheet2.png` | The two sheets of Heermann's track diagram, as read |
| `build_heermann.py`, `build_escorts.py`, `plot_escorts.py`, `heermann_diagram_offsets.json` | Scripts and data for the escort tracks |
| `App94_Yamato.csv`, `App94_Kongo.csv`, `App94_Haruna.csv` | **New:** each battleship separately, from USSBS App. 94, 0645/0650/0700-0900, one row a minute. See "Check against App. 94" |
| `App94_Taffy3_carriers.csv` | The carriers as App. 94 draws them (Kitkun Bay radar), 0700-0920. A check, not a replacement |
| `App94_digitized_points.csv` | Every point read off App. 94, with pixel position, how the time was read, and confidence |
| `Samar_app94_comparison.csv` | Each App. 94 point against the current track at the same minute: offset in nm and bearing |
| `Samar_app94_plot.png` | Current tracks and App. 94 on one plot |
| `USSBS_App94_Samar_chart.png`, `build_app94.py`, `plot_app94.py` | The chart as read (stitched from screen captures), and the scripts |
| `Samar_movement_data.csv` | Positions, courses, speeds and bearings pulled from the reports (moved here from the top of the Samar folder) |

Escort CSVs have the same columns plus `track_type`: "logged (own track diagram)" or "modeled from report times and ranges". In escort files, `point` is "keyframe" for a row tied to a source statement (the statement is in `source` and `note`), "interpolated" between keyframes, or "held" while stopped or sinking.

**Columns:**
- `time_item`, `minutes_after_0000`: Item zone time, which equals Tokyo time.
- `lat_N`, `lon_E`: decimal degrees. `lat_dm`, `lon_dm`: the same in degrees and minutes.
- `x_east_m`, `y_north_m`: metres from 11-30N 126-00E on a flat local plane. Use these directly as Blender X/Y, at 1 BU = 1 m or scaled.
- `course_true`, `speed_kts`: for the chart segment.
- `point`: "chart time label" or "interpolated".
- `source`, `confidence`, `note`.

## Method

**Georeference.** Three printed latitude lines on the chart (11-30, 11-00 and 10-30) and three meridians (125-30, 126-00 and 126-30) were found by pixel scan. I placed the meridians by the Samar coast and by thin lines that are barely visible. Positions are interpolated piecewise linearly between these lines.

**Check of the georeference.** The chart's 0545-0645 leg comes out as **352° at 13.4 kts**. Butler's log gives 350° at 14 kts. The scale and orientation hold.

**Timing.** Times come only from the chart's own time labels. Between labels, the ship is spread evenly along the drawn track. I dropped three labels as anchors because they gave impossible speeds:
- 0745: gave 9.6 then 18.5 kts.
- 0920 and 0929: gave 22-27 kts.
- 1310: gave 25 kts.

**Remaining speeds**
- Taffy 3: 13-17 kts most of the way, but 20 kts from 0902 to 0940. That is above a CVE's top speed (about 19 kts), so the chart's 0940 point is probably 1-2 nm too far along.
- Japanese cruisers: 21-34 kts. Their ticks on the chart are schematic.

**Gambier Bay (model).** Her CSV keeps her on the formation guide to 0820; I ignored her station 2,500 yd off the guide. She was hit and down to one engine at 0820 (SIB 22). From then she runs 11 kts along the same track until 0845, then lies dead in the water until she sinks about 0907. The result: she is about 2 nm astern of the formation when she stops. Her modeled sinking point is **1.7 nm** from the often-quoted 11-31N 126-12E.

**Escorts.** Added 23 Dec 2026; see "Escorts" below.

## Which fixes hold (`Samar_fix_check.csv`)

**Agree with the chart (trust):**
- **Butler's radar at 0653:** 290°, 33,000 yd, from her station 6207. It lands **1.6 nm** from the chart's Japanese main body.
- **Gambier Bay sinking, 11-31N 126-12E:** **1.7 nm** from the model. The figure may itself come from US plots, so it isn't fully independent.
- **Natoma Bay's radar at 0828:** 339°, 19 mi, measured from Taffy 2. I placed Taffy 2 using Stump's "Taffy 3 bore 300°, 17-19 mi". The result lands **3.9 nm** from the chart's main body.
- **CTF 77 plot of Center Force at 0913:** 11-43N 126-17E. It sits **6 nm** west of where the chart's main-body line ends, which fits battleships still to the northeast.
- **Taffy 2 position implied by Stump:** **8 nm** from his *corrected* 0800 position, and **24 nm** from his logged one. So use his corrected positions.

**Shifted by a constant (use the chart instead):**
- **Taffy 3's radioed 0814 position, 11-34N 126-25E:** its latitude matches the chart to 0.1'. Its longitude is **8.6 nm east**. That is a longitude offset between the radio report and the chart, not a scatter.
  - If you prefer the radio frame, add +0.146° to every longitude. Relative motion is unchanged.
  - The chart frame agrees better with Gambier Bay's quoted position and with Stump's corrected Taffy 2.
- **Japanese positions (USSBS App. 89, Kurita's battle summary, measured from Suluan light, 10-45.3N 125-57.9E):** they sit consistently **6-13 nm south or southwest** of US positions.
  - Yamato at 0645: 6.0 nm south of the chart's main body.
  - Taffy 3 as Yamato sighted it (121°, 37 km): 11.7 nm south of the chart.
  - Yamato's own position at 1148 against the US plane fix at 1145: 13.3 nm southwest.
  - So if you add Japanese-record positions later, shift them about 10-12' north to match these US tracks. The two navies' dead reckoning disagreed by about that much.

**Reject as absolute positions:**
- **Hoel's sinking, 11-46N 126-33E:** about 29 nm from where the fight was at 0855. Her report says its times and positions were "from memory" after her records went down. Treat it as unknown. Hoel sank close to the Japanese cruisers and destroyers, northeast to east of the carriers.
- **Chikuma at 0930 (combinedfleet TROM), 11-25N 126-48E:** about 39 nm east of the chart's cruisers. It is a secondary source, and wrong for this time.
- **Kurita's 0900 position, IJN grid square ヤヒセ43:** can't be converted without the grid key.

**Natoma Bay's 0916 radar:** 10.5 nm from the chart's cruisers. This check is weak, because I left out Taffy 2's movement and "main force" may not mean the cruisers.

## Japanese track facts from USSBS App. 89 (Kurita's 1YB battle summary, English extract, pp. 302-303)

- **0600:** 80 mi, bearing 358°, from Suluan light.
- **0644.5:** 60 mi, bearing 357°, from Suluan light. Seven masts sighted bearing 121°, 37 km from Yamato. Sunrise given as 0627.
- **Deployment and opening fire:** deployed in a 110° direction. Yamato opened fire at 0658. They "maneuvered to the northeast" of the enemy to keep the weather gauge.
- **0911:** all ships ordered to close in. The main body steered course 0° at 20 kts.
- **0948:** Yamato sighted another carrier force to the east.
- **Afternoon:** combat disposition 30, course 8°, 22 kts.
- **1148:** 47 mi, bearing 8°, from Suluan light.

The App. 94 chart (facing p. 318) was not read in this pass.

## Using it in Blender

- Drive each object's location from `x_east_m` and `y_north_m` against frame = `minutes_after_0000` × frames per minute. Drive Z rotation from `course_true`: Blender angle = radians(90 − course).
- The chart image can serve as a ground-plane reference. Its pixel-to-lat/long table is at the top of `build_tracks.py`.
- Individual carriers: offset each from the guide using the 5R stations in `Samar_movement_data.csv` (2,500 yd circle). Their stations after 0700 are unknown, because the circle didn't hold under fire.


## Escorts (added 23 December 2026)

**Logged vs modeled**
- **Heermann is from a primary track diagram.** Her action report (Serial 040, 1 Nov 1944; NARA scan on HyperWar) includes Enclosure G, a two-sheet "diagram of the action" with a lat/long grid, a mile scale, her track, Fanshaw Bay's track and the enemy's, all with times.
  - Its own note: the track "is based on the assumption that the track of FANSHAW BAY is reasonably correct, relative positions are approximately correct."
  - Her quartermaster's notes for 0700-0845 were destroyed by the 0845 hit, so that stretch was reconstructed after the battle.
  - I took her offset from Fanshaw Bay at each time on her diagram and added it to the Taffy 3 chart track. That keeps her in step with the formation already in these files.
  - Her diagram's Fanshaw Bay track runs about 6.7 nm east of the Taffy 3 chart, close to the radioed 0814 position. It differs in shape by up to about 2.5 nm.
- **The other six are modeled.** No track chart or position log for them was found. Each track is a set of keyframes, each tied to one statement in a report: a station, a range to the enemy at a time, or a position relative to Heermann. Between keyframes the ship's offset from the guide is interpolated, so it moves with the formation. Each keyframe's statement is in its CSV row.

**Heermann (DD-532)**
- On screen station D (about 3.4 nm, 155° from Fanshaw Bay on her diagram) until 0725. Radar contact 320°, 35,000 yd at 0725.
- 0749: backs full to avoid Hoel. 0754: seven torpedoes at a Tone-class cruiser, bearing 355°, 9,000 yd. 0800-0803: torpedoes at a Kongo-class battleship at 4,400 yd.
- Then to the formation's starboard quarter and across to the port quarter; near-collision with Johnston.
- 0845: pilot-house hit. 0902: the cruiser she was fighting turns away. Smoke across the carriers' rear; 0907-0910: engages an Atago- or Myoko-class cruiser.
- 0917: ordered to the port bow. 0940: screen formed (5R).
- 0959 to about 1045: stopped to shore bulkheads (modeled hold). Then 10-15 kts back to the formation, which she joins by about 1115.
- Check: her 0754 range to the chart's cruiser column comes out 6,600 yd, against 9,000 in her report.

**Johnston (DD-557)**
- Station F until 0650.
- 0710: opens fire at 18,000 yd. 0724: torpedoes at Kumano from about 10,000 yd. Then retires after the 14-inch hits.
- About 0835: near-collision with Heermann, placed beside Heermann. Times differ by source: Johnston c.0810, Heermann after 0826, Roberts 0840.
- About 0910: "about 2,000 yards on our port beam" of Heermann, afire amidships (Heermann report).
- About 0930: dead in the water, held there. Sinks 1010.

**Hoel (DD-533)**
- Station A until 0650. 0730: "Form on me. I bear 270 from center".
- 0745: half salvo at the leading battleship from about 9,000 yd. Her report says 0727; the logs put the attack order at 0742.
- 0805: second half salvo at a cruiser from about 6,000 yd.
- 0830: dead in the water, held there. Sinks about 0855.
- Not used:
  - Her reported sinking position, about 29 nm off.
  - Heermann's sighting of "Hoel about 4,000 yards on our port quarter" at 0907-0910, which conflicts with Hoel sinking at 0855.

**Samuel B. Roberts (DE-413)**
- Station G, "the most northwesterly screening station", until 0650.
- 0750: torpedoes at the leading cruiser from 4,000 yd. She follows about 3,000 yd behind Hoel and Johnston and is not seen through the smoke.
- Retires into smoke at about 20 kts. At 0805 the model puts her 9,150 yd from the cruisers; her report gives 10,500.
- 0840: 7,000 yd. 0855: 5,300 yd. 0900: 4,000 yd.
- Hit from 0851. Dead in the water about 0907, held there. Sinks 1005.

**John C. Butler (DE-339)**
- Station 6207 until 0653.
- 0743: closes to 13,500 yd. 0826: on Fanshaw Bay's starboard quarter when ordered to interpose. 0834: 17,000 yd. 0842: 14,000 yd. 0900: about 13,000 yd, between the cruiser and the carriers.
- 0930: on the port bow, held there to 1146.
- Her navigational track (Enclosure A of her report) is still missing; it would replace this model.

**Raymond (DE-341)**
- Station B until 0650.
- 0756: torpedoes from about 10,000 yd. 0828: 5,700 yd from a cruiser. These two come from a secondary source; no primary in hand gives them.
- 0935: port bow, after the 0917-0918 order.

**Dennis (DE-405)**
- Station C until 0650.
- 0750: DE torpedo attack; she had no torpedoes left by 0829.
- 0826-0856: about 700 yd from Butler, interposing. Hit 0856-0900; batteries out 0906.
- 0915: astern of the formation, held there.

**Known weaknesses of the escort tracks**
- **"Range from the enemy" keyframes:** each places the ship on the line from the Japanese cruiser column toward the guide, at the stated range. That fits ships placing themselves between the cruisers and the carriers, but the bearing is my assumption.
- **Speeds above the rated maximum:** these come from following the chart's cruiser track, whose time ticks imply 30+ kts.
  - Roberts: up to 27 kts for 20 minutes, 0815-0859. She could make 24, and 17 after 0851.
  - Raymond: up to 25 kts, 0903-0928.
  - Butler: up to 27 kts for 3 minutes around 0827.
  - Johnston: above 18 kts for most of 0731-0929, though she was down to about 17 kts after the 0730 hits.
- **Between keyframes:** positions are interpolated, so a ship moves in straight lines relative to the guide. Real zigzags and smoke runs are not shown.
- **Ship-to-ship spacing:** the modeled ships can pass close to each other where no source puts them together. Only these placements are sourced: Heermann-Johnston (0835, 0910) and Butler-Dennis (0826-0900).

## Check against App. 94 (added 23 December 2026)

**Source.** USSBS, *The Campaigns of the Pacific War* (1946), Appendix 94, "The Battle off Samar, 25 October 1944", facing p. 318. Its title block says it was compiled from the track charts of Yamato, Kongo and Haruna and the radar track of USS Kitkun Bay, with coordinates from the Yamato plot. Read from the ibiblio HyperWar PDF of the book (PDF page 351). That copy is a low-resolution scan: printed times and ship names read well, but many 10-minute tick numbers are blurred, so some ticks were assigned by spacing. `App94_digitized_points.csv` says for each point how its time was read.

**Georeference.** The chart's own grid (10-minute lines, 125-50E to 126-30E, 11-20N to 11-50N), piecewise between lines, with the slight skew of the scan allowed for. Grid reading is good to about 0.2 nm.

**What it confirms**
- **Same frame as SIB 22 p27.** The carrier ellipses sit within 0.5-1.5 nm of the p27 formation track at 0700, about 0740 and 0805. App. 89's Suluan-light frame, 6-13 nm further south, is the odd one out, as suspected.
- **Shape of the action.** Carriers east then south then southwest; battleships east along about 11-47N, then south; cruisers down the carriers' port (east) side. All the same as p27.
- **Battleship timing (the main gap).** Kongo has a clean run of 10-minute ticks from 0700 to 0900: 20-26 kts throughout, which fits a fast battleship at flank. Yamato's printed times (0645, 0706, 0730, 0800, 0900) give 21-26 kts, with one stretch near 29 kts at 0840-0900 that rests on a blurred tick. Haruna gives 20-29 kts. The current `JPN_main_body.csv` has a single track at an assumed 19.3 kts.
- **Cruiser timing.** App. 94 prints times at the cruiser symbols: Haguro 0800 (Chikuma, Tone, Chokai with her), then Chokai 0900, Chikuma 0857, Tone 0900, Haguro 0900. Straight-line speeds from 0800 to 0900 are 21-27 kts. The p27 cruiser track's 0800 and 0900 points are 25.4 nm apart in a straight line, the same average. So the hour is right; the 34-kt stretches inside it come from uneven tick spacing on p27, not a real burst. The drawn p27 path between those points is longer, 28.7 nm.

**What it changes**
- **The "main body" is three ships, and the p27 line is Yamato's.** 0730-0806, the p27 main body is within 0.5-2.4 nm of Yamato. Before that it runs about 4.5 nm ahead of Yamato at 0706. After 0800 they part: Yamato turned north to evade torpedoes (apex about 0806, "dive bombers, no bombs"), then ran south along about 126-19.5E to 11-28N at 0900, while the p27 line heads southeast. Kongo was 5-8 nm northeast of the p27 line 0710-0800 (11-53N, close to the p27 cruiser line), then came south along 126-24E to 11-27N at 0900. Haruna was south of Yamato and finished furthest south, at 11-22N 126-25E at 0900.
- **Cruisers at 0900 sit about 4-5 nm northwest of the p27 cruiser point** (Tone 11-23.1N 126-11.2E, Haguro 11-21.4N 126-10.8E, against p27 11-20.2N 126-15.0E). Tone is then about 6 nm east of App. 94's 0900 carriers, which fits the US reports of cruisers closing to about 10,000 yd.
- **Carriers after 0805.** App. 94 runs 2-4 nm south-southwest of p27 by 0830-0920, and its spacing implies 19-21 kts. The carriers' top speed was about 17.5-19 kts; p27 implies 15-19 kts. **Keep p27 for the carriers.** App. 94's later carrier positions look slightly overspread.

**Not used.** After 0900 the cruiser tracks run southwest to about 11-13N and loop back ("cruisers rejoin 0912", "Haguro and Tone turn away 0921"). The tick numbers there are unreadable in this scan, and the printed times would need more than 35 kts, so this part is not digitized. The two small unnamed symbols at 0745 and 0802 lie 3-5 nm from the p27 light-forces track. A third, near "Desron 10 torpedo attack", has a label that reads 08?6 or 09?6. It is entered as 0906 at low confidence.

**For Blender**
- Battleships 0645-0900: use `App94_Yamato.csv`, `App94_Kongo.csv` and `App94_Haruna.csv` in place of `JPN_main_body.csv`. Confidence: medium (Kongo), medium-low (Yamato, Haruna between printed times).
- Cruisers: `JPN_heavy_cruisers_port_flank.csv` is now re-timed 0800-0900 (see "Cruiser re-time"). Optionally move the 0900 end about 4 nm northwest toward App. 94's Tone and Haguro.
- Carriers and escorts: unchanged. p27 agrees with App. 94 to 1.5 nm before 0805, and is the better source after.
- Remaining frame uncertainty between the Japanese and US plots: about 2-5 nm.

## Cruiser re-time (added 23 December 2026)

- **What changed.** In `JPN_heavy_cruisers_port_flank.csv`, rows 0801-0859 are spread evenly along the same drawn path between the 0800 and 0900 chart times. `point` reads "re-timed (even speed)". The path and the 0800 and 0900 positions are unchanged. The speed is now a steady 28.7 kts, where it used to range from 25 to 34 kts.
- **Why 28.7 and not 25.** The drawn path is 28.7 nm long. Holding 25 kts on it would put the cruisers 4 nm short of the 0900 chart time. The 25 kts in App. 94 is the straight-line distance between the two points. 28.7 kts is within these cruisers' top speed of about 34-35 kts.
- **The cost.** The p27 0850 time label is no longer kept exactly. At 0850 the cruisers are now 0.25 nm from where that label put them. The largest shift anywhere in the hour is 0.8 nm, at 0814.
- **Escorts rebuilt.** Several modeled escort keyframes are placed by range from the cruisers (Hoel 0805; Roberts 0750 and 0805-0900; Butler 0834-0900; Raymond 0828). `build_escorts.py` was rerun on the re-timed file. Escort positions moved by at most 0.21 nm (Hoel near 0805), and the top speeds barely change: Hoel goes from 26.8 to 27.3 kts and Roberts from 27.0 to 27.1. Heermann is unchanged. `Samar_escorts_plot.png` and `Samar_app94_plot.png` were redrawn.
- **Old version.** The cruiser file, the six modeled escort files and the escorts plot from before the re-time are in `archive/previous_cruiser_timing/`, with `_before_retime` in their names. That archive is kept in the project folder only, not in the GitHub repo.
- **Rebuilding.** `build_tracks.py` still writes the original tick timing. After running it, run `retime_cruisers.py` in this folder, then `build_escorts.py`.
