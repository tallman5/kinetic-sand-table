# Klipper sensorless homing: X and Y

This guide covers tuning sensorless homing for the Voron 2.4 R2 XY CoreXY
system using the TMC2209 drivers. It is specific to the current
[`printer.cfg`](./printer.cfg) and must be rechecked if the controller board,
driver, motor, wiring, current, belt tension, or homing speed changes.

Sensorless homing deliberately moves the carriage into a mechanical travel
limit. Incorrect wiring or tuning can cause a hard collision, lost steps, or
mechanical damage. Do not begin until the prerequisites below are satisfied.

## Current configuration

| Axis | Klipper stepper | TMC2209 DIAG pin | Virtual endstop | Homing direction |
|---|---|---|---|---|
| X | `stepper_x` (Voron B motor) | `^PG6` | `tmc2209_stepper_x:virtual_endstop` | Positive |
| Y | `stepper_y` (Voron A motor) | `^PG9` | `tmc2209_stepper_y:virtual_endstop` | Positive |

The `^` requests an MCU input pull-up. Confirm the DIAG wiring and required
pull-up/polarity for the installed Octopus revision and driver modules.

Both axes currently use `homing_retract_dist: 0`, which disables the second
homing move. The checked-in `printer.cfg` currently sets `driver_SGTHRS: 66`
for both axes. Treat these values as unverified until tuned on the installed
machine; determine and record a separate threshold for each axis rather than
assuming X and Y will use the same value.

The configured 350 mm maximum and endstop positions are provisional nominal
Voron values, not verified usable drawing travel. Verify the actual mechanical
limits before homing.

## Prerequisites

- Confirm the installed Octopus board revision, TMC2209 driver type, UART
  operation, and the physical DIAG-to-MCU connections for PG6 and PG9. On the
  Octopus V1.1, install the documented DIAG routing jumpers for the X and Y
  driver slots so each TMC2209 DIAG output reaches its MCU endstop input.
  Confirm jumper positions, pull-ups, and pin polarity against the board
  documentation; do not infer them from this example.
- Confirm each motor's wiring, rotation distance, direction, and driver
  current. Verify the XY mechanics move freely through their intended travel.
- Check that the carriage can reach each homing limit without hitting cables,
  frame hardware, or other obstructions. Remove the magnet, ball, and sand for
  initial tests.
- Keep clear of the moving mechanism and have an accessible emergency stop.
  Know how to issue `M112` and recover the controller.
- Do not tune if either axis moves in the wrong direction or the DIAG signal
  has not been verified.
- Do not home if `QUERY_ENDSTOPS` reports X or Y as `TRIGGERED` while the
  carriage is stationary away from the travel limits. Resolve DIAG routing or
  signal polarity first.

**Z is not connected.** The config wraps `G28`, `G0`, `G1`, and
`STEPPER_BUZZ` to skip direct Z requests and report this in the console; bare
`G28` homes X/Y only. These wrappers do not cover arbitrary custom macros or
low-level commands. Do not issue commands intended to move Z. Home only the
axis being tuned, for example `G28 X0` or `G28 Y0`.

## Initial motor checks

Perform these checks before sensorless homing:

1. Verify the emergency-stop method is accessible. `M112` should put Klipper
   into shutdown; `FIRMWARE_RESTART` clears that software shutdown after the
   cause is understood. It is not a substitute for disconnecting motor power
   if a mechanism is moving uncontrollably.
2. With the motors disabled (`M84`), move the carriage by hand to the middle
   of its travel. Check that the gantry moves freely and there is room for
   diagonal movement in both directions. Keep the magnet, ball, and sand
   removed.
3. Buzz one motor at a time:

   ```text
   STEPPER_BUZZ STEPPER=stepper_x
   STEPPER_BUZZ STEPPER=stepper_y
   ```

   Klipper oscillates the selected motor by about 1 mm and returns it, repeating
   the test. On CoreXY, buzzing one motor moves the carriage diagonally; it
   does not command a pure X or Y move. Start near the center and verify that
   each motor moves smoothly and returns close to its starting point. If a
   motor does not move, check its enable/step wiring and driver. If it does
   not return consistently, check motor wiring and direction configuration.
4. Do not use `STEPPER_BUZZ` alone to decide which way an X or Y coordinate
   should move. Verify actual coordinate directions with the short XY moves
   below, after both axes have homed reliably.

## Tune X and Y independently

Use the procedure once for X, then repeat it for Y. Do not tune both axes at
the same time.

The supervised Moonraker helper can apply trial values and record operator
observations without editing the config. Run
`python3 -m software.kinetic_sand_table.home_extents --url
http://<moonraker-host>:7125 --tune-sgthrs` from the repository root. Read the
[CLI instructions](../../software/README.md#supervised-tmc2209-sgthrs-tuning)
before using it. It does not replace the safety checks or your judgment.

1. Start with the carriage near the center of the machine. Ensure there is
   enough clear travel in the positive homing direction.
2. Select a conservative homing speed. Klipper suggests starting near half the
   stepper rotation distance per second; with the current 40 mm rotation
   distance that is about 20 mm/s. The config currently says 25 mm/s, so review
   that value before testing and change it if needed.
3. Set the selected driver's `SGTHRS` to its maximum sensitivity:

   ```text
   SET_TMC_FIELD STEPPER=stepper_x FIELD=SGTHRS VALUE=255
   ```

   For Y, use `STEPPER=stepper_y`.
4. Home only that axis:

   ```text
   G28 X0
   ```

   For Y, use `G28 Y0`.
5. At the maximum sensitivity setting, the motor should not move or should
   stop quickly. If it continues toward the frame limit, immediately issue
   `M112`. Do not continue tuning until the DIAG wiring, pin configuration,
   and driver setup are corrected.
6. If it stops before completing the homing move, decrease `SGTHRS` in small
   steps and retry. The TMC2209's range is 0–255: 255 is most sensitive and 0
   is least sensitive. Start each attempt near the center again. Find the
   highest sensitivity that completes homing reliably and record it as
   `maximum_sensitivity`.
7. Starting from that value, reduce sensitivity in small steps and repeat the
   homing test. Find the lowest sensitivity that reaches the limit and stops
   with one gentle contact, without repeated clicking or banging. Record it as
   `minimum_sensitivity`.
8. Calculate the configured value as:

   ```text
   minimum_sensitivity
       + (maximum_sensitivity - minimum_sensitivity) / 3
   ```

   Round to the nearest integer. Repeat several homing attempts to confirm it
   is reliable, then set the resulting `driver_SGTHRS` value in the matching
   `[tmc2209 stepper_x]` or `[tmc2209 stepper_y]` section.

Allow a few seconds between attempts for the driver's stall indication to
clear. If the threshold range is very small (for example, less than five
values), homing may be unstable; reassess speed, current, wiring, or whether
sensorless homing is suitable.

## Check coordinate directions

After X and Y each home reliably, home them individually and check a small move
inward from the positive homing limits:

```text
G28 X0
G28 Y0
G91
G1 X-2 F300
G1 Y-2 F300
G90
```

Each move should move only the named coordinate, toward the interior of the
workspace. The `F300` feed rate is 5 mm/s. Watch the carriage throughout and
be ready to stop. If a move goes toward a frame limit, moves the wrong axis, or
causes the other coordinate to drift substantially, stop and check motor
direction, belt routing, axis assignment, and the provisional travel limits
before continuing. Do not use full-range moves for this check.

## Stop and investigate if

- The carriage does not stop at maximum sensitivity.
- The carriage never begins moving as sensitivity is reduced. In particular,
  if it still does not move at `SGTHRS=0`, stop tuning; there is no usable
  threshold yet.
- The carriage moves away from the intended homing limit.
- It repeatedly bangs/clicks at the limit or fails to complete homing.
- The DIAG pin state, driver status, or reported homing result is unexpected.
- Any mechanical interference, excessive motor/driver temperature, or lost
  steps occur.

Do not compensate for wiring or mechanical faults by choosing an extreme
threshold. If a homing attempt stops early or fails, Klipper may not know the
carriage's actual position; do not continue with ordinary moves until the
position has been re-established safely.

If homing returns immediately without carriage motion, check
`QUERY_ENDSTOPS` with the carriage away from the travel limit. A virtual
endstop that reports `TRIGGERED` at rest can indicate a DIAG wiring, pin
polarity, or driver configuration problem. If the endstop reports `open`, use
`STEPPER_BUZZ` to verify the motor and belt move. Also inspect
`DUMP_TMC STEPPER=stepper_x` or `DUMP_TMC STEPPER=stepper_y` and confirm the
reported `SGTHRS` matches the value being tested. Do not retry homing until
the cause is understood.

The current reported TMC dump had `stealth=1` and `stst=1` (idle/standstill).
An idle `SG_RESULT` is not a useful sensorless-homing threshold test; first
resolve any endstop that reports `TRIGGERED` while the carriage is stationary.

## Record final settings

After tuning, update the X and Y `driver_SGTHRS` values separately in
`printer.cfg` and record the motor current, homing speed, threshold,
controller/driver revision, and test result. Repeat the checks after changing
those settings or making a significant mechanical change.

See the official [Klipper TMC sensorless homing guide](https://www.klipper3d.org/TMC_Drivers.html#sensorless-homing)
for the upstream procedure and limitations.
