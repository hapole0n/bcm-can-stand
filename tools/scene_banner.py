"""banner.webp: two films of the stand and what the code makes of them.

First the rocker switches, beside them the model of the panel in step with the real lamps. Then the oscilloscope, beside
it a frame that was read from a photo of its screen.
"""

from __future__ import annotations

from common import ASSETS, ROOT, Box, clip, o, ostre
from scene_panel import GLASS, glass

from gmlan.fragments import examine, pieces
from gmlan.lamps import TURN_SIGNALS, fit_start, load_film
from gmlan.panel import BLINK_HZ, DUTY, LAMPS, ROCKERS, Panel, parse_script, sample
from gmlan.scope import Shot
from gmlan.trace import read_bits

W, H, LEFT = 840, 452, 292
THESIS = ["Engineering thesis", "2025"]
WHAT = ["A control module of an Opel Astra J,", "real lamps and two live CAN buses."]
FACTS = [("scope", "500 and 33.3 kbit/s, on screen and on a scope"), ("lamp", "12 lamps, 8 switches that break a wire")]
CLOSED = {3: 0.5, 4: 1.2}  # seconds of the film at which the rockers are closed
GROUPS = {("left", "front"): (32, 34), ("right", "front"): (104, 34)}
GROUPS |= {("left", "rear"): (32, 88), ("right", "rear"): (104, 88)}
OFFSETS = {"L9": (6, -14), "L5": (-12, -3), "L1": (5, 9), "L10": (-6, -14), "L6": (12, -3), "L2": (-5, 9)}
OFFSETS |= {"L3": (5, -11), "L7": (-12, 1), "L11": (5, 12), "L4": (-5, -11), "L8": (12, 1), "L12": (-5, 12)}


def name_window(s) -> None:
    """The title and what it is."""
    c = s.window(8, 8, LEFT, 188, "bcm-can-stand", "bcm", menu=["File", "View", "Help"], status=THESIS)
    s.text(c.x + 10, c.y + 2, "BCM on a board", "h1s", o.NAVY)
    s.lines(c.x + 11, c.y + 42, WHAT, "lead", step=18)
    for i, (icon, text) in enumerate(FACTS):
        s.icon(icon, c.x + 11, c.b - 40 + i * 19, 16)
        s.text(c.x + 32, c.b - 38 + i * 19, text, "small")


def panel(s, c: Box, lit: dict[str, bool], broken: set[str]) -> None:
    """Twelve lamps and eight rockers of the model."""
    for name, on in lit.items():
        lamp = LAMPS[name]
        x, y = (a + b for a, b in zip(GROUPS[lamp.side, lamp.end], OFFSETS[name], strict=True))
        x, y = c.x + x, c.y + y
        bright, dark, glow = GLASS[glass(name)]
        if on:
            s.d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=glow)
        s.d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(214, 216, 218), outline=(90, 90, 94))
        s.d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=bright if on else dark)
    for k, name in enumerate(ROCKERS):
        x, y = c.x + 8 + k * 17, c.y + 120
        open_ = name in broken
        s.rect(Box(x, y, 13, 21), (22, 22, 24))
        s.rect(Box(x + 2, y + 2, 9, 17), (120, 14, 26) if open_ else (206, 30, 42))
        s.d.line([(x + 3, y + (15 if open_ else 5)), (x + 9, y + (15 if open_ else 5))], fill=o.WHITE)
        s.text(x + 4, y + 22, str(k + 1), "small", o.RED if open_ else o.BLACK)


def terminal() -> list[tuple[str, tuple[int, int, int]]]:
    """What the reader prints for the photo of the whole frame."""
    finding = examine(pieces(read_bits(Shot.load("whole-frame", ROOT)).text())[0])
    frame, green, blue = finding.decoded.frame, (120, 230, 190), (120, 200, 250)
    i = frame.identifier
    return [
        ("$ gmlan photo whole-frame", o.WHITE),
        (f"{finding.decoded.fields[-1].stop} bits read from the photo", green),
        (f"identifier {i}", blue),
        (f"  priority {i.priority}, parameter {i.parameter:03X}", blue),
        (f"  sent by module {i.source:03X}", blue),
        (f"data       {frame.data.hex(' ')}", blue),
        (f"checksum   {finding.decoded.crc_read:04X}, correct", green),
    ]


def scope_scene(base, fw: int, fh: int) -> list:
    """The oscilloscope and the frame from its screen."""
    film = clip("oscilloscope.mp4", fw, fh, cx=0.35, cy=0.75, eq="contrast=1.04:saturation=1.1")
    s0 = base.copy()
    c = s0.window(8, 202, LEFT, H - 28 - 8 - 202, "gmlan", "term", status=["read from a photo of this oscilloscope"])
    s0.rect(c, o.BLACK)
    s0.taskbar([("bcm", "bcm-can-stand"), ("term", "gmlan"), ("scope", "oscilloscope.avi")], "25.11.2025", active=2)
    rows, frames = terminal(), []
    for i, picture in enumerate(film):
        s, clock = s0.copy(), f"00:{i // 10:02d}"
        for k, (text, colour) in enumerate(rows[: 1 + i // 3]):
            s.text(c.x + 8, c.y + 8 + k * 20, text, "mono", colour)
        s.player(LEFT + 16, 8, W - LEFT - 24, H - 28 - 16, "oscilloscope.avi", "scope", picture, i / 36, clock)
        frames.append(s.gotowa())
    return frames


def draw() -> None:
    """One frame of the banner for every frame of the films."""
    fw, fh = ostre.Ostry.picture_size(W - LEFT - 24, H - 28 - 16)
    film = clip("switches.mp4", fw, fh, cx=0.55, eq="contrast=1.04:saturation=1.12")
    data = load_film(ROOT)
    start, period = fit_start(data, "L1", BLINK_HZ, DUTY), 1 / BLINK_HZ
    offset = period - start  # the model begins one period before the film
    lines = ["0 on hazard", *(f"0 break {n}" for n in CLOSED), *(f"{t + offset} close {n}" for n, t in CLOSED.items())]
    states = sample(Panel(), parse_script("\n".join(lines)), data.times + offset)
    lit = data.lit()

    base = ostre.Ostry(W, H)
    name_window(base)
    scope = scope_scene(base, fw, fh)
    status = ["simulation, in step with the film"]
    model = base.window(8, 202, LEFT, H - 28 - 8 - 202, "panel.py", "lamp", status=status)
    base.taskbar([("bcm", "bcm-can-stand"), ("lamp", "panel.py"), ("player", "switches.avi")], "25.11.2025", active=2)
    board = Box(model.x + 1, model.y + 1, 148, model.h - 2)
    chart = Box(board.r + 2, model.y + 1, model.r - board.r - 3, model.h - 2)
    frames, n = [], min(len(film), len(states))
    for i in range(n):
        s = base.copy()
        s.rect(board, (232, 222, 200))
        panel(s, board, states[i], {ROCKERS[k - 1] for k, t in CLOSED.items() if data.times[i] < t})
        s.rect(chart, o.WHITE)
        step = (chart.w - 30) / n
        for r, name in enumerate(TURN_SIGNALS):
            y = chart.y + 8 + r * 27
            s.text(chart.x + 4, y + 4, name, "small", o.SHADOW)
            for j in range(i + 1):
                a, b = chart.x + 24 + round(j * step), chart.x + 24 + round((j + 1) * step) - 1
                if states[j][name]:
                    s.d.rectangle([a, y, b, y + 9], fill=o.GOLD)
                if lit[name][j]:
                    s.d.rectangle([a, y + 12, b, y + 19], fill=o.NAVY)
            s.d.line([(chart.x + 24, y + 20), (chart.r - 6, y + 20)], fill=o.LIGHT)
        y = chart.y + 118
        for k, (colour, text) in enumerate(((o.GOLD, "model"), (o.NAVY, "measured in the film"))):
            s.rect(Box(chart.x + 5, y + k * 15 + 3, 9, 7), colour)
            s.text(chart.x + 18, y + k * 15, text, "small")
        clock = f"00:{int(data.times[i]):02d}"
        s.player(LEFT + 16, 8, W - LEFT - 24, H - 28 - 16, "switches.avi", "player", film[i], i / (n - 1), clock)
        frames.append(s.gotowa())
    times = [100] * (n - 1) + [500] + [100] * (len(scope) - 1) + [900]
    size = ostre.zapisz(frames + scope, ASSETS / "banner.webp", times, quality=80)
    print("banner.webp", len(times), "frames,", size, "bytes", frames[0].shape)


if __name__ == "__main__":
    draw()
