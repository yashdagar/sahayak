import math

from lottie_kit import *  # noqa: F403


def pen_shapes(scale=0.78):
    s = scale
    parts = [
        (rect(2.6 * s, 30 * s, 1.3 * s, at=(9 * s, -82 * s)), METAL),
        (rect(16 * s, 4 * s, 0, at=(0, -58 * s)), MARIGOLD),
        (rect(3 * s, 60 * s, 1.5 * s, at=(-4 * s, -64 * s)), PEN_SHINE),
        (rect(13 * s, 9 * s, 4.5 * s, at=(0, -100 * s)), PEN_GRIP),
        (rect(16 * s, 72 * s, 7 * s, at=(0, -62 * s)), PEN_BODY),
        (rect(14 * s, 15 * s, 3 * s, at=(0, -21 * s)), PEN_GRIP),
        (path([(0, 0), (-2.2 * s, -6 * s), (2.2 * s, -6 * s)], closed=True), PEN_BODY),
        (path([(-2.2 * s, -6 * s), (-6.5 * s, -14 * s), (6.5 * s, -14 * s), (2.2 * s, -6 * s)], closed=True), METAL),
    ]
    return [group(shape, fill(colour)) for shape, colour in parts]


def handwriting(iso, u0, u1, v, h, seed):
    words, u = [], u0
    widths = [1.6, 1.1, 2.0, 0.9, 1.4]
    i = seed
    while u < u1 - 0.4:
        width = min(widths[i % len(widths)], u1 - u)
        steps = max(3, int(width / 0.28))
        pts = []
        for k in range(steps + 1):
            uu = u + width * k / steps
            wobble = 0.13 * math.sin(k * 2.4 + i) + 0.05 * math.sin(k * 5.1 + i * 1.7)
            pts.append((uu, v + wobble))
        words.append(pts)
        u += width + 0.32
        i += 1
    return words


def form_fill():
    frames = 300
    iso = Iso(12.5, (C - 8, 66))
    top = 0.8
    paper = top + 0.14
    linear = {"o": {"x": [0.4], "y": [0.4]}, "i": {"x": [0.6], "y": [0.6]}}

    def at(u, v, lift=0):
        x, y = iso(u, v, paper)
        return (x, round(y - lift, 2))

    shadow = layer([group(path(iso.quad(0.7, 11.0, 0.7, 9.0, 0), closed=True), fill(SHADOW, opacity=9))])
    board = layer(iso.slab(0, 10, 0, 8, 0, top, BOARD_TOP, BOARD_LEFT, BOARD_RIGHT))
    sheets = layer(
        [
            group(path(iso.quad(0.55, 9.45, 0.9, 7.55, paper), closed=True), fill(PAPER)),
            group(
                path([iso(9.45, 0.9, paper), iso(9.45, 7.55, paper), iso(9.45, 7.55, top + 0.07), iso(9.45, 0.9, top + 0.07)], closed=True),
                fill(SHEET_EDGE),
            ),
            group(
                path([iso(0.55, 7.55, paper), iso(9.45, 7.55, paper), iso(9.45, 7.55, top + 0.07), iso(0.55, 7.55, top + 0.07)], closed=True),
                fill(SHEET_EDGE),
            ),
            group(path(iso.quad(0.8, 9.65, 0.75, 7.75, top + 0.07), closed=True), fill(SHEET_UNDER)),
        ]
    )
    clip_h = paper + 0.4
    clip = layer(
        [
            group(path(iso.circle(5.0, -0.25, clip_h + 0.5, 0.42), closed=True), fill(BOARD_TOP)),
            *iso.slab(4.0, 6.0, -0.9, 0.4, clip_h, clip_h + 0.5, CLIP_TOP, CLIP_SIDE, CLIP_SIDE),
            *iso.slab(3.2, 6.8, 0.2, 1.35, paper, clip_h, CLIP_TOP, CLIP_SIDE, CLIP_SIDE),
            group(path([iso(3.3, 1.2, clip_h), iso(6.7, 1.2, clip_h)]), stroke(PEN_SHINE, 1.4)),
        ]
    )

    rows = (3.4, 5.0, 6.6)
    printed = [
        group(path([iso(1.2, 2.0, paper), iso(4.8, 2.0, paper)]), stroke(INK, 3)),
        group(path([iso(1.2, 2.5, paper), iso(3.6, 2.5, paper)]), stroke(FAINT, 2.2)),
        group(path(iso.quad(7.0, 8.9, 1.35, 2.85, paper), closed=True), fill(MARIGOLD_SOFT)),
        group(path(iso.circle(7.95, 1.85, paper, 0.32), closed=True), fill(BOARD_LEFT)),
        group(path([iso(7.4, 2.55, paper), iso(8.5, 2.55, paper)]), stroke(BOARD_LEFT, 3)),
    ]
    for v in rows:
        printed.append(group(path([iso(2.4, v + 0.45, paper), iso(8.9, v + 0.45, paper)]), stroke(FAINT, 1.4)))
        printed.append(group(path([iso(2.4, v - 0.42, paper), iso(3.5, v - 0.42, paper)]), stroke(FAINT, 1.8)))
        printed.append(group(path(iso.quad(1.0, 1.8, v - 0.4, v + 0.4, paper), closed=True), stroke(FAINT, 1.5), fill(PAPER)))
    printed_layer = layer(printed)

    timeline = [(16, 70, 92), (132, 186, 208)]
    reset = (254, 274)
    rest = at(8.6, 6.2, 40)
    pen_track = [(0, rest)]
    shadow_track = [(0, (40, 40))]
    written, boxes, sparks = [], [], []
    for row_index, (ws, we, cb) in enumerate(timeline):
        v = rows[row_index]
        words = handwriting(iso, 2.5, 8.6, v, paper, row_index * 2)
        total = sum(len(w) - 1 for w in words)
        done = 0
        for wi, word in enumerate(words):
            w_start = ws + (we - ws) * done / total
            w_end = ws + (we - ws) * (done + len(word) - 1) / total
            written.append(
                group(
                    path([iso(u, w, paper) for u, w in word], tangents=[((-1.2, 0), (1.2, 0))] * len(word)),
                    trim(0, [(round(w_start, 2), 0), (round(w_end, 2), 100)], ease=linear),
                    stroke(INK, 2.2, opacity=[(reset[0], 100), (reset[1], 0)]),
                )
            )
            pen_track.append((round(w_start - (2 if wi else 8), 2), at(word[0][0], word[0][1], 0 if wi == 0 else 4)))
            for k, (u, w) in enumerate(word):
                pen_track.append((round(w_start + (w_end - w_start) * k / (len(word) - 1), 2), at(u, w)))
            done += len(word) - 1
        pen_track.insert(len(pen_track) - sum(len(w) + 1 for w in words), (ws - 14, at(2.5, v, 14)))
        pen_track += [(we + 10, at(4.0, v - 0.4, 18)), (cb - 6, at(1.4, v, 12)), (cb, at(1.4, v)), (cb + 8, at(1.4, v, 3)), (cb + 22, at(2.6, v + 0.6, 22))]
        shadow_track += [(ws - 14, (60, 60)), (ws, (100, 100)), (we, (100, 100)), (we + 10, (55, 55)), (cb, (100, 100)), (cb + 22, (50, 50))]

        centre = iso(1.4, v, paper)
        tick = [iso(1.1, v - 0.02, paper + 0.02), iso(1.36, v + 0.24, paper + 0.02), iso(1.74, v - 0.3, paper + 0.02)]
        boxes.append(
            layer(
                [
                    group(path(tick), trim(0, [(cb + 4, 0), (cb + 16, 100)]), stroke(PAPER, 2.4)),
                    group(path(iso.quad(1.0, 1.8, v - 0.4, v + 0.4, paper + 0.04), closed=True), fill(SUCCESS)),
                    group(path(iso.quad(1.0, 1.8, v - 0.4, v + 0.4, paper - 0.1), closed=True), fill((0.078, 0.341, 0.212))),
                ],
                transform(position=centre, anchor=centre, scale=[(cb - 2, 0), (cb + 6, 118), (cb + 12, 100), (reset[0], 100), (reset[1], 0)], ease=EASE),
            )
        )
        sx, sy = centre
        for k in range(3):
            angle = math.radians(-160 + k * 40)
            sparks.append(
                group(
                    path([(sx + 11 * math.cos(angle), sy - 5 + 11 * math.sin(angle)), (sx + 18 * math.cos(angle), sy - 5 + 18 * math.sin(angle))]),
                    trim([(cb + 8, 0), (cb + 14, 0), (cb + 22, 100)], [(cb + 8, 0), (cb + 14, 100), (cb + 22, 100)]),
                    stroke(MARIGOLD, 2.2),
                )
            )
    pen_track += [(234, rest), (frames, rest)]
    shadow_track += [(234, (40, 40)), (frames, (40, 40))]
    pen_track.sort(key=lambda item: item[0])
    shadow_track.sort(key=lambda item: item[0])

    def on_paper(t):
        best = min(pen_track, key=lambda item: abs(item[0] - t))
        return best[1]

    pen = layer(
        pen_shapes(),
        transform(
            position=pen_track,
            rotation=[(0, 26), (40, 21), (70, 27), (150, 21), (186, 27), (234, 30), (frames, 26)],
            ease=linear,
        ),
    )
    pen_shadow = layer(
        [group(ellipse(24, 8, at=(7, 1)), fill(SHADOW, opacity=13))],
        transform(position=pen_track, scale=shadow_track, ease=linear),
    )
    return composition(
        "form_fill",
        frames,
        [pen, pen_shadow, layer(sparks), *boxes, layer(written), printed_layer, clip, sheets, board, shadow],
    )
