# DiffPair_MC: offset Monte Carlo and a corner table

An NMOS differential pair on the kit's cells, with the PDK's mismatch statistics and MOS corners. Two
`sg13_lv_nmos` (w = 10 µm, l = 1 µm, ng = 2) carry an ideal 200 µA tail into two `rppd` loads (1 × 20 µm,
about 5.2 kΩ). VDD is 1.2 V and both gates sit at Vcm = 0.75 V, so any output voltage is offset.

Every kit instance has `corner=-1`, so it follows the section chosen for its device's corner file, and `T=temp`,
so it follows the run's temperature (a kit cell's own default is 27 °C). `mm_ok` keeps its default of 1, which
switches the PDK's mismatch draws on. Outside a Monte Carlo trial every draw is its nominal value, and the
bench is an ordinary DC bench. Nominal (circuit temperature 26.85 °C): V(outp) = V(outn) = 0.6761 V,
V(tail) = 0.2398 V. The differential gain is 3.47 V/V.

The schematic holds two specs, both `use=both`: **Vos** = V(outp) − V(outn) within ±15 mV, and **Vtail** =
V(tail) ≥ 0.1 V, the tail source's headroom. It also holds the run settings (400 trials, Latin hypercube, seed 1)
and 15 corners.

## Offset Monte Carlo

```bash
./kit.sh bash -c 'cd examples && circuitrf yield mc DiffPair_MC/schematic/DiffPair_MC.csch -o results/DiffPair_MC.yield.npy'
```

The run takes 15 s. circuitRF reports `Kit statistics: 0 process, 20 mismatch`. These are W, L, Vth (DELVTO)
and mobility (FACTUO) of each MOSFET, and the six R3 draws of each resistor. At the typical resistor section,
three of the six have zero width.

| | circuitRF, kit cells | ngspice, the PDK's libraries |
|---|---|---|
| σ(Vos), output | **6.93 mV** | 6.67 mV |
| mean(Vos) | 0.005 mV | −0.14 mV |
| σ(Vos), input-referred (÷ 3.47) | 2.00 mV | 1.92 mV |
| Vos within ±15 mV | **97.5 %** (95 % interval 95.5–98.8 %), 10 of 400 outside | |
| Vtail | 0.2398 V, σ 0.78 mV; every trial ≥ 0.1 V | |

The ngspice column is 400 runs of the same circuit on `cornerMOSlv.lib mos_tt_mismatch` and
`cornerRES.lib res_typ_mismatch`, each with `mm_ok=1` and its own seed. The two σ agree within 3.8 %, about
what two 400-sample estimates scatter by.

**Adding the process spread.** Choose `mos_tt_stat` for `cornerMOSlv` in the workspace's corner panel, or as
the schematic's `CornerSelections`, and run the same command. circuitRF then reports 34 process and 20
mismatch draws. σ(Vos) stays at 6.93 mV, because a process draw moves both transistors together. Vtail spreads
with σ = 30.3 mV (lowest of 400 trials: 0.1325 V).

## Corner table

The corners were written by circuitRF from the kit's corner axis:

```bash
circuitrf yield corners DiffPair_MC/schematic/DiffPair_MC.csch \
    --generate "cornerMOSlv=mos_tt,mos_ff,mos_ss,mos_sf,mos_fs;temp=-40,27,125" --write
```

Each corner selects one section of `cornerMOSlv.lib` and one temperature. To run them:

```bash
./kit.sh bash -c 'cd examples && circuitrf yield corners DiffPair_MC/schematic/DiffPair_MC.csch -o results/DiffPair_MC.corners.npy'
```

The 16 runs (the nominal and 15 corners) take 5.5 s. Every spec is met at every corner. Without mismatch the
offset is zero at each one, so the table shows V(tail) and V(outp):

| MOS section | V(tail) −40 °C | 27 °C | 125 °C | V(outp) −40 °C | 27 °C | 125 °C |
|---|---|---|---|---|---|---|
| tt | 0.2400 | 0.2398 | 0.2369 | 0.6806 | 0.6761 | 0.6662 |
| ff | 0.2799 | 0.2797 | 0.2771 | 0.6806 | 0.6761 | 0.6662 |
| ss | 0.1987 | 0.1982 | **0.1948** | 0.6806 | 0.6761 | 0.6662 |
| sf | 0.2194 | 0.2190 | 0.2159 | 0.6806 | 0.6761 | 0.6662 |
| fs | 0.2599 | 0.2597 | 0.2570 | 0.6806 | 0.6761 | 0.6662 |

The worst corner for the headroom spec is ss at 125 °C (margin 94.8 mV). V(outp) moves only with temperature,
through the rppd temperature coefficient: the tail current is fixed and the resistors stay at their typical
section. ngspice on the PDK's libraries gives the same values at ss 125 °C (0.19481 V, 0.66615 V), ff −40 °C
(0.27988 V, 0.68061 V) and tt 27 °C (0.23979 V, 0.6761 V).

`yield corners --mc --trials 100` runs the Monte Carlo at every corner (about 4 min). The Vos yield is 92 % at
−40 °C, 97 % at 27 °C and 99 % at 125 °C, the same for each MOS section.
