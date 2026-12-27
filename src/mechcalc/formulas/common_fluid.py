"""Common fluid formulas (port of ``formulas/common-fluid.js``)."""

from __future__ import annotations

from typing import Any

from .. import numeric as num
from ..registry import register_formula
from .helpers import pressure_qv, q, qv

_s = num.number_text


def quantity_descriptor(
    kind: str, unit: str, pressure_reference: str | None = None
) -> dict[str, Any]:
    return {
        "type": "quantity",
        "kind": kind,
        "unit": unit,
        "pressureReference": pressure_reference,
        "required": True,
        "nullable": False,
        "when": None,
        "default": None,
        "allowedValues": None,
        "numericDomain": "finite",
        "shape": None,
        "items": None,
    }


def _contract() -> dict[str, Any]:
    return {
        "schemaVersion": "fa.calc.graph-port-contract.v1",
        "status": "complete",
        "inputGroups": [],
    }


def _all_finite(*values: float) -> bool:
    return all(num.is_finite(value) for value in values)


def reject_standard_flow_alias(flow_input: Any) -> None:
    token = flow_input.get("submittedUnitToken") if isinstance(flow_input, dict) else None
    unit_token = token.strip().lower() if isinstance(token, str) else ""
    # Existing unit aliases can normalize Nl/min to L/min for kind=flow;
    # reference conditions are unknown, so these are not actual volume flow.
    if unit_token in ("nl/min", "nlpm"):
        raise num.InputTypeError("기준 체적유량은 실제 유량으로 변환한 뒤 입력해야 합니다.")


# --- fluid.hydraulic-diameter-reynolds-kinematic.v1 --------------------------------------


def _hydraulic_diameter_reynolds_kinematic(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    speed = qv(inputs, "meanSpeed", "speed")
    diameter = qv(inputs, "hydraulicDiameter", "length")
    viscosity = qv(inputs, "kinematicViscosity", "kinematicViscosity")
    if not _all_finite(speed, diameter, viscosity) or speed < 0 or diameter <= 0 or viscosity <= 0:
        raise num.InputRangeError("속도는 0 이상, 수력직경과 동점도는 양수인 유한한 수여야 합니다.")
    reynolds = speed * diameter / viscosity
    if not num.is_finite(reynolds) or (speed > 0 and reynolds == 0):
        raise num.InputRangeError("Reynolds 수를 표현할 수 없습니다.")
    return {
        "outputs": {"reynoldsNumber": q("ratio", reynolds, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "hydraulic-diameter Reynolds number",
                    "expression": "Re = v D_h / ν",
                    "value": reynolds,
                    "unit": "1",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.hydraulic-diameter-reynolds-kinematic.v1",
        "title": "수력직경과 동점도를 이용한 Reynolds 수",
        "titleEn": "Reynolds number from hydraulic diameter and kinematic viscosity",
        "domain": "유체",
        "latex": r"Re=\frac{vD_h}{\nu},\quad D_h=4A/P_{\mathrm{wet}}",
        "sourceIds": ["SRC-NASA-REYNOLDS-01", "SRC-NASA-HYDRAULIC-DIAMETER-01"],
        "assumptions": [
            "평균속도와 수력직경, 같은 유체 상태의 동점도를 입력합니다. 원형관 내경은 수력직경과 같습니다.",
            "비원형 유로에서 이 Reynolds 수를 다른 상관식에 사용할 때 그 상관식의 적용 범위를 별도로 확인합니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "meanSpeed": quantity_descriptor("speed", "m/s"),
            "hydraulicDiameter": quantity_descriptor("length", "m"),
            "kinematicViscosity": quantity_descriptor("kinematicViscosity", "m²/s"),
        },  # noqa: E501
        "outputs": {"reynoldsNumber": quantity_descriptor("ratio", "1")},
        "calculate": _hydraulic_diameter_reynolds_kinematic,
    }
)


# --- fluid.pure-substance-saturated-vapor-fraction.v1 ------------------------------------


def _pure_substance_saturated_vapor_fraction(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    vapor = pressure_qv(inputs, "saturationVaporPressure", "absolute")
    total = pressure_qv(inputs, "totalPressure", "absolute")
    if not _all_finite(vapor, total) or vapor < 0 or total <= 0 or vapor > total:
        raise num.InputRangeError(
            "절대 포화증기압은 0 이상 전체 절대압 이하이며 전체 절대압은 양수여야 합니다."
        )
    fraction = vapor / total
    if not num.is_finite(fraction) or (vapor > 0 and fraction == 0):
        raise num.InputRangeError("포화 증기 분율을 표현할 수 없습니다.")
    return {
        "outputs": {"saturatedVolumeFraction": q("ratio", fraction, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "equilibrium saturated vapor volume fraction",
                    "expression": "y_sat = p_sat / P",
                    "value": fraction,
                    "unit": "1",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.pure-substance-saturated-vapor-fraction.v1",
        "title": "순수 물질의 평형 포화 증기 부피분율",
        "titleEn": "Equilibrium saturated vapor volume fraction of a pure substance",
        "domain": "유체",
        "latex": r"y_{\mathrm{sat}}=p_{\mathrm{sat}}/P",
        "sourceIds": ["SRC-CDC-SATURATED-VAPOR-01"],
        "assumptions": [
            "순수 물질의 증기와 액체가 같은 온도에서 평형이고 기체 혼합물을 이상기체로 근사합니다.",
            "입력 포화 증기압과 전체 압력은 같은 상태의 절대압입니다. 결과 0–1은 부피분율이며 100을 곱하면 부피 퍼센트입니다.",
            "포화 분율은 실제 측정 농도, 노출량, 가연한계 또는 안전 판정이 아닙니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "saturationVaporPressure": quantity_descriptor("pressure", "Pa", "absolute"),
            "totalPressure": quantity_descriptor("pressure", "Pa", "absolute"),
        },  # noqa: E501
        "outputs": {"saturatedVolumeFraction": quantity_descriptor("ratio", "1")},
        "calculate": _pure_substance_saturated_vapor_fraction,
    }
)


# --- fluid.laminar-circular-pipe-darcy-factor.v1 -----------------------------------------
# NASA NTRS 19660025317: Darcy friction factor for fully developed laminar
# circular-pipe flow. This is not the Fanning factor.


def _laminar_circular_pipe_darcy_factor(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    reynolds = qv(inputs, "reynoldsNumber", "ratio")
    if not num.is_finite(reynolds) or reynolds <= 0 or reynolds >= 2300:
        raise num.InputRangeError("관 내경 기준 Reynolds 수는 0보다 크고 2300보다 작아야 합니다.")
    factor = 64 / reynolds
    if not num.is_finite(factor) or factor <= 0:
        raise num.InputRangeError("Darcy 마찰계수를 표현할 수 없습니다.")
    return {
        "outputs": {"darcyFrictionFactor": q("ratio", factor, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "laminar Darcy friction factor",
                    "expression": "f_D = 64 / Re_D",
                    "value": factor,
                    "unit": "1",
                }
            ]
        },  # noqa: E501
    }


register_formula(
    {
        "id": "fluid.laminar-circular-pipe-darcy-factor.v1",
        "title": "원형관 층류 Darcy 마찰계수",
        "titleEn": "Darcy friction factor for laminar flow in a circular pipe",
        "domain": "유체",
        "latex": r"f_D=\frac{64}{Re_D}",
        "sourceIds": ["SRC-NASA-LAMINAR-DARCY-01"],
        "assumptions": [
            "단상 정상 완전발달 원형관 층류에서 관 내경 기준 Reynolds 수를 사용합니다.",
            "결과는 Darcy 마찰계수이며 Fanning 마찰계수가 아닙니다.",
            "0 < Re < 2300 범위만 허용합니다. 천이·난류와 국부 손실은 계산하지 않습니다.",
        ],
        "contract": _contract(),
        "inputs": {"reynoldsNumber": quantity_descriptor("ratio", "1")},
        "outputs": {"darcyFrictionFactor": quantity_descriptor("ratio", "1")},
        "calculate": _laminar_circular_pipe_darcy_factor,
    }
)


# --- fluid.laminar-circular-pipe-thermal-entry-length.v1 ---------------------------------
# NASA NTRS 20170005169: a laminar thermal-entry-length estimate, not a
# guarantee that the thermal profile is fully developed at the result.


def _laminar_circular_pipe_thermal_entry_length(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    reynolds = qv(inputs, "reynoldsNumber", "ratio")
    prandtl = qv(inputs, "prandtlNumber", "ratio")
    diameter = qv(inputs, "innerDiameter", "length")
    if (
        not _all_finite(reynolds, prandtl, diameter)
        or reynolds <= 0
        or reynolds > 2300
        or prandtl <= 0
        or diameter <= 0
    ):
        raise num.InputRangeError(
            "Re는 0보다 크고 2300 이하여야 하며 Pr와 내경은 0보다 큰 유한한 수여야 합니다."
        )
    length = 0.05 * reynolds * prandtl * diameter
    if not num.is_finite(length) or length <= 0:
        raise num.InputRangeError("열적 입구 길이를 표현할 수 없습니다.")
    return {
        "outputs": {"thermalEntryLength": q("length", length, "m")},
        "calculation": {
            "steps": [
                {
                    "label": "laminar thermal entry length",
                    "expression": "L_t ≈ 0.05 Re_D Pr D",
                    "value": length,
                    "unit": "m",
                }
            ]
        },  # noqa: E501
    }


register_formula(
    {
        "id": "fluid.laminar-circular-pipe-thermal-entry-length.v1",
        "title": "원형관 층류 열적 입구 길이 근사",
        "titleEn": "Approximate thermal entry length for laminar flow in a circular pipe",
        "domain": "유체",
        "latex": r"L_t\approx0.05Re_D Pr D",
        "sourceIds": ["SRC-NASA-THERMAL-ENTRY-01"],
        "assumptions": [
            "단상 원형관 층류의 열적 입구 길이에 대한 근사식입니다.",
            "Reynolds 수와 Prandtl 수는 같은 유체 상태에서 구하며 내경 기준 0 < Re ≤ 2300에만 사용합니다.",
            "입구 및 벽면 조건과 완전 발달의 정의에 따라 실제 길이는 달라질 수 있습니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "reynoldsNumber": quantity_descriptor("ratio", "1"),
            "prandtlNumber": quantity_descriptor("ratio", "1"),
            "innerDiameter": quantity_descriptor("length", "m"),
        },
        "outputs": {"thermalEntryLength": quantity_descriptor("length", "m")},
        "calculate": _laminar_circular_pipe_thermal_entry_length,
    }
)


# --- fluid.turbulent-circular-pipe-colebrook-darcy-factor.v1 -----------------------------
# Colebrook's implicit Darcy relation, solved in x = 1/sqrt(f_D).


def _turbulent_circular_pipe_colebrook_darcy_factor(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    reynolds = qv(inputs, "reynoldsNumber", "ratio")
    roughness = qv(inputs, "absoluteRoughness", "length")
    diameter = qv(inputs, "innerDiameter", "length")
    if (
        not _all_finite(reynolds, roughness, diameter)
        or reynolds <= 4000
        or reynolds >= 1e8
        or roughness < 0
        or diameter <= 0
    ):
        raise num.InputRangeError(
            "Re는 4000보다 크고 10⁸보다 작아야 하며 조도는 0 이상, 내경은 양수여야 합니다."
        )
    relative_roughness = roughness / diameter
    if not num.is_finite(relative_roughness) or relative_roughness > 0.05:
        raise num.InputRangeError("조도/내경은 0 이상 0.05 이하여야 합니다.")
    a = relative_roughness / 3.7
    b = 2.51 / reynolds
    # For the supported domain g(x)=x+2log10(a+bx) is strictly increasing,
    # g(0)<0 and g(100)>0, so bisection has a unique positive root.
    low = 0.0
    high = 100.0
    for _iteration in range(80):
        mid = (low + high) / 2
        if mid + 2 * num.log10(a + b * mid) > 0:
            high = mid
        else:
            low = mid
    inverse_root = (low + high) / 2
    factor = num.div(1, inverse_root * inverse_root)
    if not num.is_finite(factor) or factor <= 0:
        raise num.InputRangeError("Darcy 마찰계수를 표현할 수 없습니다.")
    return {
        "outputs": {"darcyFrictionFactor": q("ratio", factor, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "Colebrook Darcy friction factor",
                    "expression": "1/√f_D = -2 log10(ε/(3.7D) + 2.51/(Re_D √f_D))",
                    "value": factor,
                    "unit": "1",
                }
            ]
        },  # noqa: E501
    }


register_formula(
    {
        "id": "fluid.turbulent-circular-pipe-colebrook-darcy-factor.v1",
        "title": "원형관 난류 Colebrook Darcy 마찰계수",
        "titleEn": "Colebrook Darcy friction factor for turbulent flow in a circular pipe",
        "domain": "유체",
        "latex": r"\frac{1}{\sqrt{f_D}}=-2\log_{10}\!\left(\frac{\epsilon}{3.7D}+\frac{2.51}{Re_D\sqrt{f_D}}\right)",
        "sourceIds": ["SRC-NASA-COLEBROOK-01", "SRC-COLEBROOK-RANGE-01"],
        "assumptions": [
            "단상 정상 완전발달 원형관 난류에서 내경 기준 Reynolds 수와 절대 조도를 사용합니다.",
            "4000 < Re < 10⁸, 0 ≤ 조도/내경 ≤ 0.05 범위에만 적용합니다. 천이·극단 조도는 제외합니다.",
            "결과는 Darcy 계수이며 Fanning 계수나 국부 손실 계수가 아닙니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "reynoldsNumber": quantity_descriptor("ratio", "1"),
            "absoluteRoughness": quantity_descriptor("length", "m"),
            "innerDiameter": quantity_descriptor("length", "m"),
        },
        "outputs": {"darcyFrictionFactor": quantity_descriptor("ratio", "1")},
        "calculate": _turbulent_circular_pipe_colebrook_darcy_factor,
    }
)


# --- fluid.darcy-weisbach-pressure-drop.v1 -----------------------------------------------
# DOE, A Plug-and-Play Duct System Evaluation, printed p. 6, Eq. (2).


def _darcy_weisbach_pressure_drop(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    factor = qv(inputs, "darcyFrictionFactor", "ratio")
    length = qv(inputs, "pipeLength", "length")
    diameter = qv(inputs, "innerDiameter", "length")
    density = qv(inputs, "fluidDensity", "density")
    speed = qv(inputs, "meanSpeed", "speed")
    if (
        not _all_finite(factor, length, diameter, density, speed)
        or factor < 0
        or length < 0
        or diameter <= 0
        or density <= 0
        or speed < 0
    ):
        raise num.InputRangeError(
            "마찰계수·길이·유속은 0 이상, 내경·밀도는 0보다 큰 유한한 수여야 합니다."
        )
    pressure_drop = factor * (length / diameter) * density * speed * speed / 2
    if not num.is_finite(pressure_drop):
        raise num.InputRangeError("압력손실 결과는 유한한 수여야 합니다.")
    return {
        "outputs": {
            "pressureDrop": q(
                "pressure", pressure_drop, "Pa(d)", {"pressureReference": "differential"}
            )
        },
        "calculation": {
            "numericExpression": (
                f"Δp = {_s(factor)} × ({_s(length)} / {_s(diameter)}) × {_s(density)} × {_s(speed)}² / 2"
                f" = {_s(pressure_drop)} Pa"
            ),
            "steps": [
                {
                    "label": "straight-pipe friction pressure drop",
                    "expression": "Δp = f_D (L/D) ρv²/2",
                    "value": pressure_drop,
                    "unit": "Pa",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "fluid.darcy-weisbach-pressure-drop.v1",
        "title": "직관 Darcy 마찰 압력손실",
        "titleEn": "Straight pipe Darcy friction pressure drop",
        "domain": "유체",
        "latex": r"\Delta p=f_D\frac{L}{D}\frac{\rho v^2}{2}",
        "sourceIds": ["SRC-DOE-DARCY-01"],
        "assumptions": [
            "일정한 내경의 직관, 단면 평균 유속 및 구간에서 일정한 밀도와 Darcy 마찰계수를 사용합니다.",
            "유속과 내경은 같은 원형관 단면에 대응해야 합니다. 이 식은 단면적과 내경의 일치 여부를 자동 확인하지 않습니다.",
            "입력 마찰계수는 Fanning 마찰계수가 아닌 Darcy 마찰계수입니다.",
            "굴곡·밸브 등 국부손실, 고도차, 급격한 밀도 변화는 포함하지 않습니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "darcyFrictionFactor": quantity_descriptor("ratio", "1"),
            "pipeLength": quantity_descriptor("length", "m"),
            "innerDiameter": quantity_descriptor("length", "m"),
            "fluidDensity": quantity_descriptor("density", "kg/m³"),
            "meanSpeed": quantity_descriptor("speed", "m/s"),
        },
        "outputs": {"pressureDrop": quantity_descriptor("pressure", "Pa", "differential")},
        "calculate": _darcy_weisbach_pressure_drop,
    }
)


# --- fluid.full-rectangular-duct-hydraulic-radius.v1 -------------------------------------
# FHWA Eq. (4.4): hydraulic radius is area / wetted perimeter.
# NASA CR-145069, printed p. 49 item (6): hydraulic diameter = 4 area / perimeter.


def _full_rectangular_duct_hydraulic_radius(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    width = qv(inputs, "width", "length")
    height = qv(inputs, "height", "length")
    if not _all_finite(width, height) or width <= 0 or height <= 0:
        raise num.InputRangeError("유로의 너비와 높이는 0보다 큰 유한한 수여야 합니다.")
    # Avoid overflowing width*height or width+height for large finite inputs.
    smaller = num.nan_min(width, height)
    larger = num.nan_max(width, height)
    hydraulic_radius = (smaller / (1 + smaller / larger)) / 2
    hydraulic_diameter = 4 * hydraulic_radius
    if (
        not num.is_finite(hydraulic_radius)
        or not num.is_finite(hydraulic_diameter)
        or hydraulic_radius <= 0
    ):
        raise num.InputRangeError("수력반경 결과를 표현할 수 없습니다.")
    return {
        "outputs": {
            "hydraulicRadius": q("length", hydraulic_radius, "m"),
            "hydraulicDiameter": q("length", hydraulic_diameter, "m"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "hydraulic radius",
                    "expression": "R_h = wh / [2(w+h)]",
                    "value": hydraulic_radius,
                    "unit": "m",
                },  # noqa: E501
                {
                    "label": "hydraulic diameter",
                    "expression": "D_h = 4R_h",
                    "value": hydraulic_diameter,
                    "unit": "m",
                },
            ],
        },
    }


register_formula(
    {
        "id": "fluid.full-rectangular-duct-hydraulic-radius.v1",
        "title": "완전 충만 직사각 유로의 수력반경",
        "titleEn": "Hydraulic radius of a completely filled rectangular duct",
        "domain": "유체",
        "latex": r"R_h=\frac{wh}{2(w+h)},\quad D_h=4R_h",
        "sourceIds": ["SRC-FHWA-HYDRAULIC-RADIUS-01", "SRC-NASA-HYDRAULIC-DIAMETER-01"],
        "assumptions": [
            "직사각 유로가 완전히 충만하여 네 변 모두 유체에 접촉합니다.",
            "수력반경은 유동 단면적을 젖은 둘레로 나눈 값이며 수력직경은 그 네 배입니다.",
            "수력직경을 다른 유동 상관식에 사용할 때 해당 식의 비원형 유로 적용 범위를 별도로 확인해야 합니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "width": quantity_descriptor("length", "m"),
            "height": quantity_descriptor("length", "m"),
        },
        "outputs": {
            "hydraulicRadius": quantity_descriptor("length", "m"),
            "hydraulicDiameter": quantity_descriptor("length", "m"),
        },
        "calculate": _full_rectangular_duct_hydraulic_radius,
    }
)


# --- fluid.ideal-gas-density-from-molar-mass.v1 ------------------------------------------
# NASA equation of state p = rho*(R_u/M)*T. R_u is the exact SI molar
# gas constant evaluated in double precision; temperature is absolute.
MOLAR_GAS_CONSTANT = 8.31446261815324


def _ideal_gas_density_from_molar_mass(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    pressure = pressure_qv(inputs, "absolutePressure", "absolute")
    mass = qv(inputs, "molarMass", "molarMass")
    temperature = qv(inputs, "absoluteTemperature", "temperature")
    if (
        not _all_finite(pressure, mass, temperature)
        or pressure < 0
        or mass <= 0
        or temperature <= 0
    ):
        raise num.InputRangeError(
            "절대압은 0 이상, 몰질량과 절대온도는 0보다 큰 유한한 수여야 합니다."
        )
    density = num.div(pressure * mass, MOLAR_GAS_CONSTANT * temperature)
    if not num.is_finite(density) or (pressure > 0 and density == 0):
        raise num.InputRangeError("밀도 결과를 표현할 수 없습니다.")
    return {
        "outputs": {"density": q("density", density, "kg/m³")},
        "calculation": {
            "steps": [
                {
                    "label": "ideal gas density",
                    "expression": "rho = p M / (R_u T)",
                    "value": density,
                    "unit": "kg/m³",
                }
            ]
        },  # noqa: E501
    }


register_formula(
    {
        "id": "fluid.ideal-gas-density-from-molar-mass.v1",
        "title": "이상기체의 밀도",
        "titleEn": "Ideal gas density",
        "domain": "유체",
        "latex": r"\rho=\frac{pM}{R_uT}",
        "sourceIds": ["SRC-NASA-IDEAL-GAS-01", "SRC-NIST-MOLAR-GAS-CONSTANT-01"],
        "assumptions": [
            "이상기체 또는 이상기체 근사가 유효한 단일 기체 상태에만 적용합니다.",
            "압력은 절대압이며 온도는 절대온도입니다. 혼합물은 상태에 해당하는 평균 몰질량을 입력합니다.",
            "범용 몰 기체상수는 8.31446261815324 J/(mol·K)를 사용합니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "absolutePressure": quantity_descriptor("pressure", "Pa", "absolute"),
            "molarMass": quantity_descriptor("molarMass", "kg/mol"),
            "absoluteTemperature": quantity_descriptor("temperature", "K"),
        },
        "outputs": {"density": quantity_descriptor("density", "kg/m³")},
        "calculate": _ideal_gas_density_from_molar_mass,
    }
)


# --- fluid.mass-flow-from-actual-volume-flow.v1 ------------------------------------------


def _mass_flow_from_actual_volume_flow(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    reject_standard_flow_alias(inputs.get("actualVolumetricFlow"))
    flow = qv(inputs, "actualVolumetricFlow", "flow")
    density = qv(inputs, "density", "density")
    if not _all_finite(flow, density) or flow < 0 or density <= 0:
        raise num.InputRangeError("실제 체적유량은 0 이상, 밀도는 0보다 큰 유한한 수여야 합니다.")
    mass_flow = flow * density
    if not num.is_finite(mass_flow) or (flow > 0 and mass_flow == 0):
        raise num.InputRangeError("질량유량 결과를 표현할 수 없습니다.")
    return {
        "outputs": {"massFlow": q("massFlow", mass_flow, "kg/s")},
        "calculation": {
            "steps": [
                {
                    "label": "mass flow",
                    "expression": "mass flow = density × actual volume flow",
                    "value": mass_flow,
                    "unit": "kg/s",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.mass-flow-from-actual-volume-flow.v1",
        "title": "실제 체적유량에서 질량유량",
        "titleEn": "Mass flow rate from actual volumetric flow rate",
        "domain": "유체",
        "latex": r"\dot m=\rho Q",
        "sourceIds": ["SRC-NASA-VOLUME-FLOW-01"],
        "assumptions": [
            "체적유량은 해당 유체의 밀도와 같은 압력·온도·조성에서 측정한 실제 유량입니다.",
            "표준 체적유량은 실제 상태로 변환한 뒤 입력합니다.",
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {
            "actualVolumetricFlow": quantity_descriptor("flow", "m³/s"),
            "density": quantity_descriptor("density", "kg/m³"),
        },  # noqa: E501
        "outputs": {"massFlow": quantity_descriptor("massFlow", "kg/s")},
        "calculate": _mass_flow_from_actual_volume_flow,
    }
)


# --- fluid.actual-volume-flow-from-mass-flow.v1 ------------------------------------------


def _actual_volume_flow_from_mass_flow(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    mass_flow = qv(inputs, "massFlow", "massFlow")
    density = qv(inputs, "density", "density")
    if not _all_finite(mass_flow, density) or mass_flow < 0 or density <= 0:
        raise num.InputRangeError("질량유량은 0 이상, 밀도는 0보다 큰 유한한 수여야 합니다.")
    flow = mass_flow / density
    if not num.is_finite(flow) or (mass_flow > 0 and flow == 0):
        raise num.InputRangeError("체적유량 결과를 표현할 수 없습니다.")
    return {
        "outputs": {"actualVolumetricFlow": q("flow", flow, "m³/s")},
        "calculation": {
            "steps": [
                {
                    "label": "actual volume flow",
                    "expression": "actual volume flow = mass flow / density",
                    "value": flow,
                    "unit": "m³/s",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.actual-volume-flow-from-mass-flow.v1",
        "title": "질량유량에서 실제 체적유량",
        "titleEn": "Actual volumetric flow rate from mass flow rate",
        "domain": "유체",
        "latex": r"Q=\frac{\dot m}{\rho}",
        "sourceIds": ["SRC-NASA-VOLUME-FLOW-01"],
        "assumptions": [
            "밀도는 구하려는 체적유량의 압력·온도·조성과 동일한 상태의 밀도입니다.",
            "출력은 이 상태의 실제 체적유량이며 표준 체적유량은 아닙니다.",
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {
            "massFlow": quantity_descriptor("massFlow", "kg/s"),
            "density": quantity_descriptor("density", "kg/m³"),
        },
        "outputs": {"actualVolumetricFlow": quantity_descriptor("flow", "m³/s")},
        "calculate": _actual_volume_flow_from_mass_flow,
    }
)


# --- fluid.circular-pipe-reynolds-dynamic-viscosity.v1 -----------------------------------


def _circular_pipe_reynolds_dynamic_viscosity(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    density = qv(inputs, "density", "density")
    speed = qv(inputs, "meanSpeed", "speed")
    diameter = qv(inputs, "innerDiameter", "length")
    viscosity = qv(inputs, "dynamicViscosity", "dynamicViscosity")
    if (
        not _all_finite(density, speed, diameter, viscosity)
        or density <= 0
        or speed < 0
        or diameter <= 0
        or viscosity <= 0
    ):
        raise num.InputRangeError(
            "밀도·내경·동적 점도는 0보다 크고 유속 크기는 0 이상인 유한한 수여야 합니다."
        )
    reynolds = density * speed * diameter / viscosity
    if not num.is_finite(reynolds) or (speed > 0 and reynolds == 0):
        raise num.InputRangeError("Reynolds 수를 표현할 수 없습니다.")
    return {
        "outputs": {"reynoldsNumber": q("ratio", reynolds, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "Reynolds number",
                    "expression": "Re = rho v D / dynamic viscosity",
                    "value": reynolds,
                    "unit": "1",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.circular-pipe-reynolds-dynamic-viscosity.v1",
        "title": "원형관 Reynolds 수 (동적 점도 입력)",
        "titleEn": "Circular pipe Reynolds number (dynamic viscosity input)",
        "domain": "유체",
        "latex": r"Re=\frac{\rho vD}{\mu}",
        "sourceIds": ["SRC-NASA-REYNOLDS-01"],
        "assumptions": [
            "관의 내경을 특성 길이로, 해당 단면 평균 유속의 크기를 사용합니다.",
            "밀도와 동적 점도는 같은 유체의 같은 운전 상태에 대응합니다.",
            "동적 점도 μ와 동점도 ν를 혼동하지 않습니다.",
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {
            "density": quantity_descriptor("density", "kg/m³"),
            "meanSpeed": quantity_descriptor("speed", "m/s"),
            "innerDiameter": quantity_descriptor("length", "m"),
            "dynamicViscosity": quantity_descriptor("dynamicViscosity", "Pa·s"),
        },
        "outputs": {"reynoldsNumber": quantity_descriptor("ratio", "1")},
        "calculate": _circular_pipe_reynolds_dynamic_viscosity,
    }
)


# --- fluid.prandtl-number.v1 -------------------------------------------------------------


def _prandtl_number(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    cp = qv(inputs, "specificHeat", "specificHeat")
    viscosity = qv(inputs, "dynamicViscosity", "dynamicViscosity")
    conductivity = qv(inputs, "thermalConductivity", "thermalConductivity")
    if (
        not _all_finite(cp, viscosity, conductivity)
        or cp <= 0
        or viscosity <= 0
        or conductivity <= 0
    ):
        raise num.InputRangeError("정압 비열·동적 점도·열전도율은 0보다 큰 유한한 수여야 합니다.")
    prandtl = cp * viscosity / conductivity
    if not num.is_finite(prandtl) or prandtl <= 0:
        raise num.InputRangeError("Prandtl 수를 표현할 수 없습니다.")
    return {
        "outputs": {"prandtlNumber": q("ratio", prandtl, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "Prandtl number",
                    "expression": "Pr = cp mu / k",
                    "value": prandtl,
                    "unit": "1",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.prandtl-number.v1",
        "title": "Prandtl 수",
        "titleEn": "Prandtl number",
        "domain": "유체",
        "latex": r"Pr=\frac{c_p\mu}{k}",
        "sourceIds": ["SRC-NASA-PRANDTL-01"],
        "assumptions": [
            "비열 cp는 질량 기준 정압 비열이며 점도 μ는 동적 점도입니다.",
            "비열·점도·열전도율은 같은 유체의 같은 온도와 압력에 대응합니다.",
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {
            "specificHeat": quantity_descriptor("specificHeat", "J/(kg·K)"),
            "dynamicViscosity": quantity_descriptor("dynamicViscosity", "Pa·s"),
            "thermalConductivity": quantity_descriptor("thermalConductivity", "W/(m·K)"),
        },
        "outputs": {"prandtlNumber": quantity_descriptor("ratio", "1")},
        "calculate": _prandtl_number,
    }
)


# --- fluid.ideal-isentropic-choked-mass-flow.v1 ------------------------------------------


def _ideal_isentropic_choked_mass_flow(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    area = qv(inputs, "throatArea", "area")
    pressure = pressure_qv(inputs, "upstreamStagnationPressure", "absolute")
    temperature = qv(inputs, "upstreamStagnationTemperature", "temperature")
    gamma = qv(inputs, "specificHeatRatio", "ratio")
    gas_constant = qv(inputs, "specificGasConstant", "specificGasConstant")
    if (
        not _all_finite(area, pressure, temperature, gamma, gas_constant)
        or area <= 0
        or pressure <= 0
        or temperature <= 0
        or gamma <= 1
        or gas_constant <= 0
    ):
        raise num.InputRangeError(
            "면적·정체 절대압·정체온도·기체상수는 양수이며 비열비는 1보다 커야 합니다."
        )
    # log1p preserves the finite gamma→1 limit and log-domain products avoid
    # premature overflow for individually finite positive engineering inputs.
    delta = gamma - 1
    exponent = (num.div(gamma, delta) + num.div(1, delta)) / 2
    log_flow = (
        num.log(area)
        + num.log(pressure)
        + 0.5 * (num.log(gamma) - num.log(gas_constant) - num.log(temperature))
        - exponent * num.log1p(delta / 2)
    )
    mass_flow = num.exp(log_flow)
    if not num.is_finite(mass_flow) or mass_flow <= 0:
        raise num.InputRangeError("초크 질량유량 결과를 표현할 수 없습니다.")
    return {
        "outputs": {"massFlow": q("massFlow", mass_flow, "kg/s")},
        "calculation": {
            "steps": [
                {
                    "label": "ideal choked mass flow",
                    "expression": "m_dot = A*p_t*sqrt(gamma/(R*T_t))*(2/(gamma+1))^((gamma+1)/(2*(gamma-1)))",
                    "value": mass_flow,
                    "unit": "kg/s",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.ideal-isentropic-choked-mass-flow.v1",
        "title": "완전기체 이상 노즐의 초크 질량유량",
        "titleEn": "Choked mass flow rate of an ideal nozzle for a perfect gas",
        "domain": "유체",
        "latex": r"\dot m_*=A_*p_t\sqrt{\frac{\gamma}{R T_t}}\left(\frac{2}{\gamma+1}\right)^{\frac{\gamma+1}{2(\gamma-1)}}",
        "sourceIds": ["SRC-NASA-CHOKED-MASS-FLOW-01"],
        "assumptions": [
            "열량적으로 완전한 이상기체의 등엔트로피 유동이며 목에서 마하 수가 1인 이상 노즐입니다.",
            "압력과 온도는 상류 정체 절대압과 정체 절대온도, 면적은 초크된 목의 단면적입니다.",
            "손실과 열전달은 무시합니다. 실제 노즐 유출계수나 밸브의 ISO 6358 실측 계수는 포함하지 않습니다.",
            "γ는 정압·정적 비열비이며 R은 해당 기체의 질량 기준 비기체상수입니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "throatArea": quantity_descriptor("area", "m²"),
            "upstreamStagnationPressure": quantity_descriptor("pressure", "Pa", "absolute"),
            "upstreamStagnationTemperature": quantity_descriptor("temperature", "K"),
            "specificHeatRatio": quantity_descriptor("ratio", "1"),
            "specificGasConstant": quantity_descriptor("specificGasConstant", "J/(kg·K)"),
        },
        "outputs": {"massFlow": quantity_descriptor("massFlow", "kg/s")},
        "calculate": _ideal_isentropic_choked_mass_flow,
    }
)


# --- fluid.sensible-heat-to-fluid.v1 -----------------------------------------------------


def _sensible_heat_to_fluid(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    flow = qv(inputs, "massFlow", "massFlow")
    heat = qv(inputs, "specificHeat", "specificHeat")
    inlet = qv(inputs, "inletTemperature", "temperature")
    outlet = qv(inputs, "outletTemperature", "temperature")
    if (
        not _all_finite(flow, heat, inlet, outlet)
        or flow < 0
        or heat <= 0
        or inlet <= 0
        or outlet <= 0
    ):
        raise num.InputRangeError(
            "질량유량은 0 이상, 비열과 입출구 절대온도는 0보다 큰 유한한 수여야 합니다."
        )
    delta = outlet - inlet
    power = flow * heat * delta
    if not num.is_finite(power) or (flow > 0 and delta != 0 and power == 0):
        raise num.InputRangeError("현열 전달률을 표현할 수 없습니다.")
    return {
        "outputs": {"heatToFluid": q("power", power, "W")},
        "calculation": {
            "steps": [
                {
                    "label": "sensible heat to fluid",
                    "expression": "Q_fluid = mass_flow cp (T_out - T_in)",
                    "value": power,
                    "unit": "W",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.sensible-heat-to-fluid.v1",
        "title": "유체가 얻는 현열 전달률",
        "titleEn": "Sensible heat transfer rate to a fluid",
        "domain": "유체",
        "latex": r"\dot Q_{\mathrm{fluid}}=\dot m\,c_p(T_{\mathrm{out}}-T_{\mathrm{in}})",
        "sourceIds": ["SRC-MIT-HEAT-EXCHANGER-01"],
        "assumptions": [
            "단상 정상유동이며 정압 비열은 일정하거나 지정한 온도 범위의 평균값입니다.",
            "유체가 얻는 열을 양수로 정의합니다. MIT 원문의 벽으로 전달되는 열은 반대 부호입니다.",
            "운동·위치 에너지 변화와 상변화, 축일·전기일 등 별도 일률은 무시합니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "massFlow": quantity_descriptor("massFlow", "kg/s"),
            "specificHeat": quantity_descriptor("specificHeat", "J/(kg·K)"),
            "inletTemperature": quantity_descriptor("temperature", "K"),
            "outletTemperature": quantity_descriptor("temperature", "K"),
        },
        "outputs": {"heatToFluid": quantity_descriptor("power", "W")},
        "calculate": _sensible_heat_to_fluid,
    }
)


# --- fluid.circular-pipe-heat-transfer-coefficient.v1 ------------------------------------


def _circular_pipe_heat_transfer_coefficient(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    nu = qv(inputs, "nusseltNumber", "ratio")
    conductivity = qv(inputs, "thermalConductivity", "thermalConductivity")
    diameter = qv(inputs, "innerDiameter", "length")
    if not _all_finite(nu, conductivity, diameter) or nu < 0 or conductivity <= 0 or diameter <= 0:
        raise num.InputRangeError("Nu는 0 이상, 열전도율과 내경은 0보다 큰 유한한 수여야 합니다.")
    coefficient = nu * conductivity / diameter
    if not num.is_finite(coefficient) or (nu > 0 and coefficient == 0):
        raise num.InputRangeError("열전달계수 결과를 표현할 수 없습니다.")
    return {
        "outputs": {
            "heatTransferCoefficient": q("heatTransferCoefficient", coefficient, "W/(m²·K)")
        },
        "calculation": {
            "steps": [
                {
                    "label": "convective heat transfer coefficient",
                    "expression": "h = Nu k / D",
                    "value": coefficient,
                    "unit": "W/(m²·K)",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.circular-pipe-heat-transfer-coefficient.v1",
        "title": "원형관 대류 열전달계수",
        "titleEn": "Circular pipe convective heat transfer coefficient",
        "domain": "유체",
        "latex": r"h=\frac{Nu\,k}{D}",
        "sourceIds": ["SRC-NASA-NUSSELT-TRANSFER-01"],
        "assumptions": [
            "D는 동일 원형관의 내경, k는 해당 유체 및 온도·압력의 열전도율입니다.",
            "입력 Nu는 해당 단면·유체상태·유동 및 열 경계조건에 맞는 Nusselt 수입니다.",
            "이 식은 Nu 상관식을 선택하거나 그 상관식의 적용 가능성·정확성을 보증하지 않습니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "nusseltNumber": quantity_descriptor("ratio", "1"),
            "thermalConductivity": quantity_descriptor("thermalConductivity", "W/(m·K)"),
            "innerDiameter": quantity_descriptor("length", "m"),
        },
        "outputs": {
            "heatTransferCoefficient": quantity_descriptor("heatTransferCoefficient", "W/(m²·K)")
        },
        "calculate": _circular_pipe_heat_transfer_coefficient,
    }
)


# --- fluid.water-dynamic-viscosity-0p1mpa.v1 ---------------------------------------------


def _water_dynamic_viscosity_0p1mpa(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    temperature = qv(inputs, "absoluteTemperature", "temperature")
    if not num.is_finite(temperature) or temperature < 273.16 or temperature > 372.75:
        raise num.InputRangeError("0.1 MPa 안정 액체 물의 온도는 273.16–372.75 K 범위여야 합니다.")
    t = temperature / 300
    viscosity = 1e-6 * (
        280.68 * num.pow(t, -1.9)
        + 511.45 * num.pow(t, -7.7)
        + 61.131 * num.pow(t, -19.6)
        + 0.45903 * num.pow(t, -40)
    )
    return {
        "outputs": {"dynamicViscosity": q("dynamicViscosity", viscosity, "Pa·s")},
        "calculation": {
            "steps": [
                {
                    "label": "water dynamic viscosity",
                    "expression": "NIST Eq.7 and Table 5, p = 0.1 MPa",
                    "value": viscosity,
                    "unit": "Pa·s",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.water-dynamic-viscosity-0p1mpa.v1",
        "title": "0.1 MPa 안정 액체 물의 동적 점도",
        "titleEn": "Dynamic viscosity of stable liquid water at 0.1 MPa",
        "domain": "유체",
        "latex": r"\mu=10^{-6}\sum_{i=1}^4 a_i\left(\frac{T}{300\,\mathrm K}\right)^{b_i}\ \mathrm{Pa\,s}",
        "sourceIds": ["SRC-NIST-WATER-VISCOSITY-01"],
        "assumptions": [
            "순수한 물, 절대압력 0.1 MPa의 안정 액체 영역에 대한 식입니다.",
            "사용 범위는 273.16 K 이상 372.75 K 이하로 원문 액체 안정 영역 내로 제한합니다.",
            "이 범위에서 원문은 약 1% 확장 불확도(k=2)를 제시합니다. 다른 압력·유체·상태에 적용하지 않습니다.",
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {"absoluteTemperature": quantity_descriptor("temperature", "K")},
        "outputs": {"dynamicViscosity": quantity_descriptor("dynamicViscosity", "Pa·s")},
        "calculate": _water_dynamic_viscosity_0p1mpa,
    }
)


# --- fluid.cross-section-mean-speed.v1 ---------------------------------------------------
# NASA's swept volume V = A v t gives the actual volumetric flow Q = A v.
# `flow` means volumetric flow at the actual cross-section, not standard flow.


def _cross_section_mean_speed(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    reject_standard_flow_alias(inputs.get("actualVolumetricFlow"))
    flow = qv(inputs, "actualVolumetricFlow", "flow")
    area = qv(inputs, "flowArea", "area")
    if not num.is_finite(flow) or flow < 0:
        raise num.InputRangeError("실제 체적유량 크기는 0 이상의 유한한 수여야 합니다.")
    if not num.is_finite(area) or area <= 0:
        raise num.InputRangeError("유로 단면적은 0보다 큰 유한한 수여야 합니다.")
    speed = flow / area
    if not num.is_finite(speed):
        raise num.InputRangeError("평균 유속 결과는 유한한 수여야 합니다.")
    return {
        "outputs": {"meanSpeed": q("speed", speed, "m/s")},
        "calculation": {
            "numericExpression": f"v_avg = {_s(flow)} / {_s(area)} = {_s(speed)} m/s",
            "steps": [
                {
                    "label": "cross-section mean speed",
                    "expression": "v_avg = Q / A",
                    "value": speed,
                    "unit": "m/s",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "fluid.cross-section-mean-speed.v1",
        "title": "유로 단면 평균 유속",
        "titleEn": "Mean flow velocity over a flow cross-section",
        "domain": "유체",
        "latex": r"v_{\mathrm{avg}}=\frac{Q}{A}",
        "sourceIds": ["SRC-NASA-VOLUME-FLOW-01"],
        "assumptions": [
            "Q는 해당 유로 단면의 실제 상태에서 측정한 체적유량입니다. 표준·기준 상태 체적유량은 변환 후 입력합니다.",
            "결과는 단면 평균 유속의 크기이며 국부 최대 유속이나 유속 분포가 아닙니다.",
        ],
        "contract": _contract(),
        "inputs": {
            "actualVolumetricFlow": quantity_descriptor("flow", "m³/s"),
            "flowArea": quantity_descriptor("area", "m²"),
        },
        "outputs": {"meanSpeed": quantity_descriptor("speed", "m/s")},
        "calculate": _cross_section_mean_speed,
    }
)
