"""faults.webp, monitor.webp, behind.webp and night.webp: the films of the stand in windows, with what was read from them."""

from __future__ import annotations

import json
import sys

from common import ASSETS, ROOT, Box, clip, o, ostre

from gmlan.lamps import TURN_SIGNALS, edges, fit_blink, load, rocker_times


def clock(seconds: float) -> str:
    """Time for the display of the player."""
    return f"00:{int(seconds):02d}"


def faults() -> None:
    """The clip in which four lamps are disconnected and connected again, with their brightness."""
    start, seconds, fps = 3.4, 10.2, 10
    w, h = ostre.Ostry.picture_size(410, 286)
    film = clip("fault_drill.mp4", w, h, start, seconds, fps, cx=0.35, sharpen=0.4)
    recording = load(ROOT)["V42"]
    blink, gaps = fit_blink(*edges(recording)), rocker_times(recording)
    base = ostre.Ostry(840, 330)
    status = [f"{blink.hz:.2f} Hz", f"lit for {blink.duty * 100:.0f} % of the time", "brightness in the film"]
    c = base.window(424, 8, 408, 286, "turn signals", "chart", status=status)
    base.rect(c, o.WHITE)
    base.taskbar([("player", "fault_drill.avi"), ("chart", "turn signals")], "25.11.2025", active=0)
    x0, w0, row_h = c.x + 30, c.w - 38, 54 if c.h >= 224 else (c.h - 8) // 4

    def column(t: float) -> int:
        return x0 + round((t - start) / seconds * w0)

    names = ("front left", "front right", "rear left", "rear right")
    for r, lamp in enumerate(TURN_SIGNALS):
        y = c.y + 8 + r * row_h
        for a, b in gaps[lamp]:
            base.rect(Box(column(a), y, column(b) - column(a), 44), (255, 214, 206))
        base.text(c.x + 6, y + 15, lamp, "uib")
        base.d.line([(x0, y + 44), (x0 + w0, y + 44)], fill=o.SHADOW)
    frames = []
    inside = (recording.times >= start) & (recording.times <= start + seconds)
    for i, picture in enumerate(film):
        now = start + i / fps
        s = base.copy()
        for r, lamp in enumerate(TURN_SIGNALS):
            y = c.y + 8 + r * row_h
            values = recording.brightness[lamp]
            low, high = values.min(), values.max()
            points = [
                (column(t), round(y + 42 - 24 * (v - low) / (high - low)))
                for t, v in zip(recording.times[inside], values[inside], strict=True)
                if t <= now
            ]
            if len(points) > 1:
                s.d.line(points, fill=o.CRUST, width=2)
            for a, b in gaps[lamp]:
                if a <= now:
                    text = f"rocker {r + 1} open, {names[r]} lamp off"
                    s.text(column(a) + 5, y + 2, text, "small", o.RED if now < b else o.SHADOW)
        s.d.line([(column(now), c.y + 4), (column(now), c.b - 4)], fill=o.NAVY)
        s.player(8, 8, 410, 286, "fault_drill.avi", "player", picture, i / (len(film) - 1), clock(i / fps))
        frames.append(s.gotowa())
    save("faults", frames, [1000 // fps] * (len(frames) - 1) + [1200], 74)


def monitor() -> None:
    """The oscilloscope and the two tabs of the touch screen, with the frames that were read from single stills."""
    seconds, fps = 8.8, 10
    w, h = ostre.Ostry.picture_size(252, 430)
    film = clip("night.mp4", w, h, 0, seconds, fps, cy=0.42, sharpen=0.4)
    pictures = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["pictures"]
    lines = [(0.0, "$ gmlan photo clip-003 clip-006 clip-024 clip-036 clip-039", o.WHITE)]
    for name, reading in pictures.items():
        if name.startswith("clip-"):
            at = int(name[5:]) / 30
            lines.append((at, f"{name}, second {at:.2f} of the film", (150, 150, 150)))
            for part in reading["found"]:
                if part.get("checksum"):
                    lines.append((at, f"  {part['identifier']}  end of a frame, checksum {part['checksum']}", (120, 200, 250)))
                elif "identifier" in part:
                    seen = f"{part['identifier_bits']} of 29 bits"
                    lines.append((at, f"  {part['identifier']}  beginning of a frame, {seen}", (120, 200, 250)))
    notes = [
        (2.6, "touch screen, tab LS GMLAN: can1, 33333 bit/s"),
        (5.0, "touch screen, tab HS GMLAN: can0, 500000 bit/s"),
        (8.1, "and back to LS GMLAN"),
    ]
    base = ostre.Ostry(840, 474)
    c = base.window(266, 8, 566, 430, "gmlan", "term", status=["frames read from stills of this film", "low speed bus"])
    base.rect(c, o.BLACK)
    base.taskbar([("player", "night.avi"), ("term", "gmlan")], "25.11.2025", active=0)
    frames = []
    for i, picture in enumerate(film):
        now, s, y = i / fps, base.copy(), c.y + 10
        for at, text, colour in lines:
            if at <= now + 0.05:
                s.text(c.x + 10, y, text, "term", colour)
                y += 19
        y = c.b - 70
        for at, text in notes:
            if at <= now:
                s.text(c.x + 10, y, text, "term", (120, 230, 190))
                y += 19
        s.player(8, 8, 252, 430, "night.avi", "player", picture, i / (len(film) - 1), clock(now))
        frames.append(s.gotowa())
    save("monitor", frames, [1000 // fps] * (len(frames) - 1) + [1500], 74)


def behind() -> None:
    """The back of the board and the explanation at the front."""
    w, h = ostre.Ostry.picture_size(410, 330)
    left = clip("wires.mp4", w, h, cx=0.5, eq="contrast=1.04:saturation=1.1")
    right = clip("explains.mp4", w, h, cx=0.62, eq="contrast=1.04:saturation=1.1")
    base = ostre.Ostry(840, 374)
    base.taskbar([("player", "wires.avi"), ("player", "explains.avi")], "25.11.2025", active=1)
    frames, n = [], min(len(left), len(right))
    for i in range(n):
        s = base.copy()
        s.player(8, 8, 410, 330, "wires.avi", "player", left[i], i / (n - 1), clock(i / 10), active=False)
        s.player(422, 8, 410, 330, "explains.avi", "player", right[i], i / (n - 1), clock(i / 10))
        frames.append(s.gotowa())
    save("behind", frames, [100] * (n - 1) + [600], 78)


def night() -> None:
    """The end of the first night on which everything worked."""
    w, h = ostre.Ostry.picture_size(250, 400)
    film = clip("night.mp4", w, h, 9.2, 4.8, 10, cy=0.55, sharpen=0.4)
    base = ostre.Ostry(266, 416)
    frames = []
    for i, picture in enumerate(film):
        s = base.copy()
        s.player(8, 8, 250, 400, "night.avi", "player", picture, i / (len(film) - 1), clock(9.2 + i / 10))
        frames.append(s.gotowa())
    save("night", frames, [100] * (len(frames) - 1) + [900], 76)


def save(name: str, frames: list, times: list[int], quality: int) -> None:
    """Write the animation."""
    size = ostre.zapisz(frames, ASSETS / f"{name}.webp", times, quality=quality)
    print(name, len(frames), "frames,", size, "bytes", frames[0].shape)


if __name__ == "__main__":
    scenes = {"faults": faults, "monitor": monitor, "behind": behind, "night": night}
    for chosen in sys.argv[1:] or scenes:
        scenes[chosen]()
