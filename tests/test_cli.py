"""The commands of the README."""

import subprocess
import sys

import pytest

from gmlan.cli import main


def test_id(capsys):
    assert main(["id", "10264040", "0F1", "451"]) == 0
    out = capsys.readouterr().out
    assert "parameter 0x132, source 0x040" in out and "EBCMBrakePedalPosition" in out and "no public name" in out


def test_frame_and_bits_agree(capsys):
    assert main(["frame", "10264040#0000000000"]) == 0
    first = capsys.readouterr().out
    assert "checksum 0734: correct; acknowledged" in first and "108 bits" in first and "3240 us" in first
    row = "010000010100111100100000100100000100000110100000100000100000100000100000100000100000100000100001110011010010"
    assert main(["bits", row]) == 0
    assert capsys.readouterr().out == first.rsplit("108 bits", 1)[0]


def test_draw(tmp_path, capsys):
    assert main(["frame", "0F1#99000040", "--draw", str(tmp_path / "x.png")]) == 0
    assert (tmp_path / "x.png").stat().st_size > 5000


def test_photo(root, capsys):
    assert main(["photo", "whole-frame", "--root", str(root), "-v"]) == 0
    out = capsys.readouterr().out
    assert "whole frame 10264040 [5] 00 00 00 00 00, checksum 0734, checksum" in out


def test_sim_and_log(tmp_path, capsys):
    path = tmp_path / "virtual.log"
    assert main(["sim", "--seconds", "2", "--script", "0 on hazard; 1 break 1", "--out", str(path)]) == 0
    rows = {line.split()[0]: line.split()[-1] for line in capsys.readouterr().out.splitlines()[1:13]}
    assert rows["L1"][:39] == rows["L2"][:39] and "#" not in rows["L1"][41:] and "#" in rows["L2"][41:]
    assert path.read_text().startswith("# virtual log")
    assert main(["log", str(path)]) == 0
    assert "10264040" in capsys.readouterr().out


def test_blink(root, capsys):
    assert main(["blink", "--root", str(root)]) == 0
    assert "L4 disconnected" in capsys.readouterr().out


@pytest.mark.parametrize("words", [["id", "12"], ["photo", "nothing"], ["log", "/no/such/file"], ["bits", "0101"]])
def test_wrong_input_ends_with_a_message(words, capsys):
    assert main(words) == 2
    assert capsys.readouterr().err.startswith("gmlan: ")


def test_module_can_be_run():
    run = subprocess.run([sys.executable, "-m", "gmlan.cli", "--version"], capture_output=True, text=True, check=True)
    assert run.stdout.startswith("gmlan 1.")
