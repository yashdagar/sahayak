from lottie_kit import *  # noqa: F403

TILE_SIDE_L = (0.902, 0.894, 0.875)
TILE_SIDE_R = (0.831, 0.824, 0.804)
MARIGOLD_DARK = (0.788, 0.522, 0.149)
INK_SOFT = (0.231, 0.235, 0.322)
INK_SIDE = (0.051, 0.051, 0.071)
GREEN_DARK = (0.078, 0.341, 0.212)
GREEN_LIGHT = (0.243, 0.651, 0.427)
SCREEN = (0.969, 0.965, 0.953)
DEEP_RED = (0.5, 0.09, 0.06)
LINEAR = {"o": {"x": [0.4], "y": [0.4]}, "i": {"x": [0.6], "y": [0.6]}}
BOUNCE = {"o": {"x": [0.3], "y": [0]}, "i": {"x": [0.3], "y": [1.4]}}


def bob(frames, amount, cycles=1):
    steps = cycles * 2
    return [(round(frames * i / steps, 2), (0, -amount if i % 2 else 0)) for i in range(steps + 1)]


def splash_pulse():
    frames = 180
    iso = Iso(15, (C, 104))
    float_keys = bob(frames, 7, cycles=2)
    ground = iso(0, 0, 0)
    shadow = layer(
        [group(path(iso.circle(0, 0, 0, 3.6), closed=True), fill(SHADOW, opacity=12))],
        transform(anchor=ground, position=ground, scale=[(t, 90 if y else 100) for t, (_, y) in float_keys]),
    )
    rings = [
        layer(
            [iso.ring(0, 0, 0, 3.0, MARIGOLD, [(start, 3.2), (start + 120, 0.8)])],
            transform(
                anchor=ground,
                position=ground,
                scale=[(start, 100), (start + 120, 175)],
                opacity=[(start, 0), (start + 12, 85), (start + 120, 0)],
                ease=EASE,
            ),
        )
        for start in (0, 60)
    ]
    tile = [
        group(path(iso.quad(-2.4, 2.4, -2.4, 2.4, 1.9), closed=True), stroke(BORDER, 1.5)),
        *iso.slab(-2.4, 2.4, -2.4, 2.4, 0.9, 1.9, MUTED, MARIGOLD_SOFT, BOARD_TOP),
    ]
    dot = group(
        group(ellipse(8, 4.5, at=iso(-0.4, -0.5, 2.46)), fill(PAPER, opacity=60)),
        *iso.cylinder(0, 0, 1.15, 1.9, 2.45, MARIGOLD, MARIGOLD_DARK),
        tr=transform(
            anchor=iso(0, 0, 1.9),
            position=iso(0, 0, 1.9),
            scale=[(0, 100), (22, 116), (44, 100), (90, 100), (112, 116), (134, 100), (frames, 100)],
            ease=BOUNCE,
        ),
    )
    logo = layer([dot, *tile], transform(position=float_keys))
    stars = layer(
        [
            sparkle(*iso(-3.2, 1.2, 4.2), 5, MARIGOLD, 20),
            sparkle(*iso(2.6, -2.8, 4.6), 4, INK, 70),
            sparkle(*iso(3.4, 1.8, 3.4), 6, MARIGOLD, 120),
            sparkle(*iso(-1.8, -3.4, 3.8), 3.5, MARIGOLD, 150),
        ]
    )
    return composition("splash_pulse", frames, [stars, logo, *rings, shadow])


def bubble_body(width, height, tail_left):
    half_w, half_h = width / 2, height / 2
    tail_x = -half_w + 24 if tail_left else half_w - 24
    direction = -1 if tail_left else 1
    tail = path(
        [(tail_x - 9, half_h - 3), (tail_x + direction * 15, half_h + 20), (tail_x + 11, half_h - 3)],
        closed=True,
    )
    return rect(width, height, 22), tail


def language_bubbles():
    frames = 270
    hide = (236, 256)
    left_body, left_tail = bubble_body(104, 82, tail_left=True)
    devanagari = [
        path([(-26, -20), (26, -20)]),
        path([(14, -20), (14, 24)]),
        path(
            [(-22, -10), (-6, -6), (-20, 2), (-6, 10), (-22, 20)],
            tangents=[((0, 0), (9, -4)), ((0, -6), (0, 6)), ((6, -2), (-6, 2)), ((0, -6), (0, 6)), ((9, 0), (0, 0))],
        ),
        path([(-8, 3), (14, 3)]),
    ]
    writing = [
        group(p, trim(0, [(24 + i * 12, 0), (38 + i * 12, 100), (hide[0], 100), (hide[1], 0)]), stroke(INK, 5))
        for i, p in enumerate(devanagari)
    ]
    left = layer(
        [
            *writing,
            group(left_body, fill(PAPER)),
            group(left_tail, fill(PAPER)),
            group(left_body, fill(TILE_SIDE_R), tr=transform(position=(6, 7))),
            group(left_tail, fill(TILE_SIDE_R), tr=transform(position=(6, 7))),
        ],
        transform(
            anchor=(-30, 50),
            position=[(0, (58, 154)), (70, (58, 146)), (140, (58, 154)), (210, (58, 146)), (frames, (58, 154))],
            scale=[(0, 0), (10, 108), (18, 100), (hide[0], 100), (hide[1], 0)],
            rotation=[(0, -10), (18, -3), (hide[0], -3)],
        ),
    )
    right_body, right_tail = bubble_body(96, 76, tail_left=False)
    latin = [path([(-16, 22), (0, -22), (16, 22)]), path([(-9, 6), (9, 6)])]
    latin_writing = [
        group(p, trim(0, [(start, 0), (start + 16, 100), (hide[0], 100), (hide[1], 0)]), stroke(PAPER, 5.5))
        for p, start in zip(latin, (96, 114))
    ]
    right = layer(
        [
            *latin_writing,
            group(right_body, fill(MARIGOLD)),
            group(right_tail, fill(MARIGOLD)),
            group(right_body, fill(MARIGOLD_DARK), tr=transform(position=(6, 7))),
            group(right_tail, fill(MARIGOLD_DARK), tr=transform(position=(6, 7))),
        ],
        transform(
            anchor=(30, 46),
            position=[(0, (190, 202)), (70, (190, 210)), (140, (190, 202)), (210, (190, 210)), (frames, (190, 202))],
            scale=[(0, 0), (78, 0), (88, 108), (96, 100), (hide[0], 100), (hide[1], 0)],
            rotation=[(78, 10), (96, 3), (hide[0], 3)],
        ),
    )
    shadow = layer([group(ellipse(150, 16, at=(C, 222)), fill(SHADOW, opacity=8))])
    dots = layer([sparkle(30, 40, 5, MARIGOLD, 40), sparkle(214, 76, 5, INK, 120), sparkle(40, 200, 4, MARIGOLD, 160)])
    return composition("language_bubbles", frames, [dots, right, left, shadow])


def thinking_dots():
    frames = 96
    iso = Iso(14, (C, 112))
    platform = layer(
        [
            iso.ring(0, 0, 0.42, 3.0, BORDER, 1.6),
            *iso.cylinder(0, 0, 3.9, 0, 0.42, PAPER, TILE_SIDE_R, n=48),
            group(path(iso.circle(0.4, 0.4, 0, 4.2, 48), closed=True), fill(SHADOW, opacity=10)),
        ]
    )
    colours = [(INK_SOFT, INK), (MARIGOLD, MARIGOLD_DARK), (INK_SOFT, INK)]
    balls, shades = [], []
    for i, (u, v) in enumerate(((-1.9, 1.9), (0, 0), (1.9, -1.9))):
        start = i * 12
        bx, by = iso(u, v, 0.42)
        jump = [(start, 0), (start + 16, -38), (start + 32, 0), (frames, 0)]
        balls.append(
            layer(
                sphere(0, -11, 11, *colours[i]),
                transform(
                    position=[(t, (bx, by + dy)) for t, dy in jump],
                    scale=[
                        (start, (112, 86)),
                        (start + 6, (96, 106)),
                        (start + 16, (100, 100)),
                        (start + 30, (100, 100)),
                        (start + 32, (114, 84)),
                        (start + 38, (100, 100)),
                    ],
                ),
            )
        )
        shades.append(
            layer(
                [group(ellipse(24, 10), fill(SHADOW, opacity=16))],
                transform(
                    position=(bx, by),
                    scale=[(start, 100), (start + 16, 55), (start + 32, 100)],
                    opacity=[(start, 100), (start + 16, 50), (start + 32, 100)],
                ),
            )
        )
    return composition("thinking_dots", frames, [balls[2], balls[1], balls[0], *shades, platform])


def success_tick():
    frames = 150
    cx, cy = C, 104
    badge = layer(
        [
            group(path([(-30, 2), (-9, 23), (32, -20)]), trim(0, [(30, 0), (50, 100)]), stroke(PAPER, 13)),
            group(arc(46, 200, 290), stroke(PAPER, 4, opacity=45)),
            group(ellipse(108), fill(SUCCESS)),
            group(ellipse(124), fill(GREEN_LIGHT)),
            group(ellipse(124, at=(0, 9)), fill(GREEN_DARK)),
        ],
        transform(
            position=[(0, (cx, cy + 30)), (20, (cx, cy - 6)), (30, (cx, cy))],
            scale=[(0, 0), (20, 112), (30, 96), (38, 100)],
            rotation=[(0, -30), (24, 6), (34, 0)],
            ease=EASE,
        ),
    )
    ribbons = layer(
        [
            group(path([(-22, 40), (-34, 92), (-18, 82), (-8, 96), (0, 44)], closed=True), fill(MARIGOLD_DARK)),
            group(path([(22, 40), (34, 92), (18, 82), (8, 96), (0, 44)], closed=True), fill(MARIGOLD)),
        ],
        transform(anchor=(0, 40), position=(cx, cy + 40), scale=[(16, (100, 0)), (36, (100, 100))]),
    )
    shadow = layer(
        [group(ellipse(110, 18, at=(cx, 214)), fill(SHADOW, opacity=10))],
        transform(anchor=(cx, 214), position=(cx, 214), scale=[(0, 0), (24, 100)]),
    )
    bits = layer(confetti((cx, cy - 10), 16, 34, [MARIGOLD, INK, GREEN_LIGHT, MARIGOLD_DARK], spread=150, rise=90, fall=120))
    stars = layer([sparkle(52, 60, 7, MARIGOLD, 40), sparkle(192, 70, 6, MARIGOLD, 52), sparkle(206, 150, 5, INK, 64)])
    return composition("success_tick", frames, [bits, stars, badge, ribbons, shadow])


def phone_flat(iso, u0, v0, length, width, screen_lines=True):
    u1, v1 = u0 + width, v0 + length
    items = [
        group(path(iso.quad(u0 + 0.25, u1 - 0.25, v0 + 0.5, v1 - 0.6, 0.52), closed=True), fill(SCREEN)),
        *iso.slab(u0, u1, v0, v1, 0, 0.5, INK_SOFT, INK, INK_SIDE),
    ]
    if screen_lines:
        items = [
            group(
                path([iso(u0 + 0.6, v0 + 1.2 + i * 0.8, 0.53), iso(u1 - 0.8 - (i % 2) * 0.7, v0 + 1.2 + i * 0.8, 0.53)]),
                stroke(FAINT, 1.8),
            )
            for i in range(5)
        ] + items
    return items


def connecting():
    frames = 180
    iso = Iso(10.5, (C - 30, 70))
    ground = layer(
        [
            group(path(iso.quad(0.5, 4.5, 0.5, 7.5, 0), closed=True), fill(SHADOW, opacity=9)),
            group(path(iso.quad(7.5, 11.5, -2.5, 1.5, 0), closed=True), fill(SHADOW, opacity=9)),
        ]
    )
    phone = layer(phone_flat(iso, 0, 0, 7, 3.6))
    rack = []
    for h0, h1 in ((2.8, 4.05), (1.4, 2.65), (0, 1.25)):
        rack += iso.slab(7, 10.5, -2.6, 0.9, h0, h1, PAPER, TILE_SIDE_L, TILE_SIDE_R)
    lights = []
    for level, h in enumerate((0.62, 2.02, 3.42)):
        start = 30 + level * 20
        for k, colour in enumerate((MARIGOLD, GREEN_LIGHT)):
            x, y = iso(7.6 + k * 0.7, 0.9, h)
            t0 = start + k * 8
            lights.append(
                group(
                    ellipse(4.5, 3.6, at=(x, y)),
                    fill(colour, opacity=[(0, 30), (t0, 30), (t0 + 6, 100), (t0 + 30, 30), (t0 + 90, 30), (t0 + 96, 100), (t0 + 120, 30)]),
                )
            )
        for k in range(3):
            lights.append(group(path([iso(8.7 + k * 0.5, 0.9, h + 0.3), iso(8.7 + k * 0.5, 0.9, h - 0.3)]), stroke(TILE_SIDE_R, 1.4)))
    server = layer(lights + rack)
    start_pt, mid_pt, end_pt = iso(3.6, 3.4, 0.25), iso(6.2, 3.4, 0.25), iso(7.0, 0.4, 0.25)
    track = layer(
        [
            group(path([start_pt, mid_pt, end_pt]), stroke(BORDER, 2)),
            group(path([start_pt, mid_pt, end_pt]), stroke(MARIGOLD_SOFT, 8)),
        ]
    )
    cube_iso = Iso(10.5, (0, 0))
    packets = []
    for i, start in enumerate((0, 45, 90, 135)):
        top, side = (MARIGOLD, MARIGOLD_DARK) if i % 2 == 0 else (GREEN_LIGHT, GREEN_DARK)
        packets.append(
            layer(
                cube_iso.slab(-0.35, 0.35, -0.35, 0.35, 0, 0.7, top, side, side),
                transform(
                    position=[(start, start_pt), (start + 22, mid_pt), (start + 40, end_pt)],
                    opacity=[(start, 0), (start + 4, 100), (start + 36, 100), (start + 40, 0)],
                    ease=LINEAR,
                ),
            )
        )
    centre = iso(1.8, 3.5, 2.0)
    signal = layer(
        [
            group(arc(10, -140, -40, center=centre), stroke(MARIGOLD, 3, opacity=[(t, 100 if (t // 30) % 2 == 0 else 20) for t in range(0, frames + 1, 30)])),
            group(arc(17, -140, -40, center=centre), stroke(MARIGOLD, 3, opacity=[(t, 20 if (t // 30) % 2 == 0 else 100) for t in range(0, frames + 1, 30)])),
        ]
    )
    return composition("connecting", frames, [signal, *packets, server, phone, track, ground])


def offline():
    frames = 210
    iso = Iso(14, (C, 128))
    fail = 110
    reset = (186, 204)
    body = iso.slab(-3, 3, -1.6, 1.6, 0, 1.2, PAPER, TILE_SIDE_L, TILE_SIDE_R)
    vents = [group(path([iso(-2.2 + k * 0.55, -1.0, 1.21), iso(-2.2 + k * 0.55, 0.9, 1.21)]), stroke(TILE_SIDE_L, 1.6)) for k in range(5)]
    leds = []
    for k in range(3):
        x, y = iso(0.6 + k * 0.75, 1.6, 0.6)
        leds.append(group(ellipse(5, 4, at=(x, y)), fill(DANGER, opacity=[(fail + k * 4, 0), (fail + 6 + k * 4, 100), (reset[0], 100), (reset[1], 0)])))
        leds.append(
            group(
                ellipse(5, 4, at=(x, y)),
                fill(GREEN_LIGHT, opacity=[(0, 100), (20 + k * 10, 40), (30 + k * 10, 100), (fail, 100), (fail + 6, 0), (reset[1], 0), (frames, 100)]),
            )
        )
    shake = [(fail, (0, 0)), (fail + 4, (-3, 0)), (fail + 8, (3, 0)), (fail + 12, (0, 0))]
    antennas = [
        *iso.cylinder(-2.4, -1.0, 0.22, 1.2, 4.4, INK_SOFT, INK, n=12),
        *iso.cylinder(2.4, -1.0, 0.22, 1.2, 4.4, INK_SOFT, INK, n=12),
    ]
    router = layer(leds + vents + antennas + body, transform(position=shake))
    hub = iso(0, -0.6, 4.6)
    waves = []
    for i, radius in enumerate((20, 36, 52)):
        start = i * 14
        waves.append(
            group(
                arc(radius, -135, -45, center=hub),
                stroke(
                    MARIGOLD,
                    7,
                    opacity=[(0, 15), (start + 12, 100), (start + 30, 100), (start + 44, 15), (start + 58, 15), (start + 70, 100), (fail - 10, 100), (fail, 15), (frames, 15)],
                ),
            )
        )
        waves.append(group(arc(radius, -135, -45, center=hub), stroke(BORDER, 7)))
    wifi = layer(waves)
    badge = layer(
        [
            group(path([(-7, -7), (7, 7)]), path([(7, -7), (-7, 7)]), stroke(PAPER, 4)),
            group(ellipse(30), fill(DANGER)),
            group(ellipse(30, at=(0, 3)), fill(DEEP_RED)),
        ],
        transform(
            position=(hub[0] + 46, hub[1] - 12),
            scale=[(fail, 0), (fail + 10, 118), (fail + 16, 100), (reset[0], 100), (reset[1], 0)],
            ease=EASE,
        ),
    )
    shadow = layer([group(path(iso.quad(-2.6, 3.6, -1.2, 2.2, 0), closed=True), fill(SHADOW, opacity=10))])
    return composition("offline", frames, [badge, wifi, router, shadow])


def sound_waves():
    frames = 150
    iso = Iso(13, (C - 14, 168))
    base = iso.cylinder(0, 0, 2.0, 0, 0.45, INK_SOFT, INK, n=40)
    pole = iso.cylinder(0, 0, 0.22, 0.45, 3.2, METAL, (0.58, 0.6, 0.66), n=12)
    hx, hy = iso(0, 0, 3.2)
    head_y = hy - 32
    grill = [
        group(path([(hx - 13 + (k % 2) * 2, head_y - 18 + k * 7), (hx + 13 - (k % 2) * 2, head_y - 18 + k * 7)]), stroke(INK_SOFT, 1.8))
        for k in range(6)
    ]
    head = grill + [
        group(ellipse(9, 14, at=(hx - 8, head_y - 12)), fill(PAPER, opacity=25)),
        group(rect(36, 58, 18, at=(hx, head_y)), fill(INK)),
        group(rect(42, 9, 4.5, at=(hx, head_y + 18)), fill(MARIGOLD)),
        group(rect(42, 9, 4.5, at=(hx + 3, head_y + 21)), fill(MARIGOLD_DARK)),
        group(rect(36, 58, 18, at=(hx + 4, head_y + 3)), fill(INK_SIDE)),
        group(path([(hx - 22, head_y + 4), (hx - 22, head_y + 28), (hx, head_y + 38), (hx + 22, head_y + 28), (hx + 22, head_y + 4)]), stroke(METAL, 4)),
    ]
    mic = layer(
        head + pole + base,
        transform(anchor=(hx, hy), position=(hx, hy), rotation=[(0, 0), (37, -2), (75, 0), (112, 2), (frames, 0)]),
    )
    waves = []
    for side in (-1, 1):
        for start in (0, 30, 60, 90):
            sweep = (-50, 50) if side == 1 else (130, 230)
            waves.append(
                group(
                    arc(30, *sweep, center=(hx, head_y)),
                    stroke(MARIGOLD if side == 1 else INK_SOFT, [(start, 6), (start + 60, 2.5)], ease=EASE),
                    tr=transform(
                        anchor=(hx, head_y),
                        position=(hx, head_y),
                        scale=[(start, 100), (start + 60, 230)],
                        opacity=[(start, 0), (start + 8, 100), (start + 60, 0)],
                        ease=EASE,
                    ),
                )
            )
    meter = []
    for k in range(7):
        heights = [10 + ((k * 7 + j * 5) % 26) for j in range(6)]
        meter.append(
            group(
                rect(5, 30, 2.5),
                fill(MARIGOLD if k % 3 else INK_SOFT),
                tr=transform(
                    anchor=(0, 15),
                    position=(hx + 62 + k * 9, 204),
                    scale=[(round(j * frames / 5, 1), (100, h / 30 * 100)) for j, h in enumerate(heights)],
                ),
            )
        )
    shadow = layer([group(path(iso.circle(0.3, 0.3, 0, 2.5), closed=True), fill(SHADOW, opacity=12))])
    return composition("sound_waves", frames, [layer(waves), mic, layer(meter), shadow])


def call_cut():
    frames = 210
    cut = 96
    reset = (186, 204)
    iso = Iso(11, (86, 96))
    ax, ay = iso(1.8, 2.6, 0.55)
    bx, by = iso(1.8, 5.2, 0.55)
    phone_items = [
        group(ellipse(12, 7, at=(ax, ay - 3)), fill(MARIGOLD)),
        group(ellipse(20, 12, at=(ax, ay + 4)), fill(MARIGOLD_SOFT)),
        group(ellipse(16, 9, at=(bx, by)), fill(GREEN_LIGHT, opacity=[(0, 100), (cut, 100), (cut + 4, 0), (reset[1], 0), (frames, 100)])),
        group(ellipse(16, 9, at=(bx, by)), fill(DANGER)),
        *phone_flat(iso, 0, 0, 7, 3.6, screen_lines=False),
    ]
    shake = [(k, (0 if (k // 6) % 2 == 0 else 2.4, 0)) for k in range(0, cut, 6)] + [(cut, (0, 0)), (frames, (0, 0))]
    phone = layer(phone_items, transform(position=shake, ease=LINEAR))
    ring_at = iso(1.8, 3.5, 0.5)
    rings = [
        group(
            arc(14, -150, -30, center=ring_at),
            stroke(MARIGOLD, [(start, 4), (start + 24, 1.5)]),
            tr=transform(
                anchor=ring_at,
                position=ring_at,
                scale=[(start, 100), (start + 24, 260)],
                opacity=[(start, 0), (start + 4, 100), (start + 24, 0)],
                ease=EASE,
            ),
        )
        for start in (0, 24, 48, 72)
    ]
    ribbon = []
    heights = [16, 30, 22, 38, 18, 28]
    for k in range(9):
        ribbon.append(
            group(
                rect(6, 40, 3),
                fill(INK if k % 3 else MARIGOLD),
                tr=transform(
                    position=(136 + k * 10, 150),
                    scale=[
                        *[(j * 16 + k * 2, (100, heights[(j + k) % 6] / 40 * 100)) for j in range(6)],
                        (cut, (100, 60)),
                        (cut + 10, (100, 8)),
                        (reset[0], (100, 8)),
                        (frames, (100, 40)),
                    ],
                ),
            )
        )
    a, b = (128, 118), (226, 182)
    slash = layer(
        [
            group(path([a, b]), trim(0, [(cut, 0), (cut + 12, 100)]), stroke(DANGER, 7)),
            group(path([(a[0] + 3, a[1] + 4), (b[0] + 3, b[1] + 4)]), trim(0, [(cut, 0), (cut + 12, 100)]), stroke(DEEP_RED, 7)),
        ],
        transform(opacity=[(cut, 100), (reset[0], 100), (reset[1], 0)]),
    )
    shadow = layer([group(path(iso.quad(0.4, 4.0, 0.4, 7.4, 0), closed=True), fill(SHADOW, opacity=10))])
    return composition("call_cut", frames, [slash, layer(rings), phone, layer(ribbon), shadow])


def otp_arrive():
    frames = 240
    reset = (212, 232)
    px, py = 112, 124
    body = rect(96, 168, 18, at=(px, py))
    phone = layer(
        [
            group(rect(26, 5, 2.5, at=(px, py - 75)), fill(INK_SOFT)),
            group(rect(80, 140, 10, at=(px, py + 2)), fill(SCREEN)),
            group(body, fill(INK_SOFT)),
            group(body, fill(INK), tr=transform(position=(7, 7))),
        ]
    )
    envelope = layer(
        [
            group(path([(-16, -10), (0, 2), (16, -10)]), stroke(MARIGOLD_DARK, 2.4)),
            group(rect(34, 22, 3), fill(MARIGOLD)),
            group(rect(34, 22, 3, at=(3, 3)), fill(MARIGOLD_DARK)),
        ],
        transform(
            position=[(0, (226, 18)), (10, (226, 18)), (40, (px + 10, py - 44)), (48, (px + 6, py - 36))],
            scale=[(0, 100), (40, 100), (48, 0), (frames, 0)],
            rotation=[(0, 24), (40, -8)],
            opacity=[(0, 0), (10, 100)],
            ease=EASE,
        ),
    )
    trail = layer(
        [
            group(
                path([(226, 18), (180, 34), (px + 10, py - 44)], tangents=[((0, 0), (-20, -4)), ((18, -12), (-18, 12)), ((0, 0), (0, 0))]),
                trim([(14, 0), (34, 0), (50, 100)], [(10, 0), (40, 100), (50, 100)]),
                stroke(MARIGOLD, 2.4),
            )
        ]
    )
    message = layer(
        [
            group(path([(px - 22, py - 48), (px + 18, py - 48)]), stroke(INK, 3.4)),
            group(path([(px - 22, py - 39), (px + 4, py - 39)]), stroke(FAINT, 3)),
            group(rect(60, 32, 8, at=(px - 2, py - 44)), fill(MARIGOLD_SOFT)),
            group(path([(px - 30, py - 32), (px - 38, py - 22), (px - 20, py - 30)], closed=True), fill(MARIGOLD_SOFT)),
        ],
        transform(
            anchor=(px - 30, py - 30),
            position=(px - 30, py - 30),
            scale=[(48, 0), (58, 110), (64, 100), (reset[0], 100), (reset[1], 0)],
            ease=EASE,
        ),
    )
    boxes = []
    for i in range(4):
        x, y = px - 27 + i * 18, py + 18
        start = 80 + i * 16
        boxes.append(
            group(
                ellipse(7, at=(x, y)),
                fill(INK),
                tr=transform(anchor=(x, y), position=(x, y), scale=[(start, 0), (start + 6, 130), (start + 10, 100), (reset[0], 100), (reset[1], 0)]),
            )
        )
        boxes.append(group(rect(14, 18, 4, at=(x, y)), stroke(MARIGOLD, 2, opacity=[(start, 0), (start + 4, 100), (reset[0], 100), (reset[1], 0)])))
        boxes.append(group(rect(14, 18, 4, at=(x, y)), fill(PAPER), stroke(BORDER, 2)))
    unlock = 152
    shackle = group(
        path(
            [(px - 8, py + 60), (px - 8, py + 50), (px + 8, py + 50), (px + 8, py + 56)],
            tangents=[((0, 0), (0, -6)), ((0, 6), (0, -8)), ((0, -8), (0, 6)), ((0, 0), (0, 0))],
        ),
        stroke(INK, 3.2),
        tr=transform(position=[(unlock, (0, 0)), (unlock + 10, (0, -6)), (reset[0], (0, -6)), (reset[1], (0, 0))], ease=BOUNCE),
    )
    lock = [
        shackle,
        group(rect(24, 18, 4, at=(px, py + 66)), fill(GREEN_LIGHT, opacity=[(unlock, 0), (unlock + 6, 100), (reset[0], 100), (reset[1], 0)])),
        group(rect(24, 18, 4, at=(px, py + 66)), fill(INK_SOFT)),
    ]
    stars = [sparkle(px + 52, py - 70, 6, MARIGOLD, unlock + 4), sparkle(px - 54, py + 40, 5, MARIGOLD, unlock + 12), sparkle(px + 64, py + 50, 4, INK, unlock + 20)]
    shadow = layer([group(ellipse(120, 16, at=(px + 6, 222)), fill(SHADOW, opacity=10))])
    return composition("otp_arrive", frames, [envelope, trail, layer(stars), layer(lock), layer(boxes), message, phone, shadow])
