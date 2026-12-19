# Fusion 360 automation

No Fusion 360 automation script or CAD model has been generated yet.

The intended parameter source is `cad/parameters/corexy.json`. Future scripts
should be modular, read this file, validate required values and units, and
create/update named Fusion user parameters before constructing geometry.
Unknown or incomplete required inputs must stop generation with an explicit
error rather than silently substituting dimensions.

Keep generated/interchange files in `cad/models/` and document the Fusion 360
version and any manual steps needed to reproduce an export.
