#!/usr/bin/env python3
"""IED final analysis: generator-loaded operating points of the manufactured 7-inch turbine at the pool-test velocities.

Reads the original project files READ-ONLY and the team's bench workbook (inputs/Motor_Bench_Testing.xlsx); writes only inside this
folder (extracted/, results/, plots/).  Every number written carries its provenance in README.md (column dictionary).

What it does
 1. Pool test (measured): recomputes velocity, unloaded rpm and unloaded tip-speed ratio from distance / revolutions / time.
 2. Generator (measured): fits the open-circuit and 5.6-ohm loaded bench data; derives internal resistance, back-EMF constant and
    the copper-loss resisting-torque coefficient directly from the bench data, and compares them with every GL60 value on record.
 3. Recovered simulation data: extracts the 7-in Trial 1 design, the BEM Cp / Cq / torque curves of the 8-in designs, the v5
    diameter study (incl. the v5 blade scaled to 7 in) and the NeuralFoil polar Reynolds coverage to CSV.
 4. Loaded operating points: no turbine torque curve exists for the manufactured rotor at these Reynolds numbers, so the
    equilibrium T_turbine = T_generator is BOUNDED, not predicted: the turbine power at a given speed cannot exceed the ideal-rotor
    limit with wake rotation (Glauert, function of tip-speed ratio) or the Betz limit; the loaded speed lies between 0 (stall) and
    the speed where the generator absorbs that bound.
 5. Plots: torque vs rpm with the bound curves and generator line; 8-hour energy: workbook estimate vs physical limits vs bound."""
import csv, json, math, os
import numpy as np
import openpyxl
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__)); CAD = os.path.dirname(HERE)
P = lambda *a: os.path.join(CAD, *a)
XLSX = os.path.join(HERE, "inputs", "Motor_Bench_Testing.xlsx")
os.makedirs(os.path.join(HERE, "extracted"), exist_ok=True); os.makedirs(os.path.join(HERE, "results"), exist_ok=True); os.makedirs(os.path.join(HERE, "plots"), exist_ok=True)

# ----------------------------------------------------------------- constants (provenance in README)
D_IN = 7.0; R = D_IN * 0.0254 / 2; A = math.pi * R ** 2                     # manufactured rotor (team statement)
RHO, RHO_RANGE = 998.0, (997.0, 999.1)                                     # fresh water 15-25 C (pool temperature not recorded)
NU, NU_RANGE = 1.0e-6, (0.89e-6, 1.14e-6)                                  # kinematic viscosity 25 C .. 15 C
R_LOAD = 5.6
C_USER = 0.0000350752                                                      # team's calibration: P_load = C * rpm^2  (W)
K_USER = 0.000664                                                          # team's torque model: T = K * rpm  (N m)
POLE_PAIRS = 14                                                            # GL60, 24N28P (research_electrical_v3.md)
COGGING_INFERRED = 0.024                                                   # N m; inferred from the GL60 II listing, never measured
BETZ = 16 / 27
USER_TABLE = [(0.156250, 43.750), (0.177725, 56.872), (0.215827, 77.698), (0.292398, 111.111),
              (0.303644, 121.457), (0.308008, 123.203), (0.324675, 129.870), (0.350467, 140.187)]
w_ = lambda rpm: np.asarray(rpm) * 2 * math.pi / 60

def wcsv(name, rows, header):
    with open(os.path.join(HERE, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

# ================================================================= 1. pool test (measured)
wb = openpyxl.load_workbook(XLSX, data_only=True); ws = wb.worksheets[0]
pool = []
for r in range(2, 10):
    d, n, t = ws[f"Q{r}"].value, ws[f"R{r}"].value, ws[f"S{r}"].value
    x0, x1 = ws[f"X{r - 4}"].value if r >= 6 else None, ws[f"Y{r - 4}"].value if r >= 6 else None   # S6..S9 = Y2..Y5 - X2..X5 (video stamps)
    pool.append(dict(row=r, d=float(d), N=float(n), t=float(t), t_source=("video stamps %.2f -> %.2f s" % (x0, x1)) if x0 is not None else "time entered directly",
                     V_wb=float(ws[f"U{r}"].value), rpm_wb=float(ws[f"T{r}"].value), P_wb=float(ws[f"V{r}"].value), E_wb=float(ws[f"W{r}"].value)))
pool.sort(key=lambda p: p["V_wb"])
for p, (Vu, rpmu) in zip(pool, USER_TABLE):
    p["V"] = p["d"] / p["t"]; p["rpm0"] = 60 * p["N"] / p["t"]; p["tsr0"] = 2 * math.pi * R * p["N"] / p["d"]
    assert abs(p["V"] - Vu) < 1e-5 and abs(p["rpm0"] - rpmu) < 1e-3, (p, Vu, rpmu)               # workbook == table in the request
    assert abs(p["V"] - p["V_wb"]) < 1e-7 and abs(p["rpm0"] - p["rpm_wb"]) < 1e-6        # cached workbook values carry ~10 digits

# ================================================================= 2. generator bench data (measured)
oc = [(float(ws[f"A{r}"].value), float(ws[f"B{r}"].value)) for r in range(2, 19) if ws[f"A{r}"].value is not None]
ld = [(float(ws[f"L{r}"].value), float(ws[f"M{r}"].value)) for r in range(2, 20) if ws[f"L{r}"].value is not None]
assert all(abs(ws[f"N{r}"].value - R_LOAD) < 1e-12 for r in range(2, 20))
oc, ld = np.array(oc), np.array(ld)

def fit(oc, ld):
    a = (oc[:, 0] @ oc[:, 1]) / (oc[:, 0] @ oc[:, 0])                          # V_oc = a * rpm (through origin)
    b = (ld[:, 0] @ ld[:, 1]) / (ld[:, 0] @ ld[:, 0])                          # V_load = b * rpm (through origin)
    x = ld[:, 0] ** 2; Pl = ld[:, 1] ** 2 / R_LOAD; c = (x @ Pl) / (x @ x)        # P_load = c * rpm^2 (through origin, on power)
    a1, a0 = np.polyfit(oc[:, 0], oc[:, 1], 1)
    Ri = R_LOAD * (a / b - 1)
    k = a * b / R_LOAD * 60 / (2 * math.pi)                                    # copper-loss torque: T w = V_oc I = V_oc V_load / R_L
    return dict(a=a, b=b, c=c, a1=a1, a0=a0, Ri=Ri, k=k, KV_peak=1 / (math.sqrt(2) * a))
G = fit(oc, ld)
rng = np.random.default_rng(20261202); BS = []
for _ in range(4000):
    BS.append(fit(oc[rng.integers(0, len(oc), len(oc))], ld[rng.integers(0, len(ld), len(ld))]))
ci = {k: (float(np.percentile([b[k] for b in BS], 2.5)), float(np.percentile([b[k] for b in BS], 97.5))) for k in G}
Pl = ld[:, 1] ** 2 / R_LOAD; ratio = Pl / ld[:, 0] ** 2
gen = dict(n_open_circuit=len(oc), n_loaded=len(ld), rpm_range_open=[float(oc[:, 0].min()), float(oc[:, 0].max())], rpm_range_loaded=[float(ld[:, 0].min()), float(ld[:, 0].max())],
           electrical_frequency_Hz=[POLE_PAIRS * float(min(oc[:, 0].min(), ld[:, 0].min())) / 60, POLE_PAIRS * float(max(oc[:, 0].max(), ld[:, 0].max())) / 60],
           fit={k: float(v) for k, v in G.items()}, ci95_bootstrap=ci, team_c=C_USER, team_k=K_USER,
           c_vs_team_pct=(G["c"] / C_USER - 1) * 100, k_vs_team_pct=(G["k"] / K_USER - 1) * 100,
           loaded_point_scatter_of_P_over_rpm2_pct=float(np.std(ratio) / np.mean(ratio) * 100),
           Ri_with_intercept_fit_at_rpm={str(r_): float(R_LOAD * ((G["a1"] * r_ + G["a0"]) / (G["b"] * r_) - 1)) for r_ in (40, 60, 100, 140)},
           k_with_intercept_fit_at_rpm={str(r_): float((G["a1"] * r_ + G["a0"]) * G["b"] * r_ / R_LOAD / (r_ * 2 * math.pi / 60) / r_) for r_ in (40, 60, 100, 140)})
# what each recorded GL60 constant implies when combined with the team's measured calibration C_USER
recorded = [("KV 25 rpm/V (product name)", 25.0), ("Ke 44.30 V/krpm (AifitLab listing) -> KV 22.6", 1000 / 44.30), ("KV 21.5 rpm/V (manufacturer 24 V chart, digitized)", 21.5)]
gen["implied_Ri_from_team_calibration"] = {name: float(math.sqrt((1 / (kv * math.sqrt(2))) ** 2 * R_LOAD / C_USER) - R_LOAD) for name, kv in recorded}
gen["eta_el_copper_only"] = float(R_LOAD / (R_LOAD + G["Ri"]))
json.dump(gen, open(os.path.join(HERE, "results", "bench_generator_fit.json"), "w"), indent=1)
K_NOM = K_USER                                                               # team model (agrees with the bench fit, see JSON)
K_LO = min(ci["k"][0], K_USER)                                               # lowest resisting torque consistent with the bench data
K_HI = max(ci["k"][1], C_USER * (R_LOAD + gen["implied_Ri_from_team_calibration"]["KV 21.5 rpm/V (manufacturer 24 V chart, digitized)"]) / R_LOAD * 60 / (2 * math.pi))

# ================================================================= 3. recovered simulation data -> CSV
T1 = json.load(open(P("turbine_redesign_v3", "model", "trial1_reconstruction.json")))
wcsv("extracted/trial1_7in_strips_reconstructed.csv",
     [[s["strip"], round(s["r"] * 1000, 3), round(s["c"] * 1000, 3), round(s["twist"], 3), round(s["phi"], 3), round(s["lam_r"], 4), round(s["a"], 5), round(s["ap"], 5),
       round(s["F"], 5), round(s["dT"], 6), round(s["W"], 4), round(s["Re"], 0)] for s in T1["strips"]],
     ["strip", "r_mm", "chord_mm", "twist_deg", "inflow_angle_deg", "local_tsr", "axial_induction_a", "tangential_induction_ap", "prandtl_F", "strip_torque_Nm", "W_mps", "Re"])
t1 = {k: T1[k] for k in ("R", "rh", "omega", "rpm", "lam", "T", "Pw", "Cp")}
wcsv("extracted/trial1_7in_design_point.csv",
     [["design flow velocity", T1["inputs"]["Vd"], "m/s"], ["tip radius", T1["R"] * 1000, "mm"], ["hub radius", T1["rh"] * 1000, "mm"], ["blades", T1["inputs"]["B"], "-"],
      ["rotor speed", T1["rpm"], "rpm"], ["tip-speed ratio", T1["lam"], "-"], ["shaft torque", T1["T"], "N m"], ["water power", T1["Pw"], "W"], ["Cp", T1["Cp"], "-"],
      ["Cq = Cp / TSR", T1["Cp"] / T1["lam"], "-"], ["shaft power", T1["T"] * T1["omega"], "W"], ["polar (unidentified section)", "CL 1.0, CD 0.0127 at alpha 5 deg, Re 2e5", ""],
      ["rho / nu", f"{T1['inputs']['rho']} / {T1['inputs']['nu']}", "kg/m3 / m2/s"],
      ["lambda_run (exported cell; derivation not recoverable)", 6.493, "-"]], ["quantity", "value", "unit"])
CR = json.load(open(P("turbine_lowflow_v4", "model", "coupled_results.json"))); rows = []
for key in ("new", "v31", "orig"):
    for V, pv in CR["designs"][key]["res"]["perV"].items():
        V = float(V)
        for lam, cp, Q, T in zip(pv["lam"], pv["cp"], pv["Q"], pv["T"]):
            rows.append([key, CR["designs"][key]["name"], V, round(lam, 3), round(cp, 5), round(cp / lam, 5), round(Q, 6), round(T, 4),
                         round(lam * V / 0.1016 * 60 / (2 * math.pi), 2), round(Q * lam * V / 0.1016, 5)])
wcsv("extracted/bem_curves_8in_v4_designs.csv", rows, ["design_key", "design", "V_mps", "TSR", "Cp", "Cq", "torque_Nm", "thrust_N", "rpm", "shaft_power_W"])
CT = json.load(open(P("turbine_simple_v5", "out", "slides", "cp_tsr_v5.json"))); rows = []
for V, c in CT["curves"].items():
    for lam, cp in zip(c["lam"], c["cp"]):
        rows.append([float(V), lam, round(cp, 5), round(cp / lam, 5), round(cp / lam * 0.5 * 1000 * math.pi * 0.1016 ** 3 * float(V) ** 2, 6), round(lam * float(V) / 0.1016 * 60 / (2 * math.pi), 2)])
wcsv("extracted/bem_cp_tsr_v5_8in.csv", rows, ["V_mps", "TSR", "Cp", "Cq", "torque_Nm", "rpm"])
S5 = json.load(open(P("turbine_simple_v5", "out", "v5_summary_results.json"))); rows = []
for Dk, d in S5["diameter"].items():
    rows.append([Dk, round(d["R_mm"], 2), round(d["hub_ratio"], 3)] + [round(x, 4) for x in d["P"]] + [d["min_start"], d["min_sustain"], round(d["cp_peak"]["0.5"], 4), round(d["cp_peak"]["1.0"], 4),
                round(d["Qstatic05"], 5), d["breakaway"], round(d["c70_mm"], 2), round(d["Re70_07"], 0)])
wcsv("extracted/diameter_study_v5_blade.csv", rows, ["diameter_in", "R_mm", "hub_ratio"] + [f"P_net_W_at_{v}" for v in S5["VS"]] +
     ["min_selfstart_mps", "min_sustain_mps", "cp_peak_0.5", "cp_peak_1.0", "static_torque_0.5_Nm", "breakaway_Nm", "chord_70pct_mm", "Re_70pct_at_0.7mps"])
PC = json.load(open(P("turbine_lowflow_v4", "model", "polars_cache.json"))); rows = []
for f, t in PC.items():
    for i, Re in enumerate(t["Res"]):
        rows.append([f, Re, round(t["best_ld"][i], 2), round(t["clmax"][i], 3), round(t["alpha_stall"][i], 2)])
wcsv("extracted/neuralfoil_polar_coverage.csv", rows, ["foil", "Re", "best_L_over_D", "cl_max", "alpha_stall_deg"])

# ================================================================= 4. loaded operating points (bounds)
lam_g = np.linspace(1e-5, 15, 150001);
def a_of(lr):                                                                # Glauert optimum: lr^2 = (1-a)(4a-1)^2/(1-3a)
    lo, hi = np.full_like(lr, 0.25), np.full_like(lr, 1 / 3 - 1e-12)
    for _ in range(60):
        m = 0.5 * (lo + hi); f = (1 - m) * (4 * m - 1) ** 2 / (1 - 3 * m) - lr ** 2; lo, hi = np.where(f < 0, m, lo), np.where(f < 0, hi, m)
    return 0.5 * (lo + hi)
aa = a_of(lam_g); ap = (1 - 3 * aa) / (4 * aa - 1); g = ap * (1 - aa) * lam_g ** 3
I = np.concatenate([[0], np.cumsum(0.5 * (g[1:] + g[:-1]) * np.diff(lam_g))]); CPG = 8 * I / lam_g ** 2
cp_glauert = lambda lam: np.interp(lam, lam_g, CPG)
check = {l: round(float(cp_glauert(l)), 3) for l in (0.5, 1.0, 1.5, 2.0, 2.5, 5.0, 7.5, 10.0)}
ref = {0.5: 0.289, 1.0: 0.416, 1.5: 0.477, 2.0: 0.511, 2.5: 0.533, 5.0: 0.570, 7.5: 0.581, 10.0: 0.585}   # tabulated Glauert optimum-rotor values (e.g. Manwell et al., Wind Energy Explained, Table 3.2)
assert all(abs(check[l] - ref[l]) <= 0.003 for l in ref), check

def bound(V, k, cp_fun):
    Pav = 0.5 * RHO * A * V ** 3
    h = lambda rpm: cp_fun(w_(rpm) * R / V) * Pav - k * rpm * w_(rpm)
    rpm = brentq(h, 1e-3, 2000.0); om = w_(rpm); T = k * rpm; Pm = T * om
    return dict(rpm=float(rpm), tsr=float(om * R / V), T=float(T), Pm=float(Pm), Cp=float(Pm / Pav), Pel=float(C_USER * rpm ** 2))
res = []
for p in pool:
    V = p["V"]; Pav = 0.5 * RHO * A * V ** 3; Qs = 0.5 * RHO * A * V ** 2 * R
    bG, bB = bound(V, K_NOM, cp_glauert), bound(V, K_NOM, lambda lam: BETZ + 0 * lam)
    bGlo = bound(V, K_LO, cp_glauert)
    Pel_opt = C_USER * p["rpm0"] ** 2
    re_t1 = [V * math.sqrt(1 + (p["tsr0"] * s["r"] / R) ** 2) * s["c"] / NU for s in T1["strips"]]
    s70 = min(T1["strips"], key=lambda s: abs(s["r"] - 0.7 * R))
    res.append(dict(p=p, V=V, Pav=Pav, Pbetz=BETZ * Pav, Qscale=Qs, G=bG, B=bB, Glo=bGlo, Pel_opt=Pel_opt,
                    re_t1=(min(re_t1), max(re_t1)), re_t1_70=V * math.sqrt(1 + (p["tsr0"] * 0.7) ** 2) * s70["c"] / NU,
                    re_v5_70=V * math.sqrt(1 + (p["tsr0"] * 0.7) ** 2) * S5["diameter"]["7.0"]["c70_mm"] / 1000 / NU,
                    rpm_sim_t1=6.493 * V / R * 60 / (2 * math.pi)))
    for b_ in (bG, bB, bGlo): assert b_["Pel"] <= b_["Pm"] + 1e-12 and b_["Pm"] <= BETZ * Pav + 1e-12 and b_["rpm"] < p["rpm0"]
cq0_ref = S5["diameter"]["7.0"]["Qstatic05"] / (0.5 * 1000 * A * 0.5 ** 2 * R)   # BEM static-torque coefficient, v5 blade at 7 in, 0.5 m/s (model rho 1000)

hdr = ["flow_velocity_mps", "distance_m", "revolutions_counted", "time_s", "time_source", "unloaded_rpm_measured", "unloaded_tsr_measured",
       "Re_trial1_blade_min", "Re_trial1_blade_max", "Re_70pct_trial1_chord", "Re_70pct_v5blade_7in_chord",
       "simulated_unloaded_rpm_trial1_lambda_run_cell", "simulated_unloaded_rpm_bem",
       "loaded_rpm_lower_bound", "loaded_rpm_upper_bound", "rpm_reduction_min_pct", "loaded_tsr_upper_bound",
       "shaft_torque_upper_bound_Nm", "mech_power_upper_bound_W", "elec_power_5p6ohm_upper_bound_W", "elec_energy_8h_upper_bound_Wh",
       "available_hydrokinetic_power_W", "betz_limit_power_W", "Cp_upper_bound_at_equilibrium", "elec_efficiency_copper_only", "overall_water_to_load_upper_bound",
       "elec_power_upper_bound_lowest_generator_torque_W", "loaded_rpm_upper_bound_betz_only", "elec_power_upper_bound_betz_only_W",
       "workbook_estimate_elec_power_at_unloaded_rpm_W", "workbook_estimate_8h_Wh", "workbook_estimate_over_available_power",
       "hydrodynamic_torque_scale_half_rho_A_V2_R_Nm", "static_Cq_needed_to_beat_inferred_24mNm_cogging", "static_Cq_bem_v5_blade_7in_0p5mps"]
rows = []
for r in res:
    p = r["p"]; G_ = r["G"]
    rows.append([round(r["V"], 6), p["d"], p["N"], p["t"], p["t_source"], round(p["rpm0"], 3), round(p["tsr0"], 3),
                 round(r["re_t1"][0], -1), round(r["re_t1"][1], -1), round(r["re_t1_70"], -1), round(r["re_v5_70"], -1),
                 round(r["rpm_sim_t1"], 1), "not available (no BEM below Re 2e4; see README)",
                 0.0, round(G_["rpm"], 2), round((1 - G_["rpm"] / p["rpm0"]) * 100, 1), round(G_["tsr"], 3),
                 round(G_["T"], 5), round(G_["Pm"], 5), round(G_["Pel"], 5), round(8 * G_["Pel"], 4),
                 round(r["Pav"], 5), round(r["Pbetz"], 5), round(G_["Cp"], 4), round(G_["Pel"] / G_["Pm"], 4), round(G_["Pel"] / r["Pav"], 4),
                 round(r["Glo"]["Pel"], 5), round(r["B"]["rpm"], 2), round(r["B"]["Pel"], 5),
                 round(r["Pel_opt"], 5), round(8 * r["Pel_opt"], 4), round(r["Pel_opt"] / r["Pav"], 3),
                 round(r["Qscale"], 5), round(COGGING_INFERRED / r["Qscale"], 3), round(cq0_ref, 4)])
wcsv("results/loaded_operating_points.csv", rows, hdr)
summary = dict(R_m=R, A_m2=A, rho=RHO, nu=NU, k_nom=K_NOM, k_lo=K_LO, k_hi=K_HI, glauert_check=check, cq0_ref=cq0_ref,
               cases=[dict(V=r["V"], rpm0=r["p"]["rpm0"], tsr0=r["p"]["tsr0"], N=r["p"]["N"], t=r["p"]["t"], Pav=r["Pav"], Pbetz=r["Pbetz"], bound_glauert=r["G"], bound_betz=r["B"],
                           bound_glauert_lowest_k=r["Glo"], Pel_opt=r["Pel_opt"], re_t1=r["re_t1"], re_v5_70=r["re_v5_70"], rpm_sim_t1=r["rpm_sim_t1"]) for r in res])
json.dump(summary, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)

# ================================================================= 4b. uncertainty budget (measured resolutions vs assumed scenarios)
NL = json.load(open(P("turbine_simple_v5", "out", "slides", "noload_sensitivity.json")))          # no-load loss at 516 rpm: model value / manufacturer-current upper bound
Nn = np.array([p["N"] for p in pool]); tt = np.array([p["t"] for p in pool]); U = []
def rng_pct(x): return f"{np.min(x):.1f} to {np.max(x):.1f}"
U.append(["revolution count, resolution", "measured (counts recorded in 0.5-rev steps)", "+-0.25 rev", "unloaded rpm and TSR", rng_pct(25 / Nn) + " %"])
U.append(["revolution count, start/stop phase judgement", "assumed scenario", "+-0.5 rev", "unloaded rpm and TSR", rng_pct(50 / Nn) + " %"])
U.append(["timing", "measured stamps (0.01 s); scenario +-1 video frame at 30 fps at each end", "+-0.047 s", "velocity and rpm (cancels in TSR)", rng_pct(4.7 / tt) + " %"])
U.append(["distance 1.5 m", "assumed scenario (tolerance not recorded)", "+-0.02 m", "velocity (+), TSR (-)", "1.3 %"])
U.append(["flow velocity representativeness (tow/float method, spin-up, wall/wake effects)", "assumed scenario", "+-10 %", "available power", "+33 / -27 %"])
sv = []
for r in res:
    hi, lo = bound(r["V"] * 1.1, K_NOM, cp_glauert), bound(r["V"] * 0.9, K_NOM, cp_glauert); sv.append(((hi["Pel"] / r["G"]["Pel"] - 1) * 100, (lo["Pel"] / r["G"]["Pel"] - 1) * 100))
U.append(["  -> same, effect on the electrical upper bound", "derived", "+-10 % velocity", "bound P_elec", f"+{min(a for a, b in sv):.0f}..{max(a for a, b in sv):.0f} % / {min(b for a, b in sv):.0f}..{max(b for a, b in sv):.0f} %"])
U.append(["generator calibration coefficient c", "measured (bench, 18 loaded points)", f"95 % CI {ci['c'][0]:.3e}..{ci['c'][1]:.3e}", "electrical power at a given rpm", f"+-{(ci['c'][1] - ci['c'][0]) / 2 / G['c'] * 100:.1f} % (fit); point scatter {gen['loaded_point_scatter_of_P_over_rpm2_pct']:.1f} % (1 sigma)"])
U.append(["meter response at 5.8-37 Hz electrical", "unknown (instrument not recorded)", "-", "open-circuit and loaded voltages", "systematic, unquantified"])
kl, kh = [], []
for r in res:
    kl.append((bound(r["V"], K_LO, cp_glauert)["Pel"] / r["G"]["Pel"] - 1) * 100); kh.append((bound(r["V"], K_HI, cp_glauert)["Pel"] / r["G"]["Pel"] - 1) * 100)
U.append(["internal resistance / generator torque coefficient", "measured range (bench) to manufacturer-chart scenario", f"k {K_LO:.3e}..{K_HI:.3e} N m/rpm (R_i {ci['Ri'][0]:.1f}..7.5 ohm)", "bound P_elec", f"+{max(kl):.0f} % / {min(kh):.0f} %"])
U.append(["water temperature 15-25 C", "assumed (not recorded)", "rho 997-999, nu 0.89-1.14e-6", "Re; available power", "Re +-13 %; power +-0.1 %"])
U.append(["hydrodynamic model (BEM) at design Reynolds numbers", "model, v3 report", "-30 / +10 %", "rotor power", "not used here"])
U.append(["Reynolds-number extrapolation", "data coverage", f"test Re {min(r['re_t1'][0] for r in res):.0f}-{max(r['re_v5_70'] for r in res):.0f}; polars 2e4-5e5", "any BEM result", "not quantifiable: replaced by physical bounds"])
fr = []
for r in res:
    for p516 in (NL["p_base"], NL["p_upper"]):
        fr.append(p516 * (r["G"]["rpm"] / 516) ** 1.5 / r["G"]["Pm"] * 100)
U.append(["generator no-load (iron + bearing) loss", "assumed model value / manufacturer no-load-current upper bound", f"{NL['p_base']:.2f}..{NL['p_upper']:.2f} W at 516 rpm (scaled rpm^1.5)", "share of the bound shaft power", f"{min(fr):.0f} to {max(fr):.0f} % (lowers output; not in the bound)"])
U.append(["GL60 cogging torque", "inferred from the GL60 II listing, never measured", "24 mN m", "self-starting under load", "decisive; must be measured"])
U.append(["test-rig bearing friction (unloaded pool test)", "unknown", "-", "measured unloaded rpm", "lowers it below the hydrodynamic runaway"])
wcsv("results/uncertainty_budget.csv", U, ["source", "basis", "magnitude", "affects", "effect"])

# ================================================================= 5. plots
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
INK, MUTE, GRID, NAVY = "#2b2b2b", "#6e6e6e", "#e6e6e6", "#1f3a5f"
cmap = matplotlib.colormaps["Blues"]; cols = [cmap(0.35 + 0.6 * i / (len(res) - 1)) for i in range(len(res))]
# --- plot 1: torque vs rpm
fig, ax = plt.subplots(figsize=(13.0, 6.8), facecolor="white")
for r, c in zip(res, cols):
    V = r["V"]; rpm = np.linspace(0.3, r["p"]["rpm0"], 600); Q = cp_glauert(w_(rpm) * R / V) * r["Pav"] / w_(rpm)   # stop at the measured unloaded rpm
    ax.plot(rpm, Q, color=c, lw=1.6, ls=(0, (5, 2)))
    ax.plot(r["G"]["rpm"], r["G"]["T"], "o", color=c, mec=INK, mew=0.8, ms=7, zorder=5)
    ax.plot(r["p"]["rpm0"], 0, "v", color=c, mec=INK, mew=0.8, ms=8, zorder=5, clip_on=False)
rpm = np.linspace(0, 160, 400)
ax.fill_between(rpm, K_LO * rpm, K_HI * rpm, color="#c0392b", alpha=0.12, lw=0)
ax.plot(rpm, K_NOM * rpm, color="#c0392b", lw=2.4)
ax.axhline(COGGING_INFERRED, color="#7f8c8d", lw=1.2, ls=":")
ax.text(159, COGGING_INFERRED + 0.0012, "GL60 cogging 24 mN·m\n(inferred, not measured)", ha="right", va="bottom", fontsize=9.5, color="#555555")
ax.text(96, 0.0805, "generator resisting torque\nT = 0.000664 × rpm (5.6 Ω load)", fontsize=10, color="#c0392b", ha="right", va="bottom")
ax.set_xlim(0, 160); ax.set_ylim(0, 0.10); ax.grid(True, color=GRID); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_xlabel("Rotor speed (rpm)"); ax.set_ylabel("Torque (N·m)")
H = [Line2D([], [], color=c, lw=1.6, ls=(0, (5, 2)), label=f"{r['V']:.3f} m/s") for r, c in zip(res, cols)]
H += [Line2D([], [], color=INK, ls="none", marker="v", ms=8, mfc="white", label="measured unloaded rpm (turbine alone)"),
      Line2D([], [], color=INK, ls="none", marker="o", ms=7, mfc="white", label="upper bound of loaded operating point")]
ax.legend(handles=H, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=9, frameon=False, ncol=1, title="dashed: maximum possible\nturbine torque (ideal rotor,\nGlauert), drawn up to the\nmeasured unloaded rpm", title_fontsize=9.5, alignment="left")
ax.set_title("No measured or simulated turbine torque curve exists at these flows: the loaded speed is bounded between 0 (stall) and the dots",
             loc="left", fontsize=10.5, color=INK)
fig.text(0.01, 0.012, "Bound: turbine power ≤ ideal-rotor limit with wake rotation (infinite blades, no drag, open flow); real torque is lower.\nShaded band: generator torque coefficient consistent with the bench data (low edge) up to the GL60 24 V-chart constants (high edge).",
         fontsize=8.5, color=MUTE)
fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(os.path.join(HERE, "plots", "torque_vs_rpm_equilibrium.png"), dpi=200, facecolor="white"); plt.close(fig)
# --- plot 2: 8-hour energy
fig, ax = plt.subplots(figsize=(11.5, 6.4), facecolor="white")
Vs = np.array([r["V"] for r in res]); Vc = np.linspace(0.14, 0.36, 200)
Pav_c = 0.5 * RHO * A * Vc ** 3
ax.fill_between(Vc, 8 * Pav_c, 7.0, color="#c0392b", alpha=0.07, lw=0)
ax.text(0.358, 6.75, "above the solid black line: physically impossible\n(more energy than the water carries through the rotor)", fontsize=9.5, color="#a93226", ha="right", va="top")
ax.plot(Vc, 8 * Pav_c, color=INK, lw=2.0, label="available hydrokinetic energy through the swept area (½ρAV³ × 8 h)")
ax.plot(Vc, 8 * BETZ * Pav_c, color=INK, lw=1.4, ls="--", label="Betz limit (59.3 % of available), mechanical")
ax.plot(Vs, [8 * r["Pel_opt"] for r in res], "s", color="#c0392b", ms=7, label="workbook estimate: calibration applied at the UNLOADED rpm")
ax.plot(Vc, np.clip(25.6036 * Vc - 3.6576, 0, None), color="#c0392b", lw=1.2, ls=":", label="workbook trend line: 25.6036·V − 3.6576 Wh")
ax.plot(Vs, [8 * r["G"]["Pel"] for r in res], "o-", color=NAVY, lw=2.0, ms=7, label="corrected UPPER BOUND, electrical into 5.6 Ω (generator loaded)")
ax.fill_between(Vs, 0, [8 * r["G"]["Pel"] for r in res], color=NAVY, alpha=0.10, lw=0)
ax.text(0.305, 0.25, "actual output lies in this band\n(0 = stall cannot be excluded)", fontsize=9.5, color=NAVY)
ax.set_xlim(0.14, 0.36); ax.set_ylim(0, 7.0); ax.grid(True, color=GRID); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_xlabel("Flow velocity (m/s)"); ax.set_ylabel("Energy over 8 hours (Wh)")
ax.legend(loc="upper left", fontsize=9.2, frameon=False, bbox_to_anchor=(0.0, 1.0))
fig.text(0.01, 0.012, f"7-in rotor, A = {A:.5f} m², ρ = {RHO:.0f} kg/m³. Upper bound: ideal-rotor (Glauert) power limit in torque balance with the bench-calibrated generator;\nmechanical, magnetic and cogging losses and real blade drag would all lower it further.",
         fontsize=8.5, color=MUTE)
fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(os.path.join(HERE, "plots", "energy_8h_comparison.png"), dpi=200, facecolor="white"); plt.close(fig)

# ----------------------------------------------------------------- console summary
print("generator fit:", {k: round(v, 7) for k, v in G.items()}); print("95% CI:", {k: tuple(round(x, 7) for x in v) for k, v in ci.items()})
print("c vs team %+.1f %%, k vs team %+.1f %%, R_i %.2f ohm, eta_el %.3f, f %.1f-%.1f Hz" % (gen["c_vs_team_pct"], gen["k_vs_team_pct"], G["Ri"], gen["eta_el_copper_only"], *gen["electrical_frequency_Hz"]))
print("implied R_i from team calibration:", {k: round(v, 2) for k, v in gen["implied_Ri_from_team_calibration"].items()}); print("Ri(intercept fit):", {k: round(v, 2) for k, v in gen["Ri_with_intercept_fit_at_rpm"].items()})
print("k range used: lo %.3e nom %.3e hi %.3e" % (K_LO, K_NOM, K_HI)); print("Glauert check:", check, "| static Cq ref %.4f" % cq0_ref)
print(" V      N    t     rpm0  tsr0 | rpm_ub  red%  T_ub     Pm_ub   Pel_ub  E8_ub | Pav     Betz    | Pel_opt  opt/Pav | rpm_B  Pel_B | Re_t1 range      Re70_v5")
for r in res:
    p, g_ = r["p"], r["G"]
    print(f"{r['V']:.4f} {p['N']:4.1f} {p['t']:5.2f} {p['rpm0']:6.1f} {p['tsr0']:.2f} | {g_['rpm']:6.1f} {100 * (1 - g_['rpm'] / p['rpm0']):4.0f} {g_['T']:.5f} {g_['Pm']:.4f} {g_['Pel']:.4f} {8 * g_['Pel']:.3f} | {r['Pav']:.4f} {r['Pbetz']:.4f} | {r['Pel_opt']:.4f} {r['Pel_opt'] / r['Pav']:.2f} | {r['B']['rpm']:5.1f} {r['B']['Pel']:.4f} | {r['re_t1'][0]:6.0f}-{r['re_t1'][1]:6.0f} {r['re_v5_70']:7.0f}")
