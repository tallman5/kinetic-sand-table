# Engineering decision log

Record major decisions here with date, status, context, rationale, and
consequences. A proposal is not an accepted decision until it is marked as
accepted. Update existing entries rather than silently changing constraints.

## D-001: V1 is a Voron 2.4 R2 conversion

- **Status:** Accepted as initial project requirements
- **Date:** 2026-12-18
- **Context:** Establish an incremental starting point for the kinetic sand
  table project.
- **Decision:** Build V1 by converting an existing Voron 2.4 R2 (350 mm nominal
  build size), retaining the working XY CoreXY system and gantry. Mechanically
  fix the gantry. Remove Z motors, belts, homing, calibration, firmware,
  macros, and unused printer functionality. Add a removable, lightweight,
  adjustable magnetic carriage. Reuse Klipper and existing electronics only
  after verification.
- **Consequences:** Existing frame and gantry interfaces are the design
  starting point. Nominal 350 mm travel is not assumed to be the sand-drawing
  area. Exact dimensions and board-specific configuration remain unresolved
  until hardware is measured and inventoried. No belt redesign is authorized
  without a demonstrated mechanical problem.

## D-002: CAD parameter source

- **Status:** Accepted for the initial CAD workflow
- **Date:** 2026-12-18
- **Context:** Fusion 360 geometry should be generated from documented,
  repeatable parameters and should not rely on guessed dimensions.
- **Decision:** Use `cad/parameters/corexy.json` as the machine-readable
  parameter register. Each value carries a unit, status, and source field;
  unknown numeric values remain `null`. Fusion automation must validate
  required inputs before geometry generation.
- **Consequences:** The file is a parameter template, not a complete CAD
  specification. Derived travel and layout values remain unavailable until
  their inputs and datums are defined.

## Proposed decisions

Add proposals here only after documenting the approach, assumptions,
alternatives, and mechanical/software risks. Record accepted/rejected status
explicitly.
