# Development roadmap

## Version 1: Voron 2.4 R2 conversion

- Inventory and verify the existing Voron frame, XY gantry, rails, motors,
  drivers, controller, Raspberry Pi, power supply, endstops, and wiring.
- Document component provenance and remove Z-axis hardware/configuration.
- Mechanically fix the gantry and add the magnetic carriage, magnet holder,
  and simple removable drawing surface.
- Configure a safe XY-only Klipper system and validate homing, software
  limits, manual motion, and emergency-stop behavior.
- Implement normalized pattern generation, path processing, and a Klipper
  motion-adapter with automated tests.
- Support straight lines, circles, spirals, raster paths, simple geometric
  patterns, and software-generated erase patterns.

Do not generate CAD or board-specific firmware until required hardware and
dimensions are verified.

## V2

- Physical Etch A Sketch knobs and rotary encoder input.
- Manual interactive drawing and improved user interface.

## V3

- Custom coffee-table enclosure.
- Glass tabletop and LED lighting.
- Larger drawing surface.
- Improved magnetic carriage.

## V4 and beyond

- SVG import and advanced generative artwork.
- Scheduled drawing and web-based controls.
- Multiple drawing modes.
- Mechanical sand leveling.
- Alternative motion-controller adapters.

These versions are tentative and must not constrain V1 implementation.
