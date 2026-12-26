"""Measure every number that the README quotes and write them to results.json.

python tools/measure.py            all of it, about ten minutes of processor time
python tools/measure.py --quick    without the two series with hundreds of pictures
"""

from __future__ import annotations

import argparse
import io
import json
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

from gmlan.draw import photograph, screen, shot_of
from gmlan.fragments import examine, pieces
from gmlan.ids import Identifier
from gmlan.lamps import TURN_SIGNALS, edges, fit_blink, load, rocker_times
from gmlan.panel import Panel, parse_script, sample
from gmlan.player import HIGH_SPEED, LOW_SPEED, stand
from gmlan.player import load as bus_load
from gmlan.scope import Shot, burst_us, line_row, names, top_row
from gmlan.trace import bit_time, read_bits
from gmlan.wire import Frame

ROOT = Path(__file__).resolve().parents[1]
RIGHT = "10264040 [5] 00 00 00 00 00"
TRIES = 20


def pictures() -> dict:
    """What the reader finds on every photo and still."""
    out = {}
    for name in names(ROOT):
        shot = Shot.load(name, ROOT)
        flat = shot.flat()
        reading = read_bits(shot, flat)
        rows = []
        for finding in map(examine, pieces(reading.text())):
            row = {"part": finding.kind, "bits": len(finding.piece.text), "proof": finding.proof, "text": str(finding)}
            row["raw"] = finding.piece.text
            if finding.identifier:
                row |= {"identifier": str(finding.identifier), "identifier_bits": finding.identifier_bits}
            if finding.tail:
                row["identifier"] = ", ".join(str(c.identifier) for c in finding.candidates)
            if finding.decoded or finding.tail:
                row["checksum"] = f"{(finding.decoded.crc_read if finding.decoded else finding.tail.crc):04X}"
            first, last = finding.piece.first, finding.piece.first + len(finding.piece.text) - 1
            try:
                us, error = bit_time(shot, flat, reading, max(first, 1), last)
                row |= {"bit_us": round(us, 3), "bit_us_error": round(error, 3)}
            except ValueError:
                pass
            rows.append(row)
        out[name] = {"screen_bits": len(reading.bits), "misfit": round(reading.misfit, 4), "found": rows}
        print(name, [r["text"] for r in rows], flush=True)
    return out


def levels() -> dict:
    """Voltages and the length of the high speed burst, read against the graticule."""
    zero, high, burst = (3.7, 4.4), (1.3, 2.0), (1.4, 3.0)
    both, only = Shot.load("both-buses", ROOT), Shot.load("high-speed-burst", ROOT)
    a, b = both.flat(), only.flat()
    pulses = [c for x, y in ((100, 165), (208, 278), (318, 388)) for c in range(x, y)]
    base = range(800, 900)
    return {
        "low_speed_dominant_v": round(both.volts(line_row(a, pulses, zero) - line_row(a, pulses, high)), 2),
        "high_speed_line_v": [
            round(both.volts(line_row(a, base, zero) - top_row(a, range(942, 968), burst)), 2),
            round(only.volts(line_row(b, base, zero) - top_row(b, range(942, 1005), burst)), 2),
        ],
        "high_speed_burst_us": [round(burst_us(both, a, (7.5, 9.0)), 1), round(burst_us(only, b, (7.5, 9.0)), 1)],
        "frame_0F1_us": len(Frame(Identifier.parse("0F1"), bytes.fromhex("99000040")).wire_bits()) / HIGH_SPEED * 1e6,
    }


def drawn(count: int = 200) -> dict:
    """Random frames drawn as a screen, photographed at an angle and read back."""
    rng, good, wrong_but_accepted = np.random.default_rng(2026), 0, 0
    with tempfile.TemporaryDirectory() as folder:
        for _ in range(count):
            data = bytes(rng.integers(0, 256, int(rng.integers(0, 9))).tolist())
            frame = Frame(Identifier(int(rng.integers(1 << 29)), extended=True), data)
            raw = frame.wire_bits()
            scale = 200.0 if len(raw) * 30 < 2600 else 500.0
            start = float(rng.uniform(230, 15.0 * scale - len(raw) * 30))
            flat = screen(raw, start, scale, noise=0.02, rng=rng)
            path = photograph(flat, Path(folder) / "drawn.png", blur=float(rng.uniform(0.5, 1.2)), rng=rng)
            found = [examine(p) for p in pieces(read_bits(shot_of(path, us_per_div=scale)).text())]
            whole = [f.decoded for f in found if f.decoded and f.decoded.crc_ok]
            good += [d.frame for d in whole] == [frame]
            wrong_but_accepted += any(d.frame != frame for d in whole)
    print("drawn", good, "of", count, "wrong but accepted", wrong_but_accepted, flush=True)
    return {"frames": count, "read_right": good, "wrong_but_accepted": wrong_but_accepted}


def spoiled() -> dict:
    """The photo of the whole frame made worse on purpose: how often is the frame still read, checksum included."""
    base = Shot.load("whole-frame", ROOT)
    photo = Image.open(base.photo).convert("RGB")
    rng = np.random.default_rng(7)

    def right(picture: Image.Image, corners) -> tuple[bool, bool]:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.png"
            picture.save(path)
            shot = replace(base, photo=path, corners=tuple(map(tuple, corners)))
            found = [f.decoded for f in map(examine, pieces(read_bits(shot).text())) if f.decoded and f.decoded.crc_ok]
        texts = [str(d.frame) for d in found]
        return texts == [RIGHT], any(t != RIGHT for t in texts)

    def jpeg(quality: int) -> Image.Image:
        buffer = io.BytesIO()
        photo.save(buffer, "JPEG", quality=quality)
        return Image.open(buffer).convert("RGB")

    corners = np.array(base.corners)
    series: dict[str, dict] = {}

    def record(name: str, level: float, results: list[tuple[bool, bool]]) -> None:
        share = sum(r[0] for r in results) / len(results)
        series.setdefault(name, {})[str(level)] = round(share, 3)
        series[name]["wrong_but_accepted"] = series[name].get("wrong_but_accepted", 0) + sum(r[1] for r in results)
        print(name, level, share, flush=True)

    for px in (1, 2, 4, 6, 8, 12):
        record("corners_wrong_by_px", px, [right(photo, corners + rng.normal(0, px, (4, 2))) for _ in range(TRIES)])
    for scale in (1.0, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3):
        size = (round(photo.width * scale), round(photo.height * scale))
        small = photo.resize(size, Image.Resampling.LANCZOS)
        moved = [corners * scale + rng.normal(0, 0.5 * scale, (4, 2)) for _ in range(TRIES)]
        record("photo_width", size[0], [right(small, c) for c in moved])
    for sigma in (5, 10, 20, 40, 60):
        results = []
        for _ in range(TRIES):
            noisy = np.asarray(photo, float) + rng.normal(0, sigma, (photo.height, photo.width, 3))
            results.append(right(Image.fromarray(np.clip(noisy, 0, 255).astype(np.uint8)), corners))
        record("noise_grey_levels", sigma, results)
    for quality in (80, 40, 20, 10, 5):
        record("jpeg_quality", quality, [right(jpeg(quality), corners)])
    return series


def blinking() -> dict:
    """Turn signals on the clips and how well the model follows them."""
    out = {}
    for clip, recording in load(ROOT).items():
        blink = fit_blink(*edges(recording))
        gaps = rocker_times(recording)
        lines = ["0 on hazard"]
        for number, lamp in enumerate(TURN_SIGNALS, 1):
            for start, stop in gaps[lamp]:
                lines += [f"{start + 1 / blink.hz} break {number}", f"{stop + 1 / blink.hz} close {number}"]
        states = sample(
            Panel(blink.hz, blink.duty),
            parse_script("\n".join(lines)),
            recording.times - blink.start_s + 1 / blink.hz,
        )
        lit = recording.lit()
        same = [state[lamp] == lit[lamp][i] for i, state in enumerate(states) for lamp in TURN_SIGNALS]
        out[clip] = {
            "hz": round(blink.hz, 3),
            "hz_error": round(blink.hz_error, 3),
            "duty": round(blink.duty, 3),
            "duty_error": round(blink.duty_error, 3),
            "edges": blink.edges,
            "seconds": round(float(recording.times[-1] - recording.times[0]), 1),
            "disconnected_s": {k: [[round(x, 2) for x in g] for g in v] for k, v in gaps.items() if v},
            "model_agrees": round(float(np.mean(same)), 3),
            "samples": len(same),
        }
        print(clip, out[clip], flush=True)
    return out


def main() -> None:
    """Run the measurements and update results.json."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true", help="skip the drawn and the spoiled pictures")
    args = parser.parse_args()
    path = ROOT / "results.json"
    results = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def keep(name: str, value: dict) -> None:
        """Save after every part, so that an interrupted run is not lost."""
        results[name] = value
        path.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    keep("pictures", pictures())
    keep("levels", levels())
    keep("blinking", blinking())
    entries = stand(10)
    high, low = ([e for e in entries if e.bus == name] for name in ("can0", "can1"))
    loads = {
        "high_speed_load": round(bus_load(high, HIGH_SPEED, 10), 3),
        "low_speed_load": round(bus_load(low, LOW_SPEED, 10), 3),
    }
    keep("virtual_log_10_s", {"frames": len(entries), **loads})
    if not args.quick:
        keep("drawn_frames", drawn())
        keep("whole_frame_photo_spoiled", spoiled())


if __name__ == "__main__":
    main()
