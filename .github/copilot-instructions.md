# Copilot project instructions

## Project context

This is an incremental open-source DIY kinetic sand table project. The current
phase is requirements gathering for Version 1. V1 will repurpose an existing
Voron 2.4 R2 (350 mm nominal build size) as a magnetic sand-drawing machine.
See `AI.md` for the owner's project context and `docs/` for the maintained
engineering record.

V1 requirements:
- Retain the existing Voron CoreXY XY motion system and gantry.
- Completely eliminate Z-axis motion, homing, calibration, macros, and
  Z-related firmware configuration.
- Mechanically secure the gantry to the frame; it must not rely on powered
  motors to maintain position.
- Attach a lightweight, removable magnetic carriage to the existing XY
  carriage, with adjustable magnet-to-surface clearance.
- Use Klipper initially and reuse the existing Raspberry Pi, controller, XY
  motors/drivers, power supply, and XY endstops where verified.
- Do not redesign working Voron components or CoreXY belt routing unless a
  specific mechanical problem requires it.
- Do not design the coffee table enclosure, glass top, lighting, knobs,
  UI, SVG import, scheduled drawing, or mechanical leveling in V1.

## Engineering workflow

- Work incrementally and preserve accepted decisions. Before a significant
  design decision, explain the approach, assumptions, alternatives, and risks.
- Do not silently change scope or accepted requirements. Record major decisions
  in `docs/decisions.md`.
- Do not invent hardware dimensions, ratings, or specifications. Clearly label
  measured facts, estimates, and unknowns, with sources for verified values.
- The existing frame and gantry dimensions, usable XY travel, and actual
  controller hardware must be measured or verified before generating CAD or
  board-specific firmware. Nominal 350 mm build size is not usable travel.
- Identify mechanical interferences before generating geometry.
- Prefer parametric Fusion 360 designs and use `cad/parameters/corexy.json` as
  the parameter source for approved conversion geometry. Unknowns remain `null`;
  validate required inputs before using them to generate geometry.
- Keep automation modular and repeatable. Prefer Fusion 360's Python API for
  CAD automation when applicable.
- Keep pattern generation, path processing, motion-controller adaptation, and
  configuration as separate software responsibilities. Use normalized pattern
  coordinates where practical and transform to machine millimeters only in
  planning/controller layers.
- Use Klipper initially, but keep pattern algorithms independent of Klipper
  and extensible to other controllers.
- Never bypass Klipper safety mechanisms. A safe motion test must work without
  the magnet, steel ball, or sand installed. Remove unused heaters and sensors
  rather than installing dummy sensors or expanding temperature limits.
- Do not implement Etch A Sketch knobs, SVG/generative features, web controls,
  or mechanical leveling in V1.
- Reuse existing Voron parts where practical, but verify compatibility rather
  than assuming the frame, electronics, or settings are standard.

## Changes and validation

- Make focused changes that match repository conventions and update directly
  related documentation.
- Add focused tests for introduced behavior. Run relevant checks and state
  results; do not claim unrun validation.
- Test path generation, coordinate transforms, workspace limits, invalid input,
  and path continuity in Python.
- Avoid committing credentials or personal machine settings. Preserve the
  baseline Voron config in `firmware/klipper/printer.cfg` unless the user
  explicitly requests firmware changes.
