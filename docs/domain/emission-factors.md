# Methane Emission Factors and Typical Leak Rates

A field reference for translating sensor readings, asset types, and detected events into emission rates and impact estimates.

## Why this matters

Two questions every operator asks during an alert:

1. **How big is it?** (kg CH4/hr — drives severity, regulatory clock, $ at risk)
2. **Where is it likely coming from?** (which component class on this asset — drives the LDAR crew's first stop)

This document is the reference table that turns "S-301 just went to 4.8 ppm" into "probable 30-50 kg/hr leak from compressor rod packing or blowdown vent."

## Typical leak rates by component class

Ranges below are from a synthesis of EPA Subpart W defaults, the IEA Global Methane Tracker 2026, and published operator-disclosed measurements (Equinor, BP, Pioneer 2022-2024 LDAR datasets). Numbers are kg CH4/hr per leaking component when leaking; the *fraction* of components leaking is typically 1-3% at any given time.

| Component class | Typical leak (kg/hr) | High end (kg/hr) | Notes |
|---|---|---|---|
| Valve (gate, ball, check) | 0.02 - 0.4 | 2 | Single most common leak source by count |
| Flange / connector | 0.01 - 0.2 | 1 | High count, low per-event |
| Open-ended line | 0.05 - 0.5 | 3 | Often a stuck purge valve |
| Pump seal | 0.1 - 1 | 5 | Especially reciprocating pumps |
| Compressor rod packing | 1 - 10 | 50 | High-output if seal fails completely |
| Compressor blowdown vent | 5 - 100+ | 500 | Often an intentional vent stuck open |
| Centrifugal compressor wet seal | 2 - 20 | 80 | Phasing out under OOOOb |
| Pneumatic controller (high-bleed) | 0.05 - 0.5 | 1 | Banned for new installs |
| Tank thief hatch / PRV | 0.5 - 10 | 100 | Flash gas blowby; VRU prevents |
| Pipeline pinhole | 0.1 - 5 | 30 | Corrosion-driven |
| Wellhead unloading | 5 - 200 | 1000+ | Episodic (minutes-hours), not continuous |
| Casing vent (well integrity) | 0.1 - 5 | 50 | Indicator of failed cement |

## Super-emitter threshold

Under EPA OOOOb, any release **≥100 kg CH4/hr** is a super-emitter, regardless of source. Common causes:

- Stuck-open blowdown valve at a compressor station
- Catastrophic seal failure on a centrifugal compressor
- Tank battery with VRU offline and high-flash crude
- Liquids unloading event (transient but counts if sustained)
- Pipeline rupture (rare; usually escalates to safety incident)

## Emission rate to financial impact

MethaneGuard uses two conversion constants ([`backend/app/analytics.py`](../../backend/app/analytics.py)):

- **Gas value**: $0.42 per kg CH4 (≈ $3 per Mcf at 22.4 m³/kmol, 16 g/mol)
- **Methane penalty exposure**: $0.18 per kg CH4 (EPA Waste Emissions Charge: $900/ton starting 2024, ramping to $1500/ton in 2026)

For a leak detected at 40 kg/hr running for 24 hours before repair:
- 960 kg CH4 vented
- $403 gas value lost
- $173 penalty exposure
- 79 tonnes CO2e on a 20-year basis (GWP-20 ≈ 82.5)

For a super-emitter at 200 kg/hr caught within the OOOOb 5-day investigation window vs. missed by quarterly OGI (90 days):

| Response time | CH4 lost (kg) | Gas value ($) | Penalty ($) | tCO2e (20yr) |
|---|---|---|---|---|
| 1 day (continuous monitoring) | 4,800 | 2,016 | 864 | 396 |
| 5 days (OOOOb compliance) | 24,000 | 10,080 | 4,320 | 1,980 |
| 90 days (quarterly OGI only) | 432,000 | 181,440 | 77,760 | 35,640 |

This is the order-of-magnitude business case for continuous monitoring.

## Atmospheric dispersion: ppm to kg/hr

A common operator question: "the sensor reads 4.5 ppm — how big is the leak?"

There is no clean formula because the answer depends on:

- Distance from sensor to source
- Wind speed and direction relative to the source-sensor line
- Atmospheric stability class (Pasquill A-F)
- Terrain and obstacles

MethaneGuard's `estimate_emission_rate` function in [`analytics.py`](../../backend/app/analytics.py) uses a simplified Gaussian-plume-inspired model:

```
emission_rate_kg_hr ≈ weighted_excess_ppm × 8.8 + (peak_ppm - 1.85) × 4.5
```

…with multi-sensor weighting and a known-leak prior when available. Calibration coefficients come from the synthetic dataset; they should be re-tuned against site-specific data in a real deployment, ideally using flux-tower or aerial-survey ground truth.

As a rough heuristic for the demo field (sensors ~100-300 m from likely sources, moderate winds 3-5 m/s):

| Peak ppm at a sensor | Likely emission rate range |
|---|---|
| 2.0 - 2.5 | <5 kg/hr — likely background drift |
| 2.5 - 3.5 | 5 - 20 kg/hr — warning, schedule inspection |
| 3.5 - 5.0 | 20 - 60 kg/hr — high, dispatch LDAR same shift |
| 5.0 - 8.0 | 60 - 150 kg/hr — likely super-emitter |
| >8.0 | >150 kg/hr — super-emitter, OOOOb 5-day clock |

These ranges assume the sensor is downwind of the source. If wind blows the plume *away* from the sensor, the same true leak rate may register as background.

## When the model is wrong

Common false-positive sources:

- Diurnal atmospheric inversions trapping background near the ground (typically pre-dawn)
- Nearby agricultural / feedlot methane
- Sensor drift between calibrations
- Vehicle exhaust during shift change

Common false-negative sources:

- Wind blowing the plume away from all sensors
- Stack release at sufficient height to clear sensor elevation
- Sensor saturation (above its design range) collapsing back to "normal"

The wind-weighted localization (see `methane-ldar.md`) addresses the first false-negative class by inferring source location from *which* sensors are elevated and the wind vector at that time.
