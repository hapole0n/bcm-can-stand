"""panel.gif: the model of the panel. Lamps, rockers and the frames of the virtual bus, all computed by the package."""

from __future__ import annotations

from collections import Counter

from common import ASSETS, Box, Screen, film, o

from gmlan.panel import BLINK_HZ, LAMPS, ROCKERS, Panel, parse_script, sample
from gmlan.player import stand

PERIODS, FRAMES = 10, 65
SECONDS = PERIODS / BLINK_HZ
SCRIPT = """
0 on hazard
0 on position
0 on dipped
1.95 break 1
2.60 on stop
3.25 break 4
3.90 off stop
4.55 close 1
5.20 close 4
"""
BOARD = (232, 222, 200)
BOARD_EDGE = (176, 166, 144)
GLASS = {  # colour of a lamp when it is lit, when it is dark, and of the light around it
    "amber": ((255, 176, 32), (134, 84, 24), (255, 224, 150)),
    "clear": ((255, 255, 255), (150, 160, 166), (255, 246, 176)),
    "red": ((255, 48, 40), (104, 22, 26), (255, 178, 160)),
}
GROUPS = {("left", "front"): (112, 38), ("right", "front"): (200, 38)}
GROUPS |= {("left", "rear"): (112, 104), ("right", "rear"): (200, 104)}
CHIPS = ((30, 8, 9, 5), (30, 18, 9, 5), (30, 28, 9, 5), (42, 64, 14, 4), (62, 62, 12, 7), (76, 58, 9, 5))
OFFSETS = {"L9": (6, -14), "L5": (-15, -3), "L1": (5, 10), "L10": (-6, -14), "L6": (15, -3), "L2": (-5, 10)}
OFFSETS |= {"L3": (5, -12), "L7": (-15, 0), "L11": (5, 13), "L4": (-5, -12), "L8": (15, 0), "L12": (-5, 13)}


def lamp_place(name: str, b: Box) -> tuple[int, int]:
    """Centre of a lamp on the drawing."""
    lamp = LAMPS[name]
    gx, gy = GROUPS[lamp.side, lamp.end]
    dx, dy = OFFSETS[name]
    return b.x + gx + dx, b.y + gy + dy


def glass(name: str) -> str:
    """Colour of the glass of a lamp, as on the photos."""
    lamp = LAMPS[name]
    if lamp.kind == "turn":
        return "amber"
    return "red" if lamp.end == "rear" else "clear"


def fixed_parts(s: Screen, b: Box) -> None:
    """Everything on the board that does not change. The order of the parts is that of the photos, the scale is not."""
    s.rect(b, BOARD)
    s._edge(b, o.WHITE, BOARD_EDGE)
    for x, lever, label in ((6, o.BLUE, "230 V"), (40, o.RED, "12 V")):  # two switches in their boxes
        box = Box(b.x + x, b.y + 30, 32, 52)
        s.rect(box, (238, 238, 238))
        s._edge(box, o.WHITE, o.SHADOW)
        s.rect(Box(box.x + 3, box.y + 9, 26, 30), (84, 96, 102))
        s.rect(Box(box.x + 9, box.y + 20, 14, 8), lever)
        s.text(box.x + 3, box.y - 14, label, "small")
    for y, w, h, label in ((108, 52, 34, "5 V 7 A"), (174, 84, 48, "12 V 16.5 A")):  # two power supplies
        box = Box(b.x + 8, b.y + y, w, h)
        s.rect(box, (150, 156, 160))
        s._edge(box, o.WHITE, o.BLACK)
        for x in range(box.x + 4, box.r - 14, 4):
            for yy in range(box.y + 4, box.b - 3, 4):
                s.d.point((x, yy), fill=o.BLACK)
        s.rect(Box(box.r - 10, box.y + 3, 7, h - 6), (40, 40, 40))
        s.d.point([(box.r - 7, box.y + 5), (box.r - 6, box.y + 5)], fill=o.GREEN)
        s.text(box.x, box.y - 14, label, "small")
    board = Box(b.x + 262, b.y + 12, 92, 84)  # the body control module
    s.rect(board, (52, 116, 72))
    s._edge(board, (120, 176, 130), (24, 60, 36))
    s.rect(Box(board.x, board.y + 2, 14, board.h - 4), (142, 142, 146))
    for y in range(board.y + 5, board.b - 5, 3):
        s.d.line([(board.x + 14, y), (board.x + 21, y)], fill=(214, 214, 206))
    cx, cy = board.x + 66, board.y + 34
    s.d.polygon([(cx, cy - 13), (cx + 13, cy), (cx, cy + 13), (cx - 13, cy)], fill=(36, 38, 42), outline=o.GRAY)
    for x, y, w, h in CHIPS:
        s.rect(Box(board.x + x, board.y + y, w, h), (30, 34, 38))
    s.rect(Box(board.x + 28, board.y + 60, 10, 9), (236, 228, 200))  # relay
    s.text(board.x + 24, board.b + 1, "BCM", "small")
    for x, label in ((124, "low"), (152, "high")):  # interfaces, breadboard, Raspberry Pi
        box = Box(b.x + x, b.y + 158, 16, 24)
        s.rect(box, (24, 60, 140))
        s._edge(box, (110, 150, 220), o.BLACK)
        s.rect(Box(box.x + 4, box.y + 10, 8, 8), (20, 20, 24))
        s.d.point([(box.x + 12, box.y + 20), (box.x + 13, box.y + 20)], fill=o.RED)
        s.text(box.x - 2, box.y - 13, label, "small")
    s.rect(Box(b.x + 122, b.y + 184, 50, 14), (206, 206, 200))
    s.rect(Box(b.x + 118, b.y + 199, 60, 36), (44, 110, 62))
    s.d.ellipse([b.x + 134, b.y + 206, b.x + 154, b.y + 226], fill=(44, 46, 50), outline=o.GRAY)
    s.rect(Box(b.x + 166, b.y + 203, 14, 10), (206, 208, 212))
    s.rect(Box(b.x + 166, b.y + 217, 14, 12), (206, 208, 212))
    for x in (118, 146):
        s.d.ellipse([b.x + x, b.y + 264, b.x + x + 11, b.y + 275], fill=(196, 198, 200), outline=o.BLACK)
        s.d.ellipse([b.x + x + 4, b.y + 268, b.x + x + 7, b.y + 271], fill=o.BLACK)
    s.text(b.x + 106, b.y + 277, "BNC low, high", "small")
    for k in range(4):
        x = b.x + 256 + k * 22
        s.d.ellipse([x, b.y + 218, x + 11, b.y + 229], fill=(24, 24, 26))
        s.d.ellipse([x + 2, b.y + 219, x + 8, b.y + 225], fill=(206, 28, 30))
    s.text(b.x + 254, b.y + 231, "SW1 to SW4", "small")


def moving_parts(s: Screen, b: Box, lit: dict[str, bool], broken: set[str], rows: int) -> None:
    """Lamps, rockers and the list on the touch screen."""
    for name, on in lit.items():
        x, y = lamp_place(name, b)
        kind = LAMPS[name].kind
        lit_colour, dark_colour, glow = GLASS[glass(name)]
        if on:
            s.d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=glow)
        s.d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(214, 216, 218), outline=(90, 90, 94))
        s.d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=lit_colour if on else dark_colour)
        left = LAMPS[name].side == "left"
        dx = {"turn": 9, "dipped": 9, "stop": 9, "position": -23}[kind] if left else {"position": 9}.get(kind, -26)
        s.text(x + dx, y - 6, name, "small")
    screen = Box(b.x + 232, b.y + 116, 122, 82)
    s.rect(screen, (18, 18, 22))
    inner = screen.pad(4, 5)
    s.rect(inner, (14, 40, 120))
    s.rect(Box(inner.x, inner.y, inner.w, 5), (222, 246, 246))
    s.rect(Box(inner.x, inner.b - 6, inner.w, 4), (226, 96, 200))
    for k in range(9):
        y = inner.y + 12 + k * 6
        s.d.line([(inner.x + 4, y), (inner.x + 16, y)], fill=(70, 150, 220))
        s.d.line([(inner.x + 20, y), (inner.x + 28, y)], fill=(60, 230, 190))
        for c in range((3, 4, 8, 6, 4)[(k + rows) % 5]):
            s.d.line([(inner.x + 36 + c * 8, y), (inner.x + 40 + c * 8, y)], fill=(120, 220, 250))
    for k, name in enumerate(ROCKERS):
        x, y = b.x + 194 + k * 20, b.y + 262
        open_ = name in broken
        s.rect(Box(x, y, 13, 21), (22, 22, 24))
        s.rect(Box(x + 2, y + 2, 9, 17), (120, 14, 26) if open_ else (196, 26, 40))
        s.d.line([(x + 3, y + (15 if open_ else 5)), (x + 9, y + (15 if open_ else 5))], fill=o.WHITE)
        s.text(x - (0 if len(name) == 2 else 3), y + 22, name, "small", o.RED if open_ else o.BLACK)


def draw() -> None:
    """Run the script once and draw the film. It ends where it begins."""
    script = parse_script(SCRIPT)
    times = [SECONDS * (i + 0.02) / FRAMES for i in range(FRAMES)]
    states = sample(Panel(), script, times)
    entries = stand(SECONDS)
    base = Screen(840, 396)
    notes = {
        "panel": ["simulation made for this page, not the program of the stand"],
        "bus": ["can0 500 kbit/s", "can1 33.3 kbit/s", "frames as on the photos, rates invented"],
        "chart": [f"turn signals {BLINK_HZ} Hz, as measured on the clips"],
    }
    left = base.window(8, 8, 376, 352, "panel.py", "lamp", status=notes["panel"])
    board = Box(left.x + 1, left.y + 1, left.w - 2, left.h - 2)
    fixed_parts(base, board)
    bus = base.window(390, 8, 442, 220, "virtual bus", "term", status=notes["bus"])
    chart = base.window(390, 232, 442, 128, "lamps over time", "chart", status=notes["chart"])
    base.taskbar([("lamp", "panel.py"), ("term", "virtual bus"), ("chart", "lamps")], "simulation", active=0)
    order = sorted({(e.bus, str(e.frame.identifier)) for e in entries})
    broken_at = [{ROCKERS[int(a.target) - 1] for a in script if a.verb == "break" and a.time <= t} for t in times]
    closed_at = [{ROCKERS[int(a.target) - 1] for a in script if a.verb == "close" and a.time <= t} for t in times]
    frames = []
    for i, now in enumerate(times):
        s = base.copy()
        broken = broken_at[i] - closed_at[i]
        moving_parts(s, board, states[i], broken, i)
        s.rect(Box(bus.x, bus.y, bus.w, bus.h), o.BLACK)
        past = [e for e in entries if e.time <= now]
        count, last = Counter((e.bus, str(e.frame.identifier)) for e in past), {}
        for e in past:
            last[e.bus, str(e.frame.identifier)] = e.frame.data
        for r, key in enumerate(order):
            y = bus.y + 2 + r * 12
            colour = (120, 230, 190) if key[0] == "can0" else (120, 200, 250)
            fresh = any((e.bus, str(e.frame.identifier)) == key for e in past if e.time > now - 0.03)
            s.text(bus.x + 6, y, f"{key[0]}  {key[1]:>8}", "mono", o.WHITE if fresh else colour, 11)
            s.text(bus.x + 116, y, last.get(key, b"").hex(" ").upper(), "mono", colour, 11)
            s.text(bus.r - 10, y, str(count[key]), "mono", o.GRAY, 11, anchor="ra")
        s.rect(Box(chart.x, chart.y, chart.w, chart.h), o.WHITE)
        x0, w = chart.x + 28, chart.w - 36
        for r, name in enumerate(LAMPS):
            y = chart.y + 4 + r * 6 + (r // 4) * 2
            s.d.line([(x0, y + 4), (x0 + w, y + 4)], fill=o.LIGHT)
            for j in range(i + 1):
                a, z = x0 + j * w // FRAMES, x0 + (j + 1) * w // FRAMES - 1
                if states[j][name]:
                    kind = LAMPS[name].kind
                    s.d.rectangle([a, y, z, y + 4], fill={"turn": o.GOLD, "stop": o.RED}.get(kind, o.BLUE))
                elif name in broken_at[j] - closed_at[j]:
                    s.d.line([(a, y + 2), (z, y + 2)], fill=o.RED)
        for r, label in ((0, "turn"), (4, "pos."), (8, "dip."), (10, "stop")):
            s.text(chart.x + 3, chart.y + 1 + r * 6 + (r // 4) * 2, label, "small", o.SHADOW)
        x = x0 + (i + 1) * w // FRAMES
        s.d.line([(x, chart.y), (x, chart.b - 1)], fill=o.BLACK)
        frames.append(s)
    size = film.save_gif(frames, ASSETS / "panel.gif", 100, lossy=20)
    print("panel.gif", len(frames), "frames, colours and bytes", size)
    frames[24].save(ASSETS / "panel.png")


if __name__ == "__main__":
    draw()
