# Patterns

Store portable drawing definitions and examples here. Patterns should describe
controller-independent paths; machine limits and controller commands belong in
the motion-planning and hardware-communication layers.

`klipper/` contains controller-specific G-code examples. The
[`star_100mm.gcode`](./klipper/star_100mm.gcode) example calls the configured
`START_PRINT` macro and draws a 100 mm by 100 mm star centered on the configured
XY workspace midpoint. Because Z/pen lift is disabled, it includes a lead-in
from the center to the star's top point. Confirm the configured travel is safe
before running it.
