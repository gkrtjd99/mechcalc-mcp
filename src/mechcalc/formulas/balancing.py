"""Centrifugal force of a rotating mass, and the single-plane counterbalance of several masses
(static balance), as in Machinery's Handbook."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..verification_balancing import RECORDS
from .design_common import contract, out, quantity, read, result, shown, step
from .helpers import register_formula

MAX_MASSES = 6


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


# --- mechanics.centrifugal-force.v1 ----------------------------------------------------------


def _centrifugal(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    mass = read(inputs, "mass", "mass")
    radius = read(inputs, "radius", "length")
    given = [n for n in ("rotationSpeed", "tangentialSpeed") if inputs.get(n) is not None]
    if len(given) != 1:
        raise num.InputRangeError(
            "Give rotationSpeed (rpm) or tangentialSpeed (rim speed), one of them."
        )
    if given == ["rotationSpeed"]:
        omega = read(inputs, "rotationSpeed", "angularSpeed")
        speed = omega * radius
    else:
        speed = read(inputs, "tangentialSpeed", "speed")
        omega = speed / radius
    force = mass * radius * omega**2
    outputs = {
        "centrifugalForce": out("force", force, "N"),
        "rotationSpeed": out("angularSpeed", omega, "rpm"),
        "tangentialSpeed": out("speed", speed, "m/s"),
    }
    steps = [
        step(
            "rotationSpeed",
            "ω = v/R" if given == ["tangentialSpeed"] else "ω",
            "angularSpeed",
            omega,
            "rpm",
        ),
        step("tangentialSpeed", "v = ω·R", "speed", speed, "m/s"),
        step("centrifugalForce", "F = M·R·ω² = M·v²/R", "force", force, "N"),
    ]
    trace = (
        f"F = {shown('mass', mass, 'kg')} × {shown('length', radius, 'm')} × "
        f"({omega:.6g} rad/s)² = {shown('force', force, 'N')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "mechanics.centrifugal-force.v1",
        "keywords": [
            "원심력",
            "회전 질량",
            "편심 질량",
            "플라이휠 림",
            "풀리 림",
            "회전체",
            "centrifugal force",
            "rotating mass",
            "rim force",
            "eccentric mass",
            "mrω²",
        ],
        "title": "회전 질량의 원심력 (F = M·R·ω²)",
        "titleEn": "Centrifugal force of a rotating mass (F = M·R·ω²)",
        "domain": "공통 역학",
        "summary": "Centrifugal force of a mass turning on a radius about a fixed axis, F = M·R·ω² = M·v²/R, from the rotation speed or the tangential (rim) speed; with n in rpm F = 0.010966·M·R·n² (N, kg, m).",
        "latex": r"F=M R\omega^2=\frac{M v^2}{R}=\frac{\pi^2}{900}M R n^2",
        "sourceIds": _source_ids("mechanics.centrifugal-force.v1"),
        "assumptions": [
            "radius is the distance from the axis to the centre of mass (the mean rim radius for a thin rim). Give rotationSpeed or tangentialSpeed at that radius.",
            "A weight in pounds gives the force in pounds-force when entered as a mass in lb.",
        ],
        "contract": contract(),
        "inputs": {
            "mass": quantity("mass", "kg"),
            "radius": quantity("length", "m"),
            "rotationSpeed": quantity("angularSpeed", "rad/s", required=False),
            "tangentialSpeed": quantity("speed", "m/s", required=False),
        },
        "outputs": {
            "centrifugalForce": quantity("force", "N"),
            "rotationSpeed": quantity("angularSpeed", "rad/s"),
            "tangentialSpeed": quantity("speed", "m/s"),
        },
        "calculate": _centrifugal,
    }
)


# --- mechanics.static-unbalance.v1 -------------------------------------------------------------


def _unbalance(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    masses = []
    for i in range(1, MAX_MASSES + 1):
        names = (f"mass{i}", f"radius{i}", f"angle{i}")
        present = [n for n in names if inputs.get(n) is not None]
        if not present:
            continue
        if len(present) != 3:
            raise num.InputRangeError(f"Mass {i} needs mass{i}, radius{i} and angle{i}.")
        masses.append(
            (
                i,
                read(inputs, f"mass{i}", "mass"),
                read(inputs, f"radius{i}", "length", minimum="non-negative"),
                read(inputs, f"angle{i}", "angle", minimum="any"),
            )
        )
    if [m[0] for m in masses] != list(range(1, len(masses) + 1)) or not masses:
        raise num.InputRangeError(
            f"Fill mass1 and onward in order, without gaps (1 to {MAX_MASSES})."
        )
    sum_x = sum(m * r * math.cos(a) for _, m, r, a in masses)
    sum_y = sum(m * r * math.sin(a) for _, m, r, a in masses)
    unbalance = math.hypot(sum_x, sum_y)  # kg·m
    given = [n for n in ("correctionRadius", "correctionMass") if inputs.get(n) is not None]
    if len(given) != 1:
        raise num.InputRangeError(
            "Give correctionRadius (for the counterweight mass) or correctionMass (for its radius), one of them."
        )
    angle = math.atan2(-sum_y, -sum_x) % (2 * math.pi)
    heavy = math.atan2(sum_y, sum_x) % (2 * math.pi)
    outputs: dict[str, Any] = {
        "correctionAngle": out("angle", angle, "deg"),
        "unbalanceAngle": out("angle", heavy, "deg"),
    }
    steps = [
        {"label": "sumMrCos", "expression": "ΣM·r·cos θ", "value": sum_x, "unit": "kg·m"},
        {"label": "sumMrSin", "expression": "ΣM·r·sin θ", "value": sum_y, "unit": "kg·m"},
        {
            "label": "unbalance",
            "expression": "U = √[(ΣM·r·cos θ)² + (ΣM·r·sin θ)²]",
            "value": unbalance,
            "unit": "kg·m",
        },
        step("correctionAngle", "θB = atan2(−ΣM·r·sin θ, −ΣM·r·cos θ)", "angle", angle, "deg"),
    ]
    if unbalance <= 1e-12 * sum(m * r for _, m, r, _a in masses):
        raise num.InputRangeError("The masses are already in balance (zero resultant M·r).")
    if given == ["correctionRadius"]:
        radius = read(inputs, "correctionRadius", "length")
        mass = unbalance / radius
        outputs["correctionMass"] = out("mass", mass, "kg")
        steps.append(
            step("correctionMass", "MB = √[(ΣMr cos θ)² + (ΣMr sin θ)²]/rB", "mass", mass, "kg")
        )
        trace = f"MB = {unbalance:.6g} kg·m / {shown('length', radius, 'm')} = {shown('mass', mass, 'kg')}"
    else:
        mass = read(inputs, "correctionMass", "mass")
        radius = unbalance / mass
        outputs["correctionRadius"] = out("length", radius, "mm")
        steps.append(
            step(
                "correctionRadius", "rB = √[(ΣMr cos θ)² + (ΣMr sin θ)²]/MB", "length", radius, "mm"
            )
        )
        trace = f"rB = {unbalance:.6g} kg·m / {shown('mass', mass, 'kg')} = {shown('length', radius, 'mm')}"
    trace += f", θB = {math.degrees(angle):.6g}°"
    if inputs.get("rotationSpeed") is not None:
        omega = read(inputs, "rotationSpeed", "angularSpeed")
        force = unbalance * omega**2
        outputs["unbalanceForce"] = out("force", force, "N")
        steps.append(step("unbalanceForce", "F = U·ω² (before correction)", "force", force, "N"))
    if inputs.get("rotorMass") is not None:
        offset = unbalance / read(inputs, "rotorMass", "mass")
        outputs["centreOfMassOffset"] = out("length", offset, "µm")
        steps.append(step("centreOfMassOffset", "e = U/M_rotor", "length", offset, "µm"))
    return result(outputs, steps, trace)


def _unbalance_inputs() -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for i in range(1, MAX_MASSES + 1):
        fields[f"mass{i}"] = quantity("mass", "kg", required=i == 1)
        fields[f"radius{i}"] = quantity("length", "m", required=i == 1)
        fields[f"angle{i}"] = quantity("angle", "rad", required=i == 1)
    fields["correctionRadius"] = quantity("length", "m", required=False)
    fields["correctionMass"] = quantity("mass", "kg", required=False)
    fields["rotationSpeed"] = quantity("angularSpeed", "rad/s", required=False)
    fields["rotorMass"] = quantity("mass", "kg", required=False)
    return fields


register_formula(
    {
        "id": "mechanics.static-unbalance.v1",
        "keywords": [
            "불평형",
            "언밸런스",
            "정적 밸런싱",
            "단면 밸런싱",
            "평형추",
            "밸런스 웨이트",
            "균형추",
            "편심",
            "회전체 밸런싱",
            "unbalance",
            "imbalance",
            "static balance",
            "single-plane balancing",
            "counterweight",
            "balance weight",
            "counterbalance",
        ],
        "title": "단일 평면 불평형과 평형추 (정적 밸런싱)",
        "titleEn": "Single-plane unbalance and counterweight (static balancing)",
        "domain": "공통 역학",
        "summary": "Counterweight that balances up to six masses rotating in one plane: the resultant unbalance √[(ΣM·r·cos θ)² + (ΣM·r·sin θ)²], the counterweight mass for a chosen radius (or the radius for a chosen mass) and its angle θB = atan2(−ΣM·r·sin θ, −ΣM·r·cos θ); with the speed, the unbalance force U·ω², and with the rotor mass, the offset of its centre of mass.",
        "latex": r"M_B r_B=\sqrt{\left(\sum M r\cos\theta\right)^2+\left(\sum M r\sin\theta\right)^2},\quad \tan\theta_B=\frac{-\sum M r\sin\theta}{-\sum M r\cos\theta}",
        "sourceIds": _source_ids("mechanics.static-unbalance.v1"),
        "assumptions": [
            "Each mass<i> at radius<i> (axis to its centre of mass) and angle<i> from a common reference, all in one plane of rotation. Fill masses from 1 upward.",
            "Give correctionRadius for the counterweight mass, or correctionMass for its radius; correctionAngle is measured from the same reference (0 to 360°). unbalanceAngle is the direction of the heavy spot, opposite the counterweight.",
            "Masses in several planes along the shaft need two-plane (dynamic) balancing; this balances the static (single-plane) part only.",
        ],
        "contract": contract(),
        "inputs": _unbalance_inputs(),
        "outputs": {
            "correctionAngle": quantity("angle", "rad"),
            "unbalanceAngle": quantity("angle", "rad"),
            "correctionMass": quantity("mass", "kg", required=False),
            "correctionRadius": quantity("length", "m", required=False),
            "unbalanceForce": quantity("force", "N", required=False),
            "centreOfMassOffset": quantity("length", "m", required=False),
        },
        "calculate": _unbalance,
    }
)
