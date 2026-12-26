"""hardware/wiring.svg: the wiring of the stand as a drawing. Lamps and rockers come from gmlan.panel."""

from __future__ import annotations

from common import ROOT

from gmlan.panel import LAMPS, ROCKERS

W, H = 1680, 1060
MAINS, PLUS, GROUND, FIVE, BUS, SPI, VIDEO = "#7a4a1e", "#d02020", "#202020", "#c47622", "#e06a00", "#7a3b96", "#1a9850"
TURN, WHITE, RED = "#f2b233", "#ffffff", "#e05050"


class Drawing:
    """A list of SVG elements."""

    def __init__(self) -> None:
        self.parts: list[str] = []

    def rect(self, x, y, w, h, fill="#ffffff", stroke="#000000", width=2) -> None:
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'
        )

    def text(self, x, y, text, size=17, anchor="start", bold=False, fill="#000000") -> None:
        weight = ' font-weight="bold"' if bold else ""
        self.parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}"{weight} fill="{fill}">{text}</text>'
        )

    def wire(self, points, colour, width=3) -> None:
        path = " ".join(f"{x},{y}" for x, y in points)
        self.parts.append(f'<polyline points="{path}" fill="none" stroke="{colour}" stroke-width="{width}"/>')

    def pair(self, points, colour) -> None:
        """A twisted pair: a wide line with a white core."""
        self.wire(points, colour, 8)
        self.wire(points, "#ffffff", 3)

    def earth(self, points) -> None:
        """Protective earth, green and yellow and dashed, because the photos show only a part of it."""
        self.wire(points, "#f2d024", 6)
        path = " ".join(f"{x},{y}" for x, y in points)
        self.parts.append(
            f'<polyline points="{path}" fill="none" stroke="#1a9850" stroke-width="6" stroke-dasharray="10 10"/>'
        )

    def dot(self, x, y, colour, r=5) -> None:
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{colour}"/>')

    def box(self, x, y, w, h, title, *lines, fill="#f4f1e6") -> None:
        self.rect(x, y, w, h, fill)
        self.text(x + w / 2, y + 26, title, 18, "middle", True)
        for i, line in enumerate(lines):
            self.text(x + w / 2, y + 50 + i * 21, line, 15, "middle")

    def ground(self, x, y) -> None:
        for i, half in enumerate((14, 9, 4)):
            self.wire([(x - half, y + i * 6), (x + half, y + i * 6)], GROUND, 3)

    def save(self, path) -> None:
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'font-family="Liberation Sans, Arial, Helvetica, sans-serif">'
        )
        path.write_text("\n".join([head, *self.parts, "</svg>"]) + "\n", encoding="utf-8")


def lamps(d: Drawing, x: int) -> None:
    """The outputs of the module with rockers, lamps and the common ground. x is the right edge of the module."""
    top, step = 128, 38
    d.text(x + 175, 84, "rocker switch", 16, "middle", True)
    d.text(x + 335, 84, "lamp", 16, "middle", True)
    names = {"turn": "turn signal", "position": "position", "dipped": "dipped beam", "stop": "stop"}
    for i, (name, lamp) in enumerate(LAMPS.items()):
        y = top + i * step
        d.text(x - 10, y + 5, f"{names[lamp.kind]}, {lamp.end} {lamp.side}", 14, "end")
        if name in ROCKERS:
            d.wire([(x, y), (x + 145, y)], PLUS)
            d.dot(x + 145, y, "#000000", 4)
            d.wire([(x + 145, y), (x + 200, y - 15)], "#000000", 3)
            d.dot(x + 205, y, "#000000", 4)
            d.wire([(x + 205, y), (x + 320, y)], PLUS)
            d.text(x + 128, y - 6, str(ROCKERS.index(name) + 1), 14, "end", True)
        else:
            d.wire([(x, y), (x + 320, y)], PLUS)
        fill = TURN if lamp.kind == "turn" else (WHITE if lamp.end == "front" else RED)
        d.parts.append(f'<circle cx="{x + 335}" cy="{y}" r="14" fill="{fill}" stroke="#000" stroke-width="2"/>')
        d.wire([(x + 326, y - 9), (x + 344, y + 9)], "#000000", 1.5)
        d.wire([(x + 326, y + 9), (x + 344, y - 9)], "#000000", 1.5)
        d.text(x + 356, y - 5, name, 14, "start", True)
        d.wire([(x + 349, y), (x + 440, y)], GROUND)
        d.dot(x + 440, y, GROUND, 4)
    d.wire([(x + 440, top), (x + 440, top + 11 * step + 30)], GROUND, 4)
    d.ground(x + 440, top + 11 * step + 32)


def draw() -> None:
    """Place the parts and connect them."""
    d = Drawing()
    d.rect(0, 0, W, H, "#008080", "none", 0)
    d.rect(12, 12, W - 24, H - 24, "#c0c0c0")
    d.rect(18, 18, W - 36, 32, "#000080", "none", 0)
    d.text(30, 41, "wiring.svg: BCM stand", 19, bold=True, fill="#ffffff")
    d.rect(20, 54, W - 40, H - 76, "#ffffff", "#808080", 1)

    d.box(50, 90, 210, 66, "Mains 230 V", "power cord", fill="#ffe9d6")
    d.wire([(140, 156), (140, 210)], MAINS)
    d.wire([(160, 156), (160, 210)], "#1052ce")
    d.box(50, 210, 210, 66, "Q1 main switch", "230 V, two poles", fill="#ffe9d6")
    d.wire([(140, 276), (140, 330)], MAINS)
    d.wire([(160, 276), (160, 330)], "#1052ce")
    d.wire([(140, 300), (38, 300), (38, 725), (50, 725)], MAINS)
    d.wire([(160, 312), (30, 312), (30, 745), (50, 745)], "#1052ce")
    earth = [(260, 123), (290, 123), (290, 318), (235, 318), (235, 330)]
    d.earth(earth)
    d.earth([(290, 318), (290, 640), (235, 640), (235, 690)])
    d.text(306, 186, "protective earth of both", 15)
    d.text(306, 206, "metal cases: only partly", 15)
    d.text(306, 226, "on the photos, not measured", 15)
    d.box(50, 330, 210, 92, "G1 supply 12 V", "16.5 A, 198 W", "230 V in, 12 V DC out")
    d.box(50, 690, 210, 92, "G2 supply 5 V", "7 A, 35 W", "230 V in, 5 V DC out")

    d.wire([(260, 360), (340, 360)], PLUS, 5)
    d.wire([(260, 390), (340, 390)], GROUND, 5)
    d.box(340, 330, 200, 92, "Q2 DC breaker", "C16, two poles", "switches the 12 V circuit", fill="#ffdede")
    d.wire([(540, 360), (640, 360)], PLUS, 5)
    d.wire([(540, 390), (640, 390)], GROUND, 5)
    d.text(590, 350, "+12 V", 15, "middle")
    d.text(590, 412, "0 V", 15, "middle")

    d.rect(640, 90, 340, 490, "#dcefdc")
    d.text(660, 120, "A1 body control", 19, bold=True)
    d.text(660, 144, "module (BCM)", 19, bold=True)
    d.text(660, 168, "Opel Astra J", 15)
    d.text(656, 366, "supply", 14)
    lamps(d, 980)

    d.pair([(720, 580), (720, 690)], BUS)
    d.pair([(900, 580), (900, 690)], BUS)
    d.text(708, 603, "low speed GMLAN, 33.3 kbit/s", 15, "end")
    d.text(708, 622, "single wire bus: one wire carries the signal,", 15, "end")
    d.text(708, 641, "the photos do not show where the other one goes", 15, "end")
    d.text(914, 612, "high speed GMLAN, 500 kbit/s", 15)
    d.box(630, 690, 170, 92, "A2 CAN LOW", "SPI CAN interface", "can1")
    d.box(820, 690, 170, 92, "A3 CAN HIGH", "SPI CAN interface", "can0, 120 ohm closed")
    d.pair([(720, 655), (1120, 655), (1120, 700)], BUS)
    d.dot(720, 655, BUS, 7)
    d.pair([(900, 635), (1290, 635), (1290, 700)], BUS)
    d.dot(900, 635, BUS, 7)
    d.box(1050, 700, 140, 70, "X1 BNC", "LOW")
    d.box(1220, 700, 140, 70, "X2 BNC", "HIGH")
    d.wire([(1120, 770), (1120, 850)], "#404040", 5)
    d.wire([(1290, 770), (1290, 850)], "#404040", 5)
    d.box(
        1050, 850, 310, 92, "Oscilloscope", "Hantek DSO2D15, channel 1 and 2", "not a part of the board", fill="#e4e4ee"
    )

    d.wire([(690, 782), (690, 850)], SPI, 5)
    d.wire([(870, 782), (870, 850)], SPI, 5)
    d.text(780, 822, "SPI, interrupt, 5 wires each", 14, "middle", fill=SPI)
    d.box(630, 850, 360, 92, "A4 Raspberry Pi 5", "fan, breadboard for the interfaces", "runs the program of the stand")
    d.wire([(260, 725), (310, 725), (310, 890), (340, 890)], FIVE, 5)
    d.wire([(260, 750), (290, 750), (290, 915), (340, 915)], GROUND, 5)
    d.box(340, 850, 200, 92, "A5 touch screen", "two tabs: LS GMLAN,", "HS GMLAN")
    d.wire([(310, 725), (590, 725), (590, 880), (630, 880)], FIVE, 5)
    d.dot(310, 725, FIVE, 6)
    d.wire([(290, 750), (570, 750), (570, 865), (630, 865)], GROUND, 5)
    d.dot(290, 750, GROUND, 6)
    d.wire([(540, 920), (630, 920)], VIDEO, 5)
    d.text(585, 945, "HDMI, USB", 14, "middle", fill=VIDEO)
    d.text(420, 716, "+5 V", 15, "middle")

    d.text(1420, 640, "Four push buttons SW1 to SW4", 15)
    d.text(1420, 662, "are on the board and not drawn:", 15)
    d.text(1420, 684, "see hardware/README.md", 15)
    legend = (
        (MAINS, "230 V, line"),
        ("#1052ce", "230 V, neutral"),
        (PLUS, "+12 V"),
        (GROUND, "0 V"),
        (FIVE, "+5 V"),
        (SPI, "SPI"),
    )
    for i, (colour, name) in enumerate(legend):
        y = 740 + i * 26
        d.wire([(1420, y), (1470, y)], colour, 5)
        d.text(1482, y + 5, name, 15)
    d.earth([(1420, 922), (1470, 922)])
    d.text(1482, 927, "protective earth, see note", 15)
    d.pair([(1420, 896), (1470, 896)], BUS)
    d.text(1482, 901, "twisted pair of a bus", 15)
    d.text(
        50,
        1000,
        "Pin numbers of the module are left out. Lamps are drawn as switched on the plus side, not measured.",
        16,
    )
    d.text(
        50,
        1022,
        "Drawn in December 2026 from photos and labels. Not a building instruction, least of all for the 230 V part.",
        16,
    )
    d.save(ROOT / "hardware" / "wiring.svg")


if __name__ == "__main__":
    draw()
