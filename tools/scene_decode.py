"""decode.webp: the frame 10264040 is read from the photo, bit by bit. Everything shown is computed by the package."""

from __future__ import annotations

from common import ASSETS, FIELD_COLOURS, ROOT, Box, Image, Screen, field_kind, marker, o, ostre

from gmlan.draw import HIGH_ROW, ZERO_ROW
from gmlan.fragments import examine, pieces
from gmlan.scope import PX, Shot
from gmlan.trace import read_bits
from gmlan.wire import crc15

VIEW_X = (8.35, 15.25)  # part of the flat screen that is shown, in divisions
VIEW_Y = (1.35, 4.2)
CROP = (20, 640, 640, 1024)  # part of the photo with the oscilloscope
CELL = 7  # width of one bit in the row of digits


def draw() -> None:
    """Compute the reading once and draw the film."""
    shot = Shot.load("whole-frame", ROOT)
    flat = shot.flat()
    reading = read_bits(shot, flat)
    finding = examine(next(p for p in pieces(reading.text())))
    decoded, first = finding.decoded, finding.piece.first
    raw = [int(c) for c in finding.piece.text][: decoded.fields[-1].stop]
    stuffed = set(decoded.stuff_places)
    owner = {}
    for field in decoded.fields:
        for i in range(field.start, field.stop):
            owner[i] = field
    for i in stuffed:
        owner.setdefault(i, owner.get(i - 1))

    base = ostre.Ostry(840, 412)
    left = base.window(8, 8, 262, 212, "scope-whole-frame.webp", "photos", status=["1. photo", "788 x 1400 px"])
    picture = Box(left.x + 1, left.y + 1, left.w - 2, left.h - 2)
    k = picture.w / (CROP[2] - CROP[0])
    base.foto(picture, fitted(shot_photo(shot), picture))
    corners = [
        (picture.x + (x - CROP[0]) * k, picture.y + (y - CROP[1]) * picture.h / (CROP[3] - CROP[1]))
        for x, y in shot.corners
    ]
    facts = ["2. seen from the front", "500 us per division", f"bit {shot.us(reading.bit_px):.1f} us"]
    right = base.window(276, 8, 556, 212, "flat.png", "scope", status=facts)
    view = Box(right.x + 2, right.y + 1, right.w - 4, right.h - 12)
    box = tuple(int(v * PX) for v in (VIEW_X[0], VIEW_Y[0], VIEW_X[1], VIEW_Y[1]))
    base.foto(view, fitted(flat.crop(box), view))
    low = base.window(8, 226, 824, 150, "gmlan photo whole-frame", "term", status=["3. bits, fields, checksum"])
    base.taskbar([("photos", "photo"), ("scope", "flat.png"), ("term", "gmlan")], "10264040", active=2)

    def column(i: float) -> int:
        """Column of the border in front of bit i in the flat view."""
        return round(view.x + (reading.left_px(first + i) - box[0]) * view.w / (box[2] - box[0]))

    names = [(f, field_kind(f.name)) for f in decoded.fields]
    frames, times = [], []
    for step in range(5):  # the four corners, then the lines that join them
        s = base.copy()
        s.rect(Box(right.x, right.y, right.w, right.h), o.GRAY)
        for x, y in corners[: step + 1]:
            marker(s, round(x), round(y), o.RED)
        if step == 4:
            s.d.line([*[(round(x), round(y)) for x, y in corners], tuple(map(round, corners[0]))], fill=o.RED)
        s.rect(Box(low.x, low.y, low.w, low.h), o.WHITE)
        s.text(low.x + 10, low.y + 8, "The four corners of the graticule turn the photo into a flat picture.", "ui")
        frames.append(s.gotowa())
        times.append(260 if step < 4 else 900)

    def table(s: Screen, done: int) -> None:
        """The row of bits up to done, the fields under it and the running checksum."""
        s.rect(Box(low.x, low.y, low.w, low.h), o.WHITE)
        x0, y0 = low.x + 28, low.y + 6
        for i in range(done):
            colour = o.RED if i in stuffed else FIELD_COLOURS[field_kind(owner[i].name)]
            s.text(x0 + i * CELL, y0, str(raw[i]), "monob" if i in stuffed else "mono", colour)
        for field, kind in names:
            if field.start >= done:
                break
            stop = min(field.stop, done)
            s.d.rectangle([x0 + field.start * CELL, y0 + 16, x0 + stop * CELL - 2, y0 + 19], fill=FIELD_COLOURS[kind])
            if stop == field.stop and field.stop - field.start >= 4:
                plain = {"ID 28-18": "identifier", "ID 17-0": "identifier", "CRC": "checksum", "DLC": "length"}
                label = plain.get(field.name, field.name)
                s.text(x0 + field.start * CELL, y0 + 21, label, "small", FIELD_COLOURS[kind])
        seen = {f.name: f.value for f in decoded.fields if f.stop <= done}
        rows = []
        if "ID 17-0" in seen:
            i = decoded.frame.identifier
            fields = f"priority {i.priority}, parameter {i.parameter:X}, sender {i.source:03X}"
            rows.append(("identifier", f"{i}   {fields}"))
        if "DLC" in seen:
            data = [seen[f"byte {n}"] for n in range(seen["DLC"]) if f"byte {n}" in seen]
            rows.append(("data", " ".join(f"{value:02X}" for value in data)))
        head = len([i for i in range(min(done, 91)) if i not in stuffed])
        register = crc15(decoded.frame.head_bits()[: min(head, len(decoded.frame.head_bits()))])
        compared = f", {seen['CRC']:04X} read: equal" if "CRC" in seen else ""
        rows.append(("checksum", f"{register:04X} computed{compared}"))
        for n, (name, value) in enumerate(rows):
            s.text(low.x + 28, low.y + 48 + n * 16, name, "ui", o.SHADOW)
            s.text(low.x + 100, low.y + 47 + n * 16, value, "monob" if name == "identifier" else "mono", o.BLACK)
        s.text(low.x + 470, low.y + 48, "red = stuff bit, added by the sender after five", "small", o.RED)
        s.text(low.x + 470, low.y + 61, "equal bits, dropped by the reader", "small", o.RED)
        if done >= len(raw):
            verdict = f"{len(raw)} bits, checksum correct, acknowledged"
            s.text(low.x + 470, low.y + 79, verdict, "uib", FIELD_COLOURS["ACK"])

    total = len(raw)
    for done in [*range(2, total, 2), total]:
        s = base.copy()
        for x, y in corners:
            marker(s, round(x), round(y), o.RED)
        strip = Box(view.x, view.b + 1, view.w, 8)
        s.rect(strip, o.WHITE)
        for i in range(done):
            colour = o.RED if i in stuffed else FIELD_COLOURS[field_kind(owner[i].name)]
            s.d.rectangle([column(i), strip.y + 1, column(i + 1) - 1, strip.b - 1], fill=colour)
        level_y = [view.y + round((row - VIEW_Y[0]) * view.h / (VIEW_Y[1] - VIEW_Y[0])) for row in (HIGH_ROW, ZERO_ROW)]
        path = [(column(0), level_y[1])]
        for i in range(done):  # what the bits found so far would look like
            path += [(column(i), level_y[raw[i]]), (column(i + 1), level_y[raw[i]])]
        s.d.line(path, fill=o.BLACK)
        x = column(done)
        s.d.line([(x, view.y), (x, strip.b)], fill=(255, 214, 64))
        table(s, done)
        frames.append(s.gotowa())
        times.append(100)
    times[-1] = 4500
    size = ostre.zapisz(frames, ASSETS / "decode.webp", times, quality=88)
    print("decode.webp", len(frames), "frames,", size, "bytes")


def fitted(picture: Image.Image, b: Box) -> Image.Image:
    """A picture in the full resolution of a box."""
    return picture.convert("RGB").resize((2 * b.w, 2 * b.h), Image.Resampling.LANCZOS)


def shot_photo(shot: Shot):
    """The part of the photo with the screen."""
    from common import photo

    return photo(shot.photo, CROP)


if __name__ == "__main__":
    draw()
