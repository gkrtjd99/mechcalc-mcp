"""Laminar constant-wall and Dittus-Boelter Nusselt numbers."""

from __future__ import annotations

from .. import numeric as num
from .confirmed_scalar import confirmation_gate
from .helpers import q, qv, register_formula


def _quantity_descriptor(kind, unit, required=True):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None,
        "required": required, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _optional_pair(inputs, first, second, kind):
    """Both of an optional pair of check inputs, or (None, None); one alone is refused."""
    given = [inputs.get(first) is not None, inputs.get(second) is not None]
    if given[0] != given[1]:
        raise num.InputRangeError(
            f"{first} and {second} go together for the range check: give "
            f"{second if given[0] else first} too, or neither."
        )
    if not given[0]:
        return None, None
    return qv(inputs, first, kind), qv(inputs, second, kind)


_CONDITIONS = (
    "The flow is single-phase in a circular tube, hydrodynamically and thermally fully "
    "developed, with the wall condition the correlation assumes."
)


def _laminar_nusselt(inputs, _context=None):
    reynolds = (
        None if inputs.get("reynoldsNumber") is None else qv(inputs, "reynoldsNumber", "ratio")
    )
    prandtl = None if inputs.get("prandtlNumber") is None else qv(inputs, "prandtlNumber", "ratio")
    if (reynolds is not None and (reynolds <= 0 or reynolds >= 2000)) or (
        prandtl is not None and prandtl <= 0
    ):
        raise num.InputRangeError(
            "Laminar flow needs a Reynolds number with 0<Re<2000 and a positive Prandtl number."
        )
    return {
        "outputs": {"nusseltNumber": q("ratio", 3.66, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "fully developed laminar constant-wall Nusselt number",
                    "expression": "Nu_D = 3.66",
                    "value": 3.66,
                    "unit": "1",
                }
            ]
        },
    }


# NASA/TM—2020-220473 p.6: constant-wall-temperature laminar tube Nu=3.66.
register_formula(
    confirmation_gate(
        {
            "id": "fluid.fully-developed-laminar-constant-wall-nusselt.v1",
            "title": "완전 발달 원형관 층류의 일정 벽온 누셀트 수",
            "titleEn": "Constant wall temperature Nusselt number for fully developed laminar flow in a circular pipe",
            "domain": "유체",
            "latex": r"Nu_D=3.66",
            "sourceIds": ["SRC-NASA-LAMINAR-CONSTANT-WALL-NU-01"],
            "summary": "Nusselt number for hydrodynamically and thermally fully developed laminar flow in a circular pipe at constant wall temperature.",
            "assumptions": [
                "Single-phase steady forced convection, with both the circular pipe flow and the thermal boundary layer fully developed. This state is not guaranteed by the Reynolds number alone.",
                "The tube wall temperature is uniform along the axis and the fluid properties are constant. Do not confuse this with the value 4.36 for a uniform heat flux wall.",
                "Axial heat conduction and viscous heating are neglected, and the user must explicitly confirm the conditions, including these.",
                "Conservatively, only 0<Re<2000 is accepted, with Pr>0. The entrance region and transition are not calculated.",
                "reynoldsNumber and prandtlNumber are optional: Nu = 3.66 does not depend on them, and when given they are only checked against the laminar range.",
            ],
            "contract": {
                "schemaVersion": "fa.calc.graph-port-contract.v1",
                "status": "complete",
                "inputGroups": [],
            },
            "inputs": {
                "reynoldsNumber": _quantity_descriptor("ratio", "1", required=False),
                "prandtlNumber": _quantity_descriptor("ratio", "1", required=False),
            },
            "outputs": {"nusseltNumber": _quantity_descriptor("ratio", "1")},
            "calculate": _laminar_nusselt,
        },
        "conditionsConfirmed",
        _CONDITIONS,
    )
)


def _dittus_boelter(inputs, _context=None):
    reynolds = qv(inputs, "reynoldsNumber", "ratio")
    prandtl = qv(inputs, "prandtlNumber", "ratio")
    length, diameter = _optional_pair(inputs, "tubeLength", "tubeInnerDiameter", "length")
    wall, bulk = _optional_pair(inputs, "wallTemperature", "meanBulkTemperature", "temperature")
    if reynolds <= 10000 or reynolds >= 120000 or prandtl <= 0.7 or prandtl >= 100:
        raise num.InputRangeError("Only 10000<Re<120000 and 0.7<Pr<100 are supported.")
    if length is not None and (length <= 0 or diameter <= 0 or num.div(length, diameter) <= 60):
        raise num.InputRangeError("Pipe length and inner diameter must be positive, with L/D>60.")
    if wall is not None and (bulk <= 0 or wall <= bulk):
        raise num.InputRangeError(
            "Fluid heating only: the wall temperature must be above the mean bulk temperature, which must be positive."
        )
    nusselt = 0.023 * num.pow(reynolds, 0.8) * num.pow(prandtl, 0.4)
    if not num.is_finite(nusselt) or nusselt <= 0:
        raise num.InputRangeError("The Nusselt number is not a finite positive number.")
    return {
        "outputs": {"nusseltNumber": q("ratio", nusselt, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "Dittus–Boelter heating Nusselt number",
                    "expression": "Nu_D = 0.023 Re_D^0.8 Pr^0.4",
                    "value": nusselt,
                    "unit": "1",
                }
            ]
        },
    }


# NASA/TM—2020-220473 p.6 and ANL/EES-TM-214 p.97 Table 6.1,
# narrow fully-developed Dittus-Boelter heating correlation.
register_formula(
    confirmation_gate(
        {
            "id": "fluid.dittus-boelter-heating-nusselt.v1",
            "title": "원형관 난류 가열 Dittus–Boelter 누셀트 수",
            "titleEn": "Dittus–Boelter Nusselt number for turbulent heating in a circular pipe",
            "domain": "유체",
            "latex": r"Nu_D=0.023Re_D^{0.8}Pr^{0.4}",
            "sourceIds": ["SRC-NASA-DITTUS-BOELTER-01", "SRC-ARGONNE-DITTUS-BOELTER-01"],
            "summary": "A limited empirical correlation for fluid heating in fully developed turbulent flow in a circular pipe.",
            "assumptions": [
                "The user must confirm single-phase steady forced convection in a smooth straight circular pipe under hydrodynamically and thermally developed turbulent conditions.",
                "Only the exponent 0.4 for fluid heating is supported, and the representative wall temperature must be higher than the mean bulk fluid temperature. Not applicable to fluid cooling.",
                "Re and Pr are calculated from the inner diameter and the fluid properties at the mean bulk temperature. Large property variations or phase change are not assessed with this equation.",
                "Strictly applies the ranges 10000<Re<120000, 0.7<Pr<100 and L/D>60 from Argonne Table 6.1. This is an empirical approximation, and the numeric conditions alone do not guarantee that the flow is actually fully developed.",
                "tubeLength with tubeInnerDiameter, and wallTemperature with meanBulkTemperature, are optional pairs used only to check L/D>60 and that the fluid is being heated; Nu does not depend on them. Without a pair that check is not made, and the result assumes L/D>60 and a wall hotter than the fluid.",
            ],
            "contract": {
                "schemaVersion": "fa.calc.graph-port-contract.v1",
                "status": "complete",
                "inputGroups": [],
            },
            "inputs": {
                "reynoldsNumber": _quantity_descriptor("ratio", "1"),
                "prandtlNumber": _quantity_descriptor("ratio", "1"),
                "tubeLength": _quantity_descriptor("length", "m", required=False),
                "tubeInnerDiameter": _quantity_descriptor("length", "m", required=False),
                "wallTemperature": _quantity_descriptor("temperature", "K", required=False),
                "meanBulkTemperature": _quantity_descriptor("temperature", "K", required=False),
            },
            "outputs": {"nusseltNumber": _quantity_descriptor("ratio", "1")},
            "calculate": _dittus_boelter,
        },
        "conditionsConfirmed",
        _CONDITIONS,
    )
)
