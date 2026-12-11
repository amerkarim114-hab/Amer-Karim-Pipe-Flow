"""Amer Karim Pipe Flow - pipe hydraulics for engineering students.

MIT License, Copyright (c) 2026 Amer Karim.
"""
from .core import (
    G,
    WATER_20C,
    Fluid,
    PipeResult,
    PipeError,
    reynolds,
    friction_factor,
    colebrook_residual,
    minor_loss,
    solve_pipe,
    pump_power,
)

__all__ = [
    "G",
    "WATER_20C",
    "Fluid",
    "PipeResult",
    "PipeError",
    "reynolds",
    "friction_factor",
    "colebrook_residual",
    "minor_loss",
    "solve_pipe",
    "pump_power",
]
__version__ = "1.0.0"
