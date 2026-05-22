# EPA Subpart OOOOb / OOOOc — Methane Rule Reference

## What it is

The US EPA finalized two complementary rules in March 2024 under Clean Air Act §111:

- **OOOOb** — New Source Performance Standards for oil and gas facilities constructed, modified, or reconstructed after December 6, 2022.
- **OOOOc** — Emissions Guidelines for existing sources (built before that date), which states must adopt into their own State Implementation Plans (SIPs) within two years.

Together, EPA projects they will avoid roughly 58 million tons of methane between 2024 and 2038 — equivalent to ~1.5 billion tons CO2e on a 20-year basis.

## Who is covered

- Well sites (oil and gas)
- Centralized production facilities
- Compressor stations
- Natural gas processing plants
- Transmission and storage

Distribution mains and end-use customers are **not** covered by these rules (EPA addresses them separately).

## Key compliance requirements (operator perspective)

### 1. Fugitive emissions monitoring

Operators must perform regular leak surveys. Survey frequency depends on site type and equipment count:

| Site type | OGI survey frequency | AVO* frequency |
|---|---|---|
| Wellhead-only sites | Quarterly | Bimonthly |
| Sites with major equipment (separators, compressors) | Quarterly | Monthly |
| Compressor stations | Quarterly | Monthly |

(*AVO = audio, visual, olfactory — a walk-through inspection)

Detected leaks must be repaired within **30 days** (60-day allowance for unsafe-to-repair situations).

### 2. Advanced technology alternative — continuous monitoring

This is the pathway most relevant to MethaneGuard. Operators can replace scheduled OGI surveys with a **continuous monitoring system (CMS)** that meets EPA's performance criteria:

- Detection threshold equivalent to 1.5 kg/hr at a 90% probability of detection
- Localization to the equipment level (not just the site fenceline)
- Quantification of emission rate
- Data retention and reporting through an approved certification body

When an alert is generated, the operator must investigate within 5 days and report findings to EPA.

### 3. Super-emitter response program

Any release of **≥100 kg CH4 per hour** detected by an EPA-approved third party (typically satellite operators) triggers a mandatory investigation. The operator has:

- **5 days** to investigate the source
- **15 days** to file an investigation report
- Repair required as soon as practicable, with extensions for safety

Failure to act on a super-emitter notification is a per-day violation.

### 4. Equipment-specific standards

- **Storage tanks**: Vapor recovery units (VRUs) required where total VOC potential ≥ 6 tpy. Routes flash gas to sales line or destruction.
- **Pneumatic controllers**: New installations must be zero-emission (electric or instrument-air actuated). Existing high-bleed devices must be replaced.
- **Pneumatic pumps**: Capture or destruction required if upstream of sales line.
- **Reciprocating compressors**: Rod packing must be replaced every 26,000 hours of operation or every 36 months, whichever comes first.
- **Centrifugal compressors**: Wet seals are essentially banned for new equipment; dry seals or capture systems required.
- **Liquids unloading**: Must use best management practices to avoid venting (e.g., plunger lifts, automated valves).

### 5. Phase-out of routine flaring

Routine flaring of associated gas from new oil wells is **prohibited**. Operators must route gas to sales, use it on-site (e.g., for power), reinject it, or — in narrowly defined emergency situations — destroy it with documented combustion efficiency.

## Reporting

Annual reports under Subpart W of the Greenhouse Gas Reporting Program (40 CFR Part 98). OOOOb/c adds reporting on monitoring events, super-emitter responses, and equipment counts. Reports are public and used by investors, NGOs, and rating agencies.

## How MethaneGuard supports OOOOb/c compliance

- **Continuous monitoring pathway**: MethaneGuard's fixed-sensor network plus drone augmentation is designed to meet the CMS performance criteria.
- **Documentation trail**: Every alert generates an immutable record with sensor IDs, peak ppm, estimated emission rate, wind context, and operator actions taken (acknowledge, dispatch, resolve).
- **Super-emitter detection**: The localization algorithm produces a probable asset and emission-rate estimate within the 100 kg/hr threshold; alerts above that threshold are automatically tagged for the 5-day investigation clock.
- **Audit-ready CSV exports**: The daily/weekly emissions report (CO2e on a 20-year basis, gas value, avoided penalty) maps to Subpart W tables.

## Related rules and frameworks

- **EU Methane Regulation 2024/1787** — Imports of natural gas into the EU must meet methane-intensity disclosure requirements by 2027 and methane-intensity limits by 2030. See `eu-methane-regulation.md`.
- **OGMP 2.0** — Voluntary UNEP framework that operators (and increasingly investors) use to align reporting with measurement-based MRV. Gold Standard tier requires reconciliation between bottom-up inventories and top-down measurements.
- **State rules** — New Mexico, Colorado, and California have rules that meet or exceed OOOOb in stringency. OOOOc establishes a federal floor; states may go further.
