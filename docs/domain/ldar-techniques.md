# LDAR Techniques and Sensor Technologies

LDAR (Leak Detection and Repair) has evolved from quarterly handheld surveys to a layered, always-on architecture. Operators today use a mix of techniques because each has a different sensitivity, coverage area, and cost profile. MethaneGuard's role is to fuse the layers into a single operator workflow.

## The detection pyramid

```
                      ┌──────────────────────────┐
                      │ Satellite (super-emitter) │   ≥100 kg/hr, global
                      └──────────────────────────┘
                  ┌──────────────────────────────────┐
                  │ Aerial survey (plane / drone)     │   ≥1 kg/hr, basin
                  └──────────────────────────────────┘
              ┌──────────────────────────────────────────┐
              │ Continuous fixed sensors (TDLAS / metal-oxide) │   ≥0.1 kg/hr, asset
              └──────────────────────────────────────────┘
          ┌──────────────────────────────────────────────────┐
          │ OGI camera surveys (handheld / vehicle-mounted)    │   ≥0.01 kg/hr, component
          └──────────────────────────────────────────────────┘
      ┌──────────────────────────────────────────────────────────┐
      │ Method 21 (sniffer, walk-the-line)                         │   ≥0.001 kg/hr, component
      └──────────────────────────────────────────────────────────┘
```

Higher in the pyramid = larger area covered per unit cost, larger leaks detected. Lower = finer resolution, smaller leaks, slower coverage.

## Layer-by-layer

### 1. Satellites

**Examples**: GHGSat (commercial, 25 m resolution), MethaneSAT (EDF, ~400 m, global daily), TROPOMI (ESA Sentinel-5P, 5.5 km), Carbon Mapper (NASA partnership, hyperspectral).

**Detects**: Super-emitters, typically ≥100 kg/hr at GHGSat resolution, ≥500 kg/hr globally via MethaneSAT/TROPOMI.

**Cadence**: Daily to weekly revisit, depending on orbit and target tasking.

**Strengths**: Catches the long tail. Independent of operator cooperation. Public attribution (IMEO).

**Weaknesses**: Misses small but cumulatively significant leaks. Cloud / nighttime gaps. Lat-lon precision can be 50–200 m, so attribution to a specific asset within a complex site is non-trivial.

**Operator response**: Automated alert via IMEO or commercial subscription → MethaneGuard ingests as a "remote-detection" alert layer → dispatches LDAR crew with OGI for ground truth.

### 2. Aerial surveys

**Examples**: Bridger Photonics Gas Mapping LiDAR (plane-mounted, ~5 kg/hr sensitivity), Kairos Aerospace LeakSurveyor, drone-mounted TDLAS (e.g., Pergam, ABB MobileGuard).

**Detects**: 1–50 kg/hr range depending on platform and conditions.

**Cadence**: Monthly to quarterly basin sweeps; can be deployed on-demand within 24 hours.

**Strengths**: Excellent for cap-ex projects (baseline survey of a new field), for catching releases between satellite passes, and for areas where fixed sensors aren't economical.

**Weaknesses**: Weather-dependent. Crew and aircraft cost. Snapshot, not continuous.

### 3. Continuous fixed sensors

**Examples**: TDLAS analyzers (Project Canary, Qube, SeekOps fixed), metal-oxide semiconductor (low-cost, less specific), cavity-ringdown (Picarro, lab-grade), open-path infrared.

**Detects**: 0.1 kg/hr and up with good siting; below that with multi-sensor triangulation.

**Cadence**: 1-second to 5-minute sampling, continuous.

**Strengths**: 24/7 coverage. Localization through multi-sensor triangulation and wind data. Catches intermittent and overnight leaks that surveys miss.

**Weaknesses**: Capex and maintenance. Sensor drift requires periodic calibration. Wind direction must put the plume *over* the sensor, so siting matters.

**This is MethaneGuard's primary layer.** See [`methane-ldar.md`](methane-ldar.md) for the localization algorithm.

### 4. Handheld OGI (Optical Gas Imaging)

**Examples**: FLIR GF320, GF77, Opgal EyeCGas 2.0.

**How it works**: Mid-wave infrared camera with a narrowband filter at ~3.3 µm (methane's strong absorption band). Gas appears as a moving cloud on the display.

**Detects**: Visualization, not quantification, but minimum detection limit ~1 g/hr at close range under ideal conditions; 10–100 g/hr is more realistic in the field.

**Cadence**: Quarterly under OOOOb baseline; weekly or on-demand when triggered by a CMS alert.

**Strengths**: Pinpoints the leaking component (valve, flange, packing). Required by EPA for "found and fixed" documentation.

**Weaknesses**: Highly operator-skill-dependent. Wind, sun glint, and background clutter degrade detection.

### 5. Method 21 (sniffer)

**How it works**: Operator walks the equipment with a portable FID or PID, holding the probe within 1 cm of every potential leak interface. Records ppm above background at each point.

**Use case**: Required for some specific OOOOb tagging and for the historical baseline at facilities with legacy compliance programs. Slow and labor-intensive — generally being displaced by OGI + CMS.

## Decision tree (what does each layer trigger?)

```
Satellite super-emitter alert (≥100 kg/hr)
  → Open MethaneGuard alert at super-emitter severity
  → 5-day investigation clock starts (OOOOb)
  → Aerial follow-up if cloud cover blocked precise localization
  → OGI ground confirmation
  → Repair within 30 days (or document safety hold)

Aerial / drone survey hit
  → Open MethaneGuard alert at the detected emission rate
  → Schedule OGI confirmation in the same shift
  → Investigate root cause (operational vs. equipment)

Continuous fixed-sensor alert (MethaneGuard's primary path)
  → Sensor z-score >6 AND ppm ≥2.55 → "warning"
  → Multi-sensor convergence + emission rate ≥30 kg/hr → "high"
  → Estimate location via wind-weighted triangulation
  → Dispatch LDAR crew with OGI for confirmation
  → Auto-create a workflow card with timestamp, sensors, probable asset, recommended action

OGI survey hit
  → Tag component, photograph, log in LDAR database
  → Repair within 30 days
  → Re-survey post-repair to confirm
```

## Cost comparison (order-of-magnitude, US conditions, 2025)

| Layer | $/site/year | Catch rate (large leaks) |
|---|---|---|
| Quarterly OGI only | $4-8k | 60-70% (misses overnight/intermittent) |
| Aerial 4x/year | $2-5k | 75-85% |
| Continuous fixed sensors | $8-15k | 90-95% |
| Satellite (subscription) | $1-3k per basin | Super-emitters only |
| Layered (MethaneGuard-style) | $12-20k | >95% |

For comparison: the gas value of a single 40 kg/hr leak left unrepaired for a month is roughly $12,000 at $3/Mcf. A super-emitter at 200 kg/hr running for two weeks is closer to $60,000 in lost product plus the EPA penalty exposure. The continuous-monitoring business case is almost always positive once even one significant leak is caught earlier than the quarterly OGI baseline would have found it.
