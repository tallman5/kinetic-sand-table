# Mechanical design: initial XY platform

## Scope

Convert the existing Voron 2.4 R2 into a fixed-gantry XY magnetic sand-drawing
machine. The initial scope excludes the complete coffee-table enclosure,
mechanical sand leveling, and future interactive features.

## Requirements

- Reuse and retain the existing Voron XY CoreXY motion system and gantry.
- Remove all Z-axis motion and configuration, including Z motors, belts,
  homing, calibration, tilt adjustment, macros, and firmware settings.
- Secure the gantry mechanically so it is independent of powered motors.
- Attach a lightweight, removable magnetic carriage to the existing Voron XY
  carriage.
- Provide adjustable magnet-to-surface distance.
- Position a simple removable, rigid, smooth, nonmagnetic drawing surface above
  the magnet. Keep surface thickness, sand depth, magnet size, and ball diameter
  as experimental, unfinalized parameters.
- Verify original frame dimensions and usable XY travel before generating CAD.
- Prevent collisions throughout the verified XY travel range.
- Do not redesign the original CoreXY belt routing unless a measured problem
  requires it.
- Keep named, unit-aware CAD parameters for critical frame/gantry interfaces,
  magnetic carriage, magnet holder, surface supports, clearances, and usable
  travel.

## Initial design approach

Inventory the Voron 2.4 R2 frame, gantry, XY rails, belts, pulleys, motors,
electronics, and endstops. Measure verified frame interfaces and usable travel,
then add parametric carriage, fixed-gantry mounting, magnet holder, surface
support, and clearance geometry. Document all interfaces and resolve
interference before creating parametric geometry. The parameter register is
[`cad/parameters/corexy.json`](../cad/parameters/corexy.json).

No exact dimensions or belt route are selected yet. Nominal printer sizes are
not a substitute for measurements.

## Assumptions and alternatives to evaluate

- **Assumption:** printer components may be reusable, but their exact variants
  and condition are not yet inventoried.
- **Assumption:** the magnetic coupling can be carried by the XY carriage; its
  magnet, vertical adjustment, and required force are not yet specified.
- **Alternative to evaluate:** fixed mounting method for the gantry, such as
  direct extrusion/rail interfaces or new brackets, must preserve alignment
  and avoid changing working XY geometry.
- **Alternative to evaluate:** magnet-holder adjustment mechanisms must be
  removable and rigid without excessive magnetic carriage weight.

These alternatives are open questions, not decisions.

## Risks and conflicts to resolve

- Removing Z functionality or introducing configuration mismatches can cause
  homing, motion, or endstop failures.
- A fixed gantry must remain aligned and rigid; brackets must not obstruct
  rails, belts, carriage travel, or fastener access.
- The nominal 350 mm build size does not define usable drawing travel.
- Magnet-to-ball coupling force and separation may affect carriage height,
  load, and achievable acceleration; determine these before finalizing the
  carriage.
- Quiet motion and rigidity are goals to verify through design and testing,
  not assumed properties of reused parts.

## Not yet specified

Frame dimensions, extrusion series, rail selection/spacing, belt profile and
plane, pulley/idler selection, motor orientation, homing strategy, usable
travel, magnet specification, surface datum, and motion performance targets.
