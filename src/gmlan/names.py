"""Public names for the identifiers that were seen on the stand.

They come from opendbc by comma.ai (https://github.com/commaai/opendbc, MIT licence, Copyright (c) 2020 Comma.ai, Inc.),
files gm_global_a_lowspeed_1818125.dbc and generator/gm/gm_global_a_powertrain.dbc. Only the names used here are quoted.
These files describe other GM cars. That the same number means the same thing in the module of the stand is likely but
not proven, and three lengths are different here (parameter 0x132, 0F1 and 1E1).
"""

from __future__ import annotations

from dataclasses import dataclass

from gmlan.ids import Identifier


@dataclass(frozen=True, slots=True)
class Name:
    """A name from the public files with the number of data bytes that is given there."""

    text: str
    length: int
    plain: str


LOW_SPEED = {  # by the number of the parameter
    0x106: Name("Lighting_Status_LS", 5, "state of the lamps"),
    0x108: Name("Vehicle_Speed_Information", 8, "speed of the car"),
    0x110: Name("ACC_YawRate_Information_LS", 8, "acceleration and yaw rate"),
    0x117: Name("Driven_Whl_Rotational_Stat_LS", 8, "rotation of the driven wheels"),
    0x124: Name("Battery_Voltage", 7, "battery"),
    0x132: Name("HS_Indications_Fast_LS", 8, "warning lamps, passed on from the high speed bus"),
    0x165: Name("Engine_Information_1_LS", 8, "engine, part 1"),
    0x166: Name("Engine_Information_2_LS", 8, "engine, part 2"),
    0x35C: Name("Wheel_Grnd_Velocity_LS", 8, "speed of the wheels"),
}
HIGH_SPEED = {  # by the whole identifier
    0x0F1: Name("EBCMBrakePedalPosition", 6, "brake pedal"),
    0x1E1: Name("ASCMSteeringButton", 7, "buttons on the steering wheel"),
}


def name_of(identifier: Identifier) -> Name | None:
    """The public name of an identifier, or None when it is not in the short list."""
    if identifier.extended:
        return LOW_SPEED.get(identifier.parameter)
    return HIGH_SPEED.get(identifier.value)
