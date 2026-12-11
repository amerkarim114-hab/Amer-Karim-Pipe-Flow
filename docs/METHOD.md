# Method

## Reynolds number

```
Re = ρ v D / μ            v = Q / (π D² / 4)
```

`Re < 2300` is laminar, `2300 ≤ Re < 4000` is transitional, `Re ≥ 4000` is turbulent. The
transitional band is reported as such: neither formula is valid across it, and quietly picking one
would produce a number that looks authoritative and is not.

## Friction factor

Laminar flow uses the exact Hagen-Poiseuille result `f = 64/Re`.

Turbulent flow uses Colebrook-White:

```
1/√f = −2 log10( ε/(3.7 D) + 2.51/(Re √f) )
```

It has no closed form, so the solver iterates the equivalent fixed point
`f ← (−2 log10(ε/(3.7D) + 2.51/(Re√f)))⁻²`, starting from the Swamee-Jain approximation

```
f₀ = 0.25 / ( log10( ε/(3.7D) + 5.74/Re^0.9 ) )²
```

and refuses to return unless `|1/√f + 2 log10(...)| < 1e-12`. That residual check is what makes the
answer trustworthy: a converging-looking iteration that stopped early would show up immediately.

## Head loss

```
h_f = f (L/D) v²/(2g)            major loss
h_m = Σ K v²/(2g)                minor losses
h_total = h_f + h_m
Δp = ρ g h_total
```

with `g = 9.8 m/s²`, the value used in the curriculum.

## Pump power

```
P = ρ g Q H / η
```

`η` must be in `(0, 1]`; the solver rejects anything else instead of returning a negative or
infinite power.

## Worked example

Water at 20 °C, `D = 0.05 m`, `L = 20 m`, `Q = 0.002 m³/s`, `ε = 45 µm`, `K = 0.9 + 2.5`.

```
A = 0.0019635 m²        v = 1.0186 m/s
Re = 998.2 · 1.0186 · 0.05 / 1.002e-3 = 50736  → turbulent
ε/D = 0.0009            f = 0.02369 (Colebrook residual < 1e-12)
h_f = 0.02369 · 400 · 1.0186² / 19.6 = 0.5017 m
h_m = 3.4 · 1.0186² / 19.6 = 0.1800 m
h_total = 0.6817 m      Δp = 998.2 · 9.8 · 0.6817 = 6668 Pa
```

The test suite asserts every one of these against the implementation.
