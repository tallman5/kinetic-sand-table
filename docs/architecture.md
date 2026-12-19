# System architecture

## Scope and status

This document describes the intended software boundaries, not a finalized
controller or hardware design. V1 repurposes a Voron 2.4 R2 and uses Klipper
for XY control. The design should support automated drawings while keeping
drawing logic independent of Klipper. Etch A Sketch controls are V2 and are not
part of V1.

## Software layers

```text
User interaction
  rotary encoder controls / future UI
            |
Pattern generation
  geometric, generative, SVG, erase paths
            |
Motion planning
  machine limits, speed/acceleration, path-to-motion representation
            |
Hardware communication
  controller adapter (initially may target Klipper)
            |
XY mechanics and magnetic ball coupling
```

These are logical boundaries; they do not prescribe separate processes or
packages. Pattern generation should produce controller-neutral paths. Motion
planning should apply machine configuration and safety limits. A controller
adapter translates planned motion to the selected hardware interface. User
input should request motion through the same safe path rather than bypassing
limits.

## Intended capabilities

- Manual X/Y positioning, homing, configurable motion limits, and
  speed/acceleration control.
- Automated paths including spirals, geometric/generative drawings, and SVG
  input.
- Pause/resume and software-controlled erase patterns (initially raster or
  spiral approaches).
- A future V2 interface for two physical rotary encoders, one per axis.
- Emergency-stop behavior appropriate to the eventual electrical and motion
  controller design.

These are project goals, not implemented or validated features.

## Configuration and CAD

`cad/parameters/corexy.json` is the initial machine-readable CAD parameter
register. Fusion 360 automation should read it, validate required values, and
create named user parameters rather than embedding dimensions in geometry.
Machine motion configuration will eventually need a separately versioned
software/controller format; it should not be conflated with CAD geometry data.

## Open interfaces and risks

- Select the motion-controller interface after the motor drivers, controller,
  and firmware approach are inventoried.
- Define homing and limit-switch strategy with the mechanical layout.
- Establish path units, coordinate conventions, and safe motion bounds before
  implementing controller adapters.
- Encoder input, pause/resume state, and emergency-stop behavior require
  hardware-specific design and testing.
