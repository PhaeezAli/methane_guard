# Methane & Oil-and-Gas Emissions Glossary

A working glossary of the acronyms and units used throughout MethaneGuard. Where multiple definitions exist (industry vs. regulatory), the operator-side definition is given first.

## A

**API gravity** — A petroleum industry measure of how light or heavy a hydrocarbon liquid is relative to water. Higher API gravity means lighter crude.

**Asset** — In MethaneGuard's data model, a piece of operating equipment (wellhead, compressor, separator, tank, pipeline segment) that can emit methane.

## B

**Baseline (ppm)** — The local background methane concentration at a sensor location with no leak present. Typically 1.8–1.95 ppm globally; MethaneGuard uses a rolling robust median of the lowest 65% of recent readings.

**Battery sensor (atmospheric)** — A sensor that runs on a primary or rechargeable battery rather than line power. Battery percentage and drift flags drive the sensor-health overlay.

## C

**CH4** — Methane. The primary greenhouse gas tracked by MethaneGuard. A simple hydrocarbon (one carbon, four hydrogens). 80–95% of natural gas by volume.

**CO2e (carbon dioxide equivalent)** — The amount of CO2 that would have the same warming impact as a given amount of another greenhouse gas, over a chosen time horizon. For methane:
- **GWP-20 ≈ 82.5** (IPCC AR6, 20-year horizon, with carbon-cycle feedbacks). MethaneGuard reports CO2e on this 20-year basis to emphasize near-term climate impact.
- **GWP-100 ≈ 29.8** (100-year horizon). Used by most legacy compliance regimes.

**Compressor** — A machine that boosts natural gas pressure to move it through a pipeline. Compressor stations are common sources of fugitive emissions (rod packing, seals, blowdowns).

## D

**Drone (UAV) survey** — Use of an unmanned aerial vehicle equipped with a methane sensor (typically TDLAS or OGI) to scan assets from above. Effective for area surveys but limited by flight time and weather.

## E

**Emission factor** — Statistical estimate of how much methane a given piece of equipment releases per unit time, used in inventory-based reporting (e.g., EPA Subpart W). Increasingly being replaced by direct measurement.

**ESG (Environmental, Social, Governance)** — Reporting framework used by investors and rating agencies. Methane intensity (kg CH4 per unit hydrocarbon produced) is a key E metric.

## F

**Fugitive emission** — An unintentional leak from a piece of equipment that was not designed to vent (e.g., a worn valve packing, a corroded flange). Contrast with "vented" emissions, which are intentional.

**Flaring** — Combustion of natural gas at a flare stack, usually because the gas cannot be processed or sold. Converts CH4 to CO2, reducing climate impact ~25x — but only if combustion efficiency is high. Routine flaring is being phased out under the World Bank Zero Routine Flaring initiative.

## G

**GWP (Global Warming Potential)** — See CO2e.

## H

**HNSW (Hierarchical Navigable Small World)** — The pgvector index type used by MethaneGuard for cosine similarity search. Trades a small amount of recall for ~10–100x speedup over brute force.

## L

**LDAR (Leak Detection and Repair)** — A programmatic process for finding and fixing leaks, traditionally on a fixed quarterly or semi-annual schedule. Continuous monitoring (the MethaneGuard model) augments scheduled LDAR with always-on detection.

**LEL (Lower Explosive Limit)** — The minimum methane concentration in air at which it will ignite (5% by volume, or 50,000 ppm). MethaneGuard's "alarm" threshold (~4.5 ppm) is *four orders of magnitude* below LEL — these are leak-detection thresholds, not safety thresholds.

## M

**Method 21** — EPA test method using a portable VOC analyzer ("sniffer") held within 1 cm of every potential leak point. The traditional manual LDAR baseline; labor-intensive.

**Methane intensity** — Methane emissions per unit of production, typically reported in % (mass CH4 emitted ÷ mass CH4 produced) or kg CH4 per BOE (barrel of oil equivalent).

**MRV (Measurement, Reporting, Verification)** — The umbrella term for emissions data quality. Tier-1 (factor-based), Tier-2 (engineering models), Tier-3 (direct measurement) — regulators increasingly require Tier-3.

## O

**OGI (Optical Gas Imaging)** — Infrared cameras tuned to a methane-absorption wavelength (~3.3 µm) that make invisible plumes visible on screen. Used for manual surveys; minimum detection limit typically 1–10 g/hr at close range.

**OOOOb / OOOOc** — EPA New Source Performance Standards (Subpart OOOOb) and Emissions Guidelines (OOOOc), finalized 2024. Require quarterly OGI surveys, continuous monitoring as an alternative compliance pathway, super-emitter response (≥100 kg/hr triggers a 5-day response), and a phase-out of routine flaring.

## P

**ppm (parts per million)** — Concentration unit, mol/mol × 10⁶. 1 ppm CH4 in air = roughly 0.67 mg CH4 per cubic meter at sea-level conditions.

**Plume** — The downwind cone of elevated methane concentration emanating from a leak source. Shape and dispersion depend on emission rate, wind speed, atmospheric stability, and terrain.

## R

**RAG (Retrieval-Augmented Generation)** — The AI architecture used by MethaneGuard Copilot: a question is first matched against a vector database of domain documents, the top matches are concatenated as context, and the LLM is asked to answer grounded in that context.

## S

**Subpart W** — EPA Greenhouse Gas Reporting Program section that covers petroleum and natural gas systems. Sets out emission factor and direct measurement methodologies for annual GHG reporting.

**Super-emitter** — An individual source emitting ≥100 kg CH4/hr. A small number of super-emitters account for a disproportionate share of total methane emissions (the "fat tail" of the distribution). Satellites like GHGSat and MethaneSAT specifically target this class.

## T

**TDLAS (Tunable Diode Laser Absorption Spectroscopy)** — Sensor technology that fires a tuned laser through air and measures methane-specific absorption. Used in fixed sensors, drones, and vehicle-mounted scanners. Sensitive to ~0.1 ppm.

## V

**VRU (Vapor Recovery Unit)** — Equipment installed on storage tanks to capture flash gas instead of venting. Common abatement project; can pay back capital cost from recovered gas sales within 1–3 years.

## W

**Wind-direction-weighted localization** — MethaneGuard's localization technique: it doesn't just average elevated sensor positions, it weights upwind sensors higher because a plume travels downwind. See `methane-ldar.md` for the algorithm.
