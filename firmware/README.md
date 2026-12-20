# Firmware

Firmware configuration for the kinetic sand table will live here. Klipper is
the initial V1 motion-control platform, but software architecture and pattern
generation should remain independent of it.

`klipper/printer.cfg` retains the MCU, CoreXY X/Y steppers, one Z stepper/driver
configuration, controller fan, and idle timeout. Stock Klipper CoreXY
kinematics requires a Z rail; it does not require the Voron's three additional
Z motors. The Z motor and endstop hardware is currently disconnected; the
original Z0 pin mapping is present only to allow the stock kinematics to load.
Do not home or command Z; the configuration is not evidence that Z hardware is
connected or safe.

The config wraps `G28`, `G0`, `G1`, and `STEPPER_BUZZ` to skip direct Z
homing/motion requests and report that they were skipped. A bare `G28` homes
X/Y only. For mixed XY/Z move commands, the Z component is dropped and the XY
part is preserved. These wrappers do not make arbitrary custom macros or
low-level force-move commands safe; do not use commands intended to move Z.

`START_PRINT` homes each X/Y axis only if Klipper does not currently report it
as homed, then moves to the midpoint of Klipper's configured XY software
limits at 300 mm/min. Those limits are still provisional; verify them
mechanically before relying on this macro. Test with the magnet, ball, and sand
removed and supervise the motion.

The extruder, heater bed, probe, unused fans, display/neopixel configuration,
and printer macros remain removed.

The controller fan has an explicit empty `heater:` list because Klipper
otherwise defaults it to monitoring the extruder. It still monitors steppers
by default and can run for electronics cooling while motors are enabled.

At the time of this snapshot, only the A and B motors and controller fan were
physically wired; no physical endstops were connected. Sensorless homing uses
the existing Octopus X/Y TMC2209 DIAG pins (X: PG6, Y: PG9). Z uses the
original Voron Z0 endstop pin (PG10), which is not currently connected. The
350 mm XY position limits are provisional nominal build-size values, not
verified usable sand travel.

The current X/Y `driver_SGTHRS` settings are 66. Verify that these values have
been tuned safely for the installed motors before homing; the software utility
does not tune or change them. Z is not connected and must not be homed or
commanded.
See [Sensorless homing: X and Y](./klipper/sensorless-homing.md) for the
per-axis setup and tuning procedure. See the [supervised XY homing and extent
walkthrough](../software/README.md#supervised-xy-homing-and-extent-walkthrough)
for the Moonraker utility and its operating limits.

Treat this file as a starting snapshot, not homed or validated V1 machine
firmware. Before use or modification, verify serial identifiers, board
revision, pin assignments, driver settings, motor orientation, travel limits,
endstop/homing strategy, and emergency-stop capability.
