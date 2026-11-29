from lottie_kit import *  # noqa: F403
from scenes import INK_SIDE, MARIGOLD_DARK, SCREEN, TILE_SIDE_R, bob, bubble_body

GREEN_DARK = (0.078, 0.341, 0.212)
RESET = (214, 232)


def card(w, h, r, at, face=PAPER, side=TILE_SIDE_R, depth=(5, 6)):
    return extruded(rect(w, h, r, at=at), face, side, depth=depth)


def fade_out(start=100):
    return [(0, start), (RESET[0], start), (RESET[1], 0)]


def pop(start, end_scale=100):
    return [
        (0, 0),
        (start, 0),
        (start + 8, end_scale + 14),
        (start + 14, end_scale),
        (RESET[0], end_scale),
        (RESET[1], 0),
    ]


def tick(x, y, size, colour, start, width=3.2):
    points = [(x - size, y), (x - size * 0.3, y + size * 0.7), (x + size, y - size * 0.8)]
    return group(path(points), trim(0, [(start, 0), (start + 10, 100)]), stroke(colour, width))


def badge(x, y, d, start, colour=SUCCESS, mark=PAPER, minus=False):
    glyph = (
        group(path([(x - d * 0.22, y), (x + d * 0.22, y)]), stroke(mark, 3.2))
        if minus
        else tick(x, y, d * 0.22, mark, start + 6)
    )
    return group(
        glyph,
        group(ellipse(d, at=(x, y)), fill(colour)),
        tr=transform(anchor=(x, y), position=(x, y), scale=pop(start), ease=EASE),
    )


def pulses(start, period, count, peak=100):
    keys = {0: 0}
    for i in range(count):
        t = start + i * period
        keys[t] = 0
        keys[round(t + period * 0.35, 2)] = peak
        keys[round(t + period * 0.9, 2)] = 0
    return sorted(keys.items())


def floor_shadow(width=150, y=222):
    return layer([group(ellipse(width, 16, at=(C, y)), fill(SHADOW, opacity=8))])


def home_voice():
    frames = 240
    rows = (96, 126, 156)
    starts = (44, 92, 140)
    phone = layer(
        [
            group(ellipse(8, at=(64, 122)), fill(PAPER)),
            group(
                ellipse(28, at=(64, 122)),
                fill(MARIGOLD),
                tr=transform(
                    anchor=(64, 122),
                    position=(64, 122),
                    scale=[(t, 100 if i % 2 == 0 else 116) for i, t in enumerate(range(0, frames + 1, 30))],
                ),
            ),
            group(rect(26, 5, 2.5, at=(64, 74)), fill(INK_SIDE)),
            group(rect(62, 104, 10, at=(64, 124)), fill(SCREEN)),
            *card(78, 128, 16, (64, 124), INK, INK_SIDE),
        ],
        transform(position=bob(frames, 4, cycles=2)),
    )
    waves = layer(
        [
            group(arc(radius, -40, 40, center=(104, 122)), stroke(MARIGOLD, 6, opacity=pulses(i * 10, 48, 5)))
            for i, radius in enumerate((12, 22, 32))
        ]
    )
    form_items = []
    for y, start in zip(rows, starts):
        form_items += [
            badge(162, y, 18, start + 14),
            group(
                path([(176, y), (212, y)]),
                trim(0, [(start, 0), (start + 16, 100)]),
                stroke(INK, 4, opacity=fade_out()),
            ),
            group(path([(176, y), (206, y)]), stroke(FAINT, 4)),
            group(rect(16, 16, 4, at=(162, y)), stroke(BORDER, 2), fill(PAPER)),
        ]
    form = layer(
        [
            *form_items,
            group(rect(30, 5, 2.5, at=(186, 76)), fill(MARIGOLD)),
            *card(86, 112, 14, (186, 126)),
        ]
    )
    sparks = layer([sparkle(214, 58, 5, MARIGOLD, 160), sparkle(140, 190, 4, INK, 70)])
    return composition("home_voice", frames, [sparks, waves, form, phone, floor_shadow()])


def schemes_found():
    frames = 240
    rows = (76, 120, 164)
    cards = []
    for i, y in enumerate(rows):
        start = i * 8
        cards.append(
            layer(
                [
                    group(path([(64, y + 6), (104, y + 6)]), stroke(FAINT, 3)),
                    group(path([(64, y - 5), (124, y - 5)]), stroke(INK, 3.5)),
                    group(ellipse(18, at=(48, y)), fill(MARIGOLD_SOFT if i < 2 else MUTED)),
                    *card(160, 36, 11, (106, y), depth=(4, 5)),
                ],
                transform(
                    position=[(start, (0, 18)), (start + 18, (0, 0))],
                    opacity=[(start, 0), (start + 12, 100)],
                    ease=EASE,
                ),
            )
        )
    lens = layer(
        [
            group(path([(12, 12), (26, 26)]), stroke(INK, 8)),
            group(ellipse(34), stroke(INK, 6)),
            group(ellipse(34), fill(PAPER, opacity=55)),
        ],
        transform(
            position=[
                (0, (198, 38)),
                (24, (150, 76)),
                (44, (150, 76)),
                (64, (150, 120)),
                (84, (150, 120)),
                (104, (150, 164)),
                (124, (150, 164)),
                (150, (198, 38)),
                (frames, (198, 38)),
            ],
            rotation=[(0, 0), (64, -8), (104, 6), (150, 0)],
        ),
    )
    badges = layer(
        [
            badge(172, 76, 22, 44),
            badge(172, 120, 22, 84),
            badge(172, 164, 22, 124, colour=MUTED, mark=GREY, minus=True),
        ]
    )
    sparks = layer(
        [sparkle(196, 64, 5, MARIGOLD, 50), sparkle(198, 112, 4, MARIGOLD, 90), sparkle(26, 104, 4, INK, 150)]
    )
    return composition("schemes_found", frames, [lens, sparks, badges, *cards, floor_shadow(170)])


def receipt_outline(left, right, top, bottom, teeth=7):
    points = [(left, top), (right, top), (right, bottom)]
    step = (right - left) / teeth
    for i in range(teeth):
        points += [(right - step * (i + 0.5), bottom - 8), (right - step * (i + 1), bottom)]
    return path(points, closed=True)


def receipt_stamp():
    frames = 240
    outline = receipt_outline(62, 178, 36, 196)
    lines = [
        group(path([(80, 60), (160, 60)]), stroke(INK, 4.5)),
        group(path([(80, 84), (160, 84)]), stroke(FAINT, 3)),
        group(path([(80, 100), (140, 100)]), stroke(FAINT, 3)),
        group(path([(80, 116), (152, 116)]), stroke(FAINT, 3)),
        group(path([(80, 140), (118, 140)]), stroke(INK, 4)),
        group(path([(134, 140), (160, 140)]), stroke(MARIGOLD, 4)),
    ]
    paper = layer([*lines, *extruded(outline, PAPER, TILE_SIDE_R, depth=(5, 6))])
    seal = (146, 160)
    stamp = layer(
        [
            tick(seal[0], seal[1], 11, PAPER, 82, width=5),
            group(ellipse(46, at=seal), stroke(PAPER, 2.4, opacity=80)),
            group(ellipse(58, at=seal), fill(SUCCESS)),
            group(ellipse(58, at=(seal[0] + 3, seal[1] + 4)), fill(GREEN_DARK)),
        ],
        transform(
            anchor=seal,
            position=[(0, (146, 10)), (56, (146, 10)), (74, seal), (frames, seal)],
            scale=[(56, 150), (74, 96), (80, 108), (88, 100)],
            rotation=[(56, -24), (74, -10), (88, -12)],
            opacity=[(0, 0), (52, 0), (58, 100), (RESET[0], 100), (RESET[1], 0)],
            ease=EASE,
        ),
    )
    burst = layer(
        confetti(seal, 16, 76, [MARIGOLD, SUCCESS, INK, MARIGOLD_DARK], spread=160, rise=60, fall=70, seed=3)
    )
    return composition("receipt_stamp", frames, [burst, stamp, paper, floor_shadow(140)])


def folder_stack():
    frames = 240
    back = layer(
        [
            group(rect(56, 24, 8, at=(76, 92)), fill(MARIGOLD_DARK)),
            group(rect(156, 108, 14, at=(120, 142)), fill(MARIGOLD_DARK)),
        ]
    )
    sheets = []
    for i, start in enumerate((20, 70, 120)):
        dx = (-8, 0, 8)[i]
        tilt = (-12, 0, 10)[i]
        sheets.append(
            layer(
                [
                    group(path([(-36, -18), (20, -18)]), stroke(INK, 3.5)),
                    group(path([(-36, -4), (30, -4)]), stroke(FAINT, 3)),
                    group(path([(-36, 9), (12, 9)]), stroke(FAINT, 3)),
                    *card(110, 76, 8, (0, 0), depth=(3, 4)),
                ],
                transform(
                    position=[
                        (0, (120 + dx, -60)),
                        (start, (120 + dx, -60)),
                        (start + 22, (120 + dx, 124 - i * 6)),
                        (start + 30, (120 + dx, 128 - i * 6)),
                    ],
                    rotation=[(start, tilt), (start + 30, tilt / 2)],
                    opacity=fade_out(),
                    ease=EASE,
                ),
            )
        )
    front = layer(
        [
            group(rect(48, 8, 4, at=(120, 168)), fill(PAPER, opacity=70)),
            *card(164, 78, 14, (120, 170), MARIGOLD, MARIGOLD_DARK, depth=(0, 6)),
        ],
        transform(
            anchor=(120, 208),
            position=(120, 208),
            scale=[
                (0, 100),
                (40, 100),
                (46, (102, 96)),
                (52, 100),
                (92, (102, 96)),
                (98, 100),
                (142, (102, 96)),
                (148, 100),
            ],
        ),
    )
    sparks = layer([sparkle(206, 70, 5, MARIGOLD, 160), sparkle(34, 120, 4, INK, 100)])
    return composition("folder_stack", frames, [sparks, front, *reversed(sheets), back, floor_shadow(170)])


def profile_card():
    frames = 240
    avatar = (82, 124)
    lines = [
        group(path([(116, 106), (180, 106)]), trim(0, [(30, 0), (48, 100)]), stroke(INK, 5, opacity=fade_out())),
        group(path([(116, 126), (164, 126)]), trim(0, [(46, 0), (60, 100)]), stroke(FAINT, 4, opacity=fade_out())),
        group(path([(116, 144), (172, 144)]), trim(0, [(58, 0), (72, 100)]), stroke(FAINT, 4, opacity=fade_out())),
    ]
    person = group(
        group(ellipse(20, at=(avatar[0], avatar[1] - 8)), fill(MARIGOLD)),
        group(rect(34, 18, 9, at=(avatar[0], avatar[1] + 14)), fill(MARIGOLD)),
        group(ellipse(58, at=avatar), fill(MARIGOLD_SOFT)),
        tr=transform(anchor=avatar, position=avatar, scale=pop(10), ease=EASE),
    )
    body = layer(
        [
            badge(104, 146, 24, 92),
            person,
            *lines,
            group(rect(34, 8, 4, at=(120, 78)), fill(BORDER)),
            *card(176, 116, 16, (120, 126)),
        ]
    )
    chip_body, chip_tail = bubble_body(52, 40, tail_left=True)
    chip = layer(
        [
            group(path([(-9, 9), (0, -10), (9, 9)]), stroke(PAPER, 3.6)),
            group(path([(-5, 3), (5, 3)]), stroke(PAPER, 3.6)),
            group(chip_body, fill(MARIGOLD)),
            group(chip_tail, fill(MARIGOLD)),
        ],
        transform(
            anchor=(-12, 28),
            position=[(0, (196, 66)), (120, (196, 66)), (160, (196, 60)), (200, (196, 66)), (frames, (196, 66))],
            scale=[(0, 0), (116, 0), (124, 112), (130, 100), (RESET[0], 100), (RESET[1], 0)],
            rotation=[(116, 12), (130, 4)],
        ),
    )
    sparks = layer([sparkle(40, 66, 5, MARIGOLD, 100), sparkle(206, 182, 4, INK, 140)])
    return composition("profile_card", frames, [sparks, chip, body, floor_shadow(170)])


def details_grid():
    frames = 240
    tiles = []
    spots = [(x, y) for y in (74, 120, 166) for x in (80, 160)]
    for i, (x, y) in enumerate(spots):
        start = 8 + i * 14
        tiles.append(
            layer(
                [
                    group(
                        path([(x - 24, y + 6), (x + 16, y + 6)]),
                        trim(0, [(start + 8, 0), (start + 20, 100)]),
                        stroke(INK, 4.5),
                    ),
                    group(path([(x - 24, y - 8), (x + 4, y - 8)]), stroke(FAINT, 3)),
                    *card(70, 38, 10, (x, y), depth=(4, 5)),
                ],
                transform(anchor=(x, y), position=(x, y), scale=pop(start), ease=EASE),
            )
        )
    done = layer([badge(204, 44, 30, 104)])
    sparks = layer(
        [sparkle(222, 78, 5, MARIGOLD, 114), sparkle(178, 26, 4, MARIGOLD, 120), sparkle(28, 120, 4, INK, 60)]
    )
    return composition("details_grid", frames, [sparks, done, *tiles, floor_shadow(170)])
