# Hardware inventory and measurement checklist

## Inventory status

The available source machine for V1 is an existing Voron 2.4 R2 with a 350 mm
nominal build size. The conversion is expected to reuse the existing frame,
XY carriage/gantry, XY rails, CoreXY belts/pulleys, NEMA 17 motors, stepper
drivers, controller board, Raspberry Pi, power supply, and XY endstops. Exact
variants, quantities, dimensions, wiring, and condition have not been verified.

Do not treat the nominal 350 mm build size as usable drawing travel. Record
how each value was obtained. Use `verified` only after a direct measurement,
part marking, or reliable source has been recorded; keep uncertain values as
estimates or unknowns.

## V1 component disposition

For each component, assign one of the following states and record evidence:

- **Retained:** required by the unchanged Voron XY system.
- **Removed:** no longer required, such as Z motors/belts or unused printer
  heaters/sensors.
- **Modified:** retains a Voron interface but requires a conversion bracket,
  mount, secured gantry position, or firmware change.
- **Replaced:** not suitable or unavailable; include only a verified
  requirement, not an assumed replacement part.

Candidate retained components include the frame, XY rails/carriages, gantry,
X/Y motors, CoreXY belts/pulleys, XY endstops, controller, drivers, Raspberry
Pi, and power supply. Candidate removed components include Z motors, Z belts,
extruder, hotend heater/thermistor, bed heater/thermistor, part-cooling fan,
and Z homing/calibration hardware. The actual list must be confirmed by
inspection.

## Measurements to collect

Record each candidate part's source machine, quantity, manufacturer/part
number if known, condition, measurement, units, and evidence (photo, label, or
datasheet link). Avoid disassembly that would make either printer unusable
without first checking what is needed.

### Frame and extrusions

- Frame outside width/depth and clear inside dimensions at the intended XY
  plane.
- Extrusion profile/series, measured cross-section, lengths, slot geometry,
  connector type, and available fasteners.
- Existing frame layout and any members that obstruct the unchanged belt paths,
  gantry fixing method, rail mounts, or carriage clearance.

### Linear motion

- Rail make/model or markings, count, measured overall length, mounting-hole
  spacing/pattern, and usable carriage travel.
- Carriage type/count, mounting-hole pattern, stack height, and condition/play.
- Rail spacing and mounting-face dimensions on the Voron 2.4 R2.

### Belts, pulleys, and idlers

- Belt pitch/profile, width, length or source, condition, and quantity.
- Pulley tooth count, belt profile, flange arrangement, bore/shaft fit, and
  measured dimensions; distinguish pitch diameter from outside diameter.
- Idler tooth count/profile (if toothed), flange/washer stack, bearing/bore,
  axle size, and stack height.
- Any tensioners and their travel, mounting pattern, and access constraints.

### Motors and electronics

- Owner-reported: the installed XY motors are 0.9-degree, 400-step/revolution
  motors. Confirm the label/model on both motors; the pulley tooth count and
  belt pitch remain to be verified.
- Motor labels/part numbers, body dimensions, shaft diameter/length/shape,
  mounting pattern, connector/wiring, and verified electrical specifications.
- Driver/controller board model and revision, installed driver model, cooling,
  connector availability, and relevant firmware support.
- Power-supply label and verified outputs; Raspberry Pi model and available
  interfaces.
- Endstops, wiring, connectors, and other reusable parts, including quantity
  and condition.

### Candidate assembly geometry

- Rail-to-frame mounting offsets and available gantry height/clearance.
- Candidate motor center positions, shaft orientations, and tool access for
  belt tensioning and maintenance.
- Available vertical space for the moving carriage and adjustable magnet
  mount; final ball, sand bed, and surface dimensions remain undecided.

## Recording measurements

For each value, state whether it is measured, read from a part marking/datasheet,
estimated, or still unknown. Include units and source/date. Add verified
geometry inputs to `cad/parameters/corexy.json` only once their meanings and
reference datums are clear. Keep estimates out of any CAD generation run unless
the design explicitly labels and reviews them as provisional.
