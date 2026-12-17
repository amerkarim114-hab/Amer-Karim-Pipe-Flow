<!-- ak-author -->
<p align="center">
  <a href="https://eng-amer-karim.vercel.app"><img src="author.png" width="88" height="88" alt="Eng. Amer Karim"></a><br>
  <a href="https://eng-amer-karim.vercel.app"><b>Eng. Amer Karim</b> — Senior 2027 · One Day or Day One</a>
</p>

---

# Amer Karim Pipe Flow

Pipe hydraulics in pure Python: Reynolds number, the Colebrook-White friction factor, Darcy-Weisbach
head loss, minor losses and pump power. No dependencies, no magic numbers beyond the curriculum
value of gravity, `g = 9.8 m/s²`.

Built by **Amer Karim** for the engineering side of the Thanawiya work: the same calculation a
student does by hand for a house supply line or an irrigation line, with the iteration that is
tedious on paper done properly and checked against the Moody chart.

- Live page: https://amerkarim114-hab.github.io/Amer-Karim-Pipe-Flow/
- Source: https://github.com/amerkarim114-hab/Amer-Karim-Pipe-Flow

## Install and run

```bash
python -m pip install -e .          # optional, gives you the `pipeflow` command
python -m pipeflow --diameter 0.05 --length 20 --flow 0.002 --roughness 0.000045 \
                   --loss "elbow:0.9,valve:2.5" --pump-head 10 --efficiency 0.7
```

```
Amer Karim Pipe Flow
fluid water at 20 C   D 0.0500 m   L 20.00 m
flow 0.002 m3/s   velocity 1.0186 m/s
Reynolds 50736 (turbulent)   f 0.02369
friction head 0.5017 m   minor head 0.1800 m
total head 0.6817 m   pressure drop 6668.5 Pa
  minor loss elbow: K = 0.9
  minor loss valve: K = 2.5
pump power 279.5 W at efficiency 0.7
```

`--json` returns the same numbers as one object, with `"status": "ok"` or `"status": "error"` and a
message. Exit code `0` on success, `2` on bad input.

| Flag | Meaning |
|---|---|
| `--diameter` | inside diameter, m |
| `--length` | pipe length, m |
| `--flow` | volume flow rate, m³/s |
| `--roughness` | absolute wall roughness, m (default 0, smooth) |
| `--loss` | minor losses as `name:K,name:K` |
| `--fluid` | preset, currently `water` (20 °C: 998.2 kg/m³, 1.002e-3 Pa·s) |
| `--pump-head` | head the pump adds, m (optional) |
| `--efficiency` | pump efficiency 0–1 (default 0.7) |

## Library

```python
from pipeflow import WATER_20C, solve_pipe, pump_power

r = solve_pipe(WATER_20C, diameter=0.05, length=20.0, flow_rate=0.002,
               roughness=45e-6, losses=[("elbow", 0.9), ("valve", 2.5)])
print(r.regime, r.friction_factor, r.total_head, r.pressure_drop)
print(pump_power(WATER_20C, 0.002, 10.0, 0.7))
```

`PipeResult` carries velocity, Reynolds number, regime, relative roughness, friction factor, major
and minor head, total head, pressure drop and the individual loss coefficients, and `as_dict()`
gives the JSON shape.

## Method

1. `Re = ρ v D / μ`, with `v = Q / (π D²/4)`.
2. Laminar (`Re < 2300`): `f = 64/Re`.
3. Turbulent: solve Colebrook-White `1/√f = −2 log10(ε/(3.7D) + 2.51/(Re√f))` by fixed point
   iteration from the Swamee-Jain approximation, and only accept the answer when the Colebrook
   residual is below `1e-12`.
4. Darcy-Weisbach: `h_f = f (L/D) v²/(2g)`. Minor losses: `h_m = ΣK v²/(2g)`.
5. Pressure drop `Δp = ρ g h_total`, pump power `P = ρ g Q H / η`.

The 2300–4000 band is reported as `transitional` rather than being forced into laminar or
turbulent formulas that do not hold there. See [docs/METHOD.md](docs/METHOD.md).

## Tests

`python -m pytest -q` runs 57 tests: the Reynolds formula, laminar `64/Re`, Colebrook residual
below `1e-10` across five Reynolds numbers × five roughnesses, three values read off the Moody
chart, monotonicity in Reynolds number and roughness, agreement with Swamee-Jain inside 2%, the
minor loss formula, head/pressure consistency, doubling the length doubling the friction head,
laminar pipe solution, regime boundaries at 2300 and 4000, zero flow, pump power, every error path,
and the CLI including its JSON payloads and exit codes.

CI runs the suite on Python 3.10–3.13, smokes the CLI, checks that bad input is rejected, and
regenerates the demo data.

## The live page

`index.html` reads `demo_data.json`, which `tools/gen_demo.py` writes by calling the real solver on
six pipes (house supply, garden hose, riser, laboratory tube, irrigation line, fire main). Each card
shows the friction share of the total head as a bar, then the numbers.

## Limits

- Steady, single-phase, incompressible flow in a full circular pipe. No compressibility, no open
  channel flow, no transient (water hammer), no fittings database: you supply the K values.
- Water at 20 °C is the only preset; construct `Fluid(name, density, viscosity)` for anything else.
- The friction factor assumes hydraulically smooth-to-rough commercial pipe, not fouled pipe.

## License

MIT, Copyright (c) 2026 Amer Karim. See [LICENSE](LICENSE).
