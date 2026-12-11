"""Command line interface for Amer Karim Pipe Flow."""
from __future__ import annotations

import argparse
import json
import sys

from .core import G, WATER_20C, Fluid, PipeError, pump_power, solve_pipe

FLUIDS = {"water": WATER_20C}


def parse_losses(text: str) -> list:
    """'elbow:0.9,valve:2.5' -> [('elbow', 0.9), ('valve', 2.5)]"""
    out = []
    if not text:
        return out
    for chunk in text.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if ":" not in chunk:
            raise PipeError(f"loss must be name:K: {chunk!r}")
        name, _, value = chunk.partition(":")
        try:
            k = float(value)
        except ValueError:
            raise PipeError(f"loss coefficient is not a number: {chunk!r}") from None
        out.append((name.strip(), k))
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pipeflow",
        description="Amer Karim Pipe Flow - Darcy-Weisbach pipe hydraulics",
    )
    p.add_argument("--diameter", type=float, help="inside diameter, m")
    p.add_argument("--length", type=float, help="pipe length, m")
    p.add_argument("--flow", type=float, help="volume flow rate, m3/s")
    p.add_argument("--roughness", type=float, default=0.0, help="absolute roughness, m")
    p.add_argument("--loss", default="", help="minor losses as name:K,name:K")
    p.add_argument("--fluid", default="water", choices=sorted(FLUIDS), help="fluid preset")
    p.add_argument("--pump-head", type=float, default=None, help="pump head, m")
    p.add_argument("--efficiency", type=float, default=0.7, help="pump efficiency, 0-1")
    p.add_argument("--json", action="store_true", help="machine readable output")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.diameter is None or args.length is None or args.flow is None:
        print("error: --diameter, --length and --flow are required", file=sys.stderr)
        return 2
    fluid: Fluid = FLUIDS[args.fluid]
    try:
        result = solve_pipe(
            fluid,
            args.diameter,
            args.length,
            args.flow,
            roughness=args.roughness,
            losses=parse_losses(args.loss),
        )
        power = None
        if args.pump_head is not None:
            power = pump_power(fluid, args.flow, args.pump_head, args.efficiency)
    except PipeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        if args.json:
            print(json.dumps({"status": "error", "message": str(exc)}))
        return 2

    if args.json:
        payload = {"status": "ok", "g": G, **result.as_dict()}
        if power is not None:
            payload["pump_power"] = power
        print(json.dumps(payload))
        return 0

    print("Amer Karim Pipe Flow")
    print(f"fluid {result.fluid.name}   D {result.diameter:.4f} m   L {result.length:.2f} m")
    print(f"flow {result.flow_rate:.6g} m3/s   velocity {result.velocity:.4f} m/s")
    print(f"Reynolds {result.reynolds:.0f} ({result.regime})   f {result.friction_factor:.5f}")
    print(f"friction head {result.major_head:.4f} m   minor head {result.minor_head:.4f} m")
    print(f"total head {result.total_head:.4f} m   pressure drop {result.pressure_drop:.1f} Pa")
    for name, k in result.loss_coefficients.items():
        print(f"  minor loss {name}: K = {k:g}")
    if power is not None:
        print(f"pump power {power:.1f} W at efficiency {args.efficiency:g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
