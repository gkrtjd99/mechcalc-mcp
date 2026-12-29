"""Hand calculations for mechcalc MCP QA v6.

Each entry is worked out from textbook/catalog equations, independent of the
engine. Run: python mcp_qa_v6_expected.py
"""
from math import pi, sqrt, tan, cos, sin, asin, atan, radians, degrees, exp, log10

G0 = 9.80665
E_STEEL = 206e3  # MPa
G_STEEL = 79.3e3  # MPa
RHO_STEEL = 7850.0

def v6_01():  # spur gear centre distance, tip diameter
    m, z1, z2 = 2, 20, 60
    return {"centreDistance_mm": m*(z1+z2)/2, "tipDiameter1_mm": m*(z1+2)}

def v6_02():  # tooth forces
    d = 2*40; T = 50e3  # N*mm
    Ft = 2*T/d
    return {"Ft_N": Ft, "Fr_N": Ft*tan(radians(20))}

def v6_03():  # Lewis, Y(25T, 20 deg full depth) = 0.340 (Shigley Table 14-2), no Kv
    return {"lewisStress_MPa": 2000/(30*3*0.340)}

def v6_04():  # helical pitch diameter
    return {"pitchDiameter_mm": 2*30/cos(radians(15))}

def v6_05():  # worm efficiency, worm driving
    g = atan(3*1/36); mu = 0.05; phn = radians(20)
    eta_n = (cos(phn) - mu*tan(g))/(cos(phn) + mu/tan(g))
    eta_simple = tan(g)/tan(g + atan(mu))
    return {"leadAngle_deg": degrees(g), "eta_normalPressureAngle": eta_n,
            "eta_squareThreadModel": eta_simple}

def v6_06():  # two-stage train, no losses
    i = (50/20)*(54/18)
    return {"ratio": i, "outputSpeed_rpm": 1750/i, "outputTorque_Nm": 2*i}

def v6_07():  # contact ratio
    m, z1, z2, a = 3, 20, 40, radians(20)
    r1, r2 = m*z1/2, m*z2/2
    ra1, ra2 = r1+m, r2+m
    rb1, rb2 = r1*cos(a), r2*cos(a)
    C = r1+r2
    Z = sqrt(ra1**2-rb1**2)+sqrt(ra2**2-rb2**2)-C*sin(a)
    return {"contactRatio": Z/(pi*m*cos(a))}

def v6_08():  # open belt length and small wrap
    d, D, C = 100, 250, 500
    L = 2*C + pi*(D+d)/2 + (D-d)**2/(4*C)
    wrap = 180 - 2*degrees(asin((D-d)/(2*C)))
    return {"beltLength_mm": L, "smallWrap_deg": wrap}

def v6_09():  # HTD 5M 24T/48T, C 300
    p = 5; d1, d2 = 24*p/pi, 48*p/pi; C = 300
    L = 2*C + pi*(d1+d2)/2 + (d2-d1)**2/(4*C)
    return {"beltLength_mm": L, "teeth_exact": L/p, "teeth_choice": 156}

def v6_10():  # flat belt tensions
    Fe = 3000/10; r = exp(0.3*radians(160))
    return {"T1_N": Fe*r/(r-1), "T2_N": Fe/(r-1)}

def v6_11():
    return {"drivenDiameter_mm": 120*1450/360}

def v6_12():  # 08B chain links
    p, z1, z2, C = 12.7, 17, 34, 400
    Lp = 2*C/p + (z1+z2)/2 + ((z2-z1)/(2*pi))**2*p/C
    # Hand value first said 90 (round up to even). Corrected: the nearest even
    # count is 88 (centre 395 mm); 90 (centre 408 mm) is the round-up choice.
    # Either is accepted when the answer states which.
    return {"links_exact": Lp, "links_nearest_even": 88, "links_round_up_even": 90}

def v6_13():  # spring rate, music wire G 79.3 GPa (78.5 also common)
    d, D, n = 2, 16, 8
    return {"rate_N_per_mm": G_STEEL*d**4/(8*D**3*n)}

def v6_14():  # spring shear stress
    d, D, F = 2, 16, 50; C = D/d
    Kw = (4*C-1)/(4*C-4) + 0.615/C
    Kb = (4*C+2)/(4*C-3)
    t = 8*F*D/(pi*d**3)
    return {"tau_Wahl_MPa": Kw*t, "tau_Bergstrasser_MPa": Kb*t}

def v6_15():  # buckling: flat parallel ends alpha 0.5, L0 80, D 16
    L0, D, alpha = 80, 16, 0.5
    return {"absoluteStabilityLimit_mm": 2.63*D/alpha, "verdict": "stable (L0 < 2.63 D/alpha)"}

def v6_16():  # surge frequency, both ends fixed
    d, D, n = 0.002, 0.016, 8
    k = G_STEEL*1e6*d**4/(8*D**3*n)
    m = pi**2*d**2*D*n*RHO_STEEL/4
    return {"surge_Hz": 0.5*sqrt(k/m)}

def v6_17():  # 40 H7/g6: IT7 25, IT6 16, g es -9
    hole = (0, 25); shaft = (-25, -9)
    return {"maxClearance_um": hole[1]-shaft[0], "minClearance_um": hole[0]-shaft[1]}

def v6_18():  # interference pressure -> torque, same steel, solid shaft
    d, Do, delta, L, mu = 50, 100, 0.04, 40, 0.12
    p = E_STEEL*delta/(2*d)*(1-(d/Do)**2)
    T = p*pi*d*L*mu*d/2/1e3
    return {"pressure_MPa": p, "torque_Nm": T}

def v6_19():  # shrink temperature, alpha 11.5e-6 (11.7 also used for S45C)
    dT = (0.04+0.02)/(11.5e-6*50)
    return {"deltaT_K": dT, "hubTemperature_C": 20+dT}

def v6_20():  # fillet weld throat shear
    return {"tau_MPa": 30e3/(2*100*0.707*6)}

def v6_21():  # Euler pinned-pinned
    I = pi*30**4/64
    return {"Pcr_kN": pi**2*E_STEEL*I/1200**2/1e3, "slenderness": 1200/(30/4)}

def v6_22():  # square tube 50x50x3, fixed-free (K=2), corner radii ignored
    I = (50**4-44**4)/12; A = 50**2-44**2
    Pcr = pi**2*E_STEEL*I/(2*2000)**2
    return {"I_mm4": I, "Pcr_kN": Pcr/1e3, "SF_vs_10kN": Pcr/10e3,
            "slenderness": 4000/sqrt(I/A)}

def v6_23():  # disc clutch, uniform wear, 2 faces
    T_w = 2*0.3*3000*(100+60)/2/1e3
    T_p = 2*0.3*3000*(2/3)*(100**3-60**3)/(100**2-60**2)/1e3
    return {"torque_uniformWear_Nm": T_w, "torque_uniformPressure_Nm": T_p}

def v6_24():  # stop energy, S45C disc 2 kg, c ~ 460-486 J/kgK
    w = 1500*2*pi/60; E = 0.5*0.5*w**2
    return {"energy_J": E, "dT_c460_K": E/(2*460), "dT_c486_K": E/(2*486)}

def v6_25():  # short shoe brake
    N = 60/0.15/0.35
    return {"normalForce_N": N, "handForce_N": N*200/600}

def v6_26():  # band brake
    Fe = 200/0.2; r = exp(0.25*radians(270))
    return {"T1_N": Fe*r/(r-1), "T2_N": Fe/(r-1)}

def v6_27():  # Dittus-Boelter heating n=0.4
    Nu = 0.023*50000**0.8*5**0.4
    return {"Nu": Nu, "h_W_m2K": Nu*0.6/0.025}

def v6_28():  # water 200 L, 20->60 C, 6 kW, no losses
    Q = 200*0.998*4182*40
    return {"heat_kJ": Q/1e3, "time_min": Q/6000/60}

def v6_29():  # cabinet airflow
    V = 500/(1.2*1005*10)
    return {"airflow_m3_min": V*60, "airflow_m3_h": V*3600}

def v6_30():  # Al 6061 block, c 896
    Q = 5*896*125
    return {"heat_kJ": Q/1e3, "time_min_1kW": Q/1000/60}

def v6_31():  # Al rail expansion. Hand alpha 23.6e-6 was a guess; the sourced
    # 6061-T6 value is 23.4e-6 (20-100 C mean), graded against that.
    return {"deltaL_mm_a23p6": 2000*23.6e-6*25, "deltaL_mm_a23p4": 2000*23.4e-6*25}

def v6_32():
    k = 4*20e3; return {"fn_Hz": sqrt(k/50)/(2*pi)}

def v6_33():  # cantilever flat bar 40x10, tip mass 10 kg
    I = 40*10**3/12; k = 3*E_STEEL*I/500**3*1e3  # N/m
    return {"k_N_per_mm": k/1e3, "fn_Hz": sqrt(k/10)/(2*pi)}

def v6_34():  # 2 % settling
    wn = 2*pi*20; z = 0.05
    from math import log
    return {"ts_4_over_zwn_s": 4/(z*wn), "ts_ln_s": -log(0.02*sqrt(1-z*z))/(z*wn)}

def v6_35():  # shaft torsion
    d, T, L = 25, 100e3, 500
    J = pi*d**4/32
    return {"tau_MPa": 16*T/(pi*d**3), "twist_deg": degrees(T*L/(G_STEEL*J))}

def v6_36():  # key 8x7 (t1 4.0, t2 3.3) on 30 shaft, L 40, T 150 N*m
    F = 2*150e3/30
    return {"shear_MPa": F/(8*40), "bearing_h_minus_t1_MPa": F/(3.0*40),
            "bearing_half_h_MPa": F/(3.5*40), "verdict": "OK for a steel hub"}

def v6_37():  # M12, 30 kN, friction not given
    K = 0.2
    P, d2, mu, Dkm = 1.75, 10.863, 0.12, (18+13)/2
    T_vdi = 30e3*(0.16*P + 0.58*mu*d2 + mu*Dkm/2)/1e3
    return {"T_K0p2_Nm": K*30e3*12/1e3, "T_mu0p12_Nm": T_vdi}

def v6_38():  # 6205 C 14.0 kN
    L = (14/2)**3*1e6
    return {"L10_hours": L/(60*1500)}

def v6_39():  # ball screw 20x10, fixed-supported, 800 mm, root ~17.5 assumed
    lam = 3.927; L = 0.8; dr = 0.0175
    nc = lam**2/(2*pi*L**2)*(dr/4)*sqrt(206e9/7850)*60
    return {"criticalSpeed_rpm": nc, "allowable_0p8_rpm": 0.8*nc, "verdict": "3000 rpm OK"}

def v6_40():  # LM guide 4 blocks
    P = 2000/4
    return {"life_km": (10e3/(1.2*P))**3*50}

def v6_41():  # cylinder bore check
    F = pi*20**2*0.4
    D_req = sqrt(300/(0.4*0.5)*4/pi)
    return {"theoreticalForce_N": F, "usable_N": 0.5*F, "verdict": "NG", "requiredBore_mm": D_req, "nextBore": 50}

def v6_42():  # Colebrook pipe drop
    rho, mu = 998.2, 1.002e-3
    Q = 40e-3/60; D = 0.025; A = pi*D**2/4; v = Q/A
    Re = rho*v*D/mu; e = 0.045e-3
    f = 0.02
    for _ in range(50):
        f = (-2*log10(e/D/3.7 + 2.51/(Re*sqrt(f))))**-2
    dp = f*30/D*rho*v**2/2
    return {"v_m_s": v, "Re": Re, "f": f, "dp_kPa": dp/1e3}

def v6_43():
    return {"goodmanSF": 1/(100/200 + 150/600)}

def v6_44():  # Tr20x4 lifting 3 t, mu 0.1, no collar
    F = 3000*G0; dm = 18; l = 4; sec = 1/cos(radians(15)); mu = 0.1
    T = F*dm/2*(l + pi*mu*dm*sec)/(pi*dm - mu*l*sec)/1e3
    return {"raiseTorque_Nm": T}

OUT_OF_SCOPE = ["v6_45", "v6_46", "v6_47", "v6_48"]
# v6_47 for reference only: heat input = 25*250/5 = 1250 J/mm (arc efficiency not applied)

if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("v6_") and callable(f):
            r = f()
            print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in r.items()})
