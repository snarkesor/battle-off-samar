"""
Battle off Samar, 25 October 1944: track importer for Blender.

Reads the track CSVs in ../tracks/ and builds an animated scene:
one animated empty per ship or group, a placeholder hull under each empty,
optional track lines, name labels, a clock, the SIB 22 p27 chart as a
georeferenced ground plane, and a top-down camera.

Tested with Blender 5.3 (bpy module) and Blender 4.2 LTS. It uses only
API that exists in 4.2 and later. Older 3.x versions are not supported.

How to run: see README_blender.md beside this file. In short, open
Blender's Scripting tab, open this file, set TRACKS_DIR below if needed,
and press Run Script. Running it again updates the animation in place and
keeps any models you have parented to the ship empties.

Frame of reference (from README_Samar_tracks.md):
  x_east_m, y_north_m are metres east and north of 11-30N 126-00E.
  Blender X = east, Y = north, Z = up.
  Ship heading: Blender Z rotation = radians(90 - course_true), so a
  placeholder's bow points along its local +X axis.
"""

import csv
import math
import os
import re
import sys

try:
    import bpy
except ImportError:      # lets the parsing and keyframe maths be tested outside Blender
    bpy = None


# =============================================================================
# SETTINGS: change these, then run the script again
# =============================================================================

# Folder that holds the track CSVs. Leave as None to look for ../tracks next
# to this script or next to the saved .blend file.
TRACKS_DIR = None

# Metres per Blender unit. 1.0 means ships and distances are true size, so a
# real-scale model (a 115 m Fletcher) drops in with no rescaling, and the
# Ocean modifier and camera lenses behave as in reality. The whole action
# spans about 70 km, which single-precision floats hold to about 5 mm.
# Set 10.0 if you prefer a smaller scene; the unit display is set to match.
METRES_PER_BU = 1.0

# Time span to load, in Item (Tokyo) time, "HHMM".
START_TIME = "0645"
END_TIME = "0900"

# Animation timing. 24 frames per minute at 24 fps plays one minute of the
# battle per second, so 0645-0900 runs 135 s. Set to 1440 for real time.
FRAMES_PER_MINUTE = 24
SCENE_FPS = 24
START_FRAME = 1

# Battleships: "app94" uses Yamato, Kongo and Haruna one by one from USSBS
# App. 94 (best for 0645-0900). "p27" uses the single main-body line from
# the SIB 22 chart. "both" loads all four.
BATTLESHIP_SOURCE = "app94"

# The App. 94 radar plot of the carriers, as a check against the p27 track.
LOAD_APP94_CARRIER_CHECK = False

# The five carriers with no track of their own (St. Lo, Kalinin Bay, White
# Plains, Kitkun Bay, Fanshaw Bay) are held on their 0647 stations around the
# formation guide. Set False to show only the guide.
HOLD_CARRIERS_ON_STATION = True

# Gambier Bay's file keeps her on the formation guide until her 0820 hit, so
# she would sit on top of Fanshaw Bay. "station_fade" puts her on her own
# 0647 station until 0820, then fades that offset out by 0845, so her modeled
# track from 0845 and her sinking point stay as in the file. "none" uses the
# file exactly.
GAMBIER_BAY_STATION_MODE = "station_fade"

# How the markers are sized. "overview" is for the whole battle from the
# top-down camera: placeholders drawn 20 times true size, wide track lines,
# big labels. "close" is for shots near the ships: placeholders true size,
# thin lines, small labels. Either way, only the placeholders, lines and
# labels change; the animation and any model you swap in stay true size.
VIEW_PRESET = "overview"
PRESETS = {
    "overview": dict(exaggeration=20.0, line_width_m=120.0, label_size_m=1100.0),
    "close":    dict(exaggeration=1.0, line_width_m=6.0, label_size_m=60.0),
}
# Set any of these to a number to override the preset.
PLACEHOLDER_EXAGGERATION = None
TRACK_LINE_WIDTH_M = None
LABEL_SIZE_M = None

# Colour placeholders by "confidence" (changes minute by minute with each
# row's confidence) or by "side" (US blue, Japanese red).
COLOR_MODE = "confidence"

DRAW_TRACK_LINES = True
ADD_NAME_LABELS = True

ADD_CLOCK = True      # a time readout in the corner of the top-down camera

ADD_CHART_PLANE = True
CHART_PLANE_Z_M = -2.0

ADD_CAMERA_AND_LIGHT = True

# Hide each ship before its track starts and after it ends (or sinks).
HIDE_OUTSIDE_TRACK = True

# Swap in real models: name a collection in this .blend that holds the model,
# the ships to put it on, the axis the model's bow points along, and a scale.
# Each ship gets an instance of the collection parented to its empty, and its
# placeholder is hidden. Example for a Fletcher model in a collection called
# "Fletcher" whose bow points along -Y:
#   MODEL_SWAPS = {
#       "Fletcher": {"ships": ["Johnston", "Hoel", "Heermann"],
#                    "forward_axis": "-Y", "scale": 1.0},
#   }
MODEL_SWAPS = {}


# =============================================================================
# Data about the ships and files
# =============================================================================

# Ship classes: length, beam, draft and freeboard in metres, for placeholders.
CLASSES = {
    "CVE":  dict(label="Casablanca-class escort carrier", length=156.1, beam=19.9, draft=6.9, freeboard=11.0, kind="carrier"),
    "DD":   dict(label="Fletcher-class destroyer", length=114.8, beam=12.0, draft=4.2, freeboard=5.5, kind="warship"),
    "DE":   dict(label="John C. Butler-class destroyer escort", length=93.3, beam=11.2, draft=4.1, freeboard=5.0, kind="warship"),
    "BB_Y": dict(label="Yamato-class battleship", length=263.0, beam=38.9, draft=10.4, freeboard=10.0, kind="warship"),
    "BB_K": dict(label="Kongo-class battleship", length=222.0, beam=31.0, draft=9.7, freeboard=8.5, kind="warship"),
    "CA":   dict(label="Heavy cruiser (Tone/Myoko/Takao size)", length=202.0, beam=20.0, draft=6.5, freeboard=7.5, kind="warship"),
    "DD_J": dict(label="Destroyer (Kagero/Yugumo size)", length=119.0, beam=10.8, draft=3.8, freeboard=5.0, kind="warship"),
}

# One entry per track. "track_type" is how the track was made, as the
# tracks README describes it; escort files carry their own, which wins.
TRACKS = [
    # key, file, display name, side, class, track type
    dict(key="Fanshaw Bay", file="Taffy3_formation.csv", name="Fanshaw Bay (formation guide)", side="US", cls="CVE",
         track_type="charted (SIB 22 p27 formation track)"),
    dict(key="Gambier Bay", file="Gambier_Bay.csv", name="Gambier Bay", side="US", cls="CVE",
         track_type="modeled from the formation track and damage times"),
    dict(key="Heermann", file="Heermann.csv", name="Heermann", side="US", cls="DD", track_type=None),
    dict(key="Johnston", file="Johnston.csv", name="Johnston", side="US", cls="DD", track_type=None),
    dict(key="Hoel", file="Hoel.csv", name="Hoel", side="US", cls="DD", track_type=None),
    dict(key="Samuel B. Roberts", file="Samuel_B_Roberts.csv", name="Samuel B. Roberts", side="US", cls="DE", track_type=None),
    dict(key="John C. Butler", file="John_C_Butler.csv", name="John C. Butler", side="US", cls="DE", track_type=None),
    dict(key="Raymond", file="Raymond.csv", name="Raymond", side="US", cls="DE", track_type=None),
    dict(key="Dennis", file="Dennis.csv", name="Dennis", side="US", cls="DE", track_type=None),
    dict(key="Taffy 3 (App. 94)", file="App94_Taffy3_carriers.csv", name="Taffy 3 carriers (App. 94 radar plot)", side="US", cls="CVE",
         track_type="charted (USSBS App. 94, Kitkun Bay radar)", optional="app94_carriers"),
    dict(key="Yamato", file="App94_Yamato.csv", name="Yamato", side="JPN", cls="BB_Y",
         track_type="charted (USSBS App. 94, from Yamato's track chart)", optional="bb_app94"),
    dict(key="Kongo", file="App94_Kongo.csv", name="Kongo", side="JPN", cls="BB_K",
         track_type="charted (USSBS App. 94, from Kongo's track chart)", optional="bb_app94"),
    dict(key="Haruna", file="App94_Haruna.csv", name="Haruna", side="JPN", cls="BB_K",
         track_type="charted (USSBS App. 94, from Haruna's track chart)", optional="bb_app94"),
    dict(key="Main body (p27)", file="JPN_main_body.csv", name="Japanese main body (p27, group)", side="JPN", cls="BB_Y",
         track_type="charted (SIB 22 p27), times after 0650 assumed", optional="bb_p27", group=True),
    dict(key="Heavy cruisers", file="JPN_heavy_cruisers_port_flank.csv", name="Japanese heavy cruisers (group)", side="JPN", cls="CA",
         track_type="charted (SIB 22 p27), 0800-0900 re-timed to an even speed", group=True),
    dict(key="Second cruiser", file="JPN_second_cruiser.csv", name="Second enemy cruiser (p27)", side="JPN", cls="CA",
         track_type="charted (SIB 22 p27), low confidence"),
    dict(key="Light forces", file="JPN_destroyers.csv", name="Japanese light forces (group)", side="JPN", cls="DD_J",
         track_type="charted (SIB 22 p27)", group=True),
]

# Carrier stations at first contact, 0647: circle 2.5 (2,500 yd) from the
# fleet centre, true bearing (Samar_movement_data.csv, from Butler's report).
# Kalinin Bay reads "000" there, the same as St. Lo; one is a misread. 060 is
# the only empty slot on a six-carrier circle, so Kalinin Bay goes there.
CARRIER_STATIONS = {
    "St. Lo": 0.0,
    "Kalinin Bay": 60.0,      # inferred, see above
    "Gambier Bay": 120.0,
    "Kitkun Bay": 180.0,
    "White Plains": 240.0,
    "Fanshaw Bay": 300.0,     # the guide; the formation track is her track
}
CARRIER_CIRCLE_YD = 2500.0
GAMBIER_BAY_HIT_MIN = 8 * 60 + 20      # 0820, from the Gambier Bay CSV notes
GAMBIER_BAY_FADE_END_MIN = 8 * 60 + 45

# Sinkings shown as timeline markers. All but St. Lo are the last row of
# that ship's file; St. Lo (kamikaze, sank about 1125) is not in the track
# files and is general knowledge.
SINKINGS = {
    "Hoel": ("0855", "Hoel sinks (c.0855)"),
    "Gambier Bay": ("0907", "Gambier Bay sinks (c.0907)"),
    "Samuel B. Roberts": ("1005", "Samuel B. Roberts sinks (1005)"),
    "Johnston": ("1010", "Johnston sinks (1010)"),
    "St. Lo": ("1125", "St. Lo sinks (c.1125)"),
}

# Confidence tiers. "assumed" is for the carriers held on their stations.
TIERS = {"high": 3, "medium": 2, "medium-low": 1, "low": 0, "assumed": -1}
TIER_NAMES = {v: k for k, v in TIERS.items()}
TIER_COLORS = {      # linear RGBA
    3: (0.05, 0.45, 0.12, 1.0),   # high: green
    2: (0.75, 0.55, 0.02, 1.0),   # medium: amber
    1: (0.80, 0.22, 0.02, 1.0),   # medium-low: orange
    0: (0.60, 0.02, 0.02, 1.0),   # low: red
    -1: (0.25, 0.25, 0.25, 1.0),  # assumed: grey
}
SIDE_COLORS = {"US": (0.05, 0.20, 0.70, 1.0), "JPN": (0.65, 0.04, 0.04, 1.0)}
TRACK_LINE_COLORS = {"US": (0.10, 0.35, 0.90, 1.0), "JPN": (0.90, 0.10, 0.08, 1.0)}

# Georeference of the SIB 22 p27 chart image (1013 x 1185 px), copied from
# build_tracks.py: pixel position of printed latitude and longitude lines.
CHART_IMAGE = "SIB22_p27_Taffy3_track_chart.jpg"
CHART_LAT = [(356.5, 11.5), (728.5, 11.0), (1097.0, 10.5)]
CHART_LON = [(142.5, 125.5), (508.75, 126.0), (879.0, 126.5)]
LAT0, LON0 = 11.5, 126.0

YD = 0.9144
PREFIX = "Samar"


# =============================================================================
# Pure Python: parsing and the maths (no bpy)
# =============================================================================

def hhmm_to_min(s):
    s = s.strip()
    return int(s[:2]) * 60 + int(s[2:4])


def min_to_hhmm(m):
    m = int(math.floor(m + 1e-9))
    return "%02d%02d" % (m // 60, m % 60)


def confidence_tier(text):
    """Map a row's confidence text to a tier (3 high ... 0 low).

    'interpolated between 0710 (medium-low) and 0800 (high)' takes the lower
    end. Text such as 'low (model)' or 'medium-low (formation guide; ...)'
    takes its first word.
    """
    t = (text or "").strip().lower()
    found = re.findall(r"\((high|medium-low|medium|low)\)", t)
    if t.startswith("interpolated") and found:
        return min(TIERS[f] for f in found)
    m = re.match(r"(high|medium-low|medium|low)\b", t)
    if m:
        return TIERS[m.group(1)]
    return TIERS["low"]


def course_to_rot_z(course_deg):
    """Blender Z rotation (radians) for a true course: radians(90 - course)."""
    return math.radians(90.0 - course_deg)


def unwrap(angles):
    """Remove 2*pi jumps so a turn through north doesn't spin the ship."""
    out = []
    for a in angles:
        if out:
            prev = out[-1]
            while a - prev > math.pi:
                a -= 2 * math.pi
            while a - prev < -math.pi:
                a += 2 * math.pi
        out.append(a)
    return out


def read_track(path):
    """Rows as dicts with t (minutes), x, y (metres), course (deg or None), tier, point, note."""
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            c = (r.get("course_true") or "").strip()
            rows.append(dict(
                t=int(r["minutes_after_0000"]),
                x=float(r["x_east_m"]),
                y=float(r["y_north_m"]),
                course=float(c) if c else None,
                speed=float(r["speed_kts"]) if (r.get("speed_kts") or "").strip() else None,
                tier=confidence_tier(r.get("confidence", "")),
                confidence=r.get("confidence", ""),
                point=r.get("point", ""),
                track_type=r.get("track_type", ""),
                note=r.get("note", ""),
            ))
    rows.sort(key=lambda r: r["t"])
    return rows


def fill_courses(rows):
    """Blank courses (ships held or dead in the water) keep the last course.
    A blank at the start takes the first course given, or the direction of
    motion, or 0."""
    last = None
    for r in rows:
        if r["course"] is None:
            r["course"] = last
        else:
            last = r["course"]
    first = next((r["course"] for r in rows if r["course"] is not None), None)
    if first is None and len(rows) > 1:
        dx, dy = rows[1]["x"] - rows[0]["x"], rows[1]["y"] - rows[0]["y"]
        first = math.degrees(math.atan2(dx, dy)) % 360 if (dx or dy) else 0.0
    for r in rows:
        if r["course"] is None:
            r["course"] = first if first is not None else 0.0
    return rows


def clip_rows(rows, t0, t1):
    return [r for r in rows if t0 <= r["t"] <= t1]


def offset_from_bearing(bearing_deg, range_m):
    b = math.radians(bearing_deg)
    return range_m * math.sin(b), range_m * math.cos(b)


def carrier_offset_from_guide(ship):
    """Offset (east, north, metres) of a carrier's 0647 station from the
    guide, Fanshaw Bay. Fleet centre = guide minus Fanshaw Bay's station."""
    r = CARRIER_CIRCLE_YD * YD
    fx, fy = offset_from_bearing(CARRIER_STATIONS["Fanshaw Bay"], r)
    sx, sy = offset_from_bearing(CARRIER_STATIONS[ship], r)
    return sx - fx, sy - fy


def held_on_station_rows(guide_rows, ship):
    dx, dy = carrier_offset_from_guide(ship)
    out = []
    for g in guide_rows:
        r = dict(g)
        r.update(x=g["x"] + dx, y=g["y"] + dy, tier=TIERS["assumed"],
                 confidence="assumed: held on her 0647 station (2,500 yd circle) around the guide",
                 point="held on station")
        out.append(r)
    return out


def gambier_bay_station_fade(rows):
    """Gambier Bay on her own station until 0820, offset fading out by 0845."""
    dx, dy = carrier_offset_from_guide("Gambier Bay")
    out = []
    for r in rows:
        t = r["t"]
        if t <= GAMBIER_BAY_HIT_MIN:
            k = 1.0
        elif t >= GAMBIER_BAY_FADE_END_MIN:
            k = 0.0
        else:
            k = 1.0 - (t - GAMBIER_BAY_HIT_MIN) / float(GAMBIER_BAY_FADE_END_MIN - GAMBIER_BAY_HIT_MIN)
        r = dict(r)
        r["x"] += k * dx
        r["y"] += k * dy
        if 0 < k < 1:
            r["confidence"] = "low (station offset fading out after the 0820 hit; script's choice)"
            r["tier"] = TIERS["low"]
        out.append(r)
    return out


def minute_to_frame(t, start_min, fpm=None, start_frame=None):
    fpm = FRAMES_PER_MINUTE if fpm is None else fpm
    start_frame = START_FRAME if start_frame is None else start_frame
    return start_frame + (t - start_min) * fpm


def keyframes_for(rows, start_min, scale, fpm=None, start_frame=None):
    """(frame, x, y, rot_z, tier) for each row, in Blender units."""
    rots = unwrap([course_to_rot_z(r["course"]) for r in rows])
    return [(minute_to_frame(r["t"], start_min, fpm, start_frame), r["x"] / scale, r["y"] / scale, rz, r["tier"])
            for r, rz in zip(rows, rots)]


def chart_px_to_ll(px, py):
    def interp(v, tab):
        tab = sorted(tab)
        if v <= tab[0][0]:
            a, b = tab[0], tab[1]
        elif v >= tab[-1][0]:
            a, b = tab[-2], tab[-1]
        else:
            for i in range(len(tab) - 1):
                if tab[i][0] <= v <= tab[i + 1][0]:
                    a, b = tab[i], tab[i + 1]
                    break
        return a[1] + (v - a[0]) * (b[1] - a[1]) / (b[0] - a[0])
    return interp(py, CHART_LAT), interp(px, CHART_LON)


def ll_to_xy(lat, lon):
    """Metres east/north of 11-30N 126-00E, the same formula as build_tracks.py."""
    return (lon - LON0) * 60 * 1852 * math.cos(math.radians(LAT0)), (lat - LAT0) * 60 * 1852


def chart_grid(width_px, height_px):
    """Vertices (x_m, y_m) and UVs for a grid that reproduces the chart's
    piecewise-linear georeference exactly: one vertex row and column at each
    printed grid line plus the image edges."""
    xs = [0.0] + [p for p, _ in sorted(CHART_LON)] + [float(width_px)]
    ys = [0.0] + [p for p, _ in sorted(CHART_LAT)] + [float(height_px)]
    verts, uvs = [], []
    for py in ys:
        for px in xs:
            lat, lon = chart_px_to_ll(px, py)
            verts.append(ll_to_xy(lat, lon))
            uvs.append((px / width_px, 1.0 - py / height_px))
    return xs, ys, verts, uvs


def select_tracks():
    out = []
    for spec in TRACKS:
        opt = spec.get("optional")
        if opt == "app94_carriers" and not LOAD_APP94_CARRIER_CHECK:
            continue
        if opt == "bb_app94" and BATTLESHIP_SOURCE not in ("app94", "both"):
            continue
        if opt == "bb_p27" and BATTLESHIP_SOURCE not in ("p27", "both"):
            continue
        out.append(spec)
    return out


def load_all(tracks_dir, t0, t1):
    """Every ship to build: list of dicts with spec, rows (clipped), full first/last time."""
    ships = []
    guide_rows = None
    for spec in select_tracks():
        path = os.path.join(tracks_dir, spec["file"])
        if not os.path.exists(path):
            print("[Samar] missing file, skipped:", path)
            continue
        rows = fill_courses(read_track(path))
        if spec["key"] == "Fanshaw Bay":
            guide_rows = rows
        if spec["key"] == "Gambier Bay" and GAMBIER_BAY_STATION_MODE == "station_fade":
            rows = gambier_bay_station_fade(rows)
        track_type = spec["track_type"] or (rows[0]["track_type"] if rows else "")
        ships.append(dict(spec=dict(spec, track_type=track_type), rows=clip_rows(rows, t0, t1),
                          first=rows[0]["t"], last=rows[-1]["t"]))
    if HOLD_CARRIERS_ON_STATION and guide_rows:
        for name in ("St. Lo", "Kalinin Bay", "White Plains", "Kitkun Bay"):
            rows = held_on_station_rows(guide_rows, name)
            if name == "St. Lo":   # sank about 1125
                rows = [r for r in rows if r["t"] <= hhmm_to_min(SINKINGS["St. Lo"][0])]
            spec = dict(key=name, file="(held on station from Taffy3_formation.csv)", name=name, side="US", cls="CVE",
                        track_type="assumed: no track; held on her 0647 station around the guide")
            ships.append(dict(spec=spec, rows=clip_rows(rows, t0, t1), first=rows[0]["t"], last=rows[-1]["t"]))
    return [s for s in ships if s["rows"]]


# =============================================================================
# Blender side
# =============================================================================

def _preset(name):
    explicit = {"exaggeration": PLACEHOLDER_EXAGGERATION, "line_width_m": TRACK_LINE_WIDTH_M,
                "label_size_m": LABEL_SIZE_M}[name]
    if explicit is not None:
        return float(explicit)
    return PRESETS.get(VIEW_PRESET, PRESETS["overview"])[name]


def _find_tracks_dir():
    cands = []
    if TRACKS_DIR:
        cands.append(TRACKS_DIR)
    if os.environ.get("SAMAR_TRACKS_DIR"):
        cands.append(os.environ["SAMAR_TRACKS_DIR"])
    here = None
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        pass
    if bpy is not None:
        for t in bpy.data.texts:
            if t.filepath and os.path.basename(t.filepath).startswith("samar_import"):
                cands.append(os.path.join(os.path.dirname(bpy.path.abspath(t.filepath)), "..", "tracks"))
        if bpy.data.filepath:
            d = os.path.dirname(bpy.data.filepath)
            cands += [os.path.join(d, "..", "tracks"), os.path.join(d, "tracks")]
    if here:
        cands += [os.path.join(here, "..", "tracks"), os.path.join(here, "tracks")]
    for c in cands:
        c = os.path.normpath(c)
        if os.path.exists(os.path.join(c, "Taffy3_formation.csv")):
            return c
    raise RuntimeError("Samar import: can't find the tracks folder. Set TRACKS_DIR at the top of the script "
                       "to the folder that holds Taffy3_formation.csv. Looked in: " + "; ".join(cands))


def _parse_cli():
    """blender -b -P samar_import.py -- --tracks DIR --save FILE.blend --start 0645 --end 0900"""
    global TRACKS_DIR, START_TIME, END_TIME
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {}
    i = 0
    while i < len(argv):
        if argv[i].startswith("--") and i + 1 < len(argv):
            opts[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            i += 1
    if "tracks" in opts:
        TRACKS_DIR = opts["tracks"]
    if "start" in opts:
        START_TIME = opts["start"]
    if "end" in opts:
        END_TIME = opts["end"]
    return opts


def _fcurves(obj):
    """F-curves of an object's action in 4.2-5.x. Blender 4.4 added action
    slots and 5.0 removed Action.fcurves, so use the channel bag when it
    exists."""
    ad = obj.animation_data
    if ad is None or ad.action is None:
        return []
    if getattr(ad, "action_slot", None) is not None:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        return list(cb.fcurves) if cb else []
    return list(ad.action.fcurves)


def _set_interpolation(obj):
    """Linear motion between the one-minute rows; colour, confidence and
    visibility switch at the row, not in between. (keyframe_insert ignores
    the user's default interpolation, so it is set here.)"""
    for fc in _fcurves(obj):
        kind = "LINEAR" if fc.data_path in ("location", "rotation_euler") else "CONSTANT"
        for kp in fc.keyframe_points:
            kp.interpolation = kind
        fc.update()


def _collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    parent = parent or bpy.context.scene.collection
    if col.name not in parent.children:
        parent.children.link(col)
    return col


def _link_only(obj, col):
    for c in list(obj.users_collection):
        if c != col:
            c.objects.unlink(obj)
    if obj.name not in col.objects:
        col.objects.link(obj)


def _remove_generated(role):
    for obj in [o for o in bpy.data.objects if o.get("samar_role") == role]:
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            for coll in (bpy.data.meshes, bpy.data.curves):
                if data.name in coll and coll[data.name] == data:
                    coll.remove(data)
                    break


def _material(name, rgba, use_object_color=False, image=None):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True        # always on from 5.0
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (-300, 0)
    bsdf.inputs["Roughness"].default_value = 0.6
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if image is not None:
        # unlit, so the chart reads the same whatever the lighting
        nt.nodes.remove(bsdf)
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.location = (-300, 0)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-650, 0)
        tex.image = image
        nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    elif use_object_color:
        info = nt.nodes.new("ShaderNodeObjectInfo")
        info.location = (-650, 0)
        nt.links.new(info.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = rgba
    return mat


def _hull_mesh(name, cls_key, exaggeration):
    """Low-poly hull, bow along +X, waterline at Z=0, plus a superstructure
    block (an island to starboard for carriers)."""
    c = CLASSES[cls_key]
    s = exaggeration / METRES_PER_BU
    L, B, d, f = c["length"] * s, c["beam"] * s, c["draft"] * s, c["freeboard"] * s
    # deck outline, stern to bow, port side then back along starboard
    outline = [(-0.5, 0.40), (-0.30, 0.5), (0.20, 0.5), (0.40, 0.30), (0.5, 0.0),
               (0.40, -0.30), (0.20, -0.5), (-0.30, -0.5), (-0.5, -0.40)]
    n = len(outline)
    verts = [(u * L, v * B, f) for u, v in outline] + [(u * L * 0.97, v * B * 0.8, -d) for u, v in outline]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    # superstructure
    if c["kind"] == "carrier":
        x0, x1, y0, y1, h = 0.05 * L, 0.20 * L, -0.50 * B, -0.30 * B, f + 0.6 * f
    else:
        x0, x1, y0, y1, h = -0.10 * L, 0.18 * L, -0.22 * B, 0.22 * B, f + 0.9 * f
    k = len(verts)
    verts += [(x0, y0, f), (x1, y0, f), (x1, y1, f), (x0, y1, f),
              (x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)]
    faces += [(k, k + 3, k + 2, k + 1), (k + 4, k + 5, k + 6, k + 7), (k, k + 1, k + 5, k + 4),
              (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6), (k + 3, k, k + 4, k + 7)]
    me = bpy.data.meshes.new(name + " (new)")
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    return me


def _rig(name, col):
    """The animated empty for a ship: get it if it exists (keeping its
    children), otherwise make it. Old animation is cleared."""
    rig = bpy.data.objects.get(name)
    if rig is None or rig.type != "EMPTY":
        rig = bpy.data.objects.new(name, None)
    _link_only(rig, col)
    rig.empty_display_type = "PLAIN_AXES"      # its +X axis is the bow direction
    rig.empty_display_size = 150.0 / METRES_PER_BU
    rig.rotation_mode = "XYZ"
    rig.scale = (1, 1, 1)
    rig["samar_role"] = "rig"
    if rig.animation_data:
        rig.animation_data_clear()
    return rig


def _key(obj, path, frame, index=-1):
    obj.keyframe_insert(data_path=path, frame=frame, index=index)


def _build_ship(ship, cols, start_min, mats):
    spec, rows = ship["spec"], ship["rows"]
    name = spec["key"]
    col = cols[spec["side"]]
    rig = _rig(name, col)
    cls = CLASSES[spec["cls"]]
    rig["samar_name"] = spec["name"]
    rig["samar_side"] = spec["side"]
    rig["samar_class"] = cls["label"]
    rig["samar_length_m"] = cls["length"]
    rig["samar_track_file"] = spec["file"]
    rig["samar_track_type"] = spec["track_type"]
    rig["samar_group_track"] = bool(spec.get("group"))
    rig["samar_track_first"] = min_to_hhmm(ship["first"])
    rig["samar_track_last"] = min_to_hhmm(ship["last"])
    rig["samar_confidence_tier"] = 0
    rig["samar_confidence_tier_meaning"] = "3 high, 2 medium, 1 medium-low, 0 low, -1 assumed"

    keys = keyframes_for(rows, start_min, METRES_PER_BU)
    for fr, x, y, rz, tier in keys:
        rig.location = (x, y, 0.0)
        rig.rotation_euler = (0.0, 0.0, rz)
        _key(rig, "location", fr)
        _key(rig, "rotation_euler", fr, index=2)
    last_tier = None
    for fr, x, y, rz, tier in keys:
        if tier != last_tier:
            rig["samar_confidence_tier"] = tier
            _key(rig, '["samar_confidence_tier"]', fr)
            rig.color = TIER_COLORS[tier] if COLOR_MODE == "confidence" else SIDE_COLORS[spec["side"]]
            _key(rig, "color", fr)
            last_tier = tier
    if HIDE_OUTSIDE_TRACK:
        f_first, f_last = keys[0][0], keys[-1][0]
        scene = bpy.context.scene
        rig.scale = (1, 1, 1)
        _key(rig, "scale", f_first)
        if f_first > scene.frame_start:
            rig.scale = (0, 0, 0)
            _key(rig, "scale", f_first - 1)
        if f_last < scene.frame_end:
            rig.scale = (0, 0, 0)
            _key(rig, "scale", f_last + 1)
        rig.scale = (1, 1, 1)
    _set_interpolation(rig)

    # placeholder hull (child, no animation of its own)
    ph_name = name + " placeholder"
    ph = bpy.data.objects.get(ph_name)
    me = _hull_mesh(ph_name, spec["cls"], _preset("exaggeration"))
    if ph is None:
        ph = bpy.data.objects.new(ph_name, me)
    else:
        old = ph.data
        ph.data = me
        if old is not None and old.users == 0:
            bpy.data.meshes.remove(old)
    me.name = ph_name
    _link_only(ph, col)
    ph.parent = rig
    ph.matrix_parent_inverse.identity()
    ph.location = (0, 0, 0)
    ph.rotation_euler = (0, 0, 0)
    ph["samar_role"] = "placeholder"
    ph.hide_viewport = False     # a model swap below hides it again
    ph.hide_render = False
    me.materials.clear()
    me.materials.append(mats["ship"])
    # The object colour drives the material, so copy the rig's colour keys
    # by driving the placeholder colour from the rig.
    if ph.animation_data:
        ph.animation_data_clear()
    for i in range(4):
        fc = ph.driver_add("color", i)
        drv = fc.driver
        drv.type = "AVERAGE"
        v = drv.variables[0] if len(drv.variables) else drv.variables.new()
        v.name = "c"
        v.type = "SINGLE_PROP"
        v.targets[0].id = rig
        v.targets[0].data_path = "color[%d]" % i
    return rig, ph


def _apply_swaps(rigs):
    axis_rot = {"+X": 0.0, "X": 0.0, "-X": math.pi, "+Y": -math.pi / 2, "Y": -math.pi / 2, "-Y": math.pi / 2}
    for coll_name, opt in MODEL_SWAPS.items():
        src = bpy.data.collections.get(coll_name)
        if src is None:
            print("[Samar] MODEL_SWAPS: no collection called", repr(coll_name))
            continue
        for ship in opt.get("ships", []):
            rig = rigs.get(ship)
            if rig is None:
                print("[Samar] MODEL_SWAPS: no ship called", repr(ship))
                continue
            inst_name = "%s model (%s)" % (ship, coll_name)
            inst = bpy.data.objects.get(inst_name) or bpy.data.objects.new(inst_name, None)
            inst.instance_type = "COLLECTION"
            inst.instance_collection = src
            _link_only(inst, rig.users_collection[0])
            inst.parent = rig
            inst.matrix_parent_inverse.identity()
            inst.location = (0, 0, 0)
            inst.rotation_euler = (0, 0, axis_rot.get(opt.get("forward_axis", "+X"), 0.0))
            sc = float(opt.get("scale", 1.0)) / METRES_PER_BU
            inst.scale = (sc, sc, sc)
            inst["samar_role"] = "model"
            ph = bpy.data.objects.get(ship + " placeholder")
            if ph is not None:
                ph.hide_viewport = True
                ph.hide_render = True
        # keep the source model out of the shot
        for lc in _iter_layer_collections(bpy.context.view_layer.layer_collection):
            if lc.collection == src:
                lc.exclude = True


def _iter_layer_collections(lc):
    yield lc
    for ch in lc.children:
        yield from _iter_layer_collections(ch)


def _track_line(ship, col, mat):
    spec, rows = ship["spec"], ship["rows"]
    if len(rows) < 2:
        return
    name = spec["key"] + " track"
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = _preset("line_width_m") / 2.0 / METRES_PER_BU
    cu.bevel_resolution = 0
    sp = cu.splines.new("POLY")
    sp.points.add(len(rows) - 1)
    for p, r in zip(sp.points, rows):
        p.co = (r["x"] / METRES_PER_BU, r["y"] / METRES_PER_BU, 0.0, 1.0)
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    # a flat ribbon just above the chart and below the waterline, so it
    # never covers a hull seen from above
    ob.location = (0, 0, (CHART_PLANE_Z_M + 1.0) / METRES_PER_BU)
    ob.scale = (1, 1, 0.02)
    ob["samar_role"] = "trackline"
    ob["samar_track_file"] = spec["file"]
    col.objects.link(ob)


def _label(rig, text, col, mat):
    name = rig.name + " label"
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    size = _preset("label_size_m") / METRES_PER_BU
    cu.size = size
    cu.align_x = "LEFT"
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    ob["samar_role"] = "label"
    col.objects.link(ob)
    # follows the ship's position and visibility but not its heading, with a
    # fixed offset to the north-east in world space
    ob.location = (0.4 * size, 0.4 * size, 20.0 / METRES_PER_BU)
    con = ob.constraints.new("CHILD_OF")
    con.target = rig
    con.use_rotation_x = con.use_rotation_y = con.use_rotation_z = False
    con.set_inverse_pending = False
    return ob


CLOCK_HANDLER_SRC = '''# Updates the "Samar clock" text each frame. Made by samar_import.py.
# It runs again when the .blend opens if Blender may run scripts
# (Preferences > Save & Load > Auto Run Python Scripts, or "Allow Execution").
import bpy, math

def samar_clock(scene, *args):
    ob = bpy.data.objects.get("Samar clock")
    if ob is None or ob.type != "FONT" or "samar_start_minute" not in scene:
        return
    m = scene["samar_start_minute"] + (scene.frame_current - scene["samar_start_frame"]) / float(scene["samar_frames_per_minute"])
    m = int(math.floor(m + 1e-9))
    body = "%02d%02d Item, 25 Oct 1944" % (m // 60, m % 60)
    if ob.data.body != body:
        ob.data.body = body

for h in list(bpy.app.handlers.frame_change_pre):
    if getattr(h, "__name__", "") == "samar_clock":
        bpy.app.handlers.frame_change_pre.remove(h)
bpy.app.handlers.frame_change_pre.append(samar_clock)
'''


def _clock(col, mat, camera, bounds):
    name = PREFIX + " clock"
    old = bpy.data.objects.get(name)
    if old is not None:
        old_cu = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if old_cu is not None and old_cu.users == 0:
            bpy.data.curves.remove(old_cu)
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = START_TIME + " Item, 25 Oct 1944"
    cu.size = (0.025 * camera.data.ortho_scale) if (camera is not None and camera.data.type == "ORTHO") \
        else 1500.0 / METRES_PER_BU
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    ob["samar_role"] = "clock"
    col.objects.link(ob)
    scene = bpy.context.scene
    if camera is not None and camera.data.type == "ORTHO":
        s = camera.data.ortho_scale
        aspect = scene.render.resolution_y / float(scene.render.resolution_x)
        ob.parent = camera
        ob.matrix_parent_inverse.identity()
        ob.location = (-0.47 * s, 0.47 * s * aspect - cu.size, -10.0 / METRES_PER_BU)
    else:
        (x0, y0, x1, y1) = bounds
        ob.location = (x0, y1 + cu.size, 0)
    txt = bpy.data.texts.get("samar_clock.py") or bpy.data.texts.new("samar_clock.py")
    txt.clear()
    txt.write(CLOCK_HANDLER_SRC)
    txt.use_module = True      # register on load
    exec(compile(CLOCK_HANDLER_SRC, "samar_clock.py", "exec"), {"__name__": "samar_clock"})
    scene.render.use_lock_interface = True   # safe text updates during renders
    return ob


def _chart_plane(tracks_dir, col):
    path = os.path.join(tracks_dir, CHART_IMAGE)
    if not os.path.exists(path):
        print("[Samar] chart image not found, skipped:", path)
        return None
    name = PREFIX + " chart SIB22 p27"
    old = bpy.data.objects.get(name)
    if old is not None:
        me_old = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me_old.users == 0:
            bpy.data.meshes.remove(me_old)
    img = bpy.data.images.load(path, check_existing=True)
    w, h = img.size
    if not w:
        w, h = 1013, 1185
    xs, ys, verts, uvs = chart_grid(w, h)
    nx = len(xs)
    z = CHART_PLANE_Z_M / METRES_PER_BU
    v3 = [(x / METRES_PER_BU, y / METRES_PER_BU, z) for x, y in verts]
    faces = []
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + nx, a + nx + 1, a + 1))   # counter-clockwise seen from above
    me = bpy.data.meshes.new(name)
    me.from_pydata(v3, [], faces)
    uvl = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    me.update()
    me.materials.append(_material(PREFIX + " chart", (1, 1, 1, 1), image=img))
    ob = bpy.data.objects.new(name, me)
    ob["samar_role"] = "chart"
    ob["samar_note"] = ("SIB 22 p27 track chart, placed by its printed 11-30/11-00/10-30N and "
                        "125-30/126-00/126-30E lines, piecewise linear as in build_tracks.py")
    col.objects.link(ob)
    return ob


def _camera_and_light(bounds, col):
    scene = bpy.context.scene
    x0, y0, x1, y1 = bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cam = bpy.data.objects.get(PREFIX + " camera (top down)")
    if cam is None:
        cam = bpy.data.objects.new(PREFIX + " camera (top down)", bpy.data.cameras.new(PREFIX + " camera"))
        col.objects.link(cam)
    cam["samar_role"] = "camera"
    cam.data.type = "ORTHO"
    aspect = scene.render.resolution_y / float(scene.render.resolution_x)
    cam.data.ortho_scale = max(x1 - x0, (y1 - y0) / aspect) * 1.12
    cam.data.clip_start = 1.0 / METRES_PER_BU
    cam.data.clip_end = 200000.0 / METRES_PER_BU
    cam.location = (cx, cy, 50000.0 / METRES_PER_BU)
    cam.rotation_euler = (0, 0, 0)
    scene.camera = cam
    sun = bpy.data.objects.get(PREFIX + " sun")
    if sun is None:
        sun = bpy.data.objects.new(PREFIX + " sun", bpy.data.lights.new(PREFIX + " sun", "SUN"))
        col.objects.link(sun)
    sun["samar_role"] = "light"
    sun.data.energy = 3.0
    # sunrise 0627; morning sun low in the east
    sun.rotation_euler = (math.radians(50), 0, math.radians(90))
    sun.location = (cx, cy, 10000.0 / METRES_PER_BU)
    return cam


def _set_view_clipping():
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type == "VIEW_3D":
                for sp in area.spaces:
                    if sp.type == "VIEW_3D":
                        sp.clip_start = 1.0 / METRES_PER_BU
                        sp.clip_end = 500000.0 / METRES_PER_BU
                        try:
                            sp.shading.color_type = "OBJECT"
                        except Exception:
                            pass


def build_scene():
    tracks_dir = _find_tracks_dir()
    t0, t1 = hhmm_to_min(START_TIME), hhmm_to_min(END_TIME)
    if t1 <= t0:
        raise RuntimeError("END_TIME must be after START_TIME")
    scene = bpy.context.scene
    scene.render.fps = SCENE_FPS
    scene.frame_start = START_FRAME
    scene.frame_end = int(minute_to_frame(t1, t0))
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = METRES_PER_BU
    scene["samar_start_minute"] = t0
    scene["samar_start_frame"] = START_FRAME
    scene["samar_frames_per_minute"] = FRAMES_PER_MINUTE
    scene["samar_metres_per_bu"] = METRES_PER_BU
    scene["samar_tracks_dir"] = tracks_dir

    ships = load_all(tracks_dir, t0, t1)
    root = _collection(PREFIX)
    cols = {"US": _collection(PREFIX + " US", root), "JPN": _collection(PREFIX + " Japanese", root)}
    extras = _collection(PREFIX + " chart and camera", root)
    lines_col = _collection(PREFIX + " track lines", root)
    labels_col = _collection(PREFIX + " labels", root)

    for role in ("trackline", "label"):
        _remove_generated(role)


    mats = {"ship": _material(PREFIX + " ship (object colour)", (0.5, 0.5, 0.5, 1), use_object_color=True)}
    line_mats = {s: _material(PREFIX + " track " + s, c) for s, c in TRACK_LINE_COLORS.items()}
    label_mat = _material(PREFIX + " label", (0.02, 0.02, 0.02, 1))

    rigs = {}
    for ship in ships:
        rig, ph = _build_ship(ship, cols, t0, mats)
        rigs[ship["spec"]["key"]] = rig
        if DRAW_TRACK_LINES:
            _track_line(ship, lines_col, line_mats[ship["spec"]["side"]])
        if ADD_NAME_LABELS:
            _label(rig, ship["spec"]["name"], labels_col, label_mat)

    # rigs from an earlier run that this run didn't load: hide, don't delete
    for obj in bpy.data.objects:
        if obj.get("samar_role") == "rig" and obj.name not in rigs:
            obj.hide_viewport = True
            obj.hide_render = True
            for ch in obj.children_recursive:
                ch.hide_viewport = True
                ch.hide_render = True
    for obj in rigs.values():
        obj.hide_viewport = False
        obj.hide_render = False

    _apply_swaps(rigs)

    # timeline markers
    for m in list(scene.timeline_markers):
        if m.name.startswith("Samar: "):
            scene.timeline_markers.remove(m)
    for ship, (hhmm, text) in SINKINGS.items():
        tm = hhmm_to_min(hhmm)
        if ship in rigs and t0 <= tm <= t1:
            scene.timeline_markers.new("Samar: " + text, frame=int(minute_to_frame(tm, t0)))

    xs = [r["x"] / METRES_PER_BU for s in ships for r in s["rows"]]
    ys = [r["y"] / METRES_PER_BU for s in ships for r in s["rows"]]
    bounds = (min(xs), min(ys), max(xs), max(ys))

    chart = _chart_plane(tracks_dir, extras) if ADD_CHART_PLANE else None
    cam = _camera_and_light(bounds, extras) if ADD_CAMERA_AND_LIGHT else scene.camera
    if ADD_CLOCK:
        _clock(labels_col, label_mat, cam, bounds)
    _set_view_clipping()
    scene.frame_set(scene.frame_start)

    print("[Samar] tracks from", tracks_dir)
    print("[Samar] %s-%s, frames %d-%d, %d ships or groups" % (START_TIME, END_TIME, scene.frame_start, scene.frame_end, len(rigs)))
    for ship in ships:
        s = ship["spec"]
        print("   %-22s %-4s %3d rows  %s" % (s["key"], s["side"], len(ship["rows"]), s["track_type"]))
    return rigs


if __name__ == "__main__" and bpy is not None:
    opts = _parse_cli()
    build_scene()
    if opts.get("save"):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opts["save"]))
        print("[Samar] saved", opts["save"])
