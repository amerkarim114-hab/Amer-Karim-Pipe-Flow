"""Tests for the pipe hydraulics core."""
import math

import pytest

from pipeflow import (
    G,
    WATER_20C,
    Fluid,
    PipeError,
    colebrook_residual,
    friction_factor,
    minor_loss,
    pump_power,
    reynolds,
    solve_pipe,
)


def test_gravity_is_the_curriculum_value():
    assert G == 9.8


def test_reynolds_formula():
    # rho v D / mu with water at 20 C
    assert reynolds(WATER_20C, 1.5, 0.05) == pytest.approx(
        998.2 * 1.5 * 0.05 / 1.002e-3, rel=1e-12
    )
    assert reynolds(WATER_20C, 0.0, 0.1) == 0.0


def test_reynolds_rejects_bad_geometry():
    with pytest.raises(PipeError):
        reynolds(WATER_20C, 1.0, 0.0)
    with pytest.raises(PipeError):
        reynolds(WATER_20C, -1.0, 0.1)


def test_fluid_validation():
    with pytest.raises(PipeError):
        Fluid("bad", 0.0, 1e-3)
    with pytest.raises(PipeError):
        Fluid("bad", 1000.0, 0.0)


@pytest.mark.parametrize("re_value", [1.0, 10.0, 500.0, 1000.0, 2299.0])
def test_laminar_friction_factor_is_64_over_re(re_value):
    assert friction_factor(re_value, 0.0) == pytest.approx(64.0 / re_value, rel=1e-12)


@pytest.mark.parametrize("rel", [0.0, 1e-5, 0.0002, 0.005, 0.02])
@pytest.mark.parametrize("re_value", [4000.0, 1e4, 1e5, 1e6, 1e7])
def test_colebrook_residual_is_zero_at_the_answer(re_value, rel):
    f = friction_factor(re_value, rel)
    assert abs(colebrook_residual(f, re_value, rel)) < 1e-10


def test_known_moody_values():
    # Read off the Moody chart for these two points.
    assert friction_factor(1e5, 0.0002) == pytest.approx(0.0190, abs=5e-4)
    assert friction_factor(1e5, 0.0) == pytest.approx(0.0180, abs=5e-4)
    assert friction_factor(1e6, 0.001) == pytest.approx(0.0196, abs=1e-3)


def test_friction_factor_monotonic_in_re_and_roughness():
    previous = None
    for re_value in (4000, 1e4, 1e5, 1e6, 1e7):
        f = friction_factor(re_value, 0.0005)
        if previous is not None:
            assert f < previous
        previous = f
    rough = [friction_factor(1e5, rel) for rel in (0.0, 1e-5, 1e-4, 1e-3, 1e-2)]
    assert rough == sorted(rough)


def test_friction_factor_matches_swamee_jain_within_two_percent():
    for re_value in (5000, 2e4, 1e5, 1e6):
        for rel in (0.0, 0.0005, 0.002):
            f = friction_factor(re_value, rel)
            approx = 0.25 / (math.log10(rel / 3.7 + 5.74 / re_value ** 0.9) ** 2)
            assert abs(f - approx) / approx < 0.02


def test_friction_factor_errors():
    with pytest.raises(PipeError):
        friction_factor(0.0, 0.0)
    with pytest.raises(PipeError):
        friction_factor(1e4, -1e-3)
    with pytest.raises(PipeError):
        colebrook_residual(0.0, 1e4, 0.0)


def test_minor_loss_formula_and_errors():
    assert minor_loss(2.0, 3.0) == pytest.approx(3.0 * 4.0 / (2 * 9.8))
    assert minor_loss(0.0, 5.0) == 0.0
    with pytest.raises(PipeError):
        minor_loss(-1.0, 1.0)
    with pytest.raises(PipeError):
        minor_loss(1.0, -1.0)


def test_solve_pipe_velocity_and_area():
    r = solve_pipe(WATER_20C, 0.1, 10.0, 0.01)
    area = math.pi * 0.1 ** 2 / 4
    assert r.velocity == pytest.approx(0.01 / area, rel=1e-12)
    assert r.flow_rate == 0.01


def test_solve_pipe_head_and_pressure_consistency():
    r = solve_pipe(WATER_20C, 0.05, 20.0, 0.002, roughness=45e-6,
                   losses=[("elbow", 0.9), ("valve", 2.5)])
    assert r.friction_factor == pytest.approx(friction_factor(r.reynolds, 45e-6 / 0.05))
    expected_major = r.friction_factor * (20.0 / 0.05) * r.velocity ** 2 / (2 * 9.8)
    assert r.major_head == pytest.approx(expected_major, rel=1e-12)
    assert r.minor_head == pytest.approx(3.4 * r.velocity ** 2 / (2 * 9.8), rel=1e-12)
    assert r.total_head == pytest.approx(r.major_head + r.minor_head, rel=1e-12)
    assert r.pressure_drop == pytest.approx(WATER_20C.density * 9.8 * r.total_head, rel=1e-12)
    assert r.regime == "turbulent"
    assert r.loss_coefficients == {"elbow": 0.9, "valve": 2.5}


def test_head_loss_grows_with_flow_and_length():
    heads = [solve_pipe(WATER_20C, 0.05, 20.0, q, roughness=45e-6).total_head
             for q in (0.001, 0.002, 0.004)]
    assert heads == sorted(heads)
    long_pipe = solve_pipe(WATER_20C, 0.05, 40.0, 0.002, roughness=45e-6)
    short_pipe = solve_pipe(WATER_20C, 0.05, 20.0, 0.002, roughness=45e-6)
    assert long_pipe.major_head == pytest.approx(2 * short_pipe.major_head, rel=1e-12)


def test_laminar_pipe_solution():
    r = solve_pipe(WATER_20C, 0.02, 5.0, 1e-5)
    assert r.regime == "laminar"
    assert r.reynolds < 2300
    assert r.friction_factor == pytest.approx(64.0 / r.reynolds, rel=1e-12)


@pytest.mark.parametrize("re_value,regime", [
    (2299.0, "laminar"), (2300.0, "transitional"), (3999.0, "transitional"), (4000.0, "turbulent"),
])
def test_regime_boundaries(re_value, regime):
    fluid = Fluid("test", 1000.0, 1.0)
    diameter = 0.1
    velocity = re_value * fluid.viscosity / (fluid.density * diameter)
    area = math.pi * diameter ** 2 / 4
    r = solve_pipe(fluid, diameter, 10.0, velocity * area)
    assert r.regime == regime


def test_solve_pipe_rejects_bad_input():
    with pytest.raises(PipeError):
        solve_pipe(WATER_20C, 0.0, 10.0, 0.001)
    with pytest.raises(PipeError):
        solve_pipe(WATER_20C, 0.05, 0.0, 0.001)
    with pytest.raises(PipeError):
        solve_pipe(WATER_20C, 0.05, 10.0, -0.001)
    with pytest.raises(PipeError):
        solve_pipe(WATER_20C, 0.05, 10.0, 0.001, roughness=-1e-6)
    with pytest.raises(PipeError):
        solve_pipe(WATER_20C, 0.05, 10.0, 0.001, losses=[("bad", -1.0)])


def test_zero_flow_is_allowed_and_gives_zero_loss():
    r = solve_pipe(WATER_20C, 0.05, 10.0, 0.0, losses=[("valve", 2.0)])
    assert r.velocity == 0.0
    assert r.total_head == 0.0
    assert r.pressure_drop == 0.0


def test_pump_power_formula():
    p = pump_power(WATER_20C, 0.002, 10.0, 0.7)
    assert p == pytest.approx(998.2 * 9.8 * 0.002 * 10.0 / 0.7, rel=1e-12)
    with pytest.raises(PipeError):
        pump_power(WATER_20C, 0.002, 10.0, 0.0)
    with pytest.raises(PipeError):
        pump_power(WATER_20C, 0.002, 10.0, 1.5)
    with pytest.raises(PipeError):
        pump_power(WATER_20C, -0.002, 10.0, 0.7)


def test_as_dict_round_trip():
    r = solve_pipe(WATER_20C, 0.05, 20.0, 0.002, roughness=45e-6, losses={"elbow": 0.9})
    d = r.as_dict()
    assert d["fluid"] == "water at 20 C"
    assert d["loss_coefficients"] == {"elbow": 0.9}
    assert d["total_head"] == pytest.approx(r.total_head)
    assert len(r.head_components) == 2
