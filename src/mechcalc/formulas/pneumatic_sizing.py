"""Cylinder bore from the force the job needs: the step before the force, area and air formulas
of the pneumatic family, which all start from a bore that is already chosen."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_pneumatic_sizing import RECORDS
from .design_common import (
    choice,
    contract,
    out,
    quantity,
    read,
    read_choice,
    result,
    shown,
    step,
    text_output,
)
from .helpers import pressure_qv, register_formula

GRAVITY = 9.80665  # m/s², standard gravity, for a load given as a mass

# Standard bores in mm with the rod of the same standard: ISO 6432 (8 to 25) and ISO 15552
# (32 to 320).
STANDARD_BORES: tuple[tuple[float, float], ...] = (
    (8, 4), (10, 4), (12, 6), (16, 6), (20, 8), (25, 10), (32, 12), (40, 16), (50, 20),
    (63, 20), (80, 25), (100, 25), (125, 32), (160, 40), (200, 40), (250, 50), (320, 63),
)  # fmt: skip

# Load factor η (cylinder force used / theoretical force) by purpose, from the SMC selection
# guide.
LOAD_FACTORS = {"static": 0.7, "guided-horizontal": 1.0, "moving-load": 0.5}
DEFAULT_OPERATION = "moving-load"


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _force(inputs: dict[str, Any]) -> tuple[float, str]:
    given = [name for name in ("requiredForce", "loadMass") if inputs.get(name) is not None]
    if len(given) != 1:
        raise num.InputRangeError("Give requiredForce or loadMass (taken as m·g), one of them.")
    if given == ["requiredForce"]:
        return read(inputs, "requiredForce", "force"), "F"
    return read(inputs, "loadMass", "mass") * GRAVITY, "F = m·g"


def _load_factor(inputs: dict[str, Any]) -> tuple[float, str]:
    if inputs.get("loadFactor") is not None:
        if inputs.get("operation") is not None:
            raise num.InputRangeError("Give loadFactor or operation, not both.")
        value = read(inputs, "loadFactor", "ratio")
        if value > 1:
            raise num.InputRangeError("loadFactor must be above 0 and at most 1.")
        return value, "given"
    operation = (
        DEFAULT_OPERATION
        if inputs.get("operation") is None
        else read_choice(inputs, "operation", list(LOAD_FACTORS))
    )
    return LOAD_FACTORS[operation], operation


def _candidate_check(
    inputs: dict[str, Any],
    direction: str,
    rod: float | None,
    pressure: float,
    force: float,
    factor: float,
) -> tuple[dict[str, Any], list[dict[str, Any]], str] | None:
    """'Is bore X enough?': the theoretical force of candidateBoreDiameter, the load ratio
    F/F_th it would run at and whether that is within the load factor. None without one."""
    if inputs.get("candidateBoreDiameter") is None:
        if inputs.get("candidateRodDiameter") is not None:
            raise num.InputRangeError("candidateRodDiameter goes with candidateBoreDiameter.")
        return None
    bore = read(inputs, "candidateBoreDiameter", "length")
    if direction == "extend":
        if inputs.get("candidateRodDiameter") is not None:
            raise num.InputRangeError("candidateRodDiameter is used only with direction 'retract'.")
        area = math.pi / 4 * bore**2
    else:
        if inputs.get("candidateRodDiameter") is not None:
            cand_rod = read(inputs, "candidateRodDiameter", "length")
        elif rod is not None:
            cand_rod = rod
        else:
            standard = dict(STANDARD_BORES).get(round(bore * 1000, 6))
            if standard is None:
                raise num.InputRangeError(
                    "Retracting needs the rod of the candidate bore: give candidateRodDiameter "
                    "(or rodDiameter); a standard rod is known only for the standard bores."
                )
            cand_rod = standard / 1000
        if cand_rod >= bore:
            raise num.InputRangeError("The candidate rod must be smaller than the candidate bore.")
        area = math.pi / 4 * (bore**2 - cand_rod**2)
    theoretical = pressure * area
    ratio = force / theoretical
    verdict = "sufficient" if ratio <= factor * (1 + 1e-9) else "insufficient"
    outputs = {
        "candidateTheoreticalForce": out("force", theoretical, "N"),
        "candidateLoadRatio": out("ratio", ratio, "1"),
        "candidateVerdict": text_value(verdict),
    }
    steps = [
        step(
            "candidateTheoreticalForce",
            "F_th = p·A_eff (candidate bore)",
            "force",
            theoretical,
            "N",
        ),
        step("candidateLoadRatio", "F/F_th, sufficient when ≤ η", "ratio", ratio, "1"),
    ]
    trace = (
        f"candidate bore {shown('length', bore, 'mm')}: F_th = {shown('force', theoretical, 'N')},"
        f" F/F_th = {ratio:.3g} vs η {factor:g}: {verdict}"
    )
    return outputs, steps, trace


def _bore_from_force(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    force, force_note = _force(inputs)
    pressure = pressure_qv(inputs, "gaugePressure", "gauge")
    if pressure <= 0:
        raise num.InputRangeError("gaugePressure must be above 0 (gauge).")
    factor, factor_note = _load_factor(inputs)
    direction = (
        "extend"
        if inputs.get("direction") is None
        else read_choice(inputs, "direction", ["extend", "retract"])
    )
    rod = None if inputs.get("rodDiameter") is None else read(inputs, "rodDiameter", "length")
    if rod is not None and direction == "extend":
        raise num.InputRangeError("rodDiameter is used only with direction 'retract'.")

    area = force / (pressure * factor)
    steps = [
        step("requiredForce", force_note, "force", force, "N"),
        step("loadFactor", f"η ({factor_note})", "ratio", factor, "1"),
        step("requiredArea", "A = F/(p·η)", "area", area, "mm²"),
    ]
    outputs: dict[str, Any] = {
        "requiredForce": out("force", force, "N"),
        "loadFactorUsed": out("ratio", factor, "1"),
        "requiredArea": out("area", area, "mm²"),
    }
    # The least bore: the piston face for extending, the annulus around a given rod for
    # retracting. Without a rod the retracting bore is found in the table below only.
    if direction == "extend" or rod is not None:
        minimum = math.sqrt(4 * area / math.pi + (rod or 0) ** 2)
        outputs["minimumBoreDiameter"] = out("length", minimum, "mm")
        formula = "D = √(4A/π)" if rod is None else "D = √(4A/π + d²)"
        steps.append(step("minimumBoreDiameter", formula, "length", minimum, "mm"))

    def effective(bore_mm: float, rod_mm: float) -> float:
        bore, rod_m = bore_mm / 1000, rod_mm / 1000
        if direction == "extend":
            return math.pi / 4 * bore**2
        return math.pi / 4 * (bore**2 - (rod if rod is not None else rod_m) ** 2)

    chosen = next(
        ((b, r) for b, r in STANDARD_BORES if effective(b, r) > 0 and effective(b, r) >= area),
        None,
    )
    parts = [
        f"A = {shown('force', force, 'N')}/({shown('pressure', pressure, 'MPa')} × {factor:g})"
        f" = {shown('area', area, 'mm²')}"
    ]
    candidate = _candidate_check(inputs, direction, rod, pressure, force, factor)
    if candidate is not None:
        outputs |= candidate[0]
        steps += candidate[1]
        parts.append(candidate[2])
    if chosen is None:
        if candidate is not None:
            return result(outputs, steps, "; ".join(parts))
        raise num.InputRangeError(
            "The force needs a bore above 320 mm at this pressure and load factor: use a "
            "higher pressure, several cylinders or a hydraulic cylinder."
        )
    bore_mm, rod_mm = chosen
    used_rod = rod if rod is not None else rod_mm / 1000
    available = effective(bore_mm, rod_mm)
    theoretical = pressure * available
    outputs["standardBoreDiameter"] = out("length", bore_mm / 1000, "mm")
    if direction == "retract":
        outputs["rodDiameterUsed"] = out("length", used_rod, "mm")
    outputs["theoreticalForceAtStandardBore"] = out("force", theoretical, "N")
    outputs["loadRatioAtStandardBore"] = out("ratio", force / theoretical, "1")
    steps += [
        step(
            "standardBoreDiameter",
            "smallest standard bore with A_eff ≥ A",
            "length",
            bore_mm / 1000,
            "mm",
        ),  # fmt: skip
        step("theoreticalForceAtStandardBore", "F_th = p·A_eff", "force", theoretical, "N"),
        step("loadRatioAtStandardBore", "F/F_th", "ratio", force / theoretical, "1"),
    ]
    parts.append(
        f"bore {bore_mm:g} mm: F_th = {shown('force', theoretical, 'N')}, "
        f"F/F_th = {force / theoretical:.3g}"
    )
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "pneumatic.bore-from-force.v1",
        "keywords": [
            "실린더 선정",
            "실린더 사이즈",
            "실린더 내경",
            "보어 선정",
            "튜브 내경",
            "부하율",
            "cylinder sizing",
            "cylinder selection",
            "bore size",
            "bore selection",
            "load factor",
            "load ratio",
        ],
        "title": "공압 실린더 내경 선정 (A = F/(p·η))",
        "titleEn": "Pneumatic cylinder bore from the required force",
        "domain": "공압",
        "summary": "The cylinder bore a job needs: the piston area that gives the required force at the working gauge pressure with a load factor, A = F/(p·η), the least bore from that area, and the smallest standard bore that has it, with its theoretical force and the load ratio it runs at. Extending uses the piston face, retracting the annulus around the rod.",
        "latex": r"A=\frac{F}{p\,\eta},\quad D_{\min}=\sqrt{\frac{4A}{\pi}+d^2}",
        "sourceIds": _source_ids("pneumatic.bore-from-force.v1"),
        "assumptions": [
            "Give requiredForce, or loadMass for a load whose weight the cylinder must carry; loadMass is taken as F = m·g with g = 9.80665 m/s². For a load moved horizontally on a guide this is the conservative allowance of the SMC guide, not the friction force.",
            "The load factor η is the share of the theoretical force the job may use: give loadFactor, or operation for the values of the SMC guide: static (clamping, slow pressing) 0.7, guided-horizontal (load moved horizontally on a guide) 1, moving-load (load moved vertically or horizontally) 0.5. Without either, moving-load (0.5) is used. For high speeds the guide asks for less, 0.4 or below.",
            "gaugePressure is the pressure at the cylinder, gauge; the SMC guide sets the regulator at about 85 % of the supply pressure.",
            "direction 'extend' (default) uses the full piston area; 'retract' uses the annulus around the rod: with rodDiameter given, that rod for every bore; without it, the rod of each standard bore (ISO 6432 up to 25 mm, ISO 15552 from 32 mm). A load that the cylinder both pushes and pulls the same way should be sized for retract.",
            "Standard bores 8, 10, 12, 16, 20, 25 (ISO 6432) and 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 320 mm (ISO 15552). A catalog's series may have other bores or rods; check the result against it.",
            "Force only: cushioning at the stroke end, lateral load on the rod, rod buckling and the air flow for the speed are checked separately (pneumatic.kinetic-energy, pneumatic.rod-buckling, pneumatic.air-consumption).",
            "To check a bore already in mind, give candidateBoreDiameter: its theoretical force p·A_eff, the load ratio F/F_th it would run at and candidateVerdict 'sufficient' when that ratio is at most the load factor η, otherwise 'insufficient', are reported beside the standard bore. Retracting uses candidateRodDiameter, else rodDiameter, else the standard rod of that bore.",
        ],
        "contract": contract(),
        "inputs": {
            "requiredForce": quantity("force", "N", required=False),
            "loadMass": quantity("mass", "kg", required=False),
            "gaugePressure": {**quantity("pressure", "Pa"), "pressureReference": "gauge"},
            "loadFactor": quantity("ratio", "1", required=False),
            "operation": choice(list(LOAD_FACTORS), required=False),
            "direction": choice(["extend", "retract"], required=False),
            "rodDiameter": quantity("length", "m", required=False),
            "candidateBoreDiameter": quantity("length", "m", required=False),
            "candidateRodDiameter": quantity("length", "m", required=False),
        },
        "outputs": {
            "requiredForce": quantity("force", "N"),
            "loadFactorUsed": quantity("ratio", "1"),
            "requiredArea": quantity("area", "m²"),
            "minimumBoreDiameter": quantity("length", "m", required=False),
            "standardBoreDiameter": quantity("length", "m", required=False),
            "rodDiameterUsed": quantity("length", "m", required=False),
            "theoreticalForceAtStandardBore": quantity("force", "N", required=False),
            "loadRatioAtStandardBore": quantity("ratio", "1", required=False),
            "candidateTheoreticalForce": quantity("force", "N", required=False),
            "candidateLoadRatio": quantity("ratio", "1", required=False),
            "candidateVerdict": {**text_output(), "required": False},
        },
        "calculate": _bore_from_force,
    }
)
