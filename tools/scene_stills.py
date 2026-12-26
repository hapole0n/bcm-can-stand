"""panel_map.webp, diary.webp, speeds.png and spoiled.png: still pictures in windows."""

from __future__ import annotations

import json
import sys

from common import ASSETS, DIARY, PHOTOS, ROOT, Box, Image, o, ostre, sharp

from gmlan.ids import Identifier
from gmlan.player import HIGH_SPEED, LOW_SPEED
from gmlan.wire import Frame

BOARD = (396, 176, 1160, 788)  # the board on panel-front.webp: left, top, right, bottom
PARTS = (  # places of the numbers on panel-front.webp and what is there
    ("Main switch, 230 V", ((452, 330),)),
    ("Switch of the 12 V circuit", ((527, 330),)),
    ("Power supply 5 V, 7 A", ((478, 520),)),
    ("Power supply 12 V, 16.5 A", ((520, 660),)),
    ("Front lamps: turn, position, dipped", ((608, 212), (755, 212))),
    ("Rear lamps: turn, position, stop", ((612, 412), (752, 416))),
    ("Body control module, Opel Astra J", ((930, 300),)),
    ("Touch screen with both buses", ((920, 492),)),
    ("CAN interface, low speed bus", ((654, 494),)),
    ("CAN interface, high speed bus", ((748, 494),)),
    ("Raspberry Pi 5", ((756, 640),)),
    ("Four push buttons, SW1 to SW4", ((896, 582),)),
    ("BNC sockets for an oscilloscope", ((748, 668),)),
    ("Eight rocker switches that break wires", ((946, 706),)),
)


def tag(s, x: int, y: int, number: int) -> None:
    """A number on a yellow label."""
    text = str(number)
    half = 9 if number < 10 else 11
    b = Box(x - half, y - 8, 2 * half, 16)
    s.rect(b, (255, 226, 92))
    s.d.rectangle([b.x, b.y, b.r - 1, b.b - 1], outline=o.BLACK)
    s.text(b.x + (b.w - s.width(text, "uib")) // 2 + 1, b.y + 1, text, "uib")


def panel_map() -> None:
    """The board with numbers and the list of its parts."""
    left, top, right, bottom = BOARD
    w = 540
    k = w / (right - left)
    h = round((bottom - top) * k)
    s = ostre.Ostry(840, h + 66)
    c = s.window(8, 8, w + 10, h + 26 + 4, "panel-front.webp", "camera_photo")
    b = Box(c.x + 1, c.y + 1, w, h)
    cut = Image.open(PHOTOS / "panel-front.webp").convert("RGB").crop(BOARD)
    s.foto(b, cut.resize((2 * w, 2 * h), Image.Resampling.LANCZOS))
    for number, (_, places) in enumerate(PARTS, 1):
        for x, y in places:
            tag(s, b.x + round((x - left) * k), b.y + round((y - top) * k), number)
    side = s.window(w + 24, 8, 840 - w - 32, h + 30, "parts.txt", "notepad")
    s.rect(side, o.WHITE)
    step = (side.h - 16) // len(PARTS)
    for number, (name, _) in enumerate(PARTS, 1):
        y = side.y + 12 + (number - 1) * step
        tag(s, side.x + 15, y + 7, number)
        s.text(side.x + 31, y, name, "ui")
    s.taskbar([("camera_photo", "panel-front.webp"), ("notepad", "parts.txt")], "11.2025", active=0)
    Image.fromarray(s.gotowa()).save(ASSETS / "panel_map.webp", quality=90, method=6)


def diary() -> None:
    """Six photos of the build, each with its real date."""
    chosen = (
        ("2025-10-28_20-19_parts-laid-out.webp", "28.10.2025, 20:19", 0.5, 0.45),
        ("2025-10-28_20-43_first-evening.webp", "28.10.2025, 20:43", 0.42, 0.42),
        ("2025-10-30_19-03_supply-leads.webp", "30.10.2025, 19:03", 0.5, 0.6),
        ("2025-11-24_23-03_back-of-the-board.webp", "24.11.2025, 23:03", 0.5, 0.6),
        ("2025-11-25_01-29_lamps-lit.webp", "25.11.2025, 01:29", 0.5, 0.45),
        ("2025-11-30_16-14_tidying-the-cables.webp", "30.11.2025, 16:14", 0.5, 0.55),
    )
    w, h = 264, 268
    s = ostre.Ostry(840, 2 * (h + 34) + 44)
    for i, (name, date, cx, cy) in enumerate(chosen):
        c = s.window(8 + i % 3 * 277, 8 + i // 3 * (h + 36), w + 10, h + 28, date, "camera_photo", active=i == 4)
        s.foto(Box(c.x + 1, c.y + 1, w, h), sharp(DIARY / name, w, h, cx, cy))
    s.taskbar([("photos", "docs/diary")], "2025")
    Image.fromarray(s.gotowa()).save(ASSETS / "diary.webp", quality=88, method=6)


def speeds() -> None:
    """One frame of each bus on the same axis of time, computed bit by bit."""
    from style.wykres import CRUST, NAVY, okno, plt

    slow = Frame(Identifier.parse("10264040"), bytes(5)).wire_bits()
    fast = Frame(Identifier.parse("0F1"), bytes.fromhex("99000040")).wire_bits()
    fig, axes = plt.subplots(3, 1, figsize=(8.2, 4.4), height_ratios=(1, 1, 1))
    rows = (
        (axes[0], slow, LOW_SPEED, CRUST, "low speed bus, 33.3 kbit/s: 10264040, 5 bytes"),
        (axes[1], fast, HIGH_SPEED, NAVY, "high speed bus, 500 kbit/s, on the same time axis: 0F1, 4 bytes"),
        (axes[2], fast, HIGH_SPEED, NAVY, "the same 0F1 frame, 20 times closer"),
    )
    full = len(slow) / LOW_SPEED * 1e3
    for i, (ax, bits, rate, colour, title) in enumerate(rows):
        times = [t / rate * 1e3 for t in range(len(bits) + 1)]
        ax.stairs([1 - b for b in bits], times, color=colour, lw=1.2, baseline=None)
        ax.set(title=f"{title}, {len(bits) / rate * 1e3:.3f} ms", yticks=[], ylim=(-0.15, 1.15))
        ax.set_xlim(-0.05 / (20 if i == 2 else 1), (full + 0.1) / (20 if i == 2 else 1))
        ax.grid(False)
    axes[2].set_xlabel("time in milliseconds")
    okno(fig, ASSETS / "speeds.png", "one frame on each bus", "scope", status=["dominant bits are up"])


def spoiled() -> None:
    """How bad the photo of the whole frame may be before the reader gives up."""
    from style.wykres import CRUST, NAVY, RED, TEAL, okno, plt

    data = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["whole_frame_photo_spoiled"]
    series = (
        ("corners_wrong_by_px", "corners wrong by, pixels", NAVY),
        ("photo_width", "width of the photo, pixels", TEAL),
        ("noise_grey_levels", "noise, grey levels", CRUST),
        ("jpeg_quality", "JPEG quality", RED),
    )
    fig, axes = plt.subplots(1, 4, figsize=(8.2, 2.7), sharey=True)
    for ax, (key, label, colour) in zip(axes, series, strict=True):
        points = sorted((float(x), 100 * y) for x, y in data[key].items() if x != "wrong_but_accepted")
        ax.plot(*zip(*points, strict=True), "o-", color=colour, ms=4)
        ax.set(xlabel=label, ylim=(-5, 105))
    axes[0].set_ylabel("frame read right, %")
    wrong = sum(series["wrong_but_accepted"] for series in data.values())
    status = ["photo of the frame 10264040, made worse on purpose", f"wrong frames that passed the checksum: {wrong}"]
    okno(fig, ASSETS / "spoiled.png", "how bad may the photo be", "chart", status=status)


if __name__ == "__main__":
    scenes = {"panel_map": panel_map, "diary": diary, "speeds": speeds, "spoiled": spoiled}
    for chosen in sys.argv[1:] or scenes:
        scenes[chosen]()
