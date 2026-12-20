# Kinetic Sand Table

An open-source DIY kinetic sand table using a magnetically coupled steel ball
and an XY motion platform. The project is being developed incrementally across
mechanical design, electronics, firmware, and controller-independent software.

## Current scope

Version 1 is a conversion of an existing Voron 2.4 R2. It retains the original
XY CoreXY system and gantry, mechanically fixes the gantry, removes Z-axis
hardware and operation, and adds a removable adjustable magnetic carriage.
The Klipper config retains one unused Z rail because stock CoreXY kinematics
requires it; G-code wrappers skip direct Z homing/motion requests, but do not
make arbitrary macros or low-level commands safe. No CAD model or complete
table enclosure has been approved. See
[docs/mechanical-design.md](docs/mechanical-design.md) for requirements and
open questions.

## Repository map

```text
cad/
  fusion360/             Fusion 360 automation and usage notes
  models/                Native CAD and neutral exports
  parameters/            Machine-readable CAD parameter source
config/                  Machine and application configuration
docs/                    Architecture, decisions, design, and inventory
electronics/              Wiring and electronics documentation
firmware/klipper/          Project Klipper configurations (when developed)
patterns/                  Reusable drawing definitions and examples
software/                 Pattern generation and controller-independent application code
tests/                     Automated tests and simulation fixtures
.github/                   Copilot project instructions
```

The existing baseline Voron configuration is retained in
[firmware/klipper/printer.cfg](firmware/klipper/printer.cfg). It is an
out-of-the-box starting point modified to boot with only the A/B motors and
controller fan, and is not yet project machine firmware.

## CAD parameter workflow

[`cad/parameters/corexy.json`](cad/parameters/corexy.json) is the initial
parameter register and intended source of truth for Fusion 360 automation.
Unknown values are `null`, not estimates. Record units, provenance, and
verification status when dimensions are measured. Derived values such as usable
travel should be calculated only after the layout and clearances are resolved.
Fusion automation should validate required values before creating or modifying
geometry.

## Start here

- [Architecture](docs/architecture.md)
- [Mechanical design requirements](docs/mechanical-design.md)
- [Hardware inventory and measurement checklist](docs/hardware-inventory.md)
- [Decision log](docs/decisions.md)
- [Development roadmap](docs/roadmap.md)
- [Contributing](CONTRIBUTING.md)

## License

This project is released under the MIT License.

Feel free to use it, modify it, improve it, or build something
entirely new with it. Whether you're tinkering in your workshop
or building something bigger, have at it!

All I ask is that you retain the original copyright and license
notice as required by the MIT License.

See [LICENSE](LICENSE) for the full details.

Copyright © 2026 Joseph McGurkin
