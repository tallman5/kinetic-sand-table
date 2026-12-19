# Firmware

Firmware configuration for the kinetic sand table will live here. Klipper is
the initial V1 motion-control platform, but software architecture and pattern
generation should remain independent of it.

`klipper/printer.cfg` is the preserved baseline Voron 2.4 R2 configuration
that has been modified only enough to start. At the time of its recording,
only the A and B motors and controller fan were physically wired. Z hardware,
unused heaters/sensors, endstops, extruder, bed, and other printer
functionality had been stripped away or were not connected.

Treat this file as a starting snapshot, not validated V1 machine firmware.
Before use or modification, verify serial identifiers, board revision, pin
assignments, driver settings, motor orientation, homing behavior, travel
limits, and emergency-stop capability.
