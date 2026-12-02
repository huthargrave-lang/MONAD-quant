# IED final analysis: the 7-inch turbine with the GL60 KV25 at 0.16–0.35 m/s

All numbers below come from `analysis.py` in this folder, which reads the original project files read-only and the team's
bench workbook `inputs/Motor_Bench_Testing.xlsx` (byte-identical copy of the upload). Nothing outside this folder was modified.
Reproduce: `python analysis.py` (needs numpy, scipy, openpyxl, matplotlib).

## Bottom line

1. **There is no CFD anywhere in the project.** All turbine performance data are an analytical design calculation (Trial 1),
   BEM calculations, and NeuralFoil (XFOIL-surrogate) polars. None of it covers the pool-test conditions.
2. **No turbine torque curve exists for a 7-inch rotor at 0.16–0.35 m/s, and none can be defended.** The blades run at Reynolds
   numbers of about 4×10³–4.6×10⁴. That is below, or at the bottom of, the range of every polar in the project (2×10⁴–5×10⁵). In
   that range the section lift-to-drag ratio collapses (NACA 4412: L/D 49 at 8×10⁴ → 10 at 4×10⁴ → 5 at 2×10⁴).
3. **The workbook's energy estimate is physically impossible.** It applies the bench calibration at the *unloaded* rpm. That gives
   129–170 % of all the kinetic power flowing through the rotor at every one of the eight test speeds.
4. **Corrected result: a bound, not a point estimate.** The bound balances the bench-verified generator torque against the most
   torque any rotor can deliver (the ideal-rotor limit with wake rotation). It gives:
   - loaded speed **at most 17–61 rpm**, at least 56–64 % below the unloaded speed;
   - electrical power into 5.6 Ω **at most 0.010–0.131 W**;
   - **at most 0.08–1.05 Wh in 8 h**.
   
   The lower bound is zero. With the GL60 cogging torque inferred at 24 mN·m (never measured), the loaded turbine is not expected to
   self-start at any of the test speeds.
5. **The generator model is confirmed by the team's own bench data.** The fitted values are:
   - load-power coefficient 3.510×10⁻⁵ W/rpm², matching the team value;
   - internal resistance 5.33 Ω (95 % CI 4.91–5.56), consistent with the manufacturer's 5.5 Ω phase-to-phase;
   - resisting-torque coefficient 6.56×10⁻⁴ N·m/rpm, within 1.3 % of the 6.64×10⁻⁴ model.
   
   The bench back-EMF corresponds to KV ≈ 25.8 rpm/V, which matches the product name, not the 21.5 used in the v4/v5 models.
   Mechanical and magnetic (no-load) losses and cogging are **not** captured by the bench test.

## 1. Recovered data and exact paths (repository root `/home/user/MONAD-quant`)

| Content | Path | Kind | Rotor |
|---|---|---|---|
| **Group member's Trial 1** analytical design: 7 in, hub 29.8 mm, 3 blades, 20 strips, design 2.2 m/s. Strip chord, twist, inductions and Re; design-point torque, power and Cp | `cad/turbine_redesign_v3/model/trial1_reconstruction.json`, `cad/turbine_redesign_v3/model/reproduce_trial1.py` | analytical (reconstructed equations; matches the exported CSV within 0.43 %) | **7 in** |
| Audit of Trial 1 (what was wrong, Re mismatch, generator mismatch) | `cad/turbine_redesign_v3/docs/REPORT_v3.md` §3 | review | 7 in |
| Original Trial 1 CSV `IED_HW7_Focused_Analytical_apporach_Final(Trial 1).csv` | was `/home/user/packet_in/p1/Claude_turbine_redesign_packet/01_original_inputs/` — **no longer on disk** (only the reconstruction survives) | team spreadsheet export | 7 in |
| **v5 blade scaled to 7 in** (diameter study): net W 0.4–2.0 m/s, self-start, Cp peak, static torque, chord, Re | `cad/turbine_simple_v5/out/v5_summary_results.json` → `diameter["7.0"]`; script `cad/turbine_simple_v5/eval_v5_charts.py` | BEM + NeuralFoil + GL60 model | **7 in** (scaled 8-in blade) |
| BEM solver (Ning residual, Prandtl tip/hub, Buhl, Viterna, Re-dependent polars) | `cad/turbine_lowflow_v4/model/bem_lowflow.py` | model code | – |
| NeuralFoil polars, 7 sections, Re 2×10⁴–5×10⁵, α −10…18° (+Viterna) | `cad/turbine_lowflow_v4/model/polars.py`, `polars_cache.json` | NeuralFoil | – |
| Blade optimisation sweeps (B, foil, TSR, chord scale) | `cad/turbine_lowflow_v4/model/optimize_blades.py`, `sweep_stage1.json`, `sweep_stage2.json`, `selection.json`, `selected_design.json` | BEM + NeuralFoil | 8 in |
| Cp, torque, thrust vs TSR at 0.4–2.0 m/s for three 8-in designs; coupled GL60 operating points; sensitivities | `cad/turbine_lowflow_v4/model/coupled_eval.py`, `coupled_results.json` | BEM + NeuralFoil + GL60 model | 8 in |
| GL60 + friction + rectifier + converter model | `cad/turbine_lowflow_v4/model/generator_lowflow.py` | model (KV 21.5, 5.5 Ω, cogging 24 mN·m assumed) | – |
| v5 coupled results; Cp–TSR curves at 0.5/0.7/1.0 m/s; slide numbers; no-load-loss sweep | `cad/turbine_simple_v5/eval_v5.py`, `out/v5_results.json`, `out/slides/cp_tsr_v5.json`, `out/slides/slide_numbers.json`, `out/slides/noload_sensitivity.json` | BEM + NeuralFoil + GL60 model | 8 in |
| v3 rotor and system model (1–2 m/s, Re-dependent NACA 44xx model) | `cad/turbine_redesign_v3/model/rotor_v3.py`, `rotor_v3_candidates.json`, `system_model_v3.py`, `system_results_v3.json` | BEM (analytic polar model) | 8 in |
| Original rev-2 blade (1–2 m/s, Schmitz + BEM), stations and sections | `cad/water_turbine_blade/make_blade.py`, `design_spec.json`, `blade_stations.csv`, `sections_for_fusion_csv/`, `REVIEW.md` | BEM (analytic NACA 44xx polar) | 8 in |
| Generator research and electrical model of the early configurations | `cad/turbine_generator/research/research_generators.md`, `calcs_electrical.py`, `electrical_results.json`, `cad/turbine_redesign_v3/research/research_electrical_v3.md` | literature/listings + model | – |
| GL60 KV25 manufacturer 24 V performance chart, digitized | `cad/turbine_simple_v5/ref/gl60_kv25_24vdc_chart.png`, `gl60_kv25_24vdc_digitized.json` | manufacturer | – |
| IED HW7 parameter sheet (v4 numbers) | `cad/turbine_lowflow_v4/docs/IED_HW7_v4_parameters.xlsx` | spreadsheet | 8 in |

**CFD:** none. A repository-wide search finds only statements that no CFD was done
(`cad/turbine_generator/REPORT.md`, `cad/water_turbine_blade/REVIEW.md`).

## 2. Which data correspond to the manufactured 7-inch turbine

Every CAD rotor in the project (rev-2, configuration A, v3.1, v4, v5) is **8 in (203.2 mm)**. Only two records describe a 7-in rotor:

- **(a) Trial 1:** the group's own analytical design. Chord 20.4 mm at the root to 9.2 mm at the tip, twist 17.8° to 4.1°,
  hub 29.8 mm, airfoil not identified (C_L 1.0 / C_D 0.0127 at 5°, Re 2×10⁵). It has one design point only, at 2.2 m/s.
- **(b) The v5 blade scaled to 7 in:** a BEM row in the v5 diameter study. Chord at 70 % radius 47.5 mm, NACA 4412.

The files do not record which geometry was printed. **Please confirm.** The corrected results in §7 do not depend on the blade
shape: they use only the 7-in diameter, the measured flow and the bench-calibrated generator. The Reynolds numbers in §5 are given
for both candidates.

## 3. Original modelling methods and their limits

- **Trial 1** (analytical). Design-point only: Glauert optimum induction, momentum-matched chord, twist = φ − 5°, Prandtl tip and
  hub loss, and one polar (C_L 1.0, C_D 0.0127) applied at every strip.
  - It does **not** produce torque-vs-rpm or Cp–TSR curves.
  - The polar is quoted at Re 2×10⁵, but the strips run at 7.5–8.1×10⁴ even at 2.2 m/s.
  - Its electrical figure (8.08 W) is not a torque balance. See REPORT_v3 §3.
- **v3** (BEM). Analytic Re-dependent NACA 44xx model (drag ∝ Re⁻⁰·⁸ anchored at 1.5×10⁵), for the 8-in rotor at 1–2 m/s.
  Honest band −30 % / +10 % at design Re.
- **v4 / v5** (BEM + NeuralFoil). Ning-type BEM per element with Prandtl tip/hub loss, Buhl high-induction correction, Viterna
  post-stall, and a nacelle inflow factor.
  - Polars come from NeuralFoil (an XFOIL surrogate, Ncrit 9) on a Re grid of 2×10⁴–5×10⁵. Below that the lookup is clamped to
    2×10⁴, which is extrapolation.
  - The code states that XFOIL-class results are optimistic below 10⁵ (laminar separation bubbles).
  - Static torque is the BEM value at TSR 0.1.
  - The GL60 model uses KV 21.5, 5.5 Ω, cogging 24 mN·m and no-load loss 0.5 W at 700 rpm. All are assumed, none measured.
- **Common limits:** open, unbounded steady flow; no blockage, roughness, unsteadiness, laminar-bubble hysteresis or blade
  deformation; generator constants never measured until this bench test.

## 4. Raw numerical data extracted (in `extracted/`)

| File | Content |
|---|---|
| `trial1_7in_strips_reconstructed.csv` | 20 strips: r, chord, twist, inflow angle, local TSR, a, a′, F, strip torque, W, Re |
| `trial1_7in_design_point.csv` | 2.2 m/s, 990 rpm, TSR 4.19, torque 0.4995 N·m, water power 132.0 W, Cp 0.392, Cq 0.0936, shaft 51.8 W; the exported cell λ_run = 6.493 (its derivation is not recoverable) |
| `bem_curves_8in_v4_designs.csv` | TSR, Cp, Cq, torque, thrust, rpm and shaft power at 0.4–2.0 m/s for the v4 design, the v3.1 blade and the rev-2 blade (all 8 in) |
| `bem_cp_tsr_v5_8in.csv` | v5 Cp–TSR at 0.5 / 0.7 / 1.0 m/s with Cq, torque, rpm |
| `diameter_study_v5_blade.csv` | 8 / 7 / 6 / 5 in. 7 in: net 0 W at 0.4 and 0.5 m/s, 0.19 W at 0.6, 0.48 W at 0.7, 2.14 W at 1.0; self-start 0.8 m/s; static torque 17.7 mN·m at 0.5 m/s vs 40 mN·m breakaway |
| `neuralfoil_polar_coverage.csv` | per foil and Re: best L/D, C_L,max, stall angle |

## 5. Can the simulations be applied at 0.16–0.35 m/s?

**No.**

- **Reynolds number at the test conditions** (at the measured unloaded TSR, ν = 1.0×10⁻⁶ m²/s):
  - Trial 1 blades: **4.0×10³–1.2×10⁴**.
  - v5 blade at 7 in, 70 % radius: **1.5×10⁴–4.6×10⁴**.
- **Reynolds number the models were built for:**
  - Trial 1 design: 7.5–8.1×10⁴, with a 2×10⁵ polar.
  - NeuralFoil grid: 2×10⁴–5×10⁵.
  - v5 7-in design case: 7.5×10⁴ at 0.7 m/s.
- **Polar behaviour across that range.** NACA 4412 best L/D (NeuralFoil) is 79 at 2×10⁵, 49 at 8×10⁴, 39 at 6×10⁴, 10 at 4×10⁴
  and 5.3 at 2×10⁴. The thicker root section (4418) is at L/D 4–7 at and below 6×10⁴. This is the laminar-separation regime. It is
  strongly non-linear and hysteretic, and XFOIL-class tools are least reliable there. Interpolation is not possible because the
  test points lie outside the data. Extrapolation from a regime where L/D changes tenfold over a factor of 4 in Re is not defensible.
  A constant Cp would be wrong by an unknown, large factor.
- **The measurements show the same trend.** The measured unloaded TSR rises from 2.61 (0.156 m/s) to 3.72 (≥ 0.30 m/s). That is
  expected when Reynolds effects or fixed friction torque matter.
  - For comparison, the only stored "runaway" figure, Trial 1's λ_run 6.493, would mean 109–244 rpm against 44–140 rpm measured,
    1.7–2.5× too high.
  - The v5-at-7-in BEM, with GL60 losses, already predicts zero net output at 0.4 and 0.5 m/s.

## 6. Generator assumptions checked against the bench data and manufacturer values

`results/bench_generator_fit.json`. The workbook columns A–B are unlabelled. They are treated as open-circuit voltage because
they are about twice the 5.6 Ω loaded voltage at the same rpm. Please confirm.

| Quantity | Bench data (this analysis) | Team model | Recorded manufacturer / listing values |
|---|---|---|---|
| P into 5.6 Ω | 3.510×10⁻⁵·rpm² W (95 % CI 3.47–3.56; point scatter 4.7 %) | 3.50752×10⁻⁵ | – |
| Internal resistance (line-to-line) | 5.33 Ω (4.91–5.56), from V_oc / V_load | 5.5 Ω | 5.5 Ω (CubeMars snippet / AifitLab); 4.6 Ω (other listing) |
| Back-EMF | 0.0274 V_rms/rpm line-line → KV ≈ 25.8 (25.3–26.8) | – | KV 25 (name); Ke 44.3 V/krpm (≈ KV 22.6); 21.5 from the 24 V chart (used in v4/v5) |
| Resisting torque, copper only | T = 6.56×10⁻⁴·rpm N·m (6.29–6.69), from T·ω = V_oc·V_load / R_L | 6.64×10⁻⁴ | Kt 0.40–0.45 N·m/A |
| No-load (iron + bearing) loss | **not measured** (drill-driven bench) | neglected | 0.092 A at 24 V no-load (chart) → ≤ 2.15 W at 516 rpm; model value 0.32 W |
| Cogging | **not measured** | neglected | ≈ 24 mN·m inferred from the GL60 II listing |

Notes:
- With the chart value KV 21.5, the team calibration would require R_i ≈ 7.5 Ω. The bench voltages contradict that, so the bench
  data support KV ≈ 25.8 / R ≈ 5.3.
- A straight-line fit to the open-circuit points has a −0.29 V intercept. That is a sign of meter response at 5.8–37 Hz electrical
  or of rpm reading. Record the meter model.
- Copper-only electrical efficiency = R_L / (R_L + R_i) = 0.50. The load receives half of the shaft power the generator absorbs,
  less any no-load loss.

## 7. Loaded operating points (`results/loaded_operating_points.csv`)

**Method.** The equilibrium T_turbine(rpm) = T_generator(rpm) cannot be solved, because T_turbine is unknown at these Reynolds
numbers. Instead the turbine power at speed ω is bounded by the ideal-rotor limit with wake rotation:

> P ≤ C_P,Glauert(λ)·½ρAV³

This holds for infinite blades with no drag in open flow. It equals 0.416 at λ = 1 and tends to the Betz value 0.593 as λ → ∞.

The upper bound on the loaded speed is where the generator absorbs exactly that power:

> 6.64×10⁻⁴·rpm·ω = C_P,G(λ)·½ρAV³

The lower bound is 0 (stall). Values use ρ = 998 kg/m³ and A = π(0.0889 m)² = 0.02483 m².

| V (m/s) | revs / time (s) | unloaded rpm (meas.) | loaded rpm | RPM drop | shaft torque (mN·m) | shaft power (W) | elec. into 5.6 Ω (W) | 8 h (Wh) | available ½ρAV³ (W) | Betz (W) | workbook estimate (W) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.156 | 7 / 9.60 | 43.8 | 0 – 16.8 | ≥ 62 % | ≤ 11.2 | ≤ 0.020 | ≤ 0.010 | ≤ 0.08 | 0.047 | 0.028 | 0.067 (142 % of available) |
| 0.178 | 8 / 8.44 | 56.9 | 0 – 20.7 | ≥ 64 % | ≤ 13.8 | ≤ 0.030 | ≤ 0.015 | ≤ 0.12 | 0.070 | 0.041 | 0.113 (163 %) |
| 0.216 | 9 / 6.95 | 77.7 | 0 – 28.3 | ≥ 64 % | ≤ 18.8 | ≤ 0.056 | ≤ 0.028 | ≤ 0.23 | 0.125 | 0.074 | 0.212 (170 %) |
| 0.292 | 9.5 / 5.13 | 111.1 | 0 – 45.9 | ≥ 59 % | ≤ 30.5 | ≤ 0.147 | ≤ 0.074 | ≤ 0.59 | 0.310 | 0.184 | 0.433 (140 %) |
| 0.304 | 10 / 4.94 | 121.5 | 0 – 48.8 | ≥ 60 % | ≤ 32.4 | ≤ 0.165 | ≤ 0.083 | ≤ 0.67 | 0.347 | 0.206 | 0.517 (149 %) |
| 0.308 | 10 / 4.87 | 123.2 | 0 – 49.9 | ≥ 60 % | ≤ 33.1 | ≤ 0.173 | ≤ 0.087 | ≤ 0.70 | 0.362 | 0.215 | 0.532 (147 %) |
| 0.325 | 10 / 4.62 | 129.9 | 0 – 54.2 | ≥ 58 % | ≤ 36.0 | ≤ 0.204 | ≤ 0.103 | ≤ 0.82 | 0.424 | 0.251 | 0.592 (140 %) |
| 0.350 | 10 / 4.28 | 140.2 | 0 – 61.1 | ≥ 56 % | ≤ 40.6 | ≤ 0.260 | ≤ 0.131 | ≤ 1.05 | 0.533 | 0.316 | 0.689 (129 %) |

**Efficiencies at the bound:**
- Mechanical (C_P) ≤ 0.42–0.49 at the loaded TSR of ≤ 1.0–1.6. Real rotors at Re ~10⁴ reach a small fraction of this.
- Electrical 0.50 (copper only).
- Overall water-to-load ≤ 0.21–0.25.

**Energy conservation:**
- At every point, electrical < mechanical < Glauert bound < Betz < available. The script asserts this.
- The workbook estimate fails at all eight points.
- The unloaded runs extract essentially no shaft power: the rotor torque only balances bearing friction. So their rpm is the
  ceiling of the loaded speed, not an operating point.

**Simulated unloaded rpm:** none is available at these flows. The column gives the Trial 1 λ_run cell converted to rpm
(109–244 rpm), flagged because its derivation is unknown.

**Starting under load:**
- The hydrodynamic torque scale ½ρAV²R is only 27–135 mN·m at 0.16–0.35 m/s.
- Overcoming the inferred 24 mN·m cogging would need a static torque coefficient of 0.18–0.89.
- The only BEM static-torque value for a 7-in rotor (v5 blade, 0.5 m/s) is 0.064.
- So the loaded turbine is not expected to self-start at any test speed **if** the cogging is near the inferred value. This is why
  the lower bound is 0.

## 8. Uncertainty (`results/uncertainty_budget.csv`)

The workbook shows that each pool run used **one time interval for both the 1.5 m distance and the revolution count**. Hence:
- the unloaded TSR = 2πR·N / d depends only on the revolution count and the distance;
- timing errors move velocity and rpm together.

| Source | Basis | Effect |
|---|---|---|
| Revolution count | measured, 0.5-rev steps → ±0.25 rev; ±0.5 rev for start/stop judgement (scenario) | rpm and TSR ±2.5–3.6 % (±5.0–7.1 %) |
| Timing | measured video stamps (0.01 s); ±1 frame at 30 fps each end (scenario) | velocity and rpm ±0.5–1.1 %; none on TSR |
| Distance 1.5 m | tolerance not recorded; ±2 cm (scenario) | velocity ±1.3 % |
| Velocity representativeness (towing vs float, spin-up, wake/walls) | scenario ±10 % | available power +33 / −27 %; electrical bound +35 / −29 % |
| Generator calibration | measured (18 points) | ±1.3 % on the fit; 4.7 % per-point scatter; meter response at 5.8–37 Hz unknown |
| Internal resistance / torque coefficient | bench range to manufacturer-chart scenario (R_i 4.9–7.5 Ω) | electrical bound +7 / −19 % |
| Water temperature 15–25 °C | not recorded | Re ±13 %; power ±0.1 % |
| Hydrodynamic model | BEM band at design Re −30 / +10 % (v3) | not quantifiable at the test Re → replaced by bounds |
| Re extrapolation | data coverage (§5) | not quantifiable |
| No-load loss and cogging | assumed / inferred, unmeasured | no-load loss = 5–64 % of the bound shaft power; cogging decides whether it starts |
| Test-rig friction (unloaded run) | unknown | makes the measured unloaded rpm lower than the hydrodynamic runaway |

## 9. What is missing for a defensible point estimate, cheapest first

1. **A loaded pool run.** Repeat the 1.5 m runs with the GL60 and 5.6 Ω attached. Count revolutions and record the load voltage.
   This measures the operating point directly and needs no model.
2. **GL60 cogging and breakaway torque.** Use a thread on a known radius and a spring scale. Also measure the no-load drag, e.g. by
   spinning down or with a torque-sensing drill.
3. **Confirm:**
   - which 7-in blade was printed;
   - that columns A–B are open-circuit voltage;
   - the meter model and how bench rpm was read;
   - whether the pool runs were towed or drifted;
   - the water temperature.
4. Only after these, a turbine torque curve at Re 10⁴, from a braked pool test, a tow-tank test, or low-Re experimental polars.

## 10. Text for the final presentation

> Our pool tests measured the turbine spinning freely, without the generator. A free-spinning turbine extracts essentially no
> power, so its speed cannot be converted directly into electricity. Applying our bench calibration at those speeds predicts
> 129–170 % of the kinetic energy flowing through the rotor, which is physically impossible. When we balance the generator's
> resisting torque against the most torque any rotor could produce at our flows, the generator slows the turbine by at least
> 56–64 %. It could then deliver at most 10–130 mW to the 5.6 Ω load, 0.08–1.05 Wh over eight hours, at 0.16–0.35 m/s. The real
> output is lower and may be zero. At these speeds our blades operate at Reynolds numbers of about 4×10³–5×10⁴, at or below the bottom of the range our
> hydrofoil data cover, and the motor's cogging torque likely exceeds the turbine's starting torque. Our bench tests confirmed the
> generator model: 5.3 Ω internal resistance, KV ≈ 26, and a resisting torque of 0.00066 N·m per rpm. The decisive next step is a
> loaded pool test with the generator connected.

## Column dictionary for `results/loaded_operating_points.csv`

**Measured** (workbook columns Q–Y):
- `distance_m`, `revolutions_counted`, `time_s`, `time_source`
- `flow_velocity_mps` = d/t
- `unloaded_rpm_measured` = 60·N/t
- `unloaded_tsr_measured` = 2πR·N/d

**Derived from measurements:**
- `available_hydrokinetic_power_W` = ½ρAV³
- `betz_limit_power_W` = 16/27 of that
- `workbook_estimate_*` = 3.50752×10⁻⁵·rpm_unloaded² (W) and ×8 h, as in workbook columns V–W

**Physical bounds** (Glauert ideal rotor plus the bench-calibrated generator):
- `loaded_rpm_upper_bound`, `rpm_reduction_min_pct`, `loaded_tsr_upper_bound`, `shaft_torque_upper_bound_Nm`,
  `mech_power_upper_bound_W`, `elec_power_5p6ohm_upper_bound_W`, `elec_energy_8h_upper_bound_Wh`, `Cp_upper_bound_at_equilibrium`,
  `overall_water_to_load_upper_bound`
- `*_betz_only` repeats the bound with the λ-independent Betz limit.
- `*_lowest_generator_torque_W` uses the lowest bench-consistent torque coefficient.
- `loaded_rpm_lower_bound` = 0 (stall cannot be excluded).

**Model or recorded data, flagged:**
- `simulated_unloaded_rpm_trial1_lambda_run_cell`: Trial 1 export cell, derivation unknown.
- `Re_*`: estimates with ν = 10⁻⁶ m²/s and no induction, from the Trial 1 strip chords and the v5-at-7-in chord at 70 % radius.
- `static_Cq_bem_v5_blade_7in_0p5mps`: BEM, v5 diameter study.
- `static_Cq_needed_to_beat_inferred_24mNm_cogging`: uses the inferred cogging.
- `elec_efficiency_copper_only` = c·60 / (2π·k).
