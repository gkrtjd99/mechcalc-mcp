"""Port of ``engine/calculation-engine/src/version.js``."""

# Keep only identity required by the provider-neutral calculation facade. Run,
# trace, template, workflow, stage, and recommendation versions belong to the
# legacy orchestration boundary and are intentionally not part of this package.
from .engine.version import (
    ENGINE_NAME,
    ENGINE_VERSION,
    FORMULA_PACK_VERSION,
    UNIT_SYSTEM_VERSION,
)

__all__ = [
    "CALCULATION_ENGINE_FACADE_SCHEMA_VERSION",
    "CALCULATION_ENGINE_PACKAGE_NAME",
    "CALCULATION_ENGINE_PACKAGE_VERSION",
    "ENGINE_NAME",
    "ENGINE_VERSION",
    "FORMULA_PACK_VERSION",
    "UNIT_SYSTEM_VERSION",
]

CALCULATION_ENGINE_PACKAGE_NAME = "@fa/calculation-engine"
CALCULATION_ENGINE_PACKAGE_VERSION = "1.0.4"
CALCULATION_ENGINE_FACADE_SCHEMA_VERSION = "fa.calculation-engine.facade.v1"
