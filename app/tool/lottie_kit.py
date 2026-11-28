import math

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


def rounded(value):
    if isinstance(value, float):
        return round(value, 1)
    if isinstance(value, list):
        return [rounded(v) for v in value]
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    return value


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

BOARD_TOP = (0.957, 0.725, 0.388)
BOARD_LEFT = (0.851, 0.565, 0.200)
BOARD_RIGHT = (0.722, 0.459, 0.141)
SHEET_UNDER = (0.937, 0.925, 0.898)
SHEET_EDGE = (0.871, 0.859, 0.831)
CLIP_TOP = (0.180, 0.184, 0.271)
CLIP_SIDE = (0.110, 0.114, 0.173)
METAL = (0.780, 0.796, 0.851)
PEN_BODY = (0.118, 0.122, 0.180)
PEN_GRIP = (0.231, 0.235, 0.322)
PEN_SHINE = (0.420, 0.431, 0.565)
SHADOW = (0.0, 0.0, 0.0)
FAINT = (0.835, 0.827, 0.808)


class Iso:
    def __init__(self, scale, origin):
        self.scale = scale
        self.origin = origin

    def __call__(self, u, v, h=0):
        x = self.origin[0] + (u - v) * 0.866 * self.scale
        y = self.origin[1] + (u + v) * 0.5 * self.scale - h * self.scale
        return (round(x, 2), round(y, 2))

    def quad(self, u0, u1, v0, v1, h):
        return [self(u0, v0, h), self(u1, v0, h), self(u1, v1, h), self(u0, v1, h)]

    def slab(self, u0, u1, v0, v1, h0, h1, top, left, right):
        return [
            group(path(self.quad(u0, u1, v0, v1, h1), closed=True), fill(top)),
            group(path([self(u0, v1, h1), self(u1, v1, h1), self(u1, v1, h0), self(u0, v1, h0)], closed=True), fill(left)),
            group(path([self(u1, v0, h1), self(u1, v1, h1), self(u1, v1, h0), self(u1, v0, h0)], closed=True), fill(right)),
        ]

    def circle(self, uc, vc, h, r, n=24):
        return [self(uc + r * math.cos(2 * math.pi * i / n), vc + r * math.sin(2 * math.pi * i / n), h) for i in range(n)]



    def cylinder(self, uc, vc, r, h0, h1, top, side, n=32):
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        front = [(c, s) for c, s in ring if c + s >= -0.02]
        front.sort(key=lambda cs: math.atan2(cs[1] - cs[0], cs[0] + cs[1]))
        upper = [self(uc + r * c, vc + r * s, h1) for c, s in front]
        lower = [self(uc + r * c, vc + r * s, h0) for c, s in reversed(front)]
        return [
            group(path(self.circle(uc, vc, h1, r, n), closed=True), fill(top)),
            group(path(upper + lower, closed=True), fill(side)),
        ]

    def ring(self, uc, vc, h, r, colour, width, opacity=100, n=40):
        return group(path(self.circle(uc, vc, h, r, n), closed=True), stroke(colour, width, opacity))


def sphere(x, y, r, base, dark, shine=PAPER):
    return [
        group(ellipse(r * 0.55, r * 0.38, at=(x - r * 0.38, y - r * 0.42)), fill(shine, opacity=60)),
        group(ellipse(r * 1.72, r * 1.72, at=(x - r * 0.12, y - r * 0.12)), fill(base)),
        group(ellipse(r * 2, r * 2, at=(x, y)), fill(dark)),
    ]


def extruded(shape, face, side, depth=(5, 6), outline=None):
    items = [group(shape, fill(face))]
    if outline:
        items.insert(0, group(shape, stroke(*outline)))
    items.append(group(shape, fill(side), tr=transform(position=depth)))
    return items


def sparkle(x, y, size, colour, start, length=24):
    arms = [path([(x - size, y), (x + size, y)]), path([(x, y - size), (x, y + size)])]
    return group(
        *arms,
        stroke(colour, 2.2),
        tr=transform(
            anchor=(x, y),
            position=(x, y),
            scale=[(start, 0), (start + length / 2, 100), (start + length, 0)],
            rotation=[(start, 0), (start + length, 90)],
        ),
    )


def confetti(origin, count, start, colours, spread=90, rise=70, fall=110, seed=1):
    pieces = []
    for i in range(count):
        angle = math.radians(-90 - spread / 2 + spread * ((i * 37 + seed * 11) % count) / max(count - 1, 1))
        speed = 0.6 + ((i * 53 + seed) % 7) / 10
        dx = math.cos(angle) * rise * speed * 1.4
        dy = math.sin(angle) * rise * speed
        ox, oy = origin
        colour = colours[i % len(colours)]
        w, h = (6, 3) if i % 2 else (4, 4)
        pieces.append(
            group(
                rect(w, h, 1),
                fill(colour),
                tr=transform(
                    position=[
                        (start, (ox, oy)),
                        (start + 18, (ox + dx, oy + dy)),
                        (start + 60, (ox + dx * 1.35, oy + dy + fall)),
                    ],
                    rotation=[(start, i * 20), (start + 60, i * 20 + 360 * (1 if i % 2 else -1))],
                    opacity=[(start, 0), (start + 2, 100), (start + 44, 100), (start + 60, 0)],
                    ease={"o": {"x": [0.2], "y": [0.6]}, "i": {"x": [0.6], "y": [1]}},
                ),
            )
        )
    return pieces
