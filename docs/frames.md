# Frames of the stand

What can be read from my photos and films of November 2025, how it was checked, and where the facts end. Everything here
can be repeated with `gmlan photo`, the numbers are in [`results.json`](../results.json).

## The two buses

The labels on the board say CAN LOW and CAN HIGH. They mean the two speeds, not the two wires of one bus.

| | low speed | high speed |
|---|---|---|
| name on the touch screen | LS GMLAN, `can1` | HS GMLAN, `can0` |
| bit rate on the touch screen | 33333 bit/s | 500000 bit/s |
| wires | single wire bus, the signal is measured against ground | two wires, CAN H and CAN L |
| identifiers | 29 bits | 11 bits |
| bit time measured on a photo | 30.02 us (30.00 expected) | too fast for the photos |
| level of a dominant bit on the oscilloscope | about 4.8 V | about 3.7 V, one wire against ground |
| one short frame | 3.2 ms | 0.14 ms |

On the board a twisted pair is laid for both buses. For the low speed bus only one wire of it can carry the signal, what the
other one is connected to is not visible on the photos.

![One frame of each bus on the same time axis](assets/speeds.png)

## Identifiers of the low speed bus

A 29-bit identifier has three fields: 3 bits of priority, 13 bits with the number of the parameter, 13 bits with the
address of the sender. `10264040` is priority 4, parameter `0x132`, sender `0x040`.

```
1 0 2 6 4 0 4 0
100 0000100110010 0000001000000
 4      0x132        0x040
```

| Identifier | Where I saw it | Checked by | Data | Name in the public file |
|---|---|---|---|---|
| `10264040` | `whole-frame`, complete | checksum `0734` | 5 zero bytes | HS_Indications_Fast_LS, warning lamps |
| `10220040` | `clip-003`, end, and `clip-039`, beginning | checksum `53CE` | 8 zero bytes | ACC_YawRate_Information_LS |
| `102CC040` | `position-lamps`, end | checksum `4D5F` | 8 zero bytes | Engine_Information_2_LS |
| `106B8040` | `both-buses`, end | checksum `330D` | 8 zero bytes | Wheel_Grnd_Velocity_LS |
| `1020C040` | `clip-024`, beginning, all 29 bits | nothing | not seen | Lighting_Status_LS, state of the lamps |
| `102CA040` | `both-buses`, beginning, 25 of 29 bits | nothing | not seen | Engine_Information_1_LS |
| `10210040` | `clip-006`, beginning, 25 of 29 bits | nothing | not seen | Vehicle_Speed_Information |
| `10248040` | `clip-003`, beginning, 26 of 29 bits | nothing | not seen | Battery_Voltage |
| `1022E040` | `clip-036`, beginning, 26 of 29 bits | nothing | not seen | Driven_Whl_Rotational_Stat_LS |

The public file lists these frames with sender 0, so the names were found by the parameter alone.

How the ends are read: the checksum and the zero bytes in front of it are on the screen, the identifier is not. The
program computes the checksum of all 73,728 frames with priority 4, sender `0x040` and zero to eight zero bytes. Exactly one
of them fits each of the three ends. That is a strong hint, but only under those assumptions.

Bits that were not seen are written as zeros. That the sender is `0x040` in all of them follows from the five
identifiers that are complete or confirmed.

## Identifiers of the high speed bus

These frames come from the list on the touch screen, photo
[`monitor-and-oscilloscope.webp`](photos/monitor-and-oscilloscope.webp). They were read by eye from an enlarged photo.

| Identifier | Bytes | Data seen | Name in the public file |
|---|---|---|---|
| `0F1` | 4 | `99 00 00 40`, `A5 00 00 40`, first byte also `8D`, `B1` | EBCMBrakePedalPosition |
| `1E1` | 4 | `00 FE 06 00` | ASCMSteeringButton |
| `1F3` | 3 | `40 40 00` | none |
| `3C9` | 8 | `07 06 00 00 00 00 00 00` | none |
| `451` | 6 | zeros | none |

The first byte of `0F1` contains a counter. `8D 99 A5 B1` differ only in bits 5 and 4, which count 0 to 3, and in bits 3 and
2, which are the opposite of them. In `1E1` the third byte is 4 plus a counter and the second byte is minus the same
counter: `FE` is -2, `06` is 4 + 2. A receiver sees from such counters that the sender still works and that no frame is
missing.

The green burst on the oscilloscope photos lasts 147 and 140 us. A frame `0F1` with 4 bytes needs 144 us, so the burst can
be this frame. With `1E1` the result would be nearly the same.

## Facts and guesses

Certain: identifiers, bytes and checksums in the tables above, as far as the column "checked by" says; the bit time; the
two bit rates on the screen.

Likely:
- The names. They come from files that describe other GM cars. Three lengths differ here: `10264040` has 5 bytes and not
  8, `0F1` has 4 and not 6, `1E1` has 4 and not 7. The same number can have another content in an Astra J.
- Zero bytes mean that nobody delivers the values. Speed, engine data and wheel speed come from other modules of a car,
  and there are none on the board.

Not known from the pictures:
- How often each frame is sent. The periods in `gmlan sim` are my choice.
- Which module sends the high speed frames. The public file names a brake module for `0F1`, the stand has none.
- Which frame wakes the module and which ones switch the lamps. That belongs to the program, which is not published.

## About waking a GM module up

Public sources describe it for other cars. In a car the low speed bus sleeps, and the module that wants to talk first raises
the voltage of the wire for a moment. The Open Vehicle Monitoring System sends the 11-bit frame `100` in this mode and then a
frame `621` for the body control module, and its comments say that a frame `100` at the normal level does not wake a sleeping bus.
This is background for the reader, not a description of how my stand does it.

## Sources

- opendbc by comma.ai, MIT licence: [gm_global_a_lowspeed_1818125.dbc](https://github.com/commaai/opendbc/blob/master/opendbc/dbc/gm_global_a_lowspeed_1818125.dbc) with 367 frames of the low speed bus, and [gm_global_a_powertrain.dbc](https://github.com/commaai/opendbc/blob/master/opendbc/dbc/generator/gm/gm_global_a_powertrain.dbc).
- Open Vehicle Monitoring System 3, [vehicle_voltampera.cpp](https://github.com/openvehicles/Open-Vehicle-Monitoring-System-3/blob/master/vehicle/OVMS.V3/components/vehicle_voltampera/src/vehicle_voltampera.cpp): frames are matched by the 13-bit parameter, because priority and sender differ between cars, and the wake-up sequence.
- [can-utils](https://github.com/linux-can/can-utils): the format of `candump` logs and the exact length of frames, which the tests compare with.
- The layout of a CAN 2.0B frame, bit stuffing and the checksum polynomial `0x4599`: Robert Bosch GmbH, CAN Specification 2.0, 1991.
