"""Inputs a model can leave out or write loosely, and errors that say how to fix the next call.

Each test names the behaviour before the change and checks the behaviour after it.
"""

from __future__ import annotations

import math

import pytest

from mechcalc import adapter, engine, materials, mcp_server, report, sheet, units
from mechcalc.formulas.confirmed_scalar import CONDITIONS_CHECK


def ok(formula_id, inputs):
    result = mcp_server.calculate(formula_id, inputs)
    assert result.get("status") != "error", result  # an MCP error would set is_error
    return result


def exact(result, name):
    return result["exact"][name]["value"]


# --- required inputs that do not affect the requested result -----------------------------

SCREW = "ballscrew.speed-envelope.v1"


def test_speed_envelope_without_screw_limits_gives_speeds_and_names_the_unchecked_limits():
    # Before: criticalSpeed, dnLimitedSpeed and catalogMaximumSpeed were required, so a feed
    # speed from the motor limit alone was refused as missing_input.
    motor_only = ok(SCREW, {"lead": "10 mm", "gearRatio": "2", "motorMaximumSpeed": "3000 rpm"})
    assert math.isclose(exact(motor_only, "maximumLinearSpeed"), 0.25)  # 1500 rpm × 10 mm
    assert motor_only["results"]["limitingSource"] == "motor-maximum-speed"
    unchecked = motor_only["results"]["limitsNotChecked"]
    assert unchecked == "ball-screw-critical-speed, ball-screw-dn-limit, ball-screw-catalog-limit"
    assert any("limitsNotChecked" in line for line in motor_only["assumptions"])

    full = ok(
        SCREW,
        {
            "lead": "10 mm",
            "gearRatio": "2",
            "motorMaximumSpeed": "3000 rpm",
            "criticalSpeed": "1200 rpm",
            "dnLimitedSpeed": "4000 rpm",
            "catalogMaximumSpeed": "3000 rpm",
        },
    )
    assert full["results"]["limitingSource"] == "ball-screw-critical-speed"
    assert "limitsNotChecked" not in full["results"]


SERVO = "servo.torque-profile.v2"
SERVO_BASE = {
    "loadTorque": "1 N*m",
    "externalInertia": "0.001 kg*m^2",
    "motorInertia": "0.0001 kg*m^2",
    "angularAcceleration": "1000 rad/s^2",
}
SERVO_TIMES = {
    "accelerationTime": "0.1 s",
    "constantTime": "0.5 s",
    "decelerationTime": "0.1 s",
    "dwellTime": "0.3 s",
}


def test_servo_torque_profile_peak_without_segment_times():
    # Before: the four segment times were required even for the peak torque.
    peak_only = ok(SERVO, SERVO_BASE)
    assert math.isclose(exact(peak_only, "peakTorque"), 2.1)
    assert "rmsTorque" not in peak_only["results"]
    timed = ok(SERVO, {**SERVO_BASE, **SERVO_TIMES})
    assert math.isclose(exact(timed, "peakTorque"), 2.1)
    assert "rmsTorque" in timed["exact"]
    # A partial set of times would give a wrong RMS; it is refused and names what is missing.
    partial = mcp_server.calculate(SERVO, {**SERVO_BASE, "accelerationTime": "0.1 s"})
    assert partial["code"] == "invalid_input" and "dwellTime" in partial["detail"]


CONVEYOR = "conveyor.drive-load.v2"
CONVEYOR_BASE = {
    "totalMass": "50 kg",
    "acceleration": "1 m/s^2",
    "frictionCoefficient": "0.1",
    "incline": "0 deg",
    "externalResistance": "0 N",
}


def test_conveyor_forces_without_drive_radius_speed_or_efficiency():
    # Before: driveRadius, speed and efficiency were required for the forces too.
    forces = ok(CONVEYOR, CONVEYOR_BASE)
    assert math.isclose(exact(forces, "resistingForce"), 0.1 * 50 * 9.80665)
    assert set(forces["exact"]) == {"resistingForce", "inertialForce", "maximumForce"}
    full = ok(
        CONVEYOR, {**CONVEYOR_BASE, "driveRadius": "50 mm", "speed": "0.5 m/s", "efficiency": "0.9"}
    )
    assert {"loadTorque", "loadPower"} <= set(full["exact"])
    no_efficiency = mcp_server.calculate(CONVEYOR, {**CONVEYOR_BASE, "driveRadius": "50 mm"})
    assert no_efficiency["code"] == "invalid_input" and "efficiency" in no_efficiency["detail"]


ROTARY = "mechanics.rest-to-speed-inertia-torque.v1"
ROTARY_BASE = {
    "loadInertiaAtMotorAxis": "0.01 kg*m^2",
    "targetAngularSpeed": "3000 rpm",
    "accelerationTime": "0.2 s",
}


def test_confirmation_input_warns_instead_of_blocking():
    # Before: without conditionsConfirmed=true the call failed (missing_input, then
    # invalid_input for false), so no number came back.
    unconfirmed = ok(ROTARY, ROTARY_BASE)
    assert math.isclose(exact(unconfirmed, "loadInertialTorque"), 0.01 * 100 * math.pi / 0.2)
    [line] = unconfirmed["results"][CONDITIONS_CHECK]
    assert line.startswith("WARNING:") and "Not confirmed" in line and "standstill" in line
    assert "false" in unconfirmed["inputs"]["conditionsConfirmed"]
    assert ok(ROTARY, {**ROTARY_BASE, "conditionsConfirmed": "false"})["results"][CONDITIONS_CHECK][
        0
    ].startswith("WARNING:")
    confirmed = ok(ROTARY, {**ROTARY_BASE, "conditionsConfirmed": "true"})
    assert confirmed["results"][CONDITIONS_CHECK][0].startswith("PASS:")
    assert exact(confirmed, "loadInertialTorque") == exact(unconfirmed, "loadInertialTorque")


def test_no_formula_has_a_blocking_confirmation_input():
    # Every boolean that only accepted true is now optional, defaults to false, and comes
    # with the conditionsCheck output.
    for formula in engine.formulas():
        for name, descriptor in (formula.get("inputs") or {}).items():
            if descriptor.get("type") != "boolean" or not name.endswith("Confirmed"):
                continue
            assert descriptor.get("allowedValues") != [True], (formula["id"], name)
            assert descriptor.get("required") is False, (formula["id"], name)
            assert CONDITIONS_CHECK in formula["outputs"], formula["id"]


# --- unit and format consistency ---------------------------------------------------------

THERMAL = "structure.thermal-displacement.v1"


@pytest.mark.parametrize("alpha", ["16 ppm/K", "1.6e-5 1/K", "16 µm/(m·K)", "1.6e-5 1/°C"])
@pytest.mark.parametrize("rise", ["60 K", "60 °C", "60 ℃"])
def test_expansion_coefficient_and_temperature_rise_take_units(alpha, rise):
    # Before: expansionCoefficient and temperatureRise were bare numbers, so '16 ppm/K' (the
    # form lookup_material returns) and '60 K' were refused as units on a plain number.
    result = ok(THERMAL, {"expansionCoefficient": alpha, "temperatureRise": rise, "length": "1 m"})
    assert math.isclose(exact(result, "thermalDisplacement"), 16e-6 * 60)


def test_lookup_material_expansion_goes_straight_into_a_formula():
    value = materials.lookup("S45C", "thermalExpansion")["matches"][0]["values"][0]["value"]
    result = ok(
        THERMAL, {"expansionCoefficient": value, "temperatureRise": "60 K", "length": "1 m"}
    )
    assert result["exact"]["thermalDisplacement"]["value"] > 0


def test_every_expansion_coefficient_and_temperature_difference_input_has_a_unit_kind():
    for formula in engine.formulas():
        for name, descriptor in (formula.get("inputs") or {}).items():
            lowered = name.lower()
            if "expansioncoefficient" in lowered:
                assert descriptor.get("kind") == "linearThermalExpansion", (formula["id"], name)
            if lowered.endswith(("temperaturerise", "temperaturechange", "cooling")):
                assert descriptor.get("kind") == "temperatureDifference", (formula["id"], name)


@pytest.mark.parametrize(
    "unit",
    [
        "ppm/K",
        "1/K",
        "µm/(m·K)",
        "um/(m*K)",
        "µm/m/K",
        "1/°C",
        "1/℃",
        "/°C",
        "ppm/°C",
        "K^-1",
        "x10^-6/K",
    ],
)
def test_expansion_coefficient_spellings(unit):
    canonical = units.to_canonical(
        "linearThermalExpansion", 1, adapter.normalize_unit(unit, "linearThermalExpansion")
    )
    assert canonical in (1, 1e-6)


@pytest.mark.parametrize("unit", ["K", "°C", "℃", "C", "degC", "deg C", "Δ°C", "ΔK"])
def test_temperature_difference_spellings(unit):
    normalized = adapter.normalize_unit(unit, "temperatureDifference")
    assert units.to_canonical("temperatureDifference", 60, normalized) == 60
    # An absolute temperature keeps its offset; only a difference drops it.
    assert (
        units.to_canonical("temperature", 20, adapter.normalize_unit("°C", "temperature")) == 293.15
    )


@pytest.mark.parametrize(
    "written", ["15 /min", "15/min", "15 min^-1", "15 min⁻¹", "15 1/min", "15 cpm"]
)
def test_per_minute_rates(written):
    # Before: '/min' was an unknown unit and 'min⁻¹' was read as rpm, so a frequency input
    # (cycles, strokes per minute) refused both.
    parsed = adapter.parse_input(
        _frequency_formula(), _frequency_input(), written, allow_reference=False
    )
    assert math.isclose(units.to_canonical("frequency", parsed["value"], parsed["unit"]), 0.25)
    if "cpm" not in written:
        converted = mcp_server.convert_unit(written, "Hz")
        assert math.isclose(converted["value"], 0.25), converted
    # As an angular speed, per minute is still revolutions per minute.
    assert units.normalize_unit_token("angularSpeed", "/min")["unit"] == "rpm"


def _frequency_formula():
    return next(
        f["id"]
        for f in engine.formulas()
        if engine.is_runnable(f)
        and any(d.get("kind") == "frequency" for d in (f.get("inputs") or {}).values())
    )


def _frequency_input():
    formula = engine.get_formula(_frequency_formula())
    return next(n for n, d in formula["inputs"].items() if d.get("kind") == "frequency")


@pytest.mark.parametrize(
    ("written", "unit", "note"),
    [
        ("50 mm (bore)", "mm", "bore"),
        ("50 mm(bore)", "mm", "bore"),
        ("1 m [from catalog]", "m", "from catalog"),
    ],
)
def test_free_text_annotation_is_a_note(written, unit, note):
    # Before: '50 mm (bore)' was read as the unit 'mm·(bore)' and refused as unknown.
    parsed = adapter.parse_input(THERMAL, "length", written, allow_reference=False)
    assert parsed["unit"] == unit and parsed["note"] == note
    assert parsed["source"] == "user_message"


def test_unit_suffixes_in_brackets_stay_units():
    gauge = adapter.parse_input(
        "pneumatic.theoretical-force.v1", "gaugePressure", "6 bar(g)", allow_reference=False
    )
    assert gauge["unit"] == "bar(g)" and "note" not in gauge
    alpha = adapter.parse_input(
        "structure.fully-restrained-thermal-stress.v1",
        "expansionCoefficient",
        "16 µm/(m·K) (S45C) (assumed: steel)",
        allow_reference=False,
    )
    assert alpha["unit"] == "µm/(m·K)" and alpha["note"] == "S45C"
    assert alpha["assumption"] == "steel"


def test_note_is_kept_in_the_result_and_on_the_sheet():
    inputs = {"expansionCoefficient": "16 ppm/K (from catalog)", "temperatureRise": "60 K",
              "length": "800 mm (bore)"}  # fmt: skip
    result = ok(THERMAL, inputs)
    assert "note: bore" in result["inputs"]["length"]
    nodes = adapter.build_nodes([{"id": "t", "formula_id": THERMAL, "inputs": inputs}])
    built = report.build(nodes)
    assert built["status"] == "ok"
    entry = next(e for e in built["model"]["inputs"] if e["name"] == "length")
    assert entry["note"] == "bore"
    assert "bore" in built["markdown"]
    assert report.verify(built["replay"])["status"] == "ok"
    assert sheet.to_csv(built["model"]).count("from catalog") == 1


# --- error messages ----------------------------------------------------------------------

JOINT = "joint.preloaded-tension-joint.v1"


def test_non_finite_result_names_the_output_and_the_zero_input(monkeypatch):
    # Before: only "The formula produced a non-finite result." The joint formula now
    # declares its load factors finiteOrInfinity, so make a strict copy to trigger it.
    import copy

    from mechcalc import engine

    strict = copy.deepcopy(engine.get_formula(JOINT))
    strict["calculate"] = engine.get_formula(JOINT)["calculate"]
    for name in ("loadFactor", "separationFactor"):
        strict["outputs"][name].pop("numericDomain", None)
    real = engine.get_formula
    monkeypatch.setattr(engine, "get_formula", lambda fid: strict if fid == JOINT else real(fid))
    result = mcp_server.calculate(JOINT, ZERO_LOAD_JOINT)
    assert result["code"] == "invalid_input"
    message = result["message"]
    assert "separationFactor = ∞" in message and "externalLoad = 0 N" in message
    assert "Fi/(P·(1 − C))" in message  # the step that divides
    assert result["nonFinite"]["zeroInputs"] == ["externalLoad = 0 N"]


def test_zero_external_load_gives_unbounded_load_factors():
    result = mcp_server.calculate(JOINT, ZERO_LOAD_JOINT)
    assert result.get("status") != "error", result
    assert result["results"]["separationFactor"].startswith("∞") or "inf" in str(
        result["exact"]["separationFactor"]["value"]
    )


ZERO_LOAD_JOINT = {
    "preload": "20 kN",
    "externalLoad": "0 N",
    "jointConstant": "0.25",
    "tensileStressArea": "84.3 mm2",
    "proofStrength": "600 MPa",
}


def test_mass_given_for_a_force_suggests_kgf_and_back():
    # Before: only "'kg' is a unit of mass."
    result = mcp_server.calculate(
        "vacuum.required-holding-force.v1",
        {"mass": "15 kgf", "normalAcceleration": "0 m/s^2", "tangentialAcceleration": "0 m/s^2",
         "frictionCoefficient": "0.5", "safetyFactor": "2"},
    )  # fmt: skip
    assert result["code"] == "invalid_units" and "write '15 kg'" in result["message"]
    force = units.unit_mismatch_message("load", "force", "kg", value=15)
    assert "'15 kgf'" in force and "147.1 N" in force
    assert "'15 kgf·cm'" in units.unit_mismatch_message("t", "torque", "kg·cm", value=15)
    assert "15.3 kg" in mcp_server.convert_unit("150 N", "kg")["message"]
    assert "'15 kgf'" in mcp_server.convert_unit("15 kg", "N")["message"]


def test_gauge_to_absolute_points_to_the_formula_and_the_suffixes():
    # Before: "converting between them needs the ambient pressure." and nothing more.
    message = mcp_server.convert_unit("6 bar(g)", "kPa(a)")["message"]
    assert "pressure.absolute-from-gauge.v1" in message
    assert "(g)" in message and "(a)" in message and "101.325 kPa(a)" in message
    wrong = mcp_server.calculate(
        "pneumatic.theoretical-force.v1", {"gaugePressure": "6 bar(a)", "effectiveArea": "1 cm2"}
    )
    assert "pressure.absolute-from-gauge.v1" in wrong["message"]
