# CO2e Conversion: Methane Climate Math

How MethaneGuard converts a methane mass measurement into a CO2-equivalent climate impact number, and why the time horizon matters.

## The core question

A kilogram of methane is not "worth" the same as a kilogram of CO2 — climatically, it's much worse. But *how much* worse depends on whether you ask about the next 20 years or the next 100 years, because CH4 has a much shorter atmospheric lifetime than CO2.

## Global Warming Potential (GWP)

GWP is the integrated radiative forcing of 1 kg of a gas over a chosen time horizon, divided by the same integral for 1 kg of CO2. Latest IPCC AR6 values for methane (fossil-origin, including carbon-cycle feedbacks):

- **GWP-20 ≈ 82.5** — 20-year time horizon. The number used by the EU Methane Regulation, Global Methane Pledge messaging, and most climate-action contexts.
- **GWP-100 ≈ 29.8** — 100-year horizon. Historical reporting default (Kyoto Protocol, Paris pledges in many cases).
- **GWP-500 ≈ 10** — Rarely used; included here for completeness.

For biogenic methane (e.g., from agriculture) the values are about 3 lower because there is no fossil-carbon cycle adjustment. MethaneGuard tracks **fossil methane only**, so we use the fossil values.

## Why methane is "worse" on the short horizon

Methane absorbs infrared radiation about 25x more efficiently per molecule than CO2, but it only stays in the atmosphere for about 12 years before oxidizing to CO2 + water vapor. CO2, by contrast, persists for hundreds to thousands of years.

So on the 100-year integral, methane's high per-molecule impact is divided across mostly "post-decay" years where it isn't acting anymore. On the 20-year integral, almost all of its activity is captured — making it 80x worse than CO2 rather than 30x.

If you care about **near-term tipping points and 1.5°C / 2°C trajectories**, the 20-year number is the operationally relevant one. If you care about **total integrated warming over a century**, the 100-year number applies. The IPCC explicitly states that both are valid; choosing one over the other is a policy framing, not a science question.

## MethaneGuard's default: GWP-20

MethaneGuard reports CO2e on the **20-year basis** by default for three reasons:

1. **Operational relevance** — Operators are making investment decisions on a 5–15 year horizon. GWP-20 better reflects the climate impact of a leak across the life of the gathering system.
2. **Regulatory alignment** — The EU Methane Regulation, OGMP 2.0, and the Global Methane Pledge all foreground the 20-year metric.
3. **Action signal** — A 20-year framing makes methane abatement look as valuable as it really is for slowing near-term warming, which strengthens the LDAR business case.

The constant lives in [`backend/app/analytics.py`](../../backend/app/analytics.py):

```python
def co2e_tonnes_20yr(methane_kg: float) -> float:
    return round((methane_kg * 82.5) / 1000, 2)
```

Reports can be regenerated on a 100-year basis by multiplying methane mass by 29.8/82.5 ≈ 0.36, or by adding a `GWP-100` toggle to the report endpoint (roadmap).

## Worked examples

### A single 40 kg/hr leak running for one day

- Methane mass: 40 × 24 = **960 kg CH4**
- CO2e (GWP-20): 960 × 82.5 / 1000 = **79.2 tonnes CO2e**
- CO2e (GWP-100): 960 × 29.8 / 1000 = **28.6 tonnes CO2e**

For perspective: 79 tCO2e is roughly the annual carbon footprint of 17 average US passenger cars, vented in one day from one piece of equipment.

### A super-emitter at 200 kg/hr for 5 days (OOOOb investigation window)

- Methane mass: 200 × 24 × 5 = **24,000 kg CH4**
- CO2e (GWP-20): 24,000 × 82.5 / 1000 = **1,980 tonnes CO2e**

If the same event ran 90 days (i.e., caught only at the next quarterly OGI survey) it would emit 432,000 kg CH4, or 35,640 tCO2e — comparable to ~7,700 cars driven for a year.

This is why continuous monitoring (which detects within hours) compounds against quarterly surveys (which can miss intermittent or overnight events entirely).

## CO2e is not the only metric

GWP collapses a multidimensional impact (timing, persistence, indirect effects like ozone formation) into a single number. It is useful for reporting and comparison but it understates two things specific to methane:

1. **Tropospheric ozone formation** — Methane is a precursor of surface ozone, which is itself a greenhouse gas and a public health hazard. GWP-20 captures some of this but not all.
2. **Carbon-cycle feedbacks** — Methane oxidation produces CO2 from fossil-carbon sources. AR6 GWP values include this, but older accounting frameworks may not.

For investor and regulator reporting, MethaneGuard reports:

- **Mass CH4** (kg) — the raw measurement
- **CO2e (GWP-20)** — the operationally and regulatorily relevant climate number
- **Gas value at risk** (USD) — the operator's commercial impact
- **Avoided penalty** (USD) — the regulatory cost avoided by detecting + repairing
- **Methane intensity** — emissions divided by production (roadmap)

Together these answer the four questions an audit will ask: how much, how bad, how much money, and how good are we vs. industry.
