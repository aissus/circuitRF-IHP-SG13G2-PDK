# Example workspace

Test benches on the IHP SG13G2 kit. This folder is one circuitRF workspace; its benches place the cells
of `../kit/IHP_SG13G2`.

- **From a release:** on a platform the kit has no VBIC build for (it has builds for Linux, Windows and
  macOS on x86-64 and Arm), run `generator/build-vbic.sh` once, for the HBTs' VBIC model.
- **From the repository:** build the kit with `./kit.sh generator/build.sh`. The build also writes this
  workspace's copy of the technology (`tech/`), its harmonicaRF documents (`harmonica/`) and the workspaces of
  the two EM black-boxing examples.

The black-boxing examples, `inductor_coupling/` and `hbt_core_matching/`, are workspaces of their own, each
with its own README. `blackbox_common/` holds their shared code. From a release, make their workspaces with
`generator/circuitrf-ihp-workspace examples/<name>` before you open or check them.

Open `examples/.cws` with File ▸ Open Workspace in circuitRF 1.11.9 or newer, or with
`./kit.sh circuitrf examples/.cws` in the repository.

| Bench | What it shows | Ported from |
|---|---|---|
| `HBT_IcVce` | npn13G2 (Nx=1) output curves: Ic against VCE from 0 to 1.5 V, VBE 0.80 to 0.90 V | Qucs-S `dc_hbt_13g2` |
| `Resistors` | rsil, rppd and rhigh (10 µm wide) at the wcs corner: V/I from 0 to 10 V | Qucs-S `resistors` |
| `MIM_Cap` | cap_cmim 70 × 70 µm: C and Q from 100 kHz to 300 GHz | Qucs-S `ac_mim_cap` |
| `HBT_fT_fmax` | npn13G2 fT and fmax against VBE at VCE = 1.5 V, for Nx = 1, 2, 4, 8, 10 | |
| `MOS_RF_fT_fmax` | sg13_lv_nmos and sg13_lv_rf_nmos side by side: fT and fmax against VGS at VDS = 1.2 V | |
| `HBT_Ic` | the same bias network and Nx × VBE grid at DC: Ic, and Jc = Ic/Nx, the x-axis of the Jc plot | |
| `HBT_Loadpull` | npn13G2 (Nx=8) load-pull at 50 GHz: Pout and PAE contours at 1 dB compression | |
| `CE_10GHz_HB` | npn13G2 common emitter at 10 GHz: an HB drive sweep, with Pout, Gt, H2 and H3 measured | |
| `HBT_Noise` | npn13G2 (Nx=4) noise parameters from 1 to 40 GHz against VBE: NFmin, Sopt, Rn and noise circles | |
| `VCO_PhaseNoise` | a 10.46 GHz Colpitts VCO on npn13G2 and two MIM capacitors: its oscillation and phase noise | |
| [`DiffPair_MC`](DiffPair_MC/README.md) | an sg13_lv_nmos differential pair: offset Monte Carlo with the PDK's mismatch (σ = 6.93 mV at the output, 97.5 % within ±15 mV) and a corner table over the five MOS sections and three temperatures | |
| `LNA_24GHz` | npn13G2 cascode LNA at 24 GHz: S-parameters, NF and NFmin, µ, Pout and Gt against drive | |
| `LNA_24GHz_IP3` | the same LNA driven by two tones 10 MHz apart: IM3, IIP3 and OIP3 | |
| `Mixer_24GHz` | npn13G2 Gilbert cell, RF 24 GHz, LO 22 GHz, IF 2 GHz: conversion gain, SSB NF, LO leakage and port match against LO power | |
| `PA_24GHz_Loadpull` | the PA stage's core (2 × npn13G2 Nx=10 with RC feedback) load-pulled at 24 GHz: Pout and PAE contours at 1 dB compression | |
| `PA_24GHz` | that core matched to the chosen load, with 2f0 traps: Pout, Gt and PAE against drive, S-parameters and µ | |
| `VCO_Tuning` | a cross-coupled npn13G2 VCO tuned by sg13_hv_svaricap: frequency, amplitude and phase noise against the tuning voltage | |
| `inductor` | a two-turn TopMetal2 inductor from IHP's PCell: its layout, its 3D view, and one EM setup per solver | IHP's `inductor2` PCell |
| `inductor_TB` | the inductor's series L and Q from every EM run, side by side | |
| `Kit_cells` | every kit cell, placed as in the PDK's Qucs-S symbol gallery, with the status of every Qucs-S component | Qucs-S `symbols.sch` |
| `HBT_layout` | IHP's npn13G2 PCell at Nx = 1, 4 and 8, with a 3D view on the SG13G2 stack | IHP KLayout PCells |
| `harmonica/` | harmonicaRF documents: npn13G2 and npn13G2v at Nx = 1, 2, 4, 8, at 50 GHz (written by the build) | |
| [`inductor_coupling/`](inductor_coupling/README.md) | EM black-boxing: two `inductor2` coils 75 µm apart in a TopMetal1 plane, solved with both coils in the EM and with both cut out as component ports | |
| [`hbt_core_matching/`](hbt_core_matching/README.md) | EM black-boxing: a single-finger npn13G2 stage matched by those coils, with Q1 and the MIMs cut, then the coils cut too | |
| `lines/` | a TopMetal2 microstrip over Metal1 and a TopMetal2 coplanar line: Z0, εeff and loss from 10 to 100 GHz by planar EM, beside the Line Calculator | |
| `pad/` | the bond pad by planar EM, and the `bondpad_em` cell's C and substrate loss fitted to it | IHP's `bondpad` PCell |

## Running them

From the repository's top folder:

```bash
./kit.sh bash -c 'cd examples &&
  circuitrf hb HBT_IcVce/schematic/HBT_IcVce.csch -a SW2 -o results/HBT_IcVce.npy &&
  circuitrf hb Resistors/schematic/Resistors.csch -a SW1 -o results/Resistors.npy &&
  circuitrf sparam MIM_Cap/schematic/MIM_Cap.csch -o results/MIM_Cap.npy &&
  circuitrf hb HBT_Ic/schematic/HBT_Ic.csch -a SW0 -o results/HBT_Ic.npy &&
  circuitrf hb HBT_fT_fmax/schematic/HBT_fT_fmax.csch -a SW0 -o results/HBT_fT_fmax.npy &&
  circuitrf hb MOS_RF_fT_fmax/schematic/MOS_RF_fT_fmax.csch -a SW1 -o results/MOS_RF_fT_fmax.npy &&
  circuitrf hb CE_10GHz_HB/schematic/CE_10GHz_HB.csch -a SW -o results/CE_10GHz_HB.npy &&
  circuitrf lp HBT_Loadpull/schematic/HBT_Loadpull.csch -o results/HBT_Loadpull.npy &&
  circuitrf hb HBT_Noise/schematic/HBT_Noise.csch -a SW0 -o results/HBT_Noise.npy &&
  circuitrf osc VCO_PhaseNoise/schematic/VCO_PhaseNoise.csch -o results/VCO_PhaseNoise.npy &&
  circuitrf yield mc DiffPair_MC/schematic/DiffPair_MC.csch -o results/DiffPair_MC.yield.npy &&
  circuitrf yield corners DiffPair_MC/schematic/DiffPair_MC.csch -o results/DiffPair_MC.corners.npy &&
  circuitrf osc VCO_Tuning/schematic/VCO_Tuning.csch -o results/VCO_Tuning.npy'
```

The load-pull takes about 20 s; the noise sweep and the oscillator take a few seconds each. The tuning sweep,
ten oscillator solves with phase noise, takes several minutes.
Each verb runs the whole parametric sweep that wraps its analysis, and `-a <sweep>` names the sweep. In the
GUI, press Simulate on a bench as usual.

Each bench's data display (`results/<bench>.cdd`) reads the `.npy` its run writes. Every axis of every
plot autoscales to all its traces, and a marker reads the curves where it matters:

| Display | Marker m1 |
|---|---|
| `HBT_IcVce` | Ic at VCE = 1 V |
| `Resistors` | each resistor's V/I at 5 V |
| `MIM_Cap` | C and Q at 1 GHz |
| `HBT_fT_fmax` | every Nx at VBE = 0.94 V (the peak), and m2 at the peak Jc |
| `MOS_RF_fT_fmax` | both cells at VGS = 1.075 V, the RF cell's peak fmax |
| `inductor_TB` | L and Q of every solver at 10 GHz |
| `HBT_Noise` | NFmin at 20 GHz |
| `VCO_PhaseNoise` | the phase noise at 1 MHz from the carrier |
| `LNA_24GHz` | S21 and NF at 24 GHz |
| `Mixer_24GHz` | Gc at PLO = −4 dBm |
| `PA_24GHz` | S21 at 24 GHz |
| `VCO_Tuning` | Fosc and the phase noise at 1 MHz at Vtune = 1.5 V |

The three resistors share one axis. The pictures below are these displays, from `docs/make-figures.sh`, on white.

Every existing bench gives the same numbers on circuitRF 1.8.0 as on 1.7.5.

Against the same benches run on circuitRF 1.6.0 with the kit's previous build:
- **Six benches are identical** in every number: everything except the load-pull.
- **The load-pull** converges at 5 more of its 1,568 drive points (the lowest drives at two loads) and
  agrees within 0.09 dB in Pout and Gt where both converged. That change is circuitRF's load-pull
  engine between those versions, not the kit.

## Libraries

The workspace references two libraries:

- **IHP_SG13G2**, the kit, at `../kit/IHP_SG13G2`. The `.cws` names it twice:
  - as a library, so it appears in the Workspace tree and the palette;
  - under the alias `IHP_SG13G2`, which is how the benches place its cells (`ws://IHP_SG13G2/npn13G2`).
  Moving the kit means changing those two paths.
- **ihp-sg13g2**, the PDK itself, imported by circuitRF from `/foss/pdks/ihp-sg13g2` (where the image
  has it; a `.cws` cannot take a variable there).
  - It appears in File ▸ Manage Libraries and in the palette: 216 parts from IHP's xschem symbols and
    ngspice models, the corner libraries, and IHP's KLayout PCells (declared in `ihp-sg13g2-pcells/`).
    `circuitrf import pdk` wrote both records; with the PDK elsewhere, run it again with that path.
  - circuitRF translates these parts itself. The build checks its MOSFETs, resistors, MIM capacitor and
    HBTs against ngspice too (the `pdk://` rows of the kit's `VALIDATION`).
  - Its HBTs name ngspice's built-in VBIC, which circuitRF does not have. They run where the `.cws`
    declares the kit's VBIC 1.3 to stand in for it, as `generator/circuitrf-ihp-workspace` does; this
    workspace does not, because that declaration names an absolute path. Its benches use the kit's cells.

## fT and fmax

`HBT_fT_fmax` biases npn13G2 through ideal bias tees (1 H, 1 F) at VCE = 1.5 V. It steps Nx over 1, 2, 4,
8 and 10 (sweep SW0), and inside that VBE from 0.80 to 0.98 V (SW1). At each point it runs an S-parameter
analysis at one spot frequency, f0 = 20 GHz (a VAR, so it can be changed). The spot frequency sits in the
−20 dB/decade region of h21 and U, so:

    fT   = |h21|·f0,     h21 = -2·S21 / ((1-S11)(1+S22) + S12·S21)
    fmax = sqrt(U)·f0,   U = |S21/S12 - 1|² / (2·(K·|S21/S12| - Re(S21/S12)))   (Mason)

| Nx | 1 | 2 | 4 | 8 | 10 |
|---|---|---|---|---|---|
| peak fT (GHz) | 354 | 356 | 355 | 355 | 355 |
| peak fmax (GHz) | 464 | 461 | 458 | 455 | 455 |

The peaks sit at VBE = 0.93 to 0.945 V; for Nx = 1 that is Ic ≈ 2.8 mA. IHP publishes 350 GHz fT and
450 GHz fmax for SG13G2. The PDK model run directly in ngspice (Nx = 1, VBE = 0.94 V) gives fT = 356 GHz
at Ic = 2.788 mA, against the kit's 354 GHz at 2.786 mA.

The display has two plots, with fT solid and fmax dashed, one colour per Nx:
- **Against VBE**, read directly from `HBT_fT_fmax`.
- **Against Jc = Ic/Nx on a log axis**, the usual way to compare sizes: the five curves fall on top of each
  other, peaking at Jc ≈ 2.8 mA per emitter. An S-parameter run carries no DC currents, so `HBT_Ic` runs
  the same grid at DC, and each trace takes its x values from `Jc_mA` in `results/HBT_Ic.npy`. Run both
  benches after a change.

Markers m1 and m2 read every trace at the same x. Drag one and all ten values in its box follow.

![fT and fmax](../docs/images/white/HBT_fT_fmax.png)

### The MOSFET's RF model

`MOS_RF_fT_fmax` runs the same measurement on two copies of a 1.2 V NMOS, w = 10 µm, l = 0.13 µm, ng = 4,
at VDS = 1.2 V: the plain cell `sg13_lv_nmos` (ports 1 and 2) and the RF cell `sg13_lv_rf_nmos` (ports 3 and
4), the PDK's RF model with its gate, bulk and junction resistances. It sweeps VGS from 0.3 to 1.2 V (SW1)
at f0 = 20 GHz.

| At VGS = 1.075 V | fT (GHz) | fmax (GHz) |
|---|---|---|
| plain cell | 93.0 | 263.2 |
| RF cell | 92.2 | 111.2 |
| the PDK's full RF model (NQS on) in ngspice | 91.1 | 111.1 |

fT barely moves, but the gate resistance cuts fmax by more than half, so a mmWave design on the plain cell
reads its gain and input match optimistic. ngspice running the PDK's subcircuits gives the bench's numbers to
the digits shown, plain and RF (NQS off, as the cell runs). fT keeps rising to 96 GHz at VGS = 1.2 V; fmax
peaks at 1.075 to 1.1 V.

## Noise parameters

`HBT_Noise` biases npn13G2 (Nx = 4) through ideal bias tees (1 µH, 1 µF) between two 50 Ω ports at
VCE = 1.5 V, and steps VBE from 0.80 to 0.98 V (SW0), the grid of `HBT_Ic`. At each VBE an S-parameter
analysis with noise (`Noise=yes`) runs from 1 to 40 GHz. It writes the noise figure from port 1's 50 Ω (`NF`),
the noise parameters (`NFmin`, `Sopt`, `Rn`, `Zopt`), the noise temperatures (`Te`, `Tmin`) and each part's share
of the noise (`NFpct`). Two measurements draw noise circles: `ns_circle(SP1.S, SP1.NFmin + 0.25)` and
`ns_circle(SP1.S, SP1.NFmin + 1)`.

| Frequency | 10 GHz | 20 GHz | 30 GHz | 40 GHz |
|---|---|---|---|---|
| Lowest NFmin | 0.39 dB | 0.61 dB | 0.84 dB | 1.07 dB |
| at VBE (Ic) | 0.80 V (0.58 mA) | 0.81 V (0.81 mA) | 0.82 V (1.11 mA) | 0.82 V (1.11 mA) |

The current for the lowest NFmin rises with frequency and stays far below the current of the fT peak
(11.2 mA at Nx = 4, at VBE = 0.935 V). At 10 GHz NFmin is still falling at the low end of the grid. At
VBE = 0.82 V and 20 GHz, NFmin is 0.62 dB with Sopt = 0.86 ∠ 9° (Zopt = 319 + j338 Ω) and Rn = 49 Ω, so
the noise figure from 50 Ω is 3.0 dB: the device wants a high source impedance, which an input match would
have to provide. The bench runs at circuitRF's default ambient and the HBT cell at its default T = 27 °C,
while the noise figure is referred to T0 = 290 K.

The display shows NFmin and NF from 50 Ω at VBE = 0.82 V, Sopt over the band with the two noise circles
at 20 GHz, and NFmin against Jc = Ic/Nx at 10, 20, 30 and 40 GHz. Like the fT plot, the last takes its
x values from `results/HBT_Ic.npy`. The build checks the same noise analysis on npn13G2 Nx = 1, as
a cell and as the PDK's part, and on the PDK's sg13_lv_nmos against ngspice (the noise rows of
`VALIDATION`).

![Noise parameters](../docs/images/white/HBT_Noise.png)
![HBT_Noise in the schematic editor](../docs/images/gui/hbt_noise_schematic_window.png)
![The noise display in circuitRF](../docs/images/gui/hbt_noise_display_window.png)

## Phase noise

`VCO_PhaseNoise` is a common-base Colpitts oscillator on npn13G2 (Nx = 4):
- the tank: 1 nH from VCC = 2 V to the collector, with 4 Ω of loss (Q ≈ 16 at 10 GHz);
- the capacitive divider: two `cap_cmim` of 17 × 17 µm (436 fF each), collector to emitter and emitter
  to ground;
- the bias: RE = 1 kΩ, and the base at 1.6 V through 1 kΩ, decoupled by 10 pF;
- an OscProbe across the tank (`Mode=shunt`).

Its oscillator analysis (`type=osc`, `Fguess` = 10 GHz, `MaxHarm` = 9, `PhaseNoise=yes` from 1 kHz to
100 MHz) finds the oscillation at 10.456 GHz with 0.84 V of fundamental at the collector, in a few seconds. The
phase noise comes from the circuit's own noise sources over the large-signal waveform:

| Offset | 1 kHz | 10 kHz | 100 kHz | 1 MHz | 10 MHz | 100 MHz |
|---|---|---|---|---|---|---|
| L(f), dBc/Hz | −49.8 | −70.4 | −90.4 | −110.4 | −130.4 | −150.4 |

- **The slope** is 20 dB per decade from 10 kHz up. At 1 kHz the HBT's flicker noise adds 0.5 dB.
- **`PNcorner` stays empty**, and the run says why in a warning. The compiled VBIC reports its noise as
  one density, so the analysis cannot split off the flicker part. `PN` includes it.
- **At 1 MHz**, 62 % of the phase noise comes from the HBT, 28 % from the tank's 4 Ω and 8 % from RE
  (`PNpct`).

The build checks the oscillation against an ngspice transient on a validation circuit: the bench with
each MIM as an ideal 436.2 fF plus 55 mΩ in place of the `cap_cmim` cells. With the same compiled VBIC 1.3
in both, that circuit oscillates at 10.4564 GHz in circuitRF and at 10.4563 GHz in ngspice (0.0007 %),
with a collector fundamental of 0.840 V against 0.841 V (0.18 %). The bench itself, with the `cap_cmim`
cells, finds the 10.456 GHz above. There is no open reference for the phase noise. For an estimate,
Leeson's formula with the tank's Q, the 0.33 mW in the tank and a noise factor of 1 gives −122 dBc/Hz at
1 MHz: the result corresponds to an effective noise factor of 11.6 dB.

The display shows L(f) and the amplitude noise at the collector, the three largest parts' phase noise,
and the collector voltage at each harmonic. Right-click the L(f) trace's legend entry and choose **Copy
as Phase-Noise Mask** to carry this phase noise onto a source in an envelope run.

![Phase noise](../docs/images/white/VCO_PhaseNoise.png)
![VCO_PhaseNoise in the schematic editor](../docs/images/gui/vco_phasenoise_schematic_window.png)
![The phase-noise display in circuitRF](../docs/images/gui/vco_phasenoise_display_window.png)
![The oscillator analysis with its phase-noise settings](../docs/images/gui/vco_phasenoise_osc_analysis.png)

## RF circuits at 24 GHz

`LNA_24GHz`, `Mixer_24GHz` and `PA_24GHz` are a low-noise amplifier, a down-conversion mixer and a power
amplifier stage at 24 GHz, on the kit's npn13G2, rppd, rsil and cap_cmim cells. The kit has no inductor
cell, so every inductor is an `Srl`, an ideal L with the series R that gives Q = 15 at the frequency it
works at (R = 2π·f·L/15). That is the Q the `inductor` example's EM runs give for a TopMetal2 coil at
20–30 GHz (12.7 to 15.1). The R is in the DC path too; the supplies below allow for it. All runs are at
the typical corner and 27 °C.

From the repository's top folder:

```bash
./kit.sh bash -c 'cd examples &&
  circuitrf sparam LNA_24GHz/schematic/LNA_24GHz.csch -a SP1 -o results/LNA_24GHz.npy &&
  circuitrf hb LNA_24GHz/schematic/LNA_24GHz.csch -a SW1 -o results/LNA_24GHz_HB.npy &&
  circuitrf hb LNA_24GHz_IP3/schematic/LNA_24GHz_IP3.csch -a SW1 -o results/LNA_24GHz_IP3.npy &&
  circuitrf hb Mixer_24GHz/schematic/Mixer_24GHz.csch -a SW1 -o results/Mixer_24GHz.npy &&
  circuitrf sparam Mixer_24GHz/schematic/Mixer_24GHz.csch -a SP1 -o results/Mixer_24GHz_SP.npy &&
  circuitrf lp PA_24GHz_Loadpull/schematic/PA_24GHz_Loadpull.csch -o results/PA_24GHz_Loadpull.npy &&
  circuitrf sparam PA_24GHz/schematic/PA_24GHz.csch -a SP1 -o results/PA_24GHz.npy &&
  circuitrf hb PA_24GHz/schematic/PA_24GHz.csch -a SW1 -o results/PA_24GHz_HB.npy'
```

The two-tone sweep takes about 3 minutes, the load-pull and the mixer's LO sweep about 1.5 minutes each, and
the rest a few seconds each. Every bench reports the HBT voltages that pass the cells' limits (`Vce_max` =
1.6 V, `Vbe_min` = −1.6 V); the numbers below say where each circuit first passes them.

### LNA

`LNA_24GHz` is an inductively degenerated cascode:
- **Input:** a 24 × 24 µm cap_cmim DC block and LB = 310 pH in series to the base. The base is biased at
  VB = 0.83 V through rppd 1 × 7.4 µm (1.98 kΩ).
- **Input pair:** two npn13G2 Nx=10 in parallel, with LE = 60 pH from the emitters to ground. At 24 GHz and
  this current density NFmin is near its minimum for any Nx, and Re(Zopt) is about 106 Ω for one Nx=10
  device: two in parallel bring it to the 50 Ω source.
- **Cascode:** npn13G2 Nx=10, its base at VCAS = 1.75 V through rppd 1 × 1.8 µm, decoupled by a
  30 × 30 µm cap_cmim.
- **Load:** LC = 680 pH in parallel with rppd 1 × 3.1 µm (871 Ω) from VCC = 2.2 V, and a 5.5 × 5.5 µm
  cap_cmim to the 50 Ω output.

It draws 4.61 mA from 2.2 V (10.1 mW), with 0.91 V across the input pair and 1.26 V across the cascode.

| At 24 GHz | |
|---|---|
| S21 | 18.32 dB (peak 18.43 dB at 23 GHz; −3 dB from 18.9 to 28.8 GHz) |
| S11, S22, S12 | −17.2 dB, −30.8 dB, −41.4 dB (S11 below −10 dB from 18.9 to 33.8 GHz) |
| NF from 50 Ω, NFmin | 1.50 dB, 1.46 dB (NF 1.46 dB at 23 GHz, 1.54 dB at 25 GHz) |
| Stability, 1 to 60 GHz | K at least 4.21; µ above 1 throughout, closest at 1 GHz (1.00006), where the DC blocks reflect almost all |
| Gt, ICP1dB, OCP1dB | 18.32 dB, −14.5 dBm, +2.9 dBm |
| IIP3, OIP3 | −2.3 dBm, +16.0 dBm (two tones 10 MHz apart, per-tone input −50 to −34 dBm, IM3 at 3 dB/dB) |

The cascode's peak VCE passes 1.6 V from −26 dBm of input (one tone) and −32 dBm per tone (two tones):
a cascode device, its base held at AC ground, is commonly run past BVCEO, and the check reports it.

`LNA_24GHz/ngspice_check.cir` is the same circuit in ngspice on the PDK's own models (npn13G2, cap_cmim and
rppd from its corner libraries, each `Srl` as an L with its R). It gives 4.605 mA, S21 = 18.32 dB and
S11 = −17.25 dB at 24 GHz, against the bench's 4.61 mA, 18.32 dB and −17.22 dB:

```bash
./kit.sh bash -c 'cd examples/LNA_24GHz && ngspice -b ngspice_check.cir'
```

![LNA](../docs/images/white/LNA_24GHz.png)

### Mixer

`Mixer_24GHz` is a double-balanced Gilbert cell, from RF 24 GHz and LO 22 GHz to IF 2 GHz:
- **RF pair:** two npn13G2 Nx=4 on a tail npn13G2 Nx=4 (VBT = 0.87 V through rppd 1 × 7.4 µm). The RF port
  drives them through an ideal 50 Ω balun and a 4.9 × 4.9 µm cap_cmim per side, with LRF = 650 pH from each
  base to VBRF = 1.3 V: the shunt L and the series C match the port.
- **Switching quad:** four npn13G2 Nx=2. The LO port drives them the same way: an ideal balun, a
  4.27 × 4.27 µm cap_cmim per side and LLO = 985 pH to VBLO = 2.3 V.
- **Loads:** rppd 2 × 1.8 µm (268 Ω) in parallel with an 8 × 8 µm cap_cmim per side, from VCC = 3.3 V. The
  IF leaves through 60 × 60 µm cap_cmim and an ideal 250 Ω : 50 Ω balun.
- **Mismatch:** VOS = 1 mV between the two RF bases' bias, an input offset of the RF pair.

The bench runs harmonic balance on the LO alone (MaxHarm 9) and, over that solution, the small-signal
conversion and noise analysis from the RF port to the IF port, upper sideband, for IF from 0.5 to 4 GHz.
It sweeps PLO from −12 to +2 dBm. The S-parameter analysis gives the three ports' match at bias.

| PLO | −12 dBm | −8 dBm | −4 dBm | 0 dBm | +2 dBm |
|---|---|---|---|---|---|
| Gc at IF = 2 GHz | 13.94 dB | 14.11 dB | 14.27 dB | 14.51 dB | 14.77 dB |
| SSB NF at IF = 2 GHz | 5.37 dB | 5.30 dB | 5.20 dB | 5.07 dB | 4.98 dB |
| LO leakage to the IF port | −50.5 dBm | −50.3 dBm | −50.1 dBm | −50.0 dBm | −50.0 dBm |
| Icc | 2.83 mA | 2.86 mA | 2.91 mA | 3.02 mA | 3.11 mA |

- **Operating point:** PLO = −4 dBm, the highest LO power at which every HBT stays inside its limits. From
  −2 dBm the RF pair's peak VCE passes 1.6 V (2.07 V at +2 dBm), and at +2 dBm the quad's VBE reaches −1.61 V.
  At −4 dBm Gc is 14.27 dB, the SSB NF 5.20 dB and the LO-to-IF isolation 46.1 dB, from 9.6 mW.
- **IF response** at PLO = −4 dBm: Gc is within 1.8 dB of its peak from 0.5 to 4 GHz.
- **Port match:** S11 = −23.8 dB at 24 GHz (RF), S22 = −30.2 dB at 22 GHz (LO), S33 = −13.7 dB at 2 GHz (IF).
- **LO leakage:** with ideal baluns and a symmetric cell, the LO reaches both outputs only as a common-mode
  signal, which the baluns reject. The 1 mV offset unbalances the quad's currents and sets the LO-to-IF
  leakage above (−50 dBm, whatever the LO power). The LO-to-RF leakage needs an LO common mode as well, which
  the ideal LO balun does not make: it stays at the numerical floor (below −270 dBm). In silicon, balun
  imbalance and layout set it.

![Mixer](../docs/images/white/Mixer_24GHz.png)

### PA stage and its load-pull

The stage's core is two npn13G2 Nx=10 in parallel, common emitter, at VBE = 0.86 V and VCE = 1.45 V
(16.2 mA, class A). The bare device has K < 1 up to 45 GHz. An RC from collector to base, rppd 2 × 1 µm
(165 Ω) with a 57 × 57 µm cap_cmim, and rsil 6 × 2 µm in series with the base make it unconditionally stable.

`PA_24GHz_Loadpull` pulls that core at 24 GHz:
- **Source:** 9.3 + j15.5 Ω, the core's simultaneous conjugate match.
- **Load grid:** 61 loads on a polar grid about 20 Ω (|Γ| up to 0.75, referred to 20 Ω).
- **Harmonics:** both tuners short 2f0 and 3f0.
- **Drive:** −15 to +15 dBm.

Every load reaches 1 dB compression:

| Load | Pout at 1 dB compression | PAE at 1 dB compression | Small-signal Gt |
|---|---|---|---|
| 14.8 Ω (most power) | 12.83 dBm | 30.3 % | 12.53 dB |
| 31.9 + j10.5 Ω (most PAE) | 11.79 dBm | 35.1 % | 12.20 dB |
| 20 Ω (chosen) | 12.65 dBm | 32.9 % | 12.44 dB |

`PA_24GHz` matches the core to the chosen 20 Ω:
- **Output:** a 500 pH choke from VCC = 1.53 V, then LSO = 184 pH in series, a 10.5 × 10.5 µm cap_cmim to
  ground and a 40 × 40 µm DC block. Together they present 20.0 Ω at the collector at 24 GHz. The choke's 5 Ω
  drops 81 mV, so the collector sits at 1.45 V at rest.
- **Input:** a 40 × 40 µm DC block, an 11.7 × 11.7 µm cap_cmim to ground and LSI = 224 pH in series, sized for
  S11 at 24 GHz. The base is biased through a 1 nH choke from VB = 0.86 V.
- **2f0 traps:** 100 pH in series with an 8.5 × 8.5 µm cap_cmim, from the collector and from the input node
  to ground, resonant at 48 GHz. Without them the networks present 3.8 + j50 Ω at 2f0 on the input and
  6 + j19 Ω on the collector. The load-pull at 20 Ω with those harmonic impedances gives 9.1 dBm and 17.7 %
  at 1 dB compression, against 12.65 dBm and 32.9 % with harmonic shorts. The input's 2f0 impedance causes
  most of it: with the collector's alone, the figures are 12.1 dBm and 30.9 %.

| `PA_24GHz` at 24 GHz | |
|---|---|
| S21, S11, S22 | 11.38 dB, −44.6 dB, −16.5 dB |
| Stability, 1 to 60 GHz | K at least 1.268, µ at least 1.028 |
| Gt, ICP1dB, OCP1dB | 11.37 dB, +1.1 dBm, +11.5 dBm |
| PAE | 24.2 % at 1 dB compression, 24.6 % at most (+2 dBm in, 11.9 dBm out) |
| Pout at +8 dBm in | 12.8 dBm |
| Icc | 16.4 mA at small signal, 51.1 mA at +8 dBm in |

With lossless inductors (`--set QL=1e6`) the same stage gives Gt = 12.93 dB, OCP1dB = 13.4 dBm and 33.1 % PAE at
1 dB compression, close to the load-pull's 20 Ω point. The Q = 15 networks cost 1.6 dB of gain, 1.9 dB of output
power and 9 points of PAE. The collector's peak VCE passes 1.6 V from −14 dBm of input and reaches 2.46 V at
+8 dBm. A design for silicon would stack two devices or lower VCE, and trade output power for it.

![PA stage](../docs/images/white/PA_24GHz.png)
![PA core load-pull](../docs/images/white/PA_24GHz_Loadpull.png)

## Tunable VCO

`VCO_Tuning` is a differential cross-coupled oscillator on two npn13G2 (Nx = 2), tuned by one
`sg13_hv_svaricap`:
- the tank: 1 nH with 4 Ω of loss from VCC = 1.5 V to each collector;
- the varactor: w = 9.74 µm, l = 0.3 µm, Nx = 10, with G1 and G2 on the two collectors and the well W at the
  tuning voltage, so that V(G,W) = 1.5 V − Vtune. Across the tank the well is a virtual ground;
- the cross-coupling: a `cap_cmim` of 14 × 14 µm (296 fF) from each collector to the other transistor's base,
  with the bases at 1.2 V through 1 kΩ;
- the tail: 560 Ω to ground (0.7 mA). With an ideal current source as the tail, the DC solve does not converge;
- an OscProbe across the tank, between the collectors (`Mode=shunt`).

Its oscillator analysis (`Fguess` = 12 GHz, `Aguess` = 0.8 V, `MaxHarm` = 7, phase noise from 1 kHz to
100 MHz) runs inside a sweep of `Vtune` from 0 to 2.25 V in steps of 0.25 V:

| Vtune, V | Fosc, GHz | Kvco, MHz/V | Fundamental across the tank, V | L(1 MHz), dBc/Hz |
|---|---|---|---|---|
| 0 | 11.246 | 155 | 0.651 | −102.3 |
| 0.5 | 11.340 | 276 | 0.659 | −102.2 |
| 1.0 | 11.561 | 770 | 0.680 | −102.1 |
| 1.25 | 11.808 | 1381 | 0.702 | −101.9 |
| 1.5 | 12.252 | 2187 | 0.739 | −101.4 |
| 1.75 | 12.902 | 2683 | 0.793 | −101.5 |
| 2.0 | 13.593 | 2529 | 0.855 | −101.4 |
| 2.25 | 14.166 | 2291 | 0.906 | −101.5 |

- **The tuning range** is 11.25 to 14.17 GHz: 2.92 GHz, or 23 % of its centre. Kvco is the local slope of
  Fosc. It peaks at 2.7 GHz/V at Vtune = 1.75 V, where V(G,W) = −0.25 V, on the steepest part of the
  varactor's C–V curve.
- **The phase noise** falls at 20 dB per decade over the whole offset range, and at 1 MHz stays within 0.9 dB
  across the tuning range. At Vtune = 1.5 V, 30 % of it comes from the two HBTs, 24 % from the varactor (9 %
  from its well resistance), 20 % from the base resistors, 14 % from the tank's loss and 12 % from the tail
  resistor (`PNpct`). The tuning voltage is an ideal source here; noise on it would add phase noise in
  proportion to Kvco².
- **Every point stays inside the device limits**, with a smallest margin of 0.42 V.
- **Above Vtune = 2.25 V**, where V(G,W) falls below −0.75 V, circuitRF's harmonic-balance solve does not
  converge: mosvar holds its inversion charge on an internal node with the PDK's time constant of 0.1 s.
  The circuit itself still oscillates there: an ngspice transient finds 15.17 GHz at Vtune = 3 V.

An ngspice transient of the same circuit gives an independent check: the PDK's own `sg13_hv_svaricap`
subcircuit with its mosvar.osdi, the HBTs as the compiled VBIC 1.3 with the kit cell's parameters (as in the
validation's oscillator row), and each MIM as 296.2 fF in series with 55 mΩ. It runs 30 ns in steps of
0.1 ps and measures the frequency over 80 periods:

| Vtune | circuitRF | ngspice transient | Difference |
|---|---|---|---|
| 0 V | 11.2464 GHz, 0.651 V | 11.2514 GHz, 0.650 V | −0.04 % in frequency, +0.2 % in amplitude |
| 1.5 V | 12.2517 GHz, 0.739 V | 12.2564 GHz, 0.736 V | −0.04 %, +0.4 % |
| 2.25 V | 14.1662 GHz, 0.906 V | 14.1776 GHz, 0.907 V | −0.08 %, −0.04 % |

As for `VCO_PhaseNoise`, there is no open reference for the phase noise.

The display shows Fosc, the phase noise at 1 MHz and the fundamental against Vtune, and L(f) at three
tuning voltages.

![Tunable VCO](../docs/images/white/VCO_Tuning.png)

## The other benches

![HBT output curves](../docs/images/white/HBT_IcVce.png)
![Resistors](../docs/images/white/Resistors.png)
![MIM capacitor](../docs/images/white/MIM_Cap.png)
![Load-pull](../docs/images/white/HBT_Loadpull.png)

In `HBT_Loadpull`, VBE = 0.74 V biases the HBT close to class B, so its gain rises with drive before it
compresses. At 50 Ω, Gt goes from −2.7 dB at −20 dBm to +11.2 dB at −2 dBm. Keep that in mind when reading the
1 dB compression contours, or raise VBE for a class-A bench.

### harmonicaRF

Open a document with `./kit.sh circuitrf examples/harmonica/npn13G2_Nx4_50GHz.charm`, or Tools ▸
harmonicaRF ▸ File ▸ Open.
- **The device** is the kit's `models/osdi/npn13G2.osdi`: VBIC 1.3 compiled with IHP's scaling inside, so
  its row shows only Nx, corner (0 typ, 1 bcs, 2 wcs) and temp. Change Nx and the device rescales.
- **The bias** starts at VBE 0.74 V and VCE 1.6 V, with the Nx = 8 match scaled by 8/Nx.
- **Why the build writes them:** a `.charm` names its compiled device by absolute path. circuitRF uses
  that path as the device's identity, so the documents are made for wherever the kit was built.

Make others with `./kit.sh generator/harmonica_ihp.py charm <out.charm> --device npn13G2l --nx 6 --vbe 0.8
--vce 2.0 --f 94e9`.

## Differences from the Qucs-S originals

- `HBT_IcVce` steps VBE where Qucs-S steps IB: circuitRF has no DC current source.
- `MIM_Cap` uses an S-parameter sweep where Qucs-S uses AC: circuitRF has no AC analysis.
  C = −1/(ω·Im Z11).
- Parts the kit does not have are left out: the ptap/ntap body ties (the resistor bodies go to ground
  instead), and cap_rfcmim.

## The inductor

`inductor/inductor_from_pcell.py` draws the inductor with IHP's own `inductor2` PCell:
- two turns of 5.4 µm TopMetal2 at 4.1 µm spacing;
- the smallest centre opening the PCell allows for them (62.63 µm, so 92.5 µm across);
- both terminals on TopMetal1.

It writes two layouts:

```bash
./kit.sh klayout -b -r examples/inductor/inductor_from_pcell.py
```

| Layout | For | Ports |
|---|---|---|
| `inductor.clay` | the 3D solvers (Palace, EMerge, openEMS) | one lumped port on each terminal, down to a 20 µm Metal1 ring 22 µm clear of the coil |
| `inductor_mom.clay` | circuitRF's planar MoM | a TopMetal1 bar joins the two terminals, and one internal delta-gap port cuts it in the middle |

![The inductor, for the 3D solvers](../docs/images/white/inductor.png)

**Why the planar MoM gets its own layout.** The planar kernel returns every port to the
technology's ground, which here is the backside, 750 µm below. It also de-embeds an edge port by
solving calibration lines beside the structure. For this coil those lines would need 167 GB, and
their feeds must be clear of other metal by several substrate heights, which two terminals 9.5 µm
apart can never be. (circuitRF says both, and refuses the run.) A delta-gap port needs neither: it is a
cut with metal on both sides. So the MoM measures the coil differentially, terminal to terminal, and
the bar adds a few pH of its own.

![The inductor, for the planar MoM](../docs/images/white/inductor_mom.png)

`inductor_TB` compares the runs on that same footing. Each 3D run's 2-port gives its differential
impedance, and the MoM's 1-port is that impedance directly:

    Zdiff = Z11 + Z22 - Z12 - Z21 = 2·Z0·(1 - S11·S22 + S12·S21 - S12 - S21) / ((1 - S11)(1 - S22) - S12·S21)
    L = Im(Zdiff) / ω,   Q = Im(Zdiff) / Re(Zdiff)

Run the EM setups first, then the bench:

```bash
./kit.sh circuitrf em examples/inductor/em/inductor_palace.cem    # also _emerge, _mom
./kit.sh bash -c 'cd examples && circuitrf sparam inductor_TB/schematic/inductor_TB.csch -o results/inductor_TB.npy'
```

Differential L and Q on circuitRF 1.11.8 (1.11.9 meshes and solves the MoM and EMerge setups identically), each solver at the setup's own settings (12 cores, on a shared machine).
Palace's row is its circuitRF 1.7.3 run on 16 cores: 1.11.8 builds the same model for Palace, its mesh and
configuration byte for byte those of 1.7.3, so the run is not repeated.

| Run | 2 GHz | 10 GHz | 20 GHz | 30 GHz | 40 GHz | Time |
|---|---|---|---|---|---|---|
| Palace 0.18.1 (second-order elements, no refinement; the 1.7.3 run) | 448 pH, Q 1.9 | 436 pH, Q 7.4 | 467 pH, Q 11.5 | 538 pH, Q 12.7 | 691 pH, Q 11.3 | 1 h 18 min, 222,122 unknowns |
| circuitRF planar MoM | 584 pH, Q 2.1 | 585 pH, Q 8.6 | 610 pH, Q 12.7 | 668 pH, Q 14.8 | 779 pH, Q 15.0 | 8 min, 5,428 unknowns, 25 of the 100 points solved |
| EMerge 3.0.10 (first-order elements, 2.6 µm at the metal) | 447 pH, Q 1.9 | 438 pH, Q 7.9 | 465 pH, Q 13.0 | 524 pH, Q 15.1 | 642 pH, Q 14.6 | 2 min, 184,558 tetrahedra |

`inductor_emerge.cem` sets EMerge's edge refinement to 0.01, which puts 2.6 µm elements along the metal, two
across the 5.4 µm line, as circuitRF's mesh check asks. At second order that mesh has 1.19 million unknowns and
needs about 60 GB with EMerge's direct solver, so the setup uses first-order elements (224,444 unknowns, 6.4 GB).

![Differential L and Q](../docs/images/white/inductor_TB.png)

How to read it:
- **The MoM and the 3D runs do not solve quite the same structure.** The 3D layout has the Metal1 ring,
  a closed loop 22 µm around the coil, which acts as a shorted turn. Cutting it with a 5 µm slit
  raised EMerge's L by 13 % at 2 GHz and 16 % at 10 GHz, at circuitRF's default EMerge mesh. The MoM layout
  has no ring: at the 1.35 µm grid the coil's 5.4 µm lines need, meshing the ring is far past what one machine
  holds.
- **Palace without the ring's effect** would read about 505–510 pH. The modified Wheeler formula
  (Mohan et al., 1999) gives 521 pH for the coil alone, without its leads. The MoM reads about 15 %
  above that corrected Palace value (584 pH at 2 GHz). Its sheet conductors (no metal thickness) and the bar
  can account for part of it; this comparison does not separate them. circuitRF 1.11.3 and newer can solve both
  levels as thick metal, with current on both faces and the side walls (`"AutoThickMetal": true`, which a new EM
  setup writes; 4,048 unknowns on this coil on 1.11.3). This setup does not say, so it keeps the sheets.
- **Q** rises the same way on all three up to 20 GHz. Above it the MoM's is higher than Palace's, partly
  because there is no ring to lose energy to. EMerge's is higher than Palace's too (15.1 against 12.7 at
  30 GHz) on the same layout; the two meshes differ in element order and size.
- **The MoM's mesh** is 4 cells across the 5.4 µm turns, edge cells and a band along the oblique sides. Its
  mesh note reads "meshed 1 cell(s) across (target 4)" at 4 and at 6 across, on the local grid and the tensor
  grid alike: the count does not include the band. On 1.11.3 to 1.11.9 one band region of the TopMetal2 turns
  fails the band's own area check and is staircased, with a warning (BST-11). The mesh has 5,428 unknowns, against 6,811 on
  circuitRF main after 1.11.2, and L reads 2.6 % above main's at 2 and 10 GHz and 1.2 % above at 40 GHz. Raising Cells
  across conductor to 6 (8,834 unknowns, the same warning) lowers L by 2.4 % at 10 GHz, 1.9 % at 30 GHz and 1.4 %
  at 40 GHz, to within 0.3 % of main's at 4 across, and Q by 1 % at most.
- **EMerge agrees with Palace** once its mesh resolves the line: L within 0.5 % from 2 to 20 GHz, 2.6 % lower
  at 30 GHz and 7 % lower at 40 GHz. At circuitRF's default mesh, 52 µm at the metal, it read L about 25 % low
  and resonated near 40 GHz; circuitRF now warns that such a mesh cannot be trusted and names the edge
  refinement to set.

`inductor_openems.cem` is the same model for openEMS. On this coil its grid has 1.8 million cells, and the
0.2 µm cell its finest feature needs sets 1.8 million time steps per port, which circuitRF estimates at about
9 hours. FDTD on micrometre features at GHz is the expensive case. It is not in the comparison.

## Transmission lines

`lines/` solves two lines on TopMetal2 with circuitRF's planar MoM from 10 to 100 GHz, and `lines/lines.py` reads
their Z0, effective permittivity and loss:

- `msline`: a 16 µm microstrip over a Metal1 plane, 1 mm long, with de-embedded edge ports. Its layout names
  `tech/IHP_SG13G2_Metal1_ground.ctech` (see the kit README's EM Stackup), so the MoM's ground plane is Metal1,
  9.8 µm below TopMetal2.
- `cpw_300`, `cpw_600`: a coplanar line over the silicon on the main technology: a 10 µm signal, 10.6 µm gaps and
  20 µm grounds. A TopMetal2 bar shorts each end of the signal to both grounds, and an internal delta gap cuts the
  signal 10 µm inside it. The two lengths share the same ends, so their difference is the line: `lines.py` takes
  γ from the 300 µm difference, and Z0 from it with each port taken as a series element.

```bash
./kit.sh python3 examples/lines/make_lines.py      # rewrites the layouts and setups
./kit.sh bash -c 'cd examples && circuitrf em lines/em/msline.cem && circuitrf em lines/em/cpw_300.cem &&
  circuitrf em lines/em/cpw_600.cem && python3 lines/lines.py'
```

On circuitRF 1.11.8 with 6 cores (1.11.9 gives the same results) the runs take 99 s (`msline`, 412 unknowns), 234 s (`cpw_300`, 1,956) and
231 s (`cpw_600`, 3,317), all with thick metal and all 19 points solved. The Line Calculator rows are
`circuitrf line … --sweep` on the same widths: the microstrip on `IHP_SG13G2_Metal1_ground.ctech` with
`--set H=9.77um`, the coplanar line on `IHP_SG13G2.ctech`.

| f (GHz) | 10 | 25 | 40 | 55 | 70 | 85 | 100 |
|---|---|---|---|---|---|---|---|
| Microstrip Z0 (Ω), MoM | 49.6 | 49.0 | 48.8 | 48.7 | 48.8 | 47.9 | 48.2 |
| Microstrip Z0 (Ω), Line Calculator | 50.7 | 50.6 | 50.3 | 50.1 | 50.0 | 49.9 | 49.9 |
| Microstrip εeff, MoM | 3.77 | 3.68 | 3.65 | 3.63 | 3.62 | 3.61 | 3.61 |
| Microstrip εeff, Line Calculator | 3.55 | 3.53 | 3.49 | 3.47 | 3.45 | 3.44 | 3.43 |
| Microstrip loss (dB/mm), MoM | 0.22 | 0.29 | 0.34 | 0.38 | 0.42 | 0.45 | 0.48 |
| Microstrip loss (dB/mm), Line Calculator | 0.16 | 0.26 | 0.33 | 0.38 | 0.43 | 0.47 | 0.51 |
| Coplanar Z0 (Ω), MoM | 69.5 | 68.2 | 67.8 | 67.3 | 67.0 | 66.6 | 66.7 |
| Coplanar Z0 (Ω), Line Calculator | 50.2 | 50.1 | 49.8 | 49.6 | 49.4 | 49.3 | 49.3 |
| Coplanar εeff, MoM | 3.73 | 3.62 | 3.57 | 3.55 | 3.54 | 3.54 | 3.51 |
| Coplanar εeff, Line Calculator | 6.41 | 6.40 | 6.31 | 6.26 | 6.23 | 6.20 | 6.19 |
| Coplanar loss (dB/mm), MoM | 0.20 | 0.30 | 0.36 | 0.42 | 0.47 | 0.57 | 0.57 |
| Coplanar loss (dB/mm), Line Calculator | 0.22 | 0.39 | 0.50 | 0.58 | 0.65 | 0.72 | 0.78 |

How to read it:
- **The microstrip** agrees once the Line Calculator has the right height: Z0 2–4 % above the MoM's, εeff 4–6 %
  below, and the loss within 6 % from 40 GHz up. Below 40 GHz its loss is lower (0.16 against 0.22 dB/mm at
  10 GHz). Without `--set H=9.77um` it reads H 5.66 µm and Z0 36.9 Ω at 10 GHz.
- **The coplanar line** does not agree. The Line Calculator takes the dielectric as the thickness-weighted
  average of the whole stack, εr 11.84, as if the line lay on the silicon, and puts this geometry at 50 Ω.
  The MoM carries the 11 µm of oxide under TopMetal2 and reads εeff 3.5–3.7 and Z0 67–69 Ω. Its loss includes
  the silicon's conductivity, which the Line Calculator leaves out (tanδ 0). Size a coplanar line on this
  stack by EM.
- **Z0 of the coplanar line** assumes that each port, the delta gap and its 10 µm of signal, is a series element.
  The stub's shunt capacitance, about 1 fF, is left in; at 100 GHz it is a few percent of the line's admittance.

## The bond pad

`pad/pad_from_pcell.py` draws IHP's `bondpad` PCell at its defaults in KLayout and writes `pad/layout/pad_mom.clay`
from it: the 80 µm TopMetal2 octagon (5,303 µm²), the rings on TopMetal1, Metal5, Metal4 and Metal3 (1,025 µm²
each) with the via rings between them, and a 10 µm TopMetal2 lead with an edge port, de-embedded up to the pad.
`pad/em/pad_mom.cem` solves it on the main technology, with the silicon's conductivity and the ground at the
backside, from 1 to 100 GHz. `pad/fit_pad.py` fits Cox, then Rsub in parallel with Csub, to its admittance.

```bash
./kit.sh klayout -b -r examples/pad/pad_from_pcell.py
./kit.sh bash -c 'cd examples && circuitrf em pad/em/pad_mom.cem && python3 pad/fit_pad.py'
```

On circuitRF 1.11.8 with 6 cores (1.11.9 gives the same fit) the run takes 55 min (8,923 unknowns, staircase cells, 11 points).

| f (GHz) | 1 | 2.5 | 6.3 | 10 | 15.8 | 25.1 |
|---|---|---|---|---|---|---|
| C = Im(Y)/ω (fF) | 27.2 | 17.1 | 15.2 | 14.8 | 14.6 | 12.9 |
| G = Re(Y) (mS) | 0.10 | 0.14 | 0.16 | 0.17 | 0.22 | 0.53 |
| Model error in Y | 15 % | 15 % | 10 % | 9 % | 8 % | 15 % |

How to read it:
- **The fit** is Cox = 40.55 fF, Rsub = 1986 Ω and Csub = 19.74 fF, within 15.4 % in Y from 1 to 25 GHz. These
  are the defaults of the kit's `bondpad_em` cell. At a few GHz the pad's C falls from Cox towards Cox in series
  with Csub, as the silicon under it stops behaving as a conductor; Rsub sets the loss in between.
- **Above 25 GHz the run is not passive** (σmax(S) 1.20 at 39.8 GHz, and G turns negative). Its de-embedding
  peels a 612 µm lead on the lossy silicon: circuitRF lengthens the drawn 60 µm lead to the calibration's length.
  Those points are printed and not fitted, and the cell is not checked there.
- **The rings** are polygons with holes. With banded boundary cells, circuitRF 1.11.8 and 1.11.9 fail on them while meshing
  ("Sequence contains no matching element"), so the setup uses staircase cells.
- **With ESD protection**, place the kit's ESD cells (`diodevdd_*`, `diodevss_*`) with their PAD on `bondpad_em`'s
  PAD, in parallel with it, and SUB on the substrate node. Their bias-dependent junction capacitance adds to the
  load at PAD.

