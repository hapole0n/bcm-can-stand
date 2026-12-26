**English** | [Polski](README.pl.md)

![I close the rocker switches 3 and 4 and the two rear turn signals start to blink again, beside it a model of the panel in step with the film. Then the oscilloscope with frames of both buses](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/bcm-can-stand/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/bcm-can-stand/actions/workflows/ci.yml)
[![Code: MIT](https://img.shields.io/badge/code-MIT-000080)](LICENSE)
[![Documents: CC BY 4.0](https://img.shields.io/badge/documents-CC%20BY%204.0-008080)](LICENSE-docs)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-d02020)](pyproject.toml)

A body control module (BCM) decides when the lamps of a car light up. I took one from an Opel Astra J, screwed it to a board and
made it work without the car: it drives twelve lamps, and both of its CAN buses, 500 and 33.3 kbit/s, are shown live on a
touch screen and on two sockets for an oscilloscope. Eight switches break the wires of lamps, so that students have faults to look for.

This was my engineering thesis at Lublin University of Technology in 2025. The stand is at the department now and
students learn on it. **The program of the stand is not published.** Here are the build, the drawings, the films and a small
Python package that reads CAN frames from photos of the oscilloscope.

## A fault, and what it looks like

![Four rocker switches are opened one after the other, the curves on the right show how each turn signal goes dark and comes back](docs/assets/faults.webp)

All four turn signals blink. I open the switches 1 to 4 one by one, and each time one lamp drops out while the module goes on
blinking the others. Then I close them again. The curves are the brightness of the lamps in this film: 1.54 Hz, 92 flashes per
minute, lit for 47 % of the time.

## What is on the board

![The board with fourteen numbered parts](docs/assets/panel_map.webp)

| | |
|---|---|
| Control module | BCM of an Opel Astra J, board visible |
| Lamps | 4 turn signals, 4 position lamps, 2 dipped beams, 2 stop lamps |
| Faults | 8 rocker switches, one each for the turn signals, dipped beams and stop lamps |
| Buses | HS GMLAN 500 kbit/s, 11-bit identifiers; LS GMLAN 33.3 kbit/s, a single wire bus, 29-bit identifiers |
| Computer | Raspberry Pi 5, two CAN interfaces, touch screen |
| Measuring | 2 BNC sockets, one for each bus |
| Power | 230 V main switch, 12 V 16.5 A with a DC breaker, 5 V 7 A |
| Cost of the parts | 1,000 to 2,000 zł |

Parts list, power budget and safety notes: [`hardware/`](hardware/README.md).

```mermaid
flowchart LR
  mains[230 V, main switch] --> g12[supply 12 V] --> dc[DC breaker] --> bcm[BCM, Opel Astra J]
  mains --> g5[supply 5 V] --> pi[Raspberry Pi 5]
  bcm --> sw[8 rocker switches] --> lamps[8 lamps]
  bcm --> pos[4 position lamps]
  bcm <-- low speed bus --> low[CAN interface LOW] <--> pi
  bcm <-- high speed bus --> high[CAN interface HIGH] <--> pi
  pi --> screen[touch screen]
  low --- bnc1[BNC LOW]
  high --- bnc2[BNC HIGH]
```

## What a student can do on it

1. Watch the frames of both buses live on the touch screen, one tab for each bus.
2. Open a rocker switch without telling the others which one, and let them find the fault with a multimeter.
3. Connect an oscilloscope to both sockets, compare 500 with 33.3 kbit/s and measure the length of one bit.
4. Read an identifier bit by bit from the oscilloscope and compare it with the list on the screen.
5. Take a 29-bit identifier apart into priority, parameter and sender.

![The oscilloscope and the touch screen with both tabs, on the right the frames that were read from single pictures of the film](docs/assets/monitor.webp)

The film goes from the oscilloscope to the screen, first the tab of the low speed bus, then the high speed bus. The blue lines
on the right were read by the program below from five still pictures of this film.

## Behind the board

![Left: the wires at the back of the board, then me smiling. Right: I explain the stand with a microphone in my hand](docs/assets/behind.webp)

![Six photos of the build with their dates](docs/assets/diary.webp)

From the first parts on the board to working lamps it took 28 days, 28 October to 25 November 2025. All photos with
their dates are in the [diary](docs/diary/README.md), the wiring is drawn in [`hardware/wiring.svg`](hardware/wiring.svg).

<img src="docs/assets/night.webp" width="266" alt="Me on the carpet beside the running stand, a multimeter on my chest">

The same night, from the end of the film.

## In depth: a CAN frame from a photo

For this page I had photos of the oscilloscope and no log. One of them shows a complete frame of the low speed bus, and a program
can read it.

![The photo is made flat, bits appear one by one, then identifier, data and checksum](docs/assets/decode.webp)

1. Four corners of the grid on the screen turn the tilted photo into a flat one. Now a distance in pixels is a time.
2. One bit takes 30 us and is less than 2 pixels wide on the photo. Too little to decide bit by bit, so the program computes how
   bright the picture of a row of bits would be and searches for the row that fits best (Viterbi).
3. Stuff bits go out, the fields remain: identifier `10264040`, five zero bytes, checksum `0734`.
4. The checksum computed from the other bits is `0734` as well. The bit time on the photo is 30.02 us, 33,333 bit/s give 30.00.

| Result | |
|---|---|
| Low speed identifiers from photos and films | 9: one complete frame, 3 confirmed by the checksum of their end, 5 seen only at the beginning |
| High speed identifiers from the touch screen | 5, read by eye |
| Drawn screens with random frames, photographed at an angle by the computer | 199 of 200 read right |
| Wrong frames that passed the checksum, in all tests | 0 |

![The photo of the frame made worse on purpose: wrong corners, smaller photo, noise, JPEG](docs/assets/spoiled.png)

The limit is close: with corners that are wrong by 2 pixels 65 % of the attempts work, with a photo at 60 % of its size none does.
[`docs/frames.md`](docs/frames.md) has every frame with the way it was checked and says what is a guess. The
[notebook](notebooks/a_frame_from_a_photo.ipynb) goes through one photo step by step.

## What went wrong and what I changed

| Problem | What I did |
|---|---|
| The plan of March 2025 needed an engine control unit, instrument cluster, immobiliser and key from one car | One body control module instead. It has visible outputs and two buses. The [plan and the result](docs/plan.md) side by side |
| Without the car the module stays asleep. Waking it up on a desk was one of the three hardest parts | Since 25 November 2025, 01:29, it lights the lamps on the board, [photo](docs/diary/2025-11-25_01-29_lamps-lit.webp). How it is woken up is a part of the program |
| The frames were hard to understand, their meaning is not printed anywhere on the module | Both buses run live over the touch screen. For this page I compared the frames with public lists of other GM cars: eleven of the fourteen identifiers have a name there, three lengths are different |
| Wiring with two supplies: many wires behind one board | Lever connectors in October, bundled and taped on 30 November, see the [diary](docs/diary/README.md) |
| The decoder built into the oscilloscope showed only `00` and `0000` on my photo | The program above reads the same photo |
| On a photo with 2 pixels per bit the blurred edges reach into the next bit | A search over whole rows of bits, and the checksum decides |

## Run the code

```bash
git clone https://github.com/hapole0n/bcm-can-stand.git
cd bcm-can-stand
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest

gmlan photo whole-frame          # read the frame from the photo
gmlan id 10264040                # priority, parameter, sender
gmlan frame 0F1#99000040         # a frame bit by bit, as it goes over the wire
gmlan blink                      # the lamps in the films
gmlan sim --script "0 on hazard; 2 break 1; 5 close 1" --seconds 8 --out virtual.log
gmlan log virtual.log            # count the frames of a candump log
```

![Simulation of the panel: lamps, rocker switches, frames of both buses](docs/assets/panel.gif)

`gmlan sim` is a simulation that I made for this page, it is not the program of the stand. Lamps and switches follow the real ones,
the blinking has the measured frequency. The identifiers are those from the photos. How often the frames are sent is my choice, and
the bytes of the five frames of which only the beginning was seen are set to zero. The counter in `1F3` was seen in one step, the
other steps are a guess.

```
hardware/    parts, wiring, power budget, safety
docs/        diary, photos, frames, plan
src/gmlan/   identifiers, frames, photo reader, panel model
data/        corners of the photos, brightness of the lamps
tools/       scripts that measure the numbers and draw the pictures
```

`python tools/measure.py` writes the numbers above to `results.json`, it takes ten minutes of processor time. The pictures with films need the
[films of the release](https://github.com/hapole0n/bcm-can-stand/releases/tag/v1.0.0) in a folder `footage/`.

## Limitations

- The program of the stand is not here, so this repository alone does not start a module.
- This is a description and not a building instruction. The 230 V part must not be copied from it: it needs a qualified person,
  protective earth, covers and a residual current device. The [safety notes](hardware/README.md#safety) say what the photos do not show.
- The high speed frames were read by eye. Their bits are too short for the photos.
- Five low speed identifiers have no checksum behind them, only their first 25 to 29 bits were on the screen.
- What the frames mean comes from lists for other cars and was not checked on an Astra J.
- The stop lamps and the push buttons are not seen working in the films, and the current of the stand was not measured.
- The Python code never talked to the stand. It was tested on Linux with Python 3.11 and 3.13.

## About

Engineering thesis, Lublin University of Technology, 2025. Author: Oleh Kropyva.
Full films: [switches](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/switches.mp4),
[fault drill](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/fault_drill.mp4),
[oscilloscope](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/oscilloscope.mp4),
[explanation](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/explains.mp4),
[wires](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/wires.mp4),
[the night](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/night.mp4).

The photos in `docs/diary/` were put into git in December 2026, each commit carries the date of its photo. On the
photo of 30 October the screen of a phone was blurred at that time. Everything else carries the day on which it was written.

Code: [MIT](LICENSE). Photos, films, drawings and documents: [CC BY 4.0](LICENSE-docs). Names of frames: opendbc, MIT. Fonts in the
pictures: Liberation and VT323, SIL Open Font License. Contact: [mail@kropyva.com](mailto:mail@kropyva.com)
