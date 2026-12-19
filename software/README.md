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
