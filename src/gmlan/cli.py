"""Command line: gmlan id, frame, bits, photo, log, sim, blink."""

from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path

from gmlan import __version__
from gmlan.ids import Identifier
from gmlan.names import name_of
from gmlan.wire import Decoded, Frame, WireError, decode


def _frame(text: str) -> Frame:
    identifier, _, data = text.partition("#")
    return Frame(Identifier.parse(identifier), bytes.fromhex(data))


def _name(identifier: Identifier) -> str:
    name = name_of(identifier)
    return f"{name.text} ({name.plain}, {name.length} bytes in the public file)" if name else "no public name here"


def _table(decoded: Decoded, raw: Sequence[int]) -> str:
    """The fields of a frame, one per line, with the bits as they were on the wire. Stuff bits are in brackets."""
    places, lines = set(decoded.stuff_places), []
    for field in decoded.fields:
        bits = "".join(f"[{raw[i]}]" if i in places else str(raw[i]) for i in range(field.start, field.stop))
        lines.append(f"{field.start:4d}  {field.name:<14} {bits:<26} {field.value:X}")
    return "\n".join(lines)


def _report(decoded: Decoded, raw: Sequence[int]) -> None:
    print(decoded.frame)
    print(decoded.frame.identifier.explain())
    print(_name(decoded.frame.identifier))
    print(_table(decoded, raw))
    state = "correct" if decoded.crc_ok else f"wrong, the frame needs {decoded.frame.crc:04X}"
    print(f"checksum {decoded.crc_read:04X}: {state}; {'acknowledged' if decoded.acknowledged else 'no acknowledge'}")


def cmd_id(args: argparse.Namespace) -> int:
    """Take identifiers apart."""
    for text in args.identifier:
        identifier = Identifier.parse(text)
        print(identifier.explain())
        print("  " + _name(identifier))
    return 0


def cmd_frame(args: argparse.Namespace) -> int:
    """Show a frame bit by bit, as it goes over the wire."""
    frame = _frame(args.frame)
    raw = frame.wire_bits()
    _report(decode(raw), raw)
    bitrate = args.bitrate or (33_333 if frame.identifier.extended else 500_000)
    print(f"{len(raw)} bits up to the acknowledge bit, {frame.seconds(bitrate) * 1e6:.0f} us at {bitrate} bit/s")
    if args.draw:
        from gmlan.draw import screen

        us = len(raw) / bitrate * 1e6
        screen(raw, us * 0.15, us * 1.3 / 15.4, 1e6 / bitrate, rise_us=0.1e6 / bitrate).save(args.draw)
        print(f"drawn as an oscilloscope would show it: {args.draw}")
    return 0


def cmd_bits(args: argparse.Namespace) -> int:
    """Decode a row of bits."""
    raw = [int(c) for c in args.bits if c in "01"]
    _report(decode(raw), raw)
    return 0


def cmd_photo(args: argparse.Namespace) -> int:
    """Read the low speed channel from photos of the oscilloscope."""
    from gmlan.fragments import examine, pieces
    from gmlan.scope import Shot, names
    from gmlan.trace import read_bits

    for name in args.name or names(args.root):
        reading = read_bits(Shot.load(name, args.root))
        found = [examine(piece) for piece in pieces(reading.text())]
        print(f"{name}: {len(reading.bits)} bits on the screen, {len(found)} frame{'s' * (len(found) != 1)} or parts of them")
        for finding in found:
            print(f"  {finding}")
            if finding.identifier:
                print(f"    {_name(finding.identifier)}")
            if args.verbose:
                print(f"    {finding.piece.text}")
        if args.verbose and len(found) == 1 and found[0].decoded:
            print(_table(found[0].decoded, [int(c) for c in found[0].piece.text]))
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    """Count the frames of a log."""
    from gmlan.log import read

    count: Counter[tuple[str, Identifier]] = Counter()
    times: dict[tuple[str, Identifier], list[float]] = defaultdict(list)
    lengths: dict[tuple[str, Identifier], set[int]] = defaultdict(set)
    for entry in read(args.file):
        key = entry.bus, entry.frame.identifier
        count[key] += 1
        lengths[key].add(len(entry.frame.data))
        if entry.time is not None:
            times[key].append(entry.time)
    print("bus   identifier  frames  bytes  every    name")
    for (bus, identifier), number in sorted(count.items()):
        t = times[bus, identifier]
        every = f"{(t[-1] - t[0]) / (len(t) - 1) * 1e3:.0f} ms" if len(t) > 1 else "-"
        size = "/".join(map(str, sorted(lengths[bus, identifier])))
        name = name_of(identifier)
        print(f"{bus:<5} {identifier!s:<10} {number:7d}  {size:<5}  {every:<7}  {name.text if name else '-'}")
    return 0


def cmd_sim(args: argparse.Namespace) -> int:
    """Run the model of the panel, print the lamps over time, and write a virtual log if asked."""
    from gmlan.log import write
    from gmlan.panel import LAMPS, Panel, parse_script, play, sample
    from gmlan.player import stand

    text = Path(args.script).read_text(encoding="utf-8") if Path(args.script).is_file() else args.script
    script = parse_script(text)
    step = args.seconds / args.width
    states = sample(Panel(), script, [step * (i + 0.5) for i in range(args.width)])
    print(f"simulation, {args.seconds:g} s, one character is {step * 1e3:.0f} ms")
    for name, lamp in LAMPS.items():
        row = "".join("#" if state[name] else "." for state in states)
        print(f"{name:<3} {lamp.kind:<8} {lamp.side:<5} {lamp.end:<5} {row}")
    if args.out:
        entries = stand(args.seconds)
        comments = [
            "# virtual log written by gmlan sim. It is not a recording: the frames were read from photos of the stand,",
            "# how often they are sent is invented. Lamps of the model:",
            *(f"# {change}" for change in play(Panel(), script, args.seconds)),
        ]
        print(f"{write(args.out, entries, comments)} frames in {args.out}")
    return 0


def cmd_blink(args: argparse.Namespace) -> int:
    """Measure the blinking of the turn signals on the clips."""
    from gmlan.lamps import edges, fit_blink, load, rocker_times

    for clip, recording in load(args.root).items():
        blink = fit_blink(*edges(recording))
        print(
            f"{clip}: {blink.hz:.3f} +- {blink.hz_error:.3f} Hz, {blink.hz * 60:.0f} per minute, "
            f"lit for {blink.duty:.2f} +- {blink.duty_error:.2f} of the time, {blink.edges} edges"
        )
        for lamp, gaps in rocker_times(recording).items():
            for start, stop in gaps:
                print(f"  {lamp} disconnected from {start:.1f} to {stop:.1f} s")
    return 0


def parser() -> argparse.ArgumentParser:
    """All commands and their options."""
    top = argparse.ArgumentParser(prog="gmlan", description="Tools for the frames of the BCM stand.")
    top.add_argument("--version", action="version", version=f"gmlan {__version__}")
    commands = top.add_subparsers(dest="command", required=True)

    def add(name: str, function, text: str) -> argparse.ArgumentParser:
        command = commands.add_parser(name, help=text, description=text)
        command.set_defaults(run=function)
        return command

    add("id", cmd_id, "take identifiers apart").add_argument("identifier", nargs="+", help="like 10264040 or 0F1")
    frame = add("frame", cmd_frame, "show a frame bit by bit")
    frame.add_argument("frame", help="for example 10264040#0000000000")
    frame.add_argument("--bitrate", type=int, help="bit/s, by default that of the bus")
    frame.add_argument("--draw", metavar="PNG", help="also draw it as an oscilloscope would show it")
    add("bits", cmd_bits, "decode a row of bits").add_argument("bits", help="from the start bit to the acknowledge bit")
    photo = add("photo", cmd_photo, "read frames from photos of the oscilloscope")
    photo.add_argument("name", nargs="*", help="name from data/scope_photos.json, all when left out")
    photo.add_argument("--root", default=".", help="folder of the repository")
    photo.add_argument("-v", "--verbose", action="store_true", help="print the bits and the fields")
    add("log", cmd_log, "count the frames of a candump log").add_argument("file")
    sim = add("sim", cmd_sim, "run the model of the panel")
    sim.add_argument("--script", default="0 on hazard", help="file or text, for example '0 on hazard; 3 break 1'")
    sim.add_argument("--seconds", type=float, default=4.0)
    sim.add_argument("--width", type=int, default=80, help="characters per row")
    sim.add_argument("--out", metavar="LOG", help="write a virtual log of both buses")
    add("blink", cmd_blink, "measure the blinking on the clips").add_argument("--root", default=".")
    return top


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point. Wrong input ends with a message and exit code 2."""
    args = parser().parse_args(argv)
    try:
        return args.run(args)
    except (ValueError, WireError, KeyError, FileNotFoundError) as error:
        print(f"gmlan: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
