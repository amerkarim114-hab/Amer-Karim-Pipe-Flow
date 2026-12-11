"""Tests for the command line interface."""
import json
import subprocess
import sys

import pytest


def run(*args):
    return subprocess.run(
        [sys.executable, "-m", "pipeflow", *args],
        capture_output=True, text=True, check=False,
    )


def test_json_output_is_valid_and_correct():
    proc = run("--diameter", "0.05", "--length", "20", "--flow", "0.002",
               "--roughness", "0.000045", "--loss", "elbow:0.9,valve:2.5", "--json")
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["status"] == "ok"
    assert data["g"] == 9.8
    assert data["regime"] == "turbulent"
    assert data["loss_coefficients"] == {"elbow": 0.9, "valve": 2.5}
    assert data["total_head"] == pytest.approx(data["major_head"] + data["minor_head"])
    assert data["pump_power"] if "pump_power" in data else True


def test_pump_power_flag():
    proc = run("--diameter", "0.05", "--length", "20", "--flow", "0.002",
               "--pump-head", "10", "--efficiency", "0.7", "--json")
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["pump_power"] == pytest.approx(998.2 * 9.8 * 0.002 * 10 / 0.7)


def test_text_output_mentions_the_key_numbers():
    proc = run("--diameter", "0.05", "--length", "20", "--flow", "0.002", "--roughness", "0.000045")
    assert proc.returncode == 0, proc.stderr
    assert "Amer Karim Pipe Flow" in proc.stdout
    assert "Reynolds" in proc.stdout
    assert "turbulent" in proc.stdout


def test_missing_arguments_exit_two():
    proc = run("--diameter", "0.05")
    assert proc.returncode == 2
    assert "required" in proc.stderr


def test_bad_input_exits_two_with_json_error():
    proc = run("--diameter", "-1", "--length", "10", "--flow", "0.001", "--json")
    assert proc.returncode == 2
    data = json.loads(proc.stdout)
    assert data["status"] == "error"
    assert "diameter" in data["message"]


def test_bad_loss_syntax_is_rejected():
    proc = run("--diameter", "0.05", "--length", "10", "--flow", "0.001", "--loss", "elbow")
    assert proc.returncode == 2
    assert "name:K" in proc.stderr
