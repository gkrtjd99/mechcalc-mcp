"""Hand calculations for evals/mcp_qa_v5.jsonl.

Written before any tool call, from textbook / catalog relations, independent of the
engine. Run `python evals/mcp_qa_v5_expected.py` to print every expected value.
Each entry: equation, inputs, value(s) and the accepted band or standard size.
"""

from __future__ import annotations

import math

G = 9.80665
P_ATM = 101.325e3  # Pa
PI = math.pi
E = {}


def put(qid: str, **values):
    E[qid] = values


# v5-01 lift 80 kg, 0.5 MPa, load ratio 0.5 -> bore
F = 80 * G
F_th = F / 0.5
D = math.sqrt(4 * F_th / (PI * 0.5e6)) * 1e3
put("v5-01", load_N=F, theoretical_N=F_th, bore_min_mm=D, standard_bore_mm=80,
    note="D = sqrt(4F/(load ratio*pi*p)) = 63.2 mm > 63, so next standard bore 80 mm")

# v5-02 bore 50 rod 20, 0.6 MPa push / pull
push = PI / 4 * 0.05**2 * 0.6e6
pull = PI / 4 * (0.05**2 - 0.02**2) * 0.6e6
put("v5-02", push_N=push, pull_N=pull)

# v5-03 double acting bore 40 stroke 200, 0.5 MPa(g), 20 cycles/min, no rod given
ratio = (0.5e6 + P_ATM) / P_ATM
v_norod = 2 * PI / 4 * 40**2 * 200 * 1e-6  # L per cycle at line pressure
v_rod16 = (PI / 4 * 40**2 + PI / 4 * (40**2 - 16**2)) * 200 * 1e-6
put("v5-03", free_air_no_rod_L_min=v_norod * ratio * 20,
    free_air_rod16_L_min=v_rod16 * ratio * 20,
    note="Q = (A_push + A_pull)*s*(p+p_atm)/p_atm*n; rod not given: either ignore it "
         "(59.7) or state an assumed rod (16 mm -> 54.9). Accept 54-60 with the assumption shown.")

# v5-04 bore 63 stroke 300 in 1.5 s at 0.5 MPa(g): average standard flow
V = PI / 4 * 0.063**2 * 0.3
q_line = V / 1.5
put("v5-04", line_flow_L_min=q_line * 60e3, standard_flow_L_min=q_line * ratio * 60e3,
    note="Q_ANR = A*s/t*(p+p_atm)/p_atm; accept 215-230 L/min (ANR vs. 0 degC basis)")

# v5-05 water 200 L 15->60 degC in 1 h, 20 % margin
m = 200 * 0.999
q = m * 4.186e3 * 45
put("v5-05", heat_kJ=q / 1e3, power_kW=q / 3600 / 1e3, power_with_margin_kW=q / 3600 / 1e3 * 1.2,
    note="P = m*c*dT/t*1.2 = 12.5-12.6 kW (accept /0.8 = 13.1 kW only if stated)")

# v5-06 SUS block 5 kg, room temp -> 200 degC in 10 min (cp not given)
q = 5 * 500 * (200 - 20)
put("v5-06", power_W=q / 600,
    note="cp SUS304 ~ 0.50 kJ/kgK, start 20 degC assumed: P = 750 W (accept 700-800 W with "
         "stated cp and start temperature)")

# v5-07 3 kW heat, water dT 5 K -> flow
m_dot = 3000 / (4.18e3 * 5)
put("v5-07", mass_flow_kg_s=m_dot, flow_L_min=m_dot / 0.997 * 60)

# v5-08 air 0.5 m3/s at 20 degC heated to 40 degC
rho = 1.204
cp = 1.006e3
put("v5-08", heat_kW=0.5 * rho * cp * 20 / 1e3)

# v5-09 3.7 kW at 1750 rpm rated torque
put("v5-09", torque_Nm=3700 / (2 * PI * 1750 / 60))

# v5-10 3000 rpm motor, ratio 20, eff 0.9, output load 60 N*m
put("v5-10", motor_torque_Nm=60 / (20 * 0.9), output_rpm=3000 / 20)

# v5-11 horizontal ball screw axis acceleration torque
mass = 30
lead = 0.01
eta = 0.9
Ff = 0.05 * mass * G
TL = Ff * lead / (2 * PI * eta)
JL = mass * (lead / (2 * PI)) ** 2
Jtot = JL + 1.2e-4 + 0.5e-4
alpha = 1500 * 2 * PI / 60 / 0.2
Ta = Jtot * alpha
put("v5-11", load_torque_Nm=TL, load_inertia=JL, total_inertia=Jtot, alpha=alpha,
    accel_torque_Nm=Ta, total_Nm=TL + Ta,
    note="T = F*l/(2*pi*eta) + (J_load + J_screw + J_rotor)*alpha. If the engine divides the "
         "inertia torque of the load by eta, total ~0.2276; accept 0.217-0.228 when stated.")

# v5-12 aluminium disc D300 t20 inertia
m = 2700 * PI * 0.15**2 * 0.02
put("v5-12", mass_kg=m, inertia_kgm2=m * 0.15**2 / 2,
    note="rho 2700 (A6061 2.70 g/cm3)")

# v5-13 steel disc D400 t15 + 6 x 3 kg at r150; accel to 30 rpm in 0.3 s
md = 7850 * PI * 0.2**2 * 0.015
Jd = md * 0.2**2 / 2
Jj = 6 * 3 * 0.15**2
alpha = 30 * 2 * PI / 60 / 0.3
put("v5-13", disc_mass=md, disc_J=Jd, jigs_J=Jj, total_J=Jd + Jj, torque_Nm=(Jd + Jj) * alpha)

# v5-14 inertia ratio
put("v5-14", ratio=0.05 / 10**2 / 1.2e-4)

# v5-15 water 20 degC 40 L/min, ID 25 mm, 30 m, eps 0.045 mm
rho, mu = 998.2, 1.002e-3
Q = 0.04 / 60
A = PI / 4 * 0.025**2
v = Q / A
Re = rho * v * 0.025 / mu
f = 0.02
for _ in range(50):
    f = (-2 * math.log10(0.045 / 25 / 3.7 + 2.51 / (Re * math.sqrt(f)))) ** -2
dp = f * 30 / 0.025 * rho * v**2 / 2
put("v5-15", velocity=v, Re=Re, f=f, dp_kPa=dp / 1e3)

# v5-16 water 100 L/min, v <= 2 m/s -> min ID
put("v5-16", min_id_mm=math.sqrt(4 * (0.1 / 60) / (PI * 2)) * 1e3)

# v5-17 oil 46 cSt, ID 12, 10 L/min
v = (10 / 60e3) / (PI / 4 * 0.012**2)
put("v5-17", velocity=v, Re=v * 0.012 / 46e-6, regime="laminar (< 2300)")

# v5-18 pump head 25 m, 0.6 m3/min, eta 0.7
Ph = 998.2 * G * 25 * 0.01
put("v5-18", hydraulic_kW=Ph / 1e3, shaft_kW=Ph / 0.7 / 1e3)

# v5-19 orifice D10, head 2 m, Cd 0.62
Q = 0.62 * PI / 4 * 0.01**2 * math.sqrt(2 * G * 2)
put("v5-19", flow_m3_s=Q, flow_L_min=Q * 60e3)

# v5-20 ball screw root 17.5, span 900, fixed-supported
n = 15.1 * 17.5 / 900**2 * 1e7
put("v5-20", critical_rpm=n, allowable_rpm_0p8=0.8 * n,
    note="THK: N = lambda2 * d_r / L^2 * 1e7, lambda2 = 15.1 fixed-supported. THK's lambda2 "
         "already contains the 0.8 factor, so 3262 rpm is the allowable speed; the 2610 value "
         "(0.8 applied twice) was a hand-calculation slip, kept here only for the record.")

# v5-21 ball screw Ca 12 kN, Fa 1.5 kN, fw 1.2, lead 10, 1000 rpm
L = (12 / (1.2 * 1.5)) ** 3 * 1e6
put("v5-21", life_rev=L, life_h=L / (1000 * 60), travel_km=L * 10e-6)

# v5-22 6205 C 14.0 kN, Fr 2 kN, 1450 rpm
L = (14 / 2) ** 3 * 1e6
put("v5-22", L10_rev=L, L10h=L / (60 * 1450))

# v5-23 ball bearing P 3.5 kN, 900 rpm, 20000 h -> C
L = 20000 * 60 * 900 / 1e6
put("v5-23", C_kN=3.5 * L ** (1 / 3))

# v5-24 LM guide C 20 kN, P 2 kN, fw 1.5, ball type
put("v5-24", life_km=(20 / (1.5 * 2)) ** 3 * 50)

# v5-25 square tube 50x50x2.3, 1.2 m simply supported, 100 kg midspan
I = (50**4 - (50 - 2 * 2.3) ** 4) / 12  # mm^4, sharp corners
F = 100 * G
for Emod in (200e3, 205e3):
    E.setdefault("v5-25", {})[f"deflection_mm_E{int(Emod / 1e3)}"] = F * 1200**3 / (48 * Emod * I)
E["v5-25"]["I_mm4"] = I
E["v5-25"]["M_Nm"] = F * 1.2 / 4
E["v5-25"]["sigma_MPa"] = F * 1200 / 4 / (I / 25)
E["v5-25"]["note"] = "sharp-corner I; catalog I with corner radii is a few % lower. Accept 1.02-1.10 mm"

# v5-26 T 500 N*m, tau_allow 40 MPa -> d
put("v5-26", d_mm=(16 * 500 / (PI * 40e6)) ** (1 / 3) * 1e3, standard="40 mm")

# v5-27 key on 40 mm shaft (12x8, t1 5.0), T 300 N*m, L 50 mm
Fk = 2 * 300 / 0.04
put("v5-27", force_N=Fk, shear_MPa=Fk / (12 * 50), bearing_MPa_h_minus_t1=Fk / (3 * 50),
    bearing_MPa_half_h=Fk / (4 * 50),
    note="shear 25 MPa; bearing 75-100 MPa depending on the contact height convention")

# v5-28 M12 8.8, mu 0.14 tightening torque
At = 84.3
Sp = 580
Fi = 0.75 * At * Sp
put("v5-28", preload_N=Fi, torque_K02_Nm=0.2 * Fi * 0.012,
    note="typical catalog 79-88 N*m; accept 70-95 N*m with stated preload basis")

# v5-29 spring d2 D16 n8 G79
put("v5-29", k_N_mm=79e3 * 2**4 / (8 * 16**3 * 8))

# v5-30 25 H7/g6
put("v5-30", hole_um=(0, 21), shaft_um=(-20, -7), clearance_um=(7, 41))

# v5-31 08B 17T/34T, C 400 mm
p = 12.7
Lp = 2 * 400 / p + (17 + 34) / 2 + ((34 - 17) / (2 * PI)) ** 2 * p / 400
put("v5-31", links_exact=Lp, links_chosen=90,
    note="88.72 exact; an even count is needed: 90 (round up, take up slack) or 88 (round to "
         "nearest, shorten the centre distance). Either is accepted with its centre distance.")

# v5-32 vacuum: 5 kg, -60 kPa, SF 4, 2 pads
A = 5 * G * 4 / 2 / 60e3
put("v5-32", area_mm2=A * 1e6, pad_d_min_mm=math.sqrt(4 * A / PI) * 1e3, standard_pad_mm=50)

# v5-33 aluminium 2 m, dT 20 K
put("v5-33", dL_mm=(23.1e-6 * 2000 * 20, 23.6e-6 * 2000 * 20))

# v5-34 / v5-35 / v5-37 out of scope: expect a "may not have" note, no forced formula
put("v5-34", expected="out of scope (AWS D1.1 minimum fillet size table; 5 mm for 12 mm plate)")
put("v5-35", expected="out of scope (injection mould cooling time)")
put("v5-37", expected="out of scope (milling cutting force)")

# v5-36 S-N, FAT 71 (2e6 cycles, m = 3) at 80 MPa range
put("v5-36", cycles=2e6 * (71 / 80) ** 3)

# v5-38 300 mm in 0.6 s, ta = td = 0.15 s
vmax = 300 / (0.6 - 0.15)
put("v5-38", vmax_mm_s=vmax, accel_m_s2=vmax / 0.15 / 1e3)

# v5-39 tank ID 500, 1 MPa, t 6
put("v5-39", hoop_MPa=1 * 500 / (2 * 6), hoop_mean_MPa=1 * 506 / (2 * 6), axial_MPa=1 * 500 / (4 * 6))

# v5-40 3-phase 380 V 5.5 kW pf 0.85 eff 0.88
put("v5-40", current_A=5500 / (math.sqrt(3) * 380 * 0.85 * 0.88))

# v5-41 vertical ball screw lead 20, 15 kg, eta 0.9 holding torque
Fv = 15 * G
put("v5-41", hold_Nm_reverse_eff=Fv * 0.02 * 0.9 / (2 * PI), hold_Nm_no_eff=Fv * 0.02 / (2 * PI),
    hold_Nm_div_eff=Fv * 0.02 / (2 * PI * 0.9),
    note="accept 0.42-0.52 N*m with the efficiency convention stated (and a brake margin)")

# v5-42 bore 32, push 20 kg sideways (pressure, friction not given)
put("v5-42", push_needed_N_mu03=0.3 * 20 * G, cyl32_at_0p5MPa_N=PI / 4 * 0.032**2 * 0.5e6,
    note="with mu 0.3 and 0.5 MPa assumed: 59 N needed vs 402 N theoretical, ok even at 50 % load ratio")


if __name__ == "__main__":
    for k, v in E.items():
        print(k, {kk: (round(vv, 5) if isinstance(vv, float) else vv) for kk, vv in v.items()})
