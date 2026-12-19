# Python software

Version 1 software should use separate modules for:

1. Pattern generation.
2. Path processing and workspace validation.
3. Motion-controller adapters.
4. Machine and application configuration.

Pattern coordinates should use normalized coordinates where practical. Convert
normalized coordinates into machine millimeters only after applying verified
workspace dimensions and limits.

The initial controller adapter should target Klipper, but pattern generation
must remain usable with another controller adapter. Add tests for coordinate
transformations, boundaries, pattern generation, path continuity, and invalid
inputs.

## Supervised XY homing and extent walkthrough

`kinetic_sand_table.home_extents` is a standard-library Python CLI for
supervised X/Y homing and identifying operator-selected safe inward extents
through Moonraker. Run it from the repository root:

```sh
python3 -m software.kinetic_sand_table.home_extents \
  --url http://<moonraker-host>:7125
```

If Moonraker requires an API key, provide it through the environment rather
than putting it in a command or source file:

```sh
export MOONRAKER_API_KEY='<your-api-key>'
python3 -m software.kinetic_sand_table.home_extents \
  --url http://<moonraker-host>:7125
```

The CLI checks Klipper readiness, configured XY limits, and that both
sensorless endstops report open before asking for explicit operator
confirmation. It homes X and Y separately, then offers individual, confirmed
inward jogs. Defaults are 10 mm per confirmation, 300 mm/min, and a 5 mm
guard from Klipper's configured minimum. Adjust them only within the CLI's
validated limits. Review `--help` for all options. An optional `--output
<path.json>` saves a report without overwriting an existing file.

Before running:

- Complete and verify the [X/Y sensorless homing procedure](../firmware/klipper/sensorless-homing.md)
  and confirm the XY mechanics are clear and move freely.
- Keep the emergency stop accessible; supervise the machine continuously and
  stop if it moves unexpectedly or approaches an obstruction.
- Start with the magnet, ball, and sand removed. Check that the selected
  centered scan path is unobstructed.
- Do not use the CLI to establish travel beyond the configured Klipper limits.
  It does not probe hard stops, tune drivers, change configuration, home Z, or
  issue Z moves.

This is not automatic physical range measurement. Moonraker reports Klipper's
commanded coordinates, not independent carriage feedback. The operator marks
the safe inward limit while watching the mechanism. If the configured limit
guard is reached, the corresponding result is incomplete; do not increase
limits based only on this report. Review the report and verify any candidate
limits mechanically before changing firmware settings.

### Supervised TMC2209 SGTHRS tuning

Run the same CLI with `--tune-sgthrs` to guide X and Y sensorless threshold
trials instead of performing the extent scan:

```sh
python3 -m software.kinetic_sand_table.home_extents \
  --url http://<moonraker-host>:7125 \
  --tune-sgthrs \
  --output sgthrs-trials.json
```

The wizard suggests starting at 255 and reducing sensitivity in small steps.
It requires the first trial to be 255 and rejects increases or decrements
greater than 10 between trials.
For each operator-entered value, it applies `SET_TMC_FIELD` to one driver at
runtime, then asks for explicit confirmation before homing that axis only.
Watch every attempt and classify it as a gentle successful home, an early
trigger, or an unsafe/no-stop result. The unsafe/no-stop classification ends
the tuning run. If Klipper errors, the script will not restart it; resolve the
fault and manually restore Klipper before choosing to continue.

Before each trial, place the carriage near the center with the motors disabled,
ensure the positive homing path is clear, and keep the emergency stop
accessible. Remove the magnet, steel ball, and sand. Do not retry after a hard
impact, unexpected motion, lost steps, or an unexplained endstop state.

The JSON report lists the tested values and operator-marked gentle successes.
If at least two distinct values were marked successful, it calculates a
candidate using the one-third offset within that observed success range, as
described in the sensorless homing guide. This is only a starting candidate:
repeat homing at that value to verify reliable, gentle operation. Runtime
settings are not saved to `printer.cfg` and are lost after a firmware restart;
copy a verified value into the corresponding X or Y TMC2209 section yourself.
The wizard does not tune automatically or establish objective feedback about
contact force.
