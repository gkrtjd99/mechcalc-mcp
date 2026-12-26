"""Port of ``formulas/index.js``: importing this module registers every built-in formula."""

# isort: skip_file
# The import order is the JavaScript registration order; keep it.
from __future__ import annotations

from . import (  # noqa: F401 - imported for their registration side effects
    motion,
    mechanics,
    ballscrew,
    transmission,
    servo,
    servo_curve,
    bearing,
    pneumatic,
    vacuum,
    structure,
    optics,
    electrical,
    misc,
    inverse,
    common_geometry,
    common_fluid,
    common_mechanics,
    common_fasteners,
    common_pressure,
    handbook_heat,
    handbook_force,
    motorizer_inertia,
    handbook_limits,
    handbook_angular_timing,
    handbook_linear_friction,
    motorizer_angular_segment,
    motorizer_shape_mass,
    handbook_nusselt,
    handbook_fastener_count,
    handbook_asme_pressure,
    handbook_asme_hemispherical_thickness,
    handbook_restriction_flow,
    handbook_rotary_acceleration,
    motorizer_affinity,
    motorizer_linear_segment,
)
