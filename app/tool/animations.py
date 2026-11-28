import json
import math
import sys
from pathlib import Path

FPS = 60
SIZE = 240

INK = (0.086, 0.086, 0.102)
MARIGOLD = (0.910, 0.639, 0.239)
MARIGOLD_SOFT = (0.984, 0.922, 0.827)
PAPER = (1.0, 1.0, 1.0)
MUTED = (0.949, 0.945, 0.933)
BORDER = (0.894, 0.886, 0.867)
GREY = (0.549, 0.541, 0.565)
SUCCESS = (0.122, 0.478, 0.302)
SUCCESS_SOFT = (0.902, 0.957, 0.925)
DANGER = (0.706, 0.137, 0.094)

EASE = {"o": {"x": [0.33], "y": [0]}, "i": {"x": [0.2], "y": [1]}}
SMOOTH = {"o": {"x": [0.45], "y": [0]}, "i": {"x": [0.55], "y": [1]}}


def static(value):
    return {"a": 0, "k": value}


def animated(frames, ease=SMOOTH):
    return {
        "a": 1,
        "k": [{"t": t, "s": v if isinstance(v, list) else [v], **ease} for t, v in frames],
    }


def is_keyframes(value):
    return isinstance(value, list) and bool(value) and isinstance(value[0], tuple)


def scalar(value, ease=SMOOTH):
    return animated(value, ease) if is_keyframes(value) else static(value)


def pair(value, ease=SMOOTH):
    def as_list(v):
        return list(v) if isinstance(v, tuple) else [v, v]

    if is_keyframes(value):
        return animated([(t, as_list(v)) for t, v in value], ease)
    return static(as_list(value))


def transform(position=(0, 0), scale=100, rotation=0, opacity=100, anchor=(0, 0), ease=SMOOTH):
    return {
        "ty": "tr",
        "p": pair(position, ease),
        "a": static(list(anchor)),
        "s": pair(scale, ease),
        "r": scalar(rotation, ease),
        "o": scalar(opacity, ease),
        "sk": static(0),
        "sa": static(0),
    }


def fill(rgb, opacity=100):
    return {"ty": "fl", "c": static([*rgb, 1]), "o": scalar(opacity), "r": 1}


def stroke(rgb, width, opacity=100, ease=SMOOTH):
    return {
        "ty": "st",
        "c": static([*rgb, 1]),
        "o": scalar(opacity, ease),
        "w": scalar(width, ease),
        "lc": 2,
        "lj": 2,
        "ml": 4,
    }


def trim(start=0, end=100, ease=EASE):
    return {"ty": "tm", "s": scalar(start, ease), "e": scalar(end, ease), "o": static(0), "m": 1}


def ellipse(w, h=None, at=(0, 0)):
    return {"ty": "el", "p": static(list(at)), "s": static([w, w if h is None else h]), "d": 1}


def rect(w, h, radius=0, at=(0, 0)):
    return {"ty": "rc", "p": static(list(at)), "s": static([w, h]), "r": static(radius), "d": 1}


def path(points, closed=False, tangents=None):
    n = len(points)
    ins = [list(t[0]) for t in tangents] if tangents else [[0, 0]] * n
    outs = [list(t[1]) for t in tangents] if tangents else [[0, 0]] * n
    shape = {"i": ins, "o": outs, "v": [list(p) for p in points], "c": closed}
    return {"ty": "sh", "ks": static(shape), "d": 1}


def arc(radius, start_deg, end_deg, center=(0, 0)):
    segments = max(1, math.ceil(abs(end_deg - start_deg) / 90))
    step = math.radians(end_deg - start_deg) / segments
    k = 4 / 3 * math.tan(step / 4)
    points, tangents = [], []
    for i in range(segments + 1):
        a = math.radians(start_deg) + step * i
        x = center[0] + radius * math.cos(a)
        y = center[1] + radius * math.sin(a)
        tx, ty = -math.sin(a) * radius * k, math.cos(a) * radius * k
        points.append((round(x, 2), round(y, 2)))
        tangents.append(((round(-tx, 2), round(-ty, 2)), (round(tx, 2), round(ty, 2))))
    return path(points, tangents=tangents)


def group(*items, tr=None):
    return {"ty": "gr", "it": [*items, tr or transform()]}


def layer(shapes, tr=None):
    ks = tr or transform()
    return {"ks": {k: v for k, v in ks.items() if k not in ("ty", "sk", "sa")}, "shapes": shapes}


def composition(name, frames, layers):
    built = []
    for index, item in enumerate(layers, start=1):
        built.append(
            {
                "ddd": 0,
                "ind": index,
                "ty": 4,
                "nm": f"{name} {index}",
                "sr": 1,
                "ks": item["ks"],
                "ao": 0,
                "shapes": item["shapes"],
                "ip": 0,
                "op": frames,
                "st": 0,
                "bm": 0,
            }
        )
    return {
        "v": "5.7.4",
        "fr": FPS,
        "ip": 0,
        "op": frames,
        "w": SIZE,
        "h": SIZE,
        "nm": name,
        "ddd": 0,
        "assets": [],
        "layers": built,
    }


C = SIZE / 2


def splash_pulse():
    frames = 120
    dot = layer(
        [group(ellipse(34), fill(MARIGOLD))],
        transform(position=(C, C), scale=[(0, 100), (30, 118), (60, 100), (120, 100)]),
    )
    tile = layer([group(rect(96, 96, 30), fill(PAPER), stroke(BORDER, 2))], transform(position=(C, C)))
    rings = [
        layer(
            [
                group(
                    ellipse(104),
                    stroke(MARIGOLD, [(start, 4), (start + 90, 1.8)], ease=EASE),
                )
            ],
            transform(
                position=(C, C),
                scale=[(start, 100), (start + 90, 190)],
                opacity=[(start, 0), (start + 10, 90), (start + 90, 0)],
                ease=EASE,
            ),
        )
        for start in (0, 40)
    ]
    return composition("splash_pulse", frames, [dot, tile, *rings])


def bubble(width, height, tail_left):
    half_w, half_h = width / 2, height / 2
    tail_x = -half_w + 26 if tail_left else half_w - 26
    direction = -1 if tail_left else 1
    tail = path(
        [(tail_x - 10, half_h - 2), (tail_x + direction * 14, half_h + 22), (tail_x + 12, half_h - 2)],
        closed=True,
    )
    return rect(width, height, 26), tail


def language_bubbles():
    frames = 180
    body, tail = bubble(118, 82, tail_left=True)
    lines = [
        group(
            path([(-34, y), (34 - shrink, y)]),
            trim(0, [(start, 0), (start + 24, 100), (150, 100), (170, 0)]),
            stroke(INK, 6),
        )
        for y, shrink, start in ((-14, 0, 10), (4, 18, 22), (22, 34, 34))
    ]
    left = layer(
        [*lines, group(body, tail, fill(PAPER), stroke(INK, 5))],
        transform(
            position=[(0, (86, 92)), (90, (86, 82)), (180, (86, 92))],
            scale=[(0, 0), (14, 108), (24, 100)],
        ),
    )
    body2, tail2 = bubble(104, 74, tail_left=False)
    dots = [
        group(
            ellipse(12),
            fill(INK),
            tr=transform(
                position=[(start, (x, 0)), (start + 15, (x, -9)), (start + 30, (x, 0)), (start + 60, (x, 0))]
            ),
        )
        for x, start in ((-22, 60), (0, 70), (22, 80))
    ]
    right = layer(
        [*dots, group(body2, tail2, fill(MARIGOLD))],
        transform(
            position=[(0, (154, 158)), (90, (154, 168)), (180, (154, 158))],
            scale=[(0, 0), (40, 0), (54, 108), (64, 100)],
        ),
    )
    return composition("language_bubbles", frames, [right, left])


def thinking_dots():
    frames = 72
    dots = [
        layer(
            [group(ellipse(26), fill(INK))],
            transform(
                position=[
                    (start, (C + x, C)),
                    (start + 12, (C + x, C - 22)),
                    (start + 24, (C + x, C)),
                    (frames, (C + x, C)),
                ],
                opacity=[(start, 45), (start + 12, 100), (start + 24, 45)],
            ),
        )
        for x, start in ((-46, 0), (0, 10), (46, 20))
    ]
    return composition("thinking_dots", frames, dots)


def success_tick():
    frames = 96
    tick = layer(
        [
            group(
                path([(-34, 2), (-10, 26), (36, -22)]),
                trim(0, [(30, 0), (52, 100)]),
                stroke(SUCCESS, 12),
            )
        ],
        transform(position=(C, C)),
    )
    ring = layer(
        [group(arc(75, -90, 270), trim(0, [(4, 0), (34, 100)]), stroke(SUCCESS, 8))],
        transform(position=(C, C)),
    )
    disc = layer(
        [group(ellipse(150), fill(SUCCESS_SOFT))],
        transform(position=(C, C), scale=[(0, 0), (22, 106), (32, 100)], ease=EASE),
    )
    sparks = []
    for i in range(8):
        angle = math.radians(i * 45 - 90)
        sparks.append(
            layer(
                [
                    group(
                        path(
                            [
                                (92 * math.cos(angle), 92 * math.sin(angle)),
                                (112 * math.cos(angle), 112 * math.sin(angle)),
                            ]
                        ),
                        trim([(46, 0), (60, 0), (74, 100)], [(46, 0), (60, 100), (74, 100)]),
                        stroke(MARIGOLD, 6),
                    )
                ],
                transform(position=(C, C)),
            )
        )
    return composition("success_tick", frames, [tick, ring, disc, *sparks])


def connecting():
    frames = 120
    pulses = [
        layer(
            [group(ellipse(14), fill(MARIGOLD))],
            transform(
                position=[(start, (80, C)), (start + 50, (158, C))],
                opacity=[(start, 0), (start + 8, 100), (start + 42, 100), (start + 50, 0)],
            ),
        )
        for start in (0, 30, 60)
    ]
    phone = layer(
        [
            group(rect(14, 4, 2, at=(0, 26)), fill(INK)),
            group(rect(48, 76, 12), fill(PAPER), stroke(INK, 5)),
        ],
        transform(position=(50, C)),
    )
    lights = [
        group(
            ellipse(7, at=(18, y)),
            fill(MARIGOLD, opacity=[(start, 25), (start + 10, 100), (start + 30, 25)]),
        )
        for y, start in ((-26, 30), (0, 50), (26, 70))
    ]
    rows = [group(rect(64, 22, 6, at=(0, y)), fill(PAPER), stroke(INK, 5)) for y in (-26, 0, 26)]
    server = layer([*lights, *rows], transform(position=(186, C)))
    track = layer([group(path([(-44, 0), (44, 0)]), stroke(BORDER, 5))], transform(position=(C, C)))
    return composition("connecting", frames, [*pulses, phone, server, track])


def offline():
    frames = 120
    slash = layer(
        [group(path([(-60, -66), (60, 54)]), trim(0, [(70, 0), (88, 100)]), stroke(DANGER, 9))],
        transform(position=(C, C), opacity=[(70, 100), (110, 100), (119, 0)]),
    )
    dot = layer([group(ellipse(18), fill(GREY))], transform(position=(C, C + 40)))
    arcs = [
        layer(
            [
                group(
                    arc(radius, -135, -45),
                    stroke(
                        GREY,
                        9,
                        opacity=[(i * 14, 25), (i * 14 + 14, 100), (60, 100), (80, 25), (frames, 25)],
                    ),
                )
            ],
            transform(position=(C, C + 40)),
        )
        for i, radius in enumerate((30, 56, 82))
    ]
    return composition("offline", frames, [slash, dot, *arcs])


def sound_waves():
    frames = 90
    mic = layer(
        [
            group(path([(0, 30), (0, 44)]), path([(-14, 44), (14, 44)]), stroke(INK, 6)),
            group(arc(26, 0, 180, center=(0, 4)), stroke(INK, 6)),
            group(rect(26, 46, 13, at=(0, -8)), fill(INK)),
        ],
        transform(position=(56, C - 4)),
    )
    waves = [
        layer(
            [group(arc(40, -50, 50), stroke(MARIGOLD, [(start, 8), (start + 60, 3.5)], ease=EASE))],
            transform(
                position=(66, C - 4),
                scale=[(start, 100), (start + 60, 230)],
                opacity=[(start, 0), (start + 10, 100), (start + 60, 0)],
                ease=EASE,
            ),
        )
        for start in (0, 20, 40)
    ]
    return composition("sound_waves", frames, [mic, *waves])


def call_cut():
    frames = 150
    slash = layer(
        [group(path([(-70, -50), (70, 50)]), trim(0, [(64, 0), (80, 100)]), stroke(DANGER, 8))],
        transform(position=(152, C), opacity=[(64, 100), (128, 100), (140, 0)]),
    )
    handset = layer(
        [
            group(rect(18, 30, 8, at=(-30, 8)), fill(INK), tr=transform(rotation=-25)),
            group(rect(18, 30, 8, at=(30, 8)), fill(INK), tr=transform(rotation=25)),
            group(arc(34, 200, 340, center=(0, 14)), stroke(INK, 12)),
        ],
        transform(position=(56, C + 10), rotation=[(60, -135), (70, -150), (80, -125), (90, -135)]),
    )
    bars = [
        layer(
            [group(rect(12, h, 6), fill(INK))],
            transform(
                position=(118 + i * 22, C),
                scale=[
                    (0, (100, 60)),
                    (12 + i * 3, (100, 100)),
                    (24 + i * 3, (100, 60)),
                    (36 + i * 3, (100, 100)),
                    (60, (100, 100)),
                    (74, (100, 14)),
                    (130, (100, 14)),
                    (148, (100, 60)),
                ],
            ),
        )
        for i, h in enumerate((30, 54, 76, 54, 30))
    ]
    return composition("call_cut", frames, [slash, handset, *bars])


def otp_arrive():
    frames = 180
    boxes = []
    for i in range(4):
        start = 62 + i * 14
        boxes.append(
            layer(
                [
                    group(
                        ellipse(9),
                        fill(INK),
                        tr=transform(
                            scale=[(start, 0), (start + 8, 120), (start + 12, 100), (160, 100), (172, 0)]
                        ),
                    ),
                    group(rect(20, 26, 6), fill(MUTED), stroke(BORDER, 3)),
                ],
                transform(position=(C - 39 + i * 26, C + 36)),
            )
        )
    message = layer(
        [
            group(path([(-24, -2), (24, -2)]), path([(-24, 10), (8, 10)]), stroke(INK, 5)),
            group(rect(78, 42, 12), fill(MARIGOLD_SOFT), stroke(MARIGOLD, 4)),
        ],
        transform(
            position=[(0, (C, 20)), (26, (C, 20)), (44, (C, 78)), (160, (C, 78)), (176, (C, 20))],
            opacity=[(20, 0), (32, 100), (160, 100), (176, 0)],
        ),
    )
    phone = layer([group(rect(110, 168, 22), fill(PAPER), stroke(INK, 5))], transform(position=(C, C + 6)))
    return composition("otp_arrive", frames, [*boxes, message, phone])


def form_fill():
    frames = 150
    write_start, write_end = 8, 62
    left, right, y = -78, 36, 10
    wave = []
    steps = 12
    for i in range(steps + 1):
        x = left + (right - left) * i / steps
        wave.append((round(x, 1), y + (-3 if i % 2 else 3)))
    tangents = [((-3, 0), (3, 0))] * len(wave)
    pen = layer(
        [
            group(path([(0, 0), (-10, -26)]), stroke(INK, 7)),
            group(ellipse(9), fill(MARIGOLD)),
        ],
        transform(
            position=[
                (0, (C + left, C + y)),
                (write_start, (C + left, C + y)),
                (write_end, (C + right, C + y)),
                (128, (C + right, C + y)),
                (146, (C + left, C + y)),
            ],
            opacity=[(0, 0), (write_start, 100), (write_end + 6, 100), (write_end + 16, 0), (138, 0), (148, 100)],
            ease=SMOOTH,
        ),
    )
    tick = layer(
        [
            group(
                path([(-8, 0), (-2, 7), (9, -7)]),
                trim(0, [(write_end + 12, 0), (write_end + 26, 100)]),
                stroke(PAPER, 5),
            ),
            group(rect(30, 30, 9), fill(SUCCESS)),
        ],
        transform(
            position=(C + 66, C + y - 4),
            scale=[(write_end, 0), (write_end + 10, 115), (write_end + 16, 100), (128, 100), (140, 0)],
            ease=EASE,
        ),
    )
    line = layer(
        [
            group(
                path(wave, tangents=tangents),
                trim(0, [(write_start, 0), (write_end, 100), (128, 100), (140, 0)], ease=SMOOTH),
                stroke(INK, 6),
            ),
            group(path([(left - 6, y + 18), (right + 10, y + 18)]), stroke(BORDER, 3)),
            group(rect(54, 10, 5, at=(left + 21, y - 30)), fill(MUTED)),
        ],
        transform(position=(C, C)),
    )
    return composition("form_fill", frames, [pen, tick, line])


ANIMATIONS = {
    "splash_pulse": splash_pulse,
    "language_bubbles": language_bubbles,
    "thinking_dots": thinking_dots,
    "success_tick": success_tick,
    "connecting": connecting,
    "offline": offline,
    "sound_waves": sound_waves,
    "call_cut": call_cut,
    "otp_arrive": otp_arrive,
    "form_fill": form_fill,
}


def main(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, build in ANIMATIONS.items():
        data = json.dumps(build(), separators=(",", ":"))
        (out_dir / f"{name}.json").write_text(data + "\n")
        print(f"{name}.json {len(data) / 1024:.1f} KB")


if __name__ == "__main__":
    default = Path(__file__).resolve().parent.parent / "assets" / "animations"
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else default)
