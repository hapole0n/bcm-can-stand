# From the plan to the stand

Two documents from the first half of 2025 show that the thesis began as another project: a presentation of 24 March
(20 slides) and an interim report of 20 May (12 pages). I do not publish the files. They have pictures from the web in them and
the name of my supervisor on the title page. This is what they say, in short.

| | March 2025 | May 2025 | November 2025, built |
|---|---|---|---|
| Control units | engine control unit, instrument cluster, immobiliser and key, all from one car | any modules, plugged in one by one | one body control module |
| What the student sees | revolutions and temperature on the instrument cluster | panel with lamps and gauges | twelve lamps and a list of frames on a touch screen |
| Signals from outside | generator that imitates the crankshaft sensor | sensors, not fixed | Raspberry Pi 5 with two CAN interfaces |
| Buses | one, 500 kbit/s | one | two, 500 and 33.3 kbit/s |
| How it is measured | diagnostic tester at an OBD-II socket | OBD-II socket, banana sockets for an oscilloscope | two BNC sockets for an oscilloscope |
| Faults | sensor unplugged, absurd values | module unplugged, disturbance on the bus | eight switches that break the wires of lamps |
| Supply | 12 V, 3 to 5 A, fuses | at most 12 V, also from a car battery | 12 V 16.5 A and 5 V 7 A from 230 V |

In March the body control module was on the slide "possible extensions", together with the ABS unit. It became the only
control unit of the stand.

The purpose did not change: a student should see that lamps and gauges in a car follow messages,
should be able to measure these messages, and should be able to cause a fault without breaking a car.
