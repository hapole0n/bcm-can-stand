"""Brightness of the turn signals in the film switches.mp4, frame by frame, written to data/switches_film.csv.

The film is a sharper cut of the clip V42 (see data/lamp_brightness.csv): it begins while the rockers 3 and 4 are open
and shows how they are closed again. The camera moves by a few pixels, the control module on the board shows how far.
"""

from __future__ import annotations

import subprocess

import cv2
import numpy as np
from common import FOOTAGE, ROOT

SIZE, FPS = (804, 546), 10
LAMPS = {"L1": (362, 132), "L2": (445, 125), "L3": (360, 194), "L4": (441, 188)}  # centres in the frame REFERENCE
MODULE = (505, 70, 610, 200)  # left, top, right, bottom of the control module in the same frame
REFERENCE, REACH, RADIUS = 4, 15, 3


def main() -> None:
    """Measure and write the table."""
    command = ["ffmpeg", "-v", "error", "-i", str(FOOTAGE / "switches.mp4"), "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(command, capture_output=True, check=True).stdout
    film = np.frombuffer(raw, np.uint8).reshape(-1, SIZE[1], SIZE[0])
    left, top, right, bottom = MODULE
    module = film[REFERENCE][top:bottom, left:right]
    lines = [
        "# mean brightness (0 to 255) of the lamps L1 to L4 in the film switches.mp4 of 25.11.2025, one row a frame",
        "# the rockers 3 and 4 are open at the beginning and are closed one after the other",
        "time_s,L1,L2,L3,L4",
    ]
    for i, frame in enumerate(film):
        around = frame[top - REACH : bottom + REACH, left - REACH : right + REACH]
        x, y = cv2.minMaxLoc(cv2.matchTemplate(around, module, cv2.TM_CCOEFF_NORMED))[3]
        row = []
        for px, py in LAMPS.values():
            u, v = px + x - REACH, py + y - REACH
            row.append(frame[v - RADIUS : v + RADIUS + 1, u - RADIUS : u + RADIUS + 1].mean())
        lines.append(f"{i / FPS:.1f}," + ",".join(f"{value:.1f}" for value in row))
    (ROOT / "data" / "switches_film.csv").write_text("\n".join(lines) + "\n", encoding="ascii")
    print(len(film), "frames")


if __name__ == "__main__":
    main()
