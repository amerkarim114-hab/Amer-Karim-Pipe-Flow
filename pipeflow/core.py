"""Core hydraulics: Reynolds number, friction factor, head loss, pump power.

All quantities are SI: metres, seconds, kilograms, pascals, watts.
Gravitational acceleration is 9.8 m/s^2, the value used in the Egyptian
secondary school curriculum.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable, Sequence

G = 9.8  # m/s^2, curriculum value


class PipeError(ValueError):
    """Raised when the inputs cannot describe a real pipe."""


@dataclass(frozen=True)
class Fluid:
    """A Newtonian fluid."""

    name: str
    density: float      # kg/m^3
    viscosity: float    # Pa.s

    def __post_init__(self) -> None:
        if not (self.density > 0):
            raise PipeError("density must be positive")
        if not (self.viscosity > 0):
            raise PipeError("viscosity must be positive")


WATER_20C = Fluid("water at 20 C", 998.2, 1.002e-3)


def reynolds(fluid: Fluid, velocity: float, diameter: float) -> float:
    """Reynolds number Re = rho v D / mu."""
    if diameter <= 0:
        raise PipeError("diameter must be positive")
    if velocity < 0:
        raise PipeError("velocity must not be negative")
    return fluid.density * velocity * diameter / fluid.viscosity


def colebrook_residual(f: float, re: float, rel_roughness: float) -> float:
    """Residual of the Colebrook-White equation for a candidate f.

    Zero means f solves 1/sqrt(f) = -2 log10(eps/(3.7 D) + 2.51/(Re sqrt(f))).
    """
    if f <= 0:
        raise PipeError("friction factor must be positive")
    return 1.0 / math.sqrt(f) + 2.0 * math.log10(
        rel_roughness / 3.7 + 2.51 / (re * math.sqrt(f))
    )


def _swamee_jain(re: float, rel_roughness: float) -> float:
    """Explicit approximation of the Colebrook friction factor."""
    return 0.25 / (math.log10(rel_roughness / 3.7 + 5.74 / re ** 0.9)) ** 2


def friction_factor(re: float, rel_roughness: float, *, tol: float = 1e-12,
                    max_iter: int = 100) -> float:
    """Darcy friction factor.

    Laminar flow uses f = 64/Re. Turbulent flow solves Colebrook-White by
    fixed point iteration started from the Swamee-Jain approximation, and the
    result is only returned once the Colebrook residual is below `tol`.
    """
    if re <= 0:
        raise PipeError("Reynolds number must be positive")
    if rel_roughness < 0:
        raise PipeError("relative roughness must not be negative")
    if re < 2300:
        return 64.0 / re
    f = _swamee_jain(re, rel_roughness)
    for _ in range(max_iter):
        # Fixed point on the Colebrook form: f = (-2 log10(...))^-2.
        rhs = -2.0 * math.log10(
            rel_roughness / 3.7 + 2.51 / (re * math.sqrt(f))
        )
        f_new = 1.0 / rhs ** 2
        if abs(f_new - f) < 1e-15:
            f = f_new
            break
        f = f_new
    if abs(colebrook_residual(f, re, rel_roughness)) > tol:
        raise PipeError("Colebrook-White did not converge")
    return f


def minor_loss(velocity: float, k_sum: float) -> float:
    """Minor loss head for a sum of loss coefficients: h = K v^2 / (2 g)."""
    if velocity < 0:
        raise PipeError("velocity must not be negative")
    if k_sum < 0:
        raise PipeError("loss coefficient sum must not be negative")
    return k_sum * velocity ** 2 / (2.0 * G)


@dataclass
class PipeResult:
    """Everything the solver worked out for one pipe."""

    fluid: Fluid
    diameter: float
    length: float
    flow_rate: float
    velocity: float
    reynolds: float
    regime: str
    relative_roughness: float
    friction_factor: float
    major_head: float
    minor_head: float
    total_head: float
    pressure_drop: float
    loss_coefficients: dict = field(default_factory=dict)

    @property
    def head_components(self) -> list:
        return [("friction", self.major_head), *self.loss_coefficients.items()]

    def as_dict(self) -> dict:
        return {
            "fluid": self.fluid.name,
            "diameter": self.diameter,
            "length": self.length,
            "flow_rate": self.flow_rate,
            "velocity": self.velocity,
            "reynolds": self.reynolds,
            "regime": self.regime,
            "relative_roughness": self.relative_roughness,
            "friction_factor": self.friction_factor,
            "major_head": self.major_head,
            "minor_head": self.minor_head,
            "total_head": self.total_head,
            "pressure_drop": self.pressure_drop,
            "loss_coefficients": dict(self.loss_coefficients),
        }


def _regime(re: float) -> str:
    if re < 2300:
        return "laminar"
    if re < 4000:
        return "transitional"
    return "turbulent"


def solve_pipe(
    fluid: Fluid,
    diameter: float,
    length: float,
    flow_rate: float,
    *,
    roughness: float = 0.0,
    losses: Sequence[tuple] | dict | None = None,
) -> PipeResult:
    """Solve one pipe for a given flow rate.

    `roughness` is the absolute wall roughness in metres, `losses` is a
    sequence of (name, K) pairs or a mapping of name to K.
    """
    if diameter <= 0:
        raise PipeError("diameter must be positive")
    if length <= 0:
        raise PipeError("length must be positive")
    if flow_rate < 0:
        raise PipeError("flow rate must not be negative")
    if roughness < 0:
        raise PipeError("roughness must not be negative")

    items: list = []
    if losses:
        pairs = losses.items() if isinstance(losses, dict) else losses
        for name, k in pairs:
            if k < 0:
                raise PipeError(f"loss coefficient for {name!r} must not be negative")
            items.append((str(name), float(k)))
    k_sum = sum(k for _, k in items)

    area = math.pi * diameter ** 2 / 4.0
    velocity = flow_rate / area
    re = reynolds(fluid, velocity, diameter)
    rel = roughness / diameter
    f = friction_factor(re, rel) if re > 0 else 0.0
    major = f * (length / diameter) * velocity ** 2 / (2.0 * G)
    minor = minor_loss(velocity, k_sum)
    total = major + minor
    return PipeResult(
        fluid=fluid,
        diameter=diameter,
        length=length,
        flow_rate=flow_rate,
        velocity=velocity,
        reynolds=re,
        regime=_regime(re),
        relative_roughness=rel,
        friction_factor=f,
        major_head=major,
        minor_head=minor,
        total_head=total,
        pressure_drop=fluid.density * G * total,
        loss_coefficients=dict(items),
    )


def pump_power(fluid: Fluid, flow_rate: float, head: float, efficiency: float) -> float:
    """Shaft power a pump needs: P = rho g Q H / eta."""
    if flow_rate < 0:
        raise PipeError("flow rate must not be negative")
    if head < 0:
        raise PipeError("head must not be negative")
    if not (0 < efficiency <= 1):
        raise PipeError("efficiency must be in (0, 1]")
    return fluid.density * G * flow_rate * head / efficiency
