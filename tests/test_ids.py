"""Identifiers of the two buses."""

import random

import pytest

from gmlan.ids import Identifier


def test_fields_of_the_frame_from_the_photo():
    identifier = Identifier.parse("10264040")
    assert (identifier.priority, identifier.parameter, identifier.source) == (4, 0x132, 0x040)
    assert identifier.explain() == "10264040: priority 4, parameter 0x132, source 0x040"


def test_build_is_the_opposite_of_the_fields():
    rng = random.Random(1)
    for _ in range(500):
        identifier = Identifier(rng.getrandbits(29), extended=True)
        assert Identifier.build(identifier.priority, identifier.parameter, identifier.source) == identifier


def test_public_file_uses_the_same_layout():
    # BO_ 2149990400 in gm_global_a_lowspeed_1818125.dbc of opendbc, top bit = 29-bit flag, sender left at zero
    assert Identifier.build(0, 0x132, 0).value == 2149990400 & 0x1FFFFFFF


def test_eleven_bit_identifiers_have_no_fields():
    identifier = Identifier.parse("0F1")
    assert (identifier.priority, identifier.parameter, identifier.source) == (None, None, None)
    assert str(identifier) == "0F1"


def test_the_lower_number_is_more_urgent():
    assert Identifier.parse("1020C040") < Identifier.parse("10264040") < Identifier.parse("106B8040")


@pytest.mark.parametrize("text", ["", "12", "1234", "800", "20000000", "XYZ"])
def test_wrong_text_is_refused(text):
    with pytest.raises(ValueError, match=r"."):
        Identifier.parse(text)
