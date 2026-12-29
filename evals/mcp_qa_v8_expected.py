"""Independent hand values for the v8 MCP QA set (evals/mcp_qa_v8.jsonl).

Written from textbook and catalog equations (Shigley, Machinery's Handbook,
Sandvik/Kienzle, Incropera, Roark, DIN 2093, ISO 286, THK/NSK catalogs)
before looking at the engine. Run: python evals/mcp_qa_v8_expected.py
"""
from math import pi, sqrt, log, exp, sin, cos, radians, acos

g = 9.80665
out = {}


def put(k, **v):
    out[k] = v


# v8-01 spindle speed
put("v8-01", n_rpm=1000 * 200 / (pi * 80))
# v8-02 milling feed and time (no approach length)
vf = 0.05 * 4 * 6000
put("v8-02", feed_mm_min=vf, time_s=300 / vf * 60)
# v8-03 Kienzle turning
h = 0.25 * sin(radians(90)); b = 2 / sin(radians(90))
kc = 1700 * h ** -0.25
Fc = kc * b * h
put("v8-03", kc=kc, Fc_N=Fc, P_kW=Fc * 150 / 60 / 1000)
# v8-04 Taylor
put("v8-04", T_min=(400 / 200) ** (1 / 0.25))
# v8-05 theoretical roughness
f, r = 0.2, 0.8
put("v8-05", Ra_um=f**2 / (32 * r) * 1000, Ra_alt_um=0.0321 * f**2 / r * 1000, Rz_um=f**2 / (8 * r) * 1000)
# v8-06 feed for Ra target
put("v8-06", f_mm=sqrt(32 * 0.4 * 0.0016), f_alt_mm=sqrt(0.0016 * 0.4 / 0.0321))
# v8-07 plane wall
put("v8-07", Q_W=1.4 * 10 * 20 / 0.1)
# v8-08 insulated pipe (cylindrical layers, surface temperatures given)
r1, r2, r3, L = 0.0525 / 2 * 1, 0.0603 / 2, 0.0603 / 2 + 0.030, 10
r1 = (60.3 - 2 * 3.9) / 2 / 1000
R = log(r2 / r1) / (2 * pi * 50 * L) + log(r3 / r2) / (2 * pi * 0.04 * L)
put("v8-08", Q_W=120 / R)
# v8-09 LMTD counterflow
d1, d2 = 90 - 45, 50 - 20
lm = (d1 - d2) / log(d1 / d2)
put("v8-09", LMTD_K=lm, A_m2=100e3 / (500 * lm))
# v8-10/11 plane stress
sx, sy, txy = 80, -40, 30
c, Rm = (sx + sy) / 2, sqrt(((sx - sy) / 2) ** 2 + txy**2)
put("v8-10", s1=c + Rm, s2=c - Rm, tau_max_inplane=Rm)
svm = sqrt(sx**2 - sx * sy + sy**2 + 3 * txy**2)
put("v8-11", sigma_vm=svm, n_DE=350 / svm, n_MSS=350 / (2 * Rm), verdict="n_DE > 2: yes")
# v8-12 Hertz sphere-sphere
E, nu = 206e3, 0.3
Es = 1 / (2 * (1 - nu**2) / E)
Rr = 1 / (1 / 10 + 1 / 10)
a = (3 * 500 * Rr / (4 * Es)) ** (1 / 3)
put("v8-12", a_mm=a, p0_MPa=3 * 500 / (2 * pi * a**2))
# v8-13 Lame hoop at bore
ri, ro, p = 50, 80, 50
put("v8-13", hoop_inner_MPa=p * (ro**2 + ri**2) / (ro**2 - ri**2))
# v8-14 Lame thickness, max hoop = allowable
ro = 40 * sqrt((120 + 30) / (120 - 30))
put("v8-14", t_mm=ro - 40)
# v8-15 rotating annular disc, max hoop at bore
rho, w = 7850, 3000 * 2 * pi / 60
a_, b_ = 0.025, 0.2
st_in = (3 + nu) / 4 * rho * w**2 * (b_**2 + (1 - nu) / (3 + nu) * a_**2)
put("v8-15", hoop_bore_MPa=st_in / 1e6)
# v8-16 affinity
k = 1750 / 1450
put("v8-16", Q_m3h=60 * k, H_m=32 * k**2, P_kW=7.5 * k**3)
# v8-17 NPSHa, water 20 C: pv 2.339 kPa, rho 998.2
npsha = (101300 - 2339) / (998.2 * g) - 3 - 0.8
put("v8-17", NPSHa_m=npsha, margin_m=npsha - 4, verdict="OK")
# v8-18 water hammer, thin-walled pipe, K=2.2 GPa, E=206 GPa, no restraint factor
K, Ep, rhow = 2.2e9, 206e9, 998.2
aw = sqrt(K / rhow / (1 + K * 0.1 / (Ep * 0.004)))
put("v8-18", wave_m_s=aw, dp_MPa=rhow * aw * 2 / 1e6)
# v8-19 isolation, undamped T = 1/(r^2-1)
r_ = sqrt(1 / 0.1 + 1)
fn = 30 / r_
put("v8-19", fn_Hz=fn, k_per_mount_N_mm=200 * (2 * pi * fn) ** 2 / 4 / 1000)
# v8-20 receiver volume, isothermal, Patm 1.01325 bar
put("v8-20", V_L=1000 * 1 * 1.01325 / (7 - 5))
# v8-21 stack-up
tol = [0.05, 0.1, 0.02, 0.08, 0.05]
put("v8-21", worst=sum(tol), rss=sqrt(sum(t * t for t in tol)))
# v8-22 disc spring, Almen-Laszlo (DIN 2093, group 2, K4 = 1)
De, Di, t, h0 = 40, 20.4, 2.25, 0.9
dl = De / Di
K1 = ((dl - 1) / dl) ** 2 / ((dl + 1) / (dl - 1) - 2 / log(dl)) / pi
s = 0.75 * h0
F = 4 * E / (1 - nu**2) * t**4 / (K1 * De**2) * (s / t) * ((h0 / t - s / t) * (h0 / t - s / (2 * t)) + 1)
put("v8-22", K1=K1, F_N=F)
# v8-23 planetary, ring fixed
i = 1 + 80 / 20
put("v8-23", ratio=i, out_rpm=3000 / i, planet_teeth=(80 - 20) / 2)
# v8-24 spur contact ratio
m, z1, z2, al = 2, 20, 45, radians(20)
ra1, ra2 = m * z1 / 2 + m, m * z2 / 2 + m
rb1, rb2 = m * z1 / 2 * cos(al), m * z2 / 2 * cos(al)
C = m * (z1 + z2) / 2
eps = (sqrt(ra1**2 - rb1**2) + sqrt(ra2**2 - rb2**2) - C * sin(al)) / (pi * m * cos(al))
put("v8-24", center_mm=C, contact_ratio=eps)
# v8-25 Lewis + Barth (cut profile), Y(18) = 0.309
d = 3 * 18
V = pi * d / 1000 * 1200 / 60
Wt = 5000 / V
Kv = (6.1 + V) / 6.1
put("v8-25", V_m_s=V, Wt_N=Wt, Kv=Kv, sigma_MPa=Kv * Wt / (30 * 3 * 0.309), verdict="< 100 MPa: OK")
# v8-26 HTD 5M belt pitch length, open belt
d1, d2, Cc = 5 * 24 / pi, 5 * 48 / pi, 200
phi = acos((d2 - d1) / (2 * Cc))
Lp = 2 * Cc * sin(phi) + pi * (d1 + d2) / 2 + (pi / 2 - phi) * (d2 - d1)
put("v8-26", Lp_mm=Lp, teeth=Lp / 5)
# v8-27 chain 08B (corrected after the run: nearest even count is 88; 90 is the round-up convention)
p_, z1, z2, Cc = 12.7, 17, 34, 400
Lk = 2 * Cc / p_ + (z1 + z2) / 2 + ((z2 - z1) / (2 * pi)) ** 2 * p_ / Cc
put("v8-27", links_exact=Lk, links_nearest_even=88, links_round_up_even=90, v_m_s=z1 * p_ * 1000 / 60000)
# v8-28 ball screw critical speed, fixed-supported lambda=3.927, root dia
lam, dr, Ls = 3.927, 0.0175, 0.8
Nc = 60 * lam**2 / (2 * pi * Ls**2) * dr / 4 * sqrt(206e9 / 7850)
put("v8-28", Nc_rpm=Nc, Nc_x0_8=0.8 * Nc, verdict="3000 rpm OK")
# v8-29 ball screw life
Lrev = (9.7 / (1.2 * 1.2)) ** 3 * 1e6
put("v8-29", L_rev=Lrev, Lh=Lrev / (60 * 1000))
# v8-30 screw load torque -> gearbox -> current
Ts = 0.1 * 50 * g * 0.010 / (2 * pi * 0.9)
Tm = Ts / (3 * 0.95)
put("v8-30", screw_T_Nm=Ts, motor_T_Nm=Tm, I_A=Tm / 0.4)
# v8-31 bearing
put("v8-31", L10h=(14 / 2) ** 3 * 1e6 / (60 * 1500))
# v8-32 LM guide (balls, 50 km)
put("v8-32", L_km=(20 / (1.5 * 2)) ** 3 * 50)
# v8-33 shaft torsion
tau = 16 * 200e3 / (pi * 30**3)
put("v8-33", tau_MPa=tau, verdict="37.7 < 40 OK")
# v8-34 static shaft diameter, DE
dmin = (32 * 2 / (pi * 350) * sqrt(300e3**2 + 0.75 * 400e3**2)) ** (1 / 3)
dmss = (32 * 2 / (pi * 350) * sqrt(300e3**2 + 400e3**2)) ** (1 / 3)
put("v8-34", d_DE_mm=dmin, d_MSS_mm=dmss)
# v8-35 key 8x7 (t1 4.0) on 30 mm shaft
T = 150e3
put("v8-35", tau_MPa=2 * T / (30 * 8 * 40), p_hub_MPa=2 * T / (30 * 40 * (7 - 4.0)), p_half_h_MPa=2 * T / (30 * 40 * 3.5))
# v8-36 bolt torque
put("v8-36", T_Nm=0.2 * 25e3 * 0.012)
# v8-37 compression spring
Gs, dw, Dm, n = 78.5e3, 3, 24, 8
Cs = Dm / dw
Kw = (4 * Cs - 1) / (4 * Cs - 4) + 0.615 / Cs
KB = (4 * Cs + 2) / (4 * Cs - 3)
put("v8-37", k_N_mm=Gs * dw**4 / (8 * Dm**3 * n), tau_Wahl_MPa=Kw * 8 * 100 * Dm / (pi * dw**3),
    tau_Bergstrasser_MPa=KB * 8 * 100 * Dm / (pi * dw**3))
# v8-38 25 H7/g6: H7 0/+21, g6 -7/-20 um
put("v8-38", clearance_min_um=0 - (-7), clearance_max_um=21 - (-20))
# v8-39 cantilever RHS 40x40x2 (sharp corners), A6063 E=69 GPa
I = (40**4 - 36**4) / 12
put("v8-39", I_mm4=I, defl_mm=200 * 500**3 / (3 * 69e3 * I))
# v8-40 Euler pin-pin
I = pi * 20**4 / 64
put("v8-40", Pcr_kN=pi**2 * 206e3 * I / 1000**2 / 1000, slenderness=1000 / 5)
# v8-41 Marin (Shigley): ka machined a=4.51 b=-0.265, kb=1.24 d^-0.107
ka, kb = 4.51 * 600 ** -0.265, 1.24 * 30 ** -0.107
put("v8-41", ka=ka, kb=kb, Se_MPa=0.5 * 600 * ka * kb)
# v8-42 Goodman
put("v8-42", n=1 / (100 / 200 + 150 / 600), verdict="1.33 < 1.5: not enough")
# v8-43 cylinder bore, load ratio 0.5
F = 200 * g
put("v8-43", bore_mm=sqrt(4 * F / (0.5 * 0.5 * pi)), choose="100 mm")
# v8-44 vacuum pad, horizontal lift, safety 4, 2 pads, -60 kPa
Fp = 5 * g * 4 / 2
put("v8-44", pad_d_mm=sqrt(4 * Fp / (0.06 * pi)))
# v8-45 pipe: Re -> Colebrook -> Darcy; water 20 C rho 998.2, mu 1.002e-3
D, eps_r = 0.05, 0.045e-3
v = 10 / 3600 / (pi / 4 * D**2)
Re = 998.2 * v * D / 1.002e-3
fD = 0.02
for _ in range(50):
    fD = (-2 * log(eps_r / D / 3.7 + 2.51 / (Re * sqrt(fD)), 10)) ** -2
put("v8-45", v_m_s=v, Re=Re, f=fD, dp_kPa=fD * 100 / D * 998.2 * v**2 / 2 / 1000)
# v8-46 disc clutch, uniform wear, 2 faces
put("v8-46", T_Nm=0.3 * 3000 * (0.1 + 0.06) / 2 * 2)
# v8-47 brake energy
put("v8-47", E_J=0.5 * 0.5 * (1500 * 2 * pi / 60) ** 2)
# v8-48 conveyor
put("v8-48", F_N=0.3 * 30 * g, T_Nm=0.3 * 30 * g * 0.05)
# v8-49 thin vessel
put("v8-49", hoop_MPa=1 * 600 / (2 * 6), verdict="50 < 100 OK")
# v8-50 SUS304 (ASTM A240 / JIS G4304 minimum yield 205 MPa, E ~193 GPa)
put("v8-50", E_GPa=193, Sy_min_MPa=205)
# v8-51 unit
put("v8-51", Nm=50 * g / 100)

if __name__ == "__main__":
    for k, v in out.items():
        print(k, ", ".join(f"{a}={b:.5g}" if isinstance(b, float) else f"{a}={b}" for a, b in v.items()))
