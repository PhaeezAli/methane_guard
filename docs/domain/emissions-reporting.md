# Methane Emissions and CO2e Reporting

Methane emissions are often reported as methane mass and carbon dioxide equivalent. Methane mass is commonly expressed as kilograms per hour or kilograms per day. CO2e converts methane impact into an equivalent amount of carbon dioxide using a global warming potential factor over a chosen time horizon.

MethaneGuard AI uses daily methane mass, CO2e, gas value, avoided penalty, confidence, and event count to make emissions alerts useful for both operations and ESG reporting. The dashboard should avoid presenting CO2e as a replacement for measured methane; it is a reporting conversion layered on top of detected methane release estimates.

For ESG-style summaries, useful fields include reporting window, detected events, probable asset, peak methane ppm, estimated emission rate, estimated methane mass, CO2e, alert status, and recommended action. A good report should separate measured telemetry from model-derived estimates.

Operationally, the most important question is not only the total CO2e but also whether the release is active, whether the source is localized, and whether a repair crew has enough context to act quickly.
