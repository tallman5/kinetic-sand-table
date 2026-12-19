# Contributing

Contributions to mechanical design, electronics, firmware, software, and
documentation are welcome. The project is still in its requirements and
measurement phase; please help keep proposed geometry and configuration
grounded in verified hardware data.

## Before making a change

- Read [the architecture](docs/architecture.md), [mechanical requirements](docs/mechanical-design.md),
  and [the decision log](docs/decisions.md) for current scope and constraints.
- For a significant design choice, describe the proposal, assumptions,
  alternatives, and risks before implementing it. Do not silently change a
  recorded decision.
- Distinguish measured/verified data from estimates and cite its source.
- Do not add guessed hardware specifications or treat unknown dimensions as
  defaults.

## CAD and hardware data

- Keep reusable geometry parametric and source dimensions from
  `cad/parameters/corexy.json`.
- Preserve units and provenance for each measured parameter. Leave unknown
  values `null`; do not commit a model generated from incomplete parameters.
- Identify belt-path, rail, frame, and toolhead/magnet-clearance conflicts
  before generating CAD.
- Do not include personal machine credentials or unredacted local configuration.

## Software

- Keep pattern generation independent of motion planning and hardware
  communication.
- Prefer small, testable Python modules and add focused tests for new behavior.
- Run the relevant tests and checks before submitting a change; report anything
  that could not be run.

## Pull requests

Explain the problem and scope, summarize the approach and tradeoffs, link
related decisions, and include validation results. For mechanical changes,
include units, parameter sources, and screenshots or exports where useful.
