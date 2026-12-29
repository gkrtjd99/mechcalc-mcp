"""Hand values for mcp_qa_v7.jsonl.

Every value here comes from a textbook or catalog equation written out below,
independent of the mechcalc engine. Run: python evals/mcp_qa_v7_expected.py
"""

from math import asin, cos, e, exp, log, log10, pi, sin, sqrt  # noqa: F401

G0 = 9.80665
out = {}


def put(qid, **vals):
    out[qid] = vals


# v7-01 spur gear, m=2, z=40: d = m z, da = m (z + 2)
put("v7-01", pitch_dia_mm=2 * 40, tip_dia_mm=2 * (40 + 2))

# v7-02 Lewis bending: sigma = Ft / (b m Y), Y = 0.32 given, allowable 150 MPa
s = 1500 / (20 * 2 * 0.32)
put("v7-02", bending_MPa=s, verdict="OK" if s <= 150 else "NG")

# v7-03 open belt length: L = 2C + pi (D + d) / 2 + (D - d)^2 / (4C)
D, d, C = 250, 100, 500
put("v7-03", length_mm=2 * C + pi * (D + d) / 2 + (D - d) ** 2 / (4 * C))

# v7-04 flat belt (Euler-Eytelwein): T1/T2 = exp(mu theta); P = (T1 - T2) v
th = 160 * pi / 180
T2 = 800 / exp(0.3 * th)
put("v7-04", slack_N=T2, power_W=(800 - T2) * 10)

# v7-05 sprocket pitch diameter: d = p / sin(180 deg / z), 08B p = 12.7 mm
put("v7-05", pcd_mm=12.7 / sin(pi / 17))

# v7-06 chain length in pitches:
# Lp = 2C/p + (z1 + z2)/2 + ((z2 - z1)/(2 pi))^2 * p / C, rounded up to even
p, C, z1, z2 = 12.7, 500, 19, 38
Lp = 2 * C / p + (z1 + z2) / 2 + ((z2 - z1) / (2 * pi)) ** 2 * p / C
put("v7-06", links_exact=Lp, links_even=int(-(-Lp // 2) * 2))

# v7-07 ball screw critical speed, fixed-supported (lambda = 3.927),
# root diameter 17.5 mm, steel E 206 GPa, rho 7850 kg/m^3
# n = 60 lambda^2 / (2 pi L^2) * sqrt(E I / (rho A)), sqrt(I/A) = d/4
lam, L, dr = 3.927, 0.8, 0.0175
n_th = 60 * lam**2 / (2 * pi * L**2) * (dr / 4) * sqrt(206e9 / 7850)
put("v7-07", theoretical_rpm=n_th, allowable_rpm_x0_8=0.8 * n_th)

# v7-08 screw drive torque T = F l / (2 pi eta) -> gearbox i = 2, eta 0.95
Ts = 500 * 0.010 / (2 * pi * 0.9)
put("v7-08", screw_torque_Nm=Ts, motor_torque_Nm=Ts / (2 * 0.95))

# v7-09 load inertia at motor: J / i^2
put("v7-09", reflected_kgm2=0.02 / 10**2)

# v7-10 RMS torque over the cycle
segs = [(2.0, 0.1), (0.5, 0.5), (1.0, 0.1), (0.0, 0.3)]
tr = sqrt(sum(T * T * t for T, t in segs) / sum(t for _, t in segs))
put("v7-10", rms_Nm=tr, verdict="OK" if tr <= 1.27 else "NG")

# v7-11 ball bearing L10h = (C/P)^3 * 1e6 / (60 n)
put("v7-11", L10h=(14.0 / 2.0) ** 3 * 1e6 / (60 * 1500))

# v7-12 roller bearing L10h = (C/P)^(10/3) * 1e6 / (60 n), need 20000 h
h = (30 / 5) ** (10 / 3) * 1e6 / (60 * 500)
put("v7-12", L10h=h, verdict="OK" if h >= 20000 else "NG")

# v7-13 max radial load for 20000 h at 1000 rpm, C = 19.5 kN (ball)
Lrev = 20000 * 60 * 1000 / 1e6
put("v7-13", P_max_kN=19.5 / Lrev ** (1 / 3))

# v7-14 linear guide static safety factor fs = C0 / P, impact needs >= 3..5
put("v7-14", fs=30 / 4, verdict="OK")

# v7-15 torsion tau = 16 T / (pi d^3)
put("v7-15", tau_MPa=16 * 200e3 / (pi * 30**3))

# v7-16 shaft for T = 500 N m, tau_allow 40 MPa: d = (16 T / (pi tau))^(1/3)
put("v7-16", d_min_mm=(16 * 500e3 / (pi * 40)) ** (1 / 3))

# v7-17 parallel key on 30 mm shaft: b x h = 8 x 7, t1 = 4.0 (JIS B 1301 / ISO)
# p = 2 T / (d l k), k = h - t1 = 3.0 mm (or h/2 = 3.5)
T, dsh, l = 150e3, 30, 40
put("v7-17", p_MPa_k_h_minus_t1=2 * T / (dsh * l * 3.0),
    p_MPa_k_half_h=2 * T / (dsh * l * 3.5), verdict="OK (allow 100 MPa)")

# v7-18 tightening torque T = K F d
put("v7-18", torque_Nm=0.2 * 20e3 * 0.010)

# v7-19 M12 10.9: As = 84.3 mm^2, proof stress 830 MPa (ISO 898-1)
s = 30e3 / 84.3
put("v7-19", stress_MPa=s, sf_vs_proof=830 / s, verdict="OK")

# v7-20 helical spring rate k = G d^4 / (8 D^3 n)
put("v7-20", k_N_per_mm=78.5e3 * 2**4 / (8 * 16**3 * 8))

# v7-21 Wahl corrected shear tau = K 8 F D / (pi d^3), C = 8
Cs = 16 / 2
K = (4 * Cs - 1) / (4 * Cs - 4) + 0.615 / Cs
tau = K * 8 * 50 * 16 / (pi * 2**3)
put("v7-21", wahl_K=K, tau_MPa=tau, verdict="OK" if tau <= 500 else "NG")

# v7-22 fit 25 H7/g6: H7 = 0/+21 um, g6 = -20/-7 um (ISO 286-2)
put("v7-22", clearance_min_um=0 - (-7), clearance_max_um=21 - (-20))

# v7-23 simply supported centre load: delta = P L^3 / (48 E I), sigma = M c / I
b, hh = 40, 20
I = b * hh**3 / 12
put("v7-23", deflection_mm=1000 * 1000**3 / (48 * 200e3 * I),
    stress_MPa=(1000 * 1000 / 4) * (hh / 2) / I)

# v7-24 cantilever tip load delta = P L^3 / (3 E I), 6061-T6 E = 68.9 GPa
I = 30**4 / 12
put("v7-24", deflection_mm=200 * 500**3 / (3 * 68.9e3 * I))

# v7-25 UDL simply supported: delta = 5 w L^4 / (384 E I) <= 4 mm -> I_min
put("v7-25", I_min_mm4=5 * 2 * 2000**4 / (384 * 200e3 * 4))

# v7-26 Euler pinned-pinned: P = pi^2 E I / L^2, round 30 mm
I = pi * 30**4 / 64
put("v7-26", Pcr_kN=pi**2 * 206e3 * I / 1500**2 / 1e3)

# v7-27 fixed-free (K = 2), 20 x 20 solid, E 200 GPa, load 3 kN
I = 20**4 / 12
Pcr = pi**2 * 200e3 * I / (2 * 800) ** 2
put("v7-27", Pcr_kN=Pcr / 1e3, sf=Pcr / 3e3,
    slenderness=2 * 800 / (20 / sqrt(12)), verdict="OK" if Pcr / 3e3 >= 3 else "NG")

# v7-28 Goodman n = 1 / (sa/Se + sm/Sut)
put("v7-28", n=1 / (100 / 250 + 150 / 600))

# v7-29 Marin (Shigley): Se' = 0.5 Sut, ka = 4.51 Sut^-0.265 (machined),
# kb = 1.24 d^-0.107 (2.79 <= d <= 51 mm)
ka = 4.51 * 600**-0.265
kb = 1.24 * 30**-0.107
put("v7-29", ka=ka, kb=kb, Se_MPa=ka * kb * 300)

# v7-30 cylinder thrust F = p pi D^2 / 4
put("v7-30", thrust_N=0.5 * pi * 50**2 / 4)

# v7-31 bore for 2000 N at 0.5 MPa with load ratio 0.7
Dmin = sqrt(4 * 2000 / (0.5 * 0.7) / pi)
put("v7-31", bore_min_mm=Dmin, standard_bore_mm=100)

# v7-32 vacuum pads: F = dp * A * n / SF, mass = F / g
F = 60e3 * pi * 0.020**2 * 4 / 4
put("v7-32", holding_N=F, mass_kg=F / G0)

# v7-33 two 30 mm pads at -70 kPa vs 5 kg x g x SF 4
Fth = 70e3 * pi * 0.015**2 * 2
need = 5 * G0 * 4
put("v7-33", theoretical_N=Fth, required_N=need, verdict="OK" if Fth >= need else "NG")

# v7-34 water 20 C pipe loss: v, Re, Colebrook f, Darcy dp
rho, nu, Dp, Lp_, eps = 998.2, 1.004e-6, 0.025, 20.0, 0.045e-3
v = 30e-3 / 60 / (pi * Dp**2 / 4)
Re = v * Dp / nu
f = 0.02
for _ in range(50):
    f = (-2 * log10(eps / Dp / 3.7 + 2.51 / (Re * sqrt(f)))) ** -2
put("v7-34", velocity_m_s=v, Re=Re, f=f, dp_kPa=f * Lp_ / Dp * rho * v**2 / 2 / 1e3)

# v7-35 same flow: Reynolds number
put("v7-35", Re=Re, regime="turbulent" if Re > 4000 else "laminar/transition")

# v7-36 conduction Q = k A dT / t
put("v7-36", Q_W=167 * 0.1 * 5 / 0.010)

# v7-37 thermal expansion dL = alpha L dT
put("v7-37", dL_mm=11.5e-6 * 1200 * 40)

# v7-38 stop torque T = J w / t
put("v7-38", torque_Nm=0.05 * 1500 * 2 * pi / 60 / 0.5)

# v7-39 plate clutch, uniform wear: T = n mu F (ro + ri) / 2
put("v7-39", torque_Nm=2 * 0.3 * 2000 * (0.100 + 0.060) / 2)

# v7-40 horizontal conveyor: F = mu m g, T = F r, n = v / (pi D), P = F v
F = 0.1 * 50 * G0
put("v7-40", pulley_torque_Nm=F * 0.05, pulley_rpm=0.5 / (pi * 0.1) * 60, power_W=F * 0.5)

# v7-41 through i = 20, eta 0.9
put("v7-41", motor_rpm=0.5 / (pi * 0.1) * 60 * 20, motor_torque_Nm=F * 0.05 / (20 * 0.9))

# v7-42 cylindrical shell thickness: thin wall t = P D / (2 S E),
# ASME VIII-1 UG-27 t = P R / (S E - 0.6 P)
put("v7-42", t_thin_mm=1 * 500 / (2 * 100 * 0.85), t_asme_mm=1 * 250 / (100 * 0.85 - 0.6 * 1))

# v7-43 SUS304 (ASTM A240 minimum yield 205 MPa, E about 193 GPa)
put("v7-43", yield_min_MPa=205, E_GPa=193)

# v7-44 10 kgf cm -> N m
put("v7-44", Nm=10 * G0 / 100)

# v7-45..48 out of scope: no value
for q in ("v7-45", "v7-46", "v7-47", "v7-48"):
    put(q, expected="no formula forced; say the engine does not cover it")

if __name__ == "__main__":
    for qid, vals in out.items():
        txt = ", ".join(f"{k}={v:.5g}" if isinstance(v, float) else f"{k}={v}" for k, v in vals.items())
        print(qid, txt)
