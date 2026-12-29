"""Verification records for the stress-analysis formulas taken from Shigley's Mechanical
Engineering Design (2024 release) and, for the thick-cylinder wall thickness, Machinery's
Handbook 32. Every locator was opened and the equations checked against the printed page; the
worked examples named in each method are reproduced by the golden tests."""

from __future__ import annotations

from typing import Any

SHIGLEY = "SRC-SHIGLEY-MED-2024-01"
SHIGLEY_BOOK = (
    "R. G. Budynas and J. K. Nisbett, Shigley's Mechanical Engineering Design, "
    "2024 release (McGraw Hill)"
)
MACHINERYS = "SRC-MACHINERYS-HANDBOOK-32-01"
MACHINERYS_BOOK = "Machinery's Handbook, 32nd edition, digital edition (Industrial Press, 2024)"


def _shigley(where: str) -> dict[str, str]:
    return {"sourceId": SHIGLEY, "locator": f"{SHIGLEY_BOOK}, {where}"}


def _machinerys(where: str) -> dict[str, str]:
    return {"sourceId": MACHINERYS, "locator": f"{MACHINERYS_BOOK}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "structure.principal-stresses.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Plane-stress transformation σx', σy', τx'y' for a rotation φ, in-plane principal stresses (σx+σy)/2 ± √(((σx−σy)/2)² + τxy²), the principal direction tan 2φp = 2τxy/(σx−σy), the planes of extreme in-plane shear at φp ± 45°, and the three principal shear stresses with the zero third principal stress, the largest being the absolute maximum shear. Reproduces Example 3–4 (σx' = −41.7, σy' = −38.3, τx'y' = −170.9 MPa at 35°), Example 3–5 (σ1 = 104, σ2 = −24, τ = 64 MPa, φp = 25.7° clockwise, φs = 19.3° counterclockwise) and Example 3–6 (τ12 = 64.0 kpsi, absolute maximum τ13 = 82.0 kpsi).",
        "sourceLocators": [
            _shigley(
                "Sec. 3–6 and 3–7, Eqs. (3–10) to (3–17) and (3–19), Examples 3–4, 3–5 and 3–6, pp. 103–111"
            ),
        ],
        "applicability": [
            "A point in a part under plane stress (no stress on the third face), as at a free surface",
        ],
        "limitations": [
            "Plane stress only; a general three-dimensional stress state is not solved",
            "The stresses at the point come from the user; stress concentration is not applied",
        ],
        "goldenTests": [
            "test_principal_stresses_shigley_example_3_5",
            "test_principal_stresses_rotation_shigley_example_3_4",
            "test_principal_stresses_absolute_maximum_shear_example_3_6",
            "test_principal_stresses_input_errors",
        ],
    },
    "structure.static-failure-safety.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Static safety factors from the ordered principal stresses σ1 ≥ σ2 ≥ σ3: maximum shear stress n = Sy/(σ1 − σ3), distortion energy n = Sy/σ' with the von Mises stress σ', ductile Coulomb–Mohr 1/n = σ1/Syt − σ3/Syc with Ssy = Syt·Syc/(Syt + Syc), and for brittle materials under plane stress the brittle Coulomb–Mohr and modified Mohr design equations by quadrant. Reproduces Example 5–1 (b) to (e) (for (c): σ' = 87.6 kpsi, n = 1.14 by DE and 1.02 by MSS), Example 5–2 (Coulomb–Mohr n = 1.10, Ssy = 82.4 MPa) and Example 5–5 (fracture at 167 lbf by brittle Coulomb–Mohr and 176 lbf by modified Mohr).",
        "sourceLocators": [
            _shigley(
                "Sec. 5–4 to 5–6, Eqs. (5–3), (5–12), (5–13), (5–15), (5–19), (5–21), (5–26), (5–27), Examples 5–1 and 5–2, pp. 259–270"
            ),
            _shigley("Sec. 5–9 and 5–10, Eqs. (5–31) and (5–32), Example 5–5, pp. 275–278"),
        ],
        "applicability": [
            "Static (non-fatigue) loading of isotropic materials, ductile or brittle",
        ],
        "limitations": [
            "Fatigue, impact and stress concentration in ductile parts are not covered",
            "The brittle criteria are applied to plane stress only, as in the source",
            "Which criterion to use is left to the user; the source recommends distortion energy for ductile and modified Mohr for brittle materials",
        ],
        "goldenTests": [
            "test_failure_ductile_shigley_example_5_1",
            "test_failure_coulomb_mohr_shigley_example_5_2",
            "test_failure_brittle_shigley_example_5_5",
            "test_failure_input_errors",
        ],
    },
    "beam.transverse-shear-stress.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Transverse shear stress τ = V·Q/(I·b) and the Table 3–1 maxima at the neutral axis: 3V/(2A) for a rectangle, 4V/(3A) for a solid circle, 2V/A for a thin-walled round tube and V/A_web for a thin-web I beam; the rectangle and circle profiles τ(y) follow from the same Q. Reproduces Example 3–9 (27.2 MPa in a 50 mm peg under 40 kN) and Example 3–10 (828 psi at the neutral axis and 52.2 psi in the flange of the I beam).",
        "sourceLocators": [
            _shigley(
                "Sec. 3–11, Eqs. (3–33) and (3–34), Table 3–1, Examples 3–9 and 3–10, pp. 118–125"
            ),
        ],
        "applicability": [
            "Straight prismatic beams in linear elastic bending with a shear force",
        ],
        "limitations": [
            "Shear stress is taken as uniform across the width b; the I-beam value is the thin-web approximation",
            "Bending stress at the same point and torsional shear are not added",
        ],
        "goldenTests": [
            "test_transverse_shear_shigley_examples_3_9_and_3_10",
            "test_transverse_shear_rectangle_tube_and_web",
            "test_transverse_shear_input_errors",
        ],
    },
    "mechanics.hertz-contact-stress.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Hertz contact of two spheres (contact radius a, pmax = 3F/(2πa²)) and of two parallel cylinders (half-width b, pmax = 2F/(πbl)), with the principal stresses on the load axis below the surface and the largest shear stress found by searching the depth. Checked against the equations of the source; the source has no numerical example, so the test values are computed by hand from them, and the subsurface maxima match the values stated with Figures 3–43 and 3–45 (about 0.3·pmax at z = 0.48a for spheres with ν = 0.3, 0.30·pmax at z = 0.786b for cylinders).",
        "sourceLocators": [
            _shigley("Sec. 3–19, Eqs. (3–72) to (3–81), Figures 3–43 and 3–45, pp. 150–153"),
        ],
        "applicability": [
            "Sphere on sphere, flat or spherical seat, and cylinder on cylinder, flat or cylindrical bore, with smooth surfaces",
        ],
        "limitations": [
            "Frictionless, elastic contact of homogeneous bodies; no traction, lubrication or residual stress",
            "Crossed or crowned bodies with an elliptical contact patch are not covered",
            "The cylinder results hold away from the ends of the contact",
        ],
        "goldenTests": [
            "test_hertz_spheres_by_hand",
            "test_hertz_cylinders_by_hand",
            "test_hertz_subsurface_shear_ratios",
            "test_hertz_input_errors",
        ],
    },
    "pressure.thick-wall-cylinder-stress.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Lamé stresses in a thick-walled cylinder under internal and external pressure, σt and σr = (pi·ri² − po·ro² ± ri²·ro²·(pi − po)/r²)/(ro² − ri²), with the closed-end longitudinal stress (pi·ri² − po·ro²)/(ro² − ri²) and the largest shear and von Mises stress at the bore and the outer surface. Reproduces Example 3–17(b): (σt)max = 12 000 psi, (σr)max = −774 psi and τmax = 6392 psi for a 7.5 in bore, 0.25 in wall and 774 psi.",
        "sourceLocators": [
            _shigley("Sec. 3–14, Eqs. (3–49) to (3–53), Example 3–17, pp. 138–141"),
        ],
        "applicability": [
            "Cylinders, tubes, hydraulic cylinder barrels and housings of any wall thickness under uniform pressure",
        ],
        "limitations": [
            "Sections well away from the ends and from holes, ports and other stress raisers",
            "Elastic, homogeneous material; no autofrettage, shrink-fit or thermal stress",
        ],
        "goldenTests": [
            "test_thick_wall_stress_shigley_example_3_17",
            "test_thick_wall_stress_external_and_closed_ends",
            "test_thick_wall_stress_input_errors",
        ],
    },
    "pressure.thick-wall-cylinder-thickness.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Wall thickness of a thick cylinder under internal pressure for an allowable tensile stress: Lamé t = (D/2)·(√((S + p)/(S − p)) − 1) for brittle materials, which is the bore tangential stress of the Lamé solution set equal to S, and the Clavarino (closed ends) and Birnie (open ends) forms for ductile materials. The Lamé form reproduces the handbook's table example (10 in bore, 2500 psi, 6000 psi: radius ratio 1.558, wall about 2.79 in); the handbook gives no worked example for Clavarino and Birnie, which are checked against the printed equations by hand.",
        "sourceLocators": [
            _machinerys(
                "'Strength of Cylinders Subjected to Internal Pressure', Formulas (23) and (25) to (27) and the table 'Ratio of Outside Radius to Inside Radius, Thick Cylinders', pp. 284–286"
            ),
            _shigley("Sec. 3–14, Eq. (3–51), p. 139"),
        ],
        "applicability": [
            "Cylinders under internal pressure only, sized for a given allowable tensile stress",
        ],
        "limitations": [
            "The allowable stress, with its safety margin, comes from the user",
            "External pressure, collapse and code rules (ASME, EN) are not covered",
        ],
        "goldenTests": [
            "test_thick_wall_thickness_lame_machinerys_example",
            "test_thick_wall_thickness_clavarino_birnie_by_hand",
            "test_thick_wall_thickness_input_errors",
        ],
    },
    "flywheel.annular-disc-stress.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Tangential and radial stresses in a rotating ring or disc of constant thickness, σt and σr = ρω²(3 + ν)/8·(ri² + ro² ± ri²ro²/r² − c·r²) with c = (1 + 3ν)/(3 + ν) for σt and 1 for σr, the maximum tangential stress at the bore, the maximum radial stress at r = √(ri·ro), τmax = (σt)max/2 and the outer radius growth ro·σt(ro)/E. Reproduces Example 3–18: (σt)max = 77.7 kpsi, τmax = 38.9 kpsi, (σr)max = 23.3 kpsi at 8.485 in, σt = 20.3 kpsi at the rim and a growth of 0.0122 in.",
        "sourceLocators": [
            _shigley("Sec. 3–15, Eqs. (3–57) to (3–59), Example 3–18, pp. 141–143"),
        ],
        "applicability": [
            "Flywheels, rotors, gear blanks, fan and grinding discs of constant axial thickness",
        ],
        "limitations": [
            "Thin disc (outer radius at least 10 times the thickness) with stresses constant through the thickness",
            "Hubs, spokes, rims of another thickness, keyways and thermal stress are not covered",
        ],
        "goldenTests": [
            "test_rotating_disc_shigley_example_3_18",
            "test_rotating_disc_solid_by_hand",
            "test_rotating_disc_input_errors",
        ],
    },
    "shaft.lumped-mass-critical-speed.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "First critical speed of a simply supported shaft carrying lumped masses: Rayleigh ω² = g·Σwy/Σwy² (an upper bound) and Dunkerley 1/ω² ≈ Σ 1/ωii² (a lower bound), with the deflections from the influence coefficients of a uniform shaft (Eq. 7–24) or from deflections given by the user, and the shaft's own critical speed (π/l)²·√(EI/(ρA)) added to Dunkerley as in Eq. (7–34). Reproduces Example 7–5: δ11 = 2.061·10⁻⁴, δ22 = 3.534·10⁻⁴, δ12 = 2.224·10⁻⁴ in/lbf, Rayleigh 124.8 rad/s (1192 rev/min), Dunkerley 120.3 rad/s (1149 rev/min), shaft alone 520.4 rad/s and Dunkerley with the shaft 117.3 rad/s.",
        "sourceLocators": [
            _shigley(
                "Sec. 7–6, Eqs. (7–22) to (7–25), (7–32) and (7–34), Example 7–5, pp. 407–412"
            ),
        ],
        "applicability": [
            "Shafts and rollers between two bearings carrying gears, pulleys, rotors or chucks",
        ],
        "limitations": [
            "Simply supported, rigid bearings; overhung masses and bearing stiffness are not covered",
            "The influence coefficients are for a uniform shaft; for a stepped shaft give the deflections",
            "Gyroscopic effects and higher modes are not considered",
        ],
        "goldenTests": [
            "test_critical_speed_shigley_example_7_5",
            "test_critical_speed_from_static_deflections",
            "test_critical_speed_input_errors",
        ],
    },
    "joint.bolt-group-eccentric-shear.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Bolt group under an eccentric in-plane load: centroid of equal bolts, primary shear F/n in the load direction, secondary shear M·r/Σr² perpendicular to the radius from the centroid, and their vector sum on each bolt; the largest resultant gives the bolt shear stress and the bearing stress on the thinnest plate. Reproduces Example 8–7: 4 kN primary and 17.7 kN secondary shear, 21.0 kN on bolts A and B and 14.8 kN on C and D, 104 MPa shank shear stress and 131 MPa bearing on the 10 mm channel web.",
        "sourceLocators": [
            _shigley("Sec. 8–12, Eqs. (8–53), (8–55) to (8–57), Example 8–7, pp. 474–482"),
        ],
        "applicability": [
            "Tight-fitting bolts, shoulder bolts, pins or rivets of one diameter carrying an in-plane load by shear and bearing",
        ],
        "limitations": [
            "Rigid plates rotating about the bolt-group centroid; friction from preload is ignored",
            "Bolts of different diameters, out-of-plane loads and the net section and edge distance of the plates are not covered",
        ],
        "goldenTests": [
            "test_eccentric_bolt_group_shigley_example_8_7",
            "test_eccentric_bolt_group_patterns",
            "test_eccentric_bolt_group_input_errors",
        ],
    },
}
