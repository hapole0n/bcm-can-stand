# Hardware

![The board with numbers and the list of its parts](../docs/assets/panel_map.webp)

The photo was taken before the labels were glued on. With labels: [`panel-labelled.webp`](../docs/photos/panel-labelled.webp).

## Parts

The numbers are those of the picture. All parts together cost between 1,000 and 2,000 zł.

| No. | Part | Pieces | What the label or the photo says |
|---|---|---|---|
| 1 | Main switch | 1 | WYŁĄCZNIK GŁÓWNY 230 V, two poles, in a closed box |
| 2 | Switch of the 12 V circuit | 1 | WYŁĄCZNIK OBWODU DC 12 V, EARU EADBDC-63, C16, two poles, made for DC |
| 3 | Power supply 5 V | 1 | 5 V, 7 A |
| 4 | Power supply 12 V | 1 | 12 V, 16.5 A |
| 5 | Front lamps | 6 | orange L1, L2 turn; clear L5, L6 position; clear L9, L10 dipped beam |
| 6 | Rear lamps | 6 | orange L3, L4 turn; red L7, L8 position; red L11, L12 stop |
| 7 | Body control module | 1 | from an Opel Astra J, without its case, so that the board is visible |
| 8 | Touch screen | 1 | two tabs, LS GMLAN and HS GMLAN |
| 9, 10 | CAN interface | 2 | controller with SPI (`INT SCK SI SO CS GND VCC`), screw terminal, jumper for 120 ohm |
| 11 | Raspberry Pi 5 | 1 | with a fan, next to it a breadboard for the wires of the interfaces |
| 12 | Push button | 4 | SW1 to SW4 |
| 13 | BNC socket | 2 | LOW and HIGH, for the two channels of an oscilloscope |
| 14 | Rocker switch | 8 | 1 to 4 turn signals L1 to L4, 5 and 6 dipped beam L9, L10, 7 and 8 stop L11, L12 |

Also used: a white board, lever connectors for the supply wires, twisted pairs for the buses, and for the demonstration an
oscilloscope Hantek DSO2D15, which is not a part of the stand.

The label that explains the four push buttons is cut off on my photo, so I do not write here what each of them does.

## Wiring

![Wiring diagram: supplies, module, eight rocker switches, twelve lamps, two buses, Raspberry Pi and screen](wiring.svg)

The drawing is made by [`tools/draw_wiring.py`](../tools/draw_wiring.py). It shows what is connected with what. Pin numbers of
the module are not in it.

- A rocker switch sits between the module and one lamp. When it is open, the lamp stays dark and the module goes on
  working. The position lamps L5 to L8 have no switch.
- Each bus goes from the module to its CAN interface and to a BNC socket, as a twisted pair.
- The interface of the high speed bus has its 120 ohm resistor switched on (jumper closed), see
  [this photo](../docs/diary/2025-11-25_02-38_can-interface.webp).
- 230 V ends in the two supplies. Everything else works with 12 V or 5 V.

## Power budget

Ratings from the labels:

| Supply | Voltage | Current | Power |
|---|---|---|---|
| G1 | 12 V | 16.5 A | 198 W |
| G2 | 5 V | 7 A | 35 W |

The breaker of the 12 V circuit is a C16. Its 16 A are below the 16.5 A of the supply.

What the lamps of a real car would take, if they were all on, with the usual bulbs:

| Lamps | Bulb | Pieces | Power |
|---|---|---|---|
| turn signals | 21 W | 4 | 84 W |
| position | 5 W | 4 | 20 W |
| dipped beam | 55 W | 2 | 110 W |
| stop | 21 W | 2 | 42 W |
| together | | 12 | 256 W, 21.3 A at 12 V |

That is more than the supply and the breaker allow. The stand has small indicator lamps instead of car bulbs. I have no
measurement of the current that the stand takes, so none is given here.

On the 5 V side the Raspberry Pi 5 is specified with a 5 V, 5 A supply. That leaves 2 A of the 7 A for the screen and the
two CAN interfaces.

## Safety

- Behind the main switch there are 230 V up to the input terminals of both supplies. The covers stay closed, the plug is pulled
  before anybody works at the back of the board.
- On the photos of November 2025 the screw terminals of the supplies can be touched from the front. Their 230 V side needs a
  cover when a group works with the stand.
- 12 V does not hurt, but the supply can deliver 16 A into a short circuit. The breaker of the 12 V circuit is switched off
  before a wire is moved.
- The case of the module is removed. Metal parts and wet hands stay away from the board.
- The oscilloscope has its ground connected to protective earth. The clip of a probe goes to 0 V and nowhere else.

These notes are advice and not a test report. There is no report of electrical tests in this repository.
