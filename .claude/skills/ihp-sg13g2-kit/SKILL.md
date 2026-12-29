---
name: ihp-sg13g2-kit
description: Design and simulate circuits on IHP SG13G2 (130 nm SiGe BiCMOS) in circuitRF with the circuitRF-IHP-SG13G2 kit. Covers the SG13G2 HBTs (npn13G2, npn13G2l, npn13G2v), MOSFETs (sg13_lv_nmos, sg13_lv_pmos, sg13_hv_nmos, sg13_hv_pmos, and their RF models sg13_lv_rf_nmos, sg13_lv_rf_pmos, sg13_hv_rf_nmos, sg13_hv_rf_pmos), poly resistors (rsil, rppd, rhigh), MIM capacitors (cap_cmim), the MOS varactor (sg13_hv_svaricap), on-chip inductors and EM on the SG13G2 stackup. Use it to set up a workspace on the kit, place kit cells in a schematic or netlist, choose analyses (DC/I-V, S-parameters, fT/fmax, harmonic balance, load-pull, noise figure and noise parameters, oscillators and phase noise) or EM solvers, drive circuitRF's MCP tools, or fix an HBT run that fails for a missing VBIC model.
---

# IHP SG13G2 kit for circuitRF

## Where things are

- **Kit:** `kit/IHP_SG13G2/` holds one folder per cell (`.ccell`, schematic, symbol, `README.md`),
  `tech/IHP_SG13G2.ctech` and `models/osdi/`. Do not edit it.
- **Examples:** `examples/` is a workspace with a working bench for each task (see the table at the end).
  Copy from these benches.
- **Commands:**
  - Release (the unzipped folder): `circuitrf <verb> ...`, from your own circuitRF 1.11.9 or newer (the kit is built and validated on 1.11.9).
  - Repository: `./kit.sh circuitrf <verb> ...`. It runs in the image and starts in the top folder, so give
    paths relative to the top folder.
  - The verb always comes first.
- **MCP server root:** the unzipped folder in a release, and `examples/` in the repository. Every tool path is
  relative to the root, and outputs must stay inside it.

## The HBTs' VBIC model on a platform without a build

The HBT cells run `vbic_1p3_5t.osdi`. The kit ships it compiled for `linux-x64`, `win-x64`, `osx-x64`,
`linux-arm64`, `osx-arm64` and `win-arm64`, with the MOSFETs' `psp103.osdi` (the RF MOSFETs'
`psp103_nqs.osdi`), the varactor's `mosvar.osdi` and the resistors' `r3_cmc.osdi`, in `kit/IHP_SG13G2/models/osdi/<platform>/`; circuitRF looks there first, then
in `models/osdi/`. On a platform with no build, `check` and every HBT run fail with a message like:

    There is no build of 'vbic_1p3_5t.osdi' for win-x86: ...

To fix it, run `generator/build-vbic.sh` once from the top folder:
- It needs `openvaf` on `PATH`, or `OPENVAF=/path/to/openvaf`.
- It compiles VBIC 1.3 from `generator/vbic/` into `models/osdi/vbic_1p3_5t.osdi`.
- With `PDKPATH` set (IIC-OSIC-TOOLS), it also builds harmonicaRF's devices `npn13G2{,l,v}.osdi`.

Resistors, `cap_cmim`, the technology and EM work without it. PSP 103 and R3 have no such step: on another
platform, the same "There is no build" message names them. In the repository, `generator/build.sh` runs it.

## The cells

The pins below are in netlist order. Lengths are in metres (`10u`, `10e-6`). `T` is in °C (default 27, the PDK
nominal). `dtemp` and `trise` are offsets in K. `corner` is 0 typ, 1 bcs, 2 wcs; -1 follows the workspace's
kit corner ([Monte Carlo and corners](#monte-carlo-and-corners)). Every cell also takes `mm_ok` (default 1).

| Cell | Pins | Parameters (default) | PDK validity / notes |
|---|---|---|---|
| `npn13G2` | c b e bn | Nx=1 corner=0 T=27 dtemp=0 selft=1 | Nx 1–10 (emitter 0.07×0.9 µm² each). VBE 0.65–0.96 V, VCE 0.4–2.0 V, Ic < 3 mA·Nx. BVCEO 1.6 V. |
| `npn13G2l` | c b e bn | same, plus le=2.5e-6 | Nx 1–4, le 1–2.5 µm. VBE 0.65–0.96 V, VCE 0.4–2.0 V. BVCEO 1.6 V. |
| `npn13G2v` | c b e bn | same, plus le=2.5e-6 | Nx 1–4 (model card; the PCell draws up to 8), le 1–5 µm. VBE 0.65–0.84 V, VCE 0.8–2.3 V. BVCEO 2.5 V; the card's vce_max, the device limit, is 2.2 V. |
| `rsil` | 1 2 bn | w=0.5e-6 l=0.5e-6 m=1 corner=0 T=27 trise=0 | 7 Ω/□ typ. w, l ≥ 0.5 µm. |
| `rppd` | 1 2 bn | same, plus b=0 (bends) | 260 Ω/□ typ. w, l ≥ 0.5 µm. |
| `rhigh` | 1 2 bn | w=0.5e-6 l=0.96e-6, plus b=0 | 1360 Ω/□ typ. w ≥ 0.5 µm, l ≥ 0.96 µm. |
| `cap_cmim` | PLUS MINUS | w=7e-6 l=7e-6 corner=0 T=27 | 1.5 fF/µm² + 40 aF/µm of perimeter, 55 mΩ in series. w, l ≥ 1.14 µm. 7×7 µm gives 74.6 fF. |
| `sg13_lv_nmos`, `sg13_lv_pmos` | d g s b | w=3.5e-7 l=3.4e-7 (pmos 2.8e-7) ng=1 m=1 corner=0 T=27 trise=0 pre_layout=1 | PSP 103.6. w is the total width over ng fingers. 1.2 V devices; corner 0 tt, 1 ff, 2 ss, 3 sf, 4 fs. A PMOS takes negative VGS, VDS. |
| `sg13_hv_nmos`, `sg13_hv_pmos` | d g s b | same | PSP 103.6, 3.3 V devices (thick oxide). |
| `sg13_lv_rf_nmos`, `sg13_lv_rf_pmos`, `sg13_hv_rf_nmos`, `sg13_hv_rf_pmos` | d g s b | same, plus nqs=0 | The same devices on the PDK's RF model (rfmode 1, PSP 103 NQS module): gate, bulk and junction resistances. DC as the plain cell. Use them for RF and mmWave small signal and noise; at 100 GHz the plain cell's S21 is 34 % off. Keep nqs=0 (quasi-static): circuitRF's NQS (nqs=1) differs from ngspice. Layout: the RF PCells (`rfnmos` etc.), guard ring = b. |
| `npn13G2_5t`, `npn13G2l_5t`, `npn13G2v_5t` | c b e bn t | as the HBT | The HBT with its thermal node t as a terminal: V(t) is the temperature rise in K. Open, it self-heats as the four-terminal cell; tied to ground, it stays at T; tie two together to couple them thermally. |
| `diodevdd_2kv`, `diodevdd_4kv` | VDD PAD VSS | m=1 T=27 | ESD diode PAD→VDD (anode PAD) plus the VSS→VDD substrate diode. 21.7 fF (2 kV) at 1.2 V reverse. |
| `diodevss_2kv`, `diodevss_4kv` | VDD PAD VSS | m=1 T=27 | ESD diode VSS→PAD (anode VSS) plus the substrate diode. 24.2 fF (2 kV) at 1.2 V reverse. |
| `dantenna`, `dpantenna` | 1 2 | w=0.78e-6 l=0.78e-6 T=27 | Antenna diodes, anode 1. |
| `schottky_nbl1` | A C S | w=0.3e-6 l=1e-6 Nx=1 Ny=1 corner=0 T=27 | Schottky with its reverse leakage, substrate diode and PNP, 1.36 kΩ series. corner 0 tt, 1 ff, 2 ss. |
| `pnpMPA` | c b e | w=1e-6 l=2e-6 ac=13.33e-12 corner=0 T=27 | Vertical PNP (collector = substrate). Emitter area w·l (the PDK's `a`). |
| `ntap1`, `ptap1` | 1 2 | R=262.8 w=0.78e-6 l=0.78e-6 | Ties: the PDK's fixed resistor; w and l only size the PCell. |
| `sg13_hv_svaricap` | G1 W G2 bn | w=3.74e-6 l=0.3e-6 Nx=1 corner=0 T=27 trise=0 | mosvar 1.3 (the PDK's mosvar.osdi): two gates, G1 and G2, over one n-well W; bn is the substrate. Defaults are the PCell's (the PDK subckt's 3×0.6 µm is below the card's minimum width). Nx 1–10. G1 and G2 tied, W at 1.5 V: C = 5.9, 10.5, 12.7 fF at V(G,W) = −1.5, 0, +1.5 V; Q at 1 GHz 403, 224, 185. corner 0 tt, 1 ff, 2 ss, -1 the workspace corner; mm_ok as the MOSFETs. |
| `bondpad_em` | PAD SUB | Cox=40.55e-15 Rsub=1986 Csub=19.74e-15 | Bond pad: PAD–Cox–(Rsub ∥ Csub)–SUB, fitted to a planar MoM run of IHP's default `bondpad` PCell (80 µm octagon) on the kit stack, 1–25 GHz (within 15.4 % in Y). SUB is the wafer backside; a substrate tie near the pad lowers Rsub. No corner or Monte Carlo (the PDK has no pad statistics). ESD: place the diodevdd/diodevss cells with their PAD on this PAD, in parallel. Layout pin 1 (circuitRF draws its own BONDPAD). |

The diodes, Schottky, pnpMPA and taps are circuitRF's own Diode, PNP, Resistor and Capacitor with the PDK's cards. Their C matches the PDK exactly. circuitRF's diode has no high-injection knee (ikf), so forward current is within 5 % at moderate bias and too high at high current (an antenna diode's knee is about 14 µA per 100 µm²); the ESD diodes' forward conduction is for checking a pad's loading, not for simulating an ESD event.

The PDK's other Qucs-S components (cap_rfcmim, isolbox, nmoscl, the `idiodev*` variants) are not kit cells: `generator/qucs_cells.json` says what each one is and why. Do not reference them with `ws://IHP_SG13G2/...`.

The PDK's own parts: a workspace from `generator/circuitrf-ihp-workspace` (and `examples/`) also has the IHP PDK as circuitRF imports it. Its 216 parts are placed as `"CellRef": "pdk://ihp-sg13g2/<part>"`, with the PDK's pin and parameter names and its corner libraries, and simulate as imported: the MOSFETs, resistors and MIM capacitor match ngspice (the `pdk://` rows of `kit/IHP_SG13G2/VALIDATION`). The HBTs among them run only where the `.cws` declares the kit's VBIC 1.3 as `standIns` (the workspace script does; `examples/` does not, because the declaration names an absolute path). Without it a run is refused with the declaration to write. The kit's cells stay the validated reference, and the only ones with the `corner`/`T` parameters, harmonicaRF devices and Qucs-S symbols. An imported MOS with an even `ng` gets the odd-`ng` drain and source areas (circuitRF's import settles the PDK's `.if` on `ng` once, at `ng = 1`), so its junction capacitance is a few % off; use the kit cell for that. An imported MOS with `rfmode = 1` runs the plain model (the same `.if`, settled at `rfmode = 0`); use the kit's RF cells (`sg13_lv_rf_nmos` etc.).

Three of the PDK's RF parts do not simulate as the PDK means them (circuitRF 1.11.9):
- **RF MOS:** `rfmode=1` on a `pdk://` MOSFET is ignored (the import settles the PDK's `.if` on it once): the part gets the plain card, without the RF card's gate, bulk and well resistances and NQS, so it reads optimistic at mm-wave (w = 10 µm, l = 0.13 µm, ng = 4 at 100 GHz: |S11| 0.907 against 0.726 in ngspice). Use the kit's RF cells (`sg13_lv_rf_nmos` …) instead.
- **Varicap:** `pdk://ihp-sg13g2/sg13_svaricap` is refused (its subcircuit sets `m` on a device whose cell does not declare it). Use the kit cell `sg13_hv_svaricap` instead.
- **ESD diodes:** `diodevss_2kv` is refused (circuitRF finds no cell `diodevss_mod`); use the kit cells `diodevdd_*`/`diodevss_*`.

The RF MIM, `pdk://ihp-sg13g2/cap_rfcmim`, works as imported and matches ngspice (10 × 10 µm: 0.563 − j1049.7 Ω at 1 GHz, 0.766 − j12.44 Ω at 60 GHz): place it for an RF MIM with its skin-effect and substrate network.

Layout: IHP's own KLayout PCells (38 devices: HBTs, MOS, resistors, MIM/MOM, inductors, diodes, ESD, pads, seal ring) come with the PDK import: circuitRF declares them in the workspace's `ihp-sg13g2-pcells/` and draws them unmodified; `kit/IHP_SG13G2/PCELLS` lists each one, compared with KLayout's drawing. They need Python 3.10 or newer and run once the PDK is allowed (headless: `--trust-kit <workspace>/ihp-sg13g2-pcells`). Most parameters are text: lengths as `0.9u` or `9e-07`; a bare number in a text field is ignored and the default kept. `examples/HBT_layout` places npn13G2 at Nx 1, 4 and 8: `circuitrf render examples/HBT_layout/layout/HBT_layout.clay -o hbt.png --trust-kit examples/ihp-sg13g2-pcells`. Each kit cell names its PCell (`LayoutGenerator`) and pin map (`Terminals`): Update Layout from Schematic places a kit cell as its PCell at the instance's values and LVS pairs the two. `bondpad` is the exception among the PCells: see Known notes.

Notes:
- **Ranges and limits:** the HBT, MOSFET and varactor cells carry the PDK cards' voltage ratings as device limits
  (npn13G2 and npn13G2l: |Vbe| and |Vce| 1.6 V, |Vbc| 5.1 V; npn13G2v: |Vbe| 1.6 V, |Vce| 2.2 V, |Vbc| 7.0 V;
  1.2 V MOSFETs: 1.6 V on every pair; 3.3 V MOSFETs: 3.0 V gate and drain-source, 1.6 V drain- and
  source-bulk; the varactor: |V(G1,W)| and |V(G2,W)| 3.0 V, the HV PMOS card's vgb_max). DC,
  harmonic-balance, transient and envelope runs warn when an instance goes past one and
  write `LimitPeak` and `LimitMargin`; load-pull and S-parameter runs do not check them. The model's validity
  ranges in the table (VBE, Ic < 3 mA·Nx, −40 to 125 °C) are not checked, so keep the design inside them
  yourself.
- **R and C without a simulation:** Component Parameters shows the resistors' R and the MIM's C at the placed
  values.
- **bn:** the HBT substrate (through the PDK's Rsub ∥ Csub) or the resistor body. Tie it to ground, as the
  benches do.
- **Self-heating:** every HBT has an internal thermal node. `selft=0` turns self-heating off.
- **Reference values from the kit** (npn13G2, Nx=1):
  - Ic = 0.90 mA at VBE 0.85 V into 200 Ω from 3 V. The corners give 1.32 mA (bcs) and 0.63 mA (wcs).
  - Peak fT 354 GHz and fmax 464 GHz at VBE ≈ 0.94 V (Ic ≈ 2.8 mA per emitter), VCE 1.5 V.

## A workspace on the kit

- **Quick benches:** add a cell to `examples/`.
- **Your own workspace:**
  - Run `generator/circuitrf-ihp-workspace <dir>`. It copies the technology, references the kit, and imports the
    IHP PDK with circuitRF (its parts, corners and PCells), declaring the kit's VBIC 1.3 as the stand-in for the
    PDK's HBTs. The PDK and the stand-in are absolute paths.
  - For a workspace you share or commit, write the `.cws` with relative paths instead. This is for `<dir>`
    beside `kit/`:

```json
{
  "FormatVersion": 2,
  "LibraryRefs": ["../kit/IHP_SG13G2"],
  "ReferencedWorkspaces": [{"Alias": "IHP_SG13G2", "Path": "../kit/IHP_SG13G2/.cws"}],
  "KnownFiles": [],
  "DefaultTechRef": "tech/IHP_SG13G2.ctech"
}
```

  Then copy the technology in with `mkdir -p <dir>/tech && cp kit/IHP_SG13G2/tech/IHP_SG13G2.ctech <dir>/tech/`.
- **What the `.cws` fields do:**
  - `LibraryRefs` puts the kit in the Workspace tree and the palette.
  - The `IHP_SG13G2` alias is what `ws://IHP_SG13G2/<cell>` resolves through. The alias must be `IHP_SG13G2`.
  - `DefaultTechRef` is the workspace's own copy of the technology.
  - `PdkRefs` is optional: the PDK's own parts, written by `circuitrf import pdk <PDK> --into <dir>` (never by
    hand). Its `Settings.standIns` entry is what lets the PDK's HBTs run; see "The PDK's own parts" above.
- **Add a cell:** use `create` with `what=cell workspace=<dir> name=<cell>`, or `circuitrf new cell <dir> <cell>`.
  Both make `<cell>/schematic/<cell>.csch`.

## Placing kit cells

### In a schematic (.csch): the supported way

- **The component:** `"Symbol": "Generic"` with `"CellRef": "ws://IHP_SG13G2/<cell>"`. List only the parameters
  you change; the rest take their defaults.
- **Pin offsets at R0** (rotation R90 maps (x, y) to (−y, x)):
  - HBTs: c (0,−300), b (−300,0), e (0,300), bn (100,0).
  - Resistors: 1 (0,−300), 2 (0,300), bn (−300,0).
  - `cap_cmim`: PLUS (0,−300), MINUS (0,300).
  - MOSFETs: d (0,−300), g (−300,0), s (0,300), b (200,0).
- **Wires:** a wire must have a point exactly on each pin it connects.
- **Other parts:** `reference components <TYPE>` gives a primitive's pins (Vdc: + (0,−200), − (0,200); Resistor:
  (0,−200), (0,200); TermG: (0,−200); Ground: (0,0); IProbe: np (0,100), nm (100,100)).

This complete bench is a common emitter with a 200 Ω load. It finds the operating point and sweeps VBE (checked:
0 errors; Ic = 0.027, 0.177, 0.901, 2.31, 3.93 mA at VBE 0.75 to 0.95 V):

```json
{
  "FormatVersion": 2,
  "CellName": "ce_amp",
  "Components": [
    { "InstanceName": "VAR1", "Symbol": "Var", "X": -1200, "Y": -900,
      "Parameters": [ { "Name": "VBE", "Expression": "0.85" }, { "Name": "VCC", "Expression": "3" } ] },
    { "InstanceName": "Q1", "Symbol": "Generic", "X": 0, "Y": 0, "CellRef": "ws://IHP_SG13G2/npn13G2",
      "Parameters": [ { "Name": "Nx", "Expression": "1" }, { "Name": "corner", "Expression": "0" } ] },
    { "InstanceName": "RL", "Symbol": "Resistor", "X": 0, "Y": -700,
      "Parameters": [ { "Name": "R", "Expression": "200" } ] },
    { "InstanceName": "VB", "Symbol": "Vdc", "X": -600, "Y": 200,
      "Parameters": [ { "Name": "Vdc", "Expression": "VBE" } ] },
    { "InstanceName": "VC", "Symbol": "Vdc", "X": 600, "Y": -700,
      "Parameters": [ { "Name": "Vdc", "Expression": "VCC" } ] },
    { "InstanceName": "G1", "Symbol": "Ground", "X": 0, "Y": 600 },
    { "InstanceName": "G2", "Symbol": "Ground", "X": 300, "Y": 100 },
    { "InstanceName": "G3", "Symbol": "Ground", "X": -600, "Y": 500 },
    { "InstanceName": "G4", "Symbol": "Ground", "X": 600, "Y": -400 },
    { "InstanceName": "M1", "Symbol": "Meas", "X": -1200, "Y": 900,
      "Parameters": [ { "Name": "Ic_mA", "Expression": "(DC1.V(\"vcc\")-DC1.V(\"nc\"))/200*1e3" } ] }
  ],
  "Wires": [
    { "Points": [ [0, -300], [0, -500] ] },
    { "Points": [ [-300, 0], [-600, 0] ] },
    { "Points": [ [0, 300], [0, 600] ] },
    { "Points": [ [100, 0], [300, 0], [300, 100] ] },
    { "Points": [ [-600, 400], [-600, 500] ] },
    { "Points": [ [0, -900], [600, -900] ] },
    { "Points": [ [600, -500], [600, -400] ] }
  ],
  "NetLabels": [
    { "X": 0, "Y": -400, "Name": "nc", "OwnerWireIndex": 0, "AlongT": 0.5 },
    { "X": -450, "Y": 0, "Name": "nb", "OwnerWireIndex": 1, "AlongT": 0.5 },
    { "X": 300, "Y": -900, "Name": "vcc", "OwnerWireIndex": 5, "AlongT": 0.5 }
  ],
  "Analyses": [
    { "Type": "dc", "Name": "DC1" },
    { "Type": "sweep", "Name": "SW1", "PsaVarName": "VBE", "PsaInnerName": "DC1",
      "PsaMode": "StepSize", "PsaStart": 0.75, "PsaStop": 0.95, "PsaStepOrCount": 0.05, "PsaKind": "Linear" }
  ]
}
```

The other cells place the same way. These two components were checked:
- `{ "InstanceName": "R1", "Symbol": "Generic", "CellRef": "ws://IHP_SG13G2/rsil", "Parameters": [ { "Name": "w", "Expression": "1u" }, { "Name": "l", "Expression": "10u" } ] }`
  gives 78.3 Ω.
- `{ "InstanceName": "C1", "Symbol": "Generic", "CellRef": "ws://IHP_SG13G2/cap_cmim" }` gives 74.6 fF.

Other rules:
- **Parameters:** a parameter takes an expression. `"corner": "crn"`, with `crn` in a Var block and a list sweep
  over 0, 1, 2, runs all three corners in one run.
- **Checking the drawing:** `netlist <file.csch>` shows what you drew. Each kit cell appears once as
  `define <cell> (pins) ... end <cell>`, and each instance as `<cell>:<name> <nets> <params>`.

### In a netlist (.cnl)

- **No direct reference:** a `.cnl` cannot name a kit cell. There is no include and no `ws://`, inside a
  workspace or with `--workspace`. `npn13G2:Q1 ...` fails with `Cell 'npn13G2' not found in libraries`.
  `netlist --to-schematic` refuses a `.cnl` that defines cells.
- **Prefer a .csch:** use one whenever a kit cell is involved.
- **If a netlist is required:**
  1. Run `netlist` on a schematic that places the cell. `examples/Kit_cells` places every kit cell.
  2. Paste its `define <cell> ... end <cell>` block into your `.cnl`.
  3. Rewrite the `File="..."` on its `VerilogA:` line, which extraction writes absolute, relative to the `.cnl`'s
     folder. For example, from `<dir>/` beside `kit/`: `File="../kit/IHP_SG13G2/models/osdi/vbic_1p3_5t.osdi"`.
  4. Instantiate it: `npn13G2:Q1 nc nb 0 0 Nx=1`. This gives the same 0.901 mA as the schematic.

## Monte Carlo and corners

The cells carry the PDK's statistics. Use circuitRF's own tools (`yield mc`, `yield corners`, the Yield panel):

- **Follow the workspace's corner:** set `corner=-1` on the instance. The cell then reads the PDK's corner globals,
  bound from the section chosen for its device's file: `cornerMOSlv.lib` and `cornerMOShv.lib` (`mos_tt`, `mos_ff`,
  `mos_ss`, `mos_sf`, `mos_fs`, `mos_tt_stat`), `cornerHBT.lib`, `cornerRES.lib` and `cornerCAP.lib` (`*_typ`,
  `*_bcs`, `*_wcs`, the `_stat` section). Choose it in the corner panel or in the schematic's
  `"CornerSelections": {"ihp-sg13g2|libs.tech/ngspice/models/cornerMOSlv.lib": "mos_ss"}`. With nothing chosen,
  circuitRF binds the first section (typical). corner=-1 needs a workspace that imports the PDK (`examples/`, or
  one from `generator/circuitrf-ihp-workspace`). Without one the run stops with `Parameter 'rsh' of 'r3_cmc'
  expects a number, but is set to 'crn_rsh_rsil'` (or the like for the other cells). An integer corner works in
  any workspace.
- **Process Monte Carlo:** corner=-1 with the `_stat` section chosen (`mos_tt_stat`, `hbt_typ_stat`, `res_stat`,
  `cap_typ_stat`). Each draw is shared by every instance, except the resistors': the PDK draws those in each
  instance's card, so circuitRF counts them as mismatch.
- **Mismatch:** `mm_ok=1` (the default; the PDK's is 0) draws per instance: MOS W, L, Vth (DELVTO) and mobility
  (FACTUO) by gate area; HBT emitter area (applied as `m`); resistor sheet resistance, W and L; MIM C by area.
  `mm_ok=0` turns it off for that instance.
- **Temperature corners:** a kit cell's temperature is its own `T` (default 27 °C), not the run's. Set `T=temp`
  on each instance so that a corner's temperature, or `--set temp=…`, reaches it.
- **Corners from the kit axes:** `circuitrf yield corners f.csch --generate "cornerMOSlv=mos_tt,mos_ff,mos_ss,mos_sf,mos_fs;temp=-40,27,125" --write`
  writes the cross product into the schematic. `circuitrf yield corners f.csch` then runs every corner, and
  `--mc` runs a Monte Carlo at each.
- `yield mc` prints `Kit statistics: <n> process, <m> mismatch`, and the `.npy` holds one `z:<kind>:<instance>.<param>`
  stream per draw. Outside a trial every draw is its nominal value.
- The PDK's imported parts (`pdk://`) do not draw: circuitRF 1.11.9 reports "Nothing varies" for them. Use the
  kit cells for statistics.

`examples/DiffPair_MC` is a worked case: σ(Vos) = 6.93 mV at the output (ngspice on the PDK: 6.67 mV), 97.5 %
within ±15 mV over 400 trials in 15 s, and a 15-corner table in 5.5 s.

## Analyses for typical tasks

Every run verb (`dc`, `sparam`, `hb`, `lp`, `osc`) runs the outermost enabled sweep around its analysis. Name a chain
with `-a <name>` (MCP: `name`). `reference analyses <type>` lists every key.

| Task | Analysis | Template | Run (CLI / MCP `run`) |
|---|---|---|---|
| Operating point | `dc` | the bench above | `circuitrf dc f.csch` / `analysis=dc` |
| I–V curves, Ic vs VBE, corners | `dc` inside `sweep`s | `HBT_IcVce`, `HBT_Ic`, `Resistors` | `circuitrf dc f.csch -o r.npy` or `circuitrf hb f.csch -a SW1 -o r.npy` / `analysis=dc` (values inline; takes no `output`) or `analysis=hb name=SW1 output=r.npy` |
| S-parameters, C and Q | `sp` (`.cnl`: `type=sparam`) | `MIM_Cap` | `circuitrf sparam f.csch -o r.npy` (or `.s2p`) / `analysis=sparam` |
| fT and fmax vs bias | `sp` at one spot frequency inside sweeps | `HBT_fT_fmax` | as S-parameters |
| Large signal: Pout, gain, harmonics | `hb` inside a power sweep, `P1Tone` source | `CE_10GHz_HB` | `circuitrf hb f.csch -a SW -o r.npy` / `analysis=hb` |
| Load-pull | `lp` over a `.gam` Γ grid, `Tuner` source and load | `HBT_Loadpull` (about 20 s) | `circuitrf lp f.csch -o r.npy` / `analysis=lp`; `lpp` searches for the optima |
| Noise figure, NFmin, Sopt, Rn, noise circles | `sp` with `Noise=yes` (`.csch`: `"NoiseExpr": "yes"`), in a VBE sweep | `HBT_Noise` (a few seconds) | `circuitrf hb f.csch -a SW0 -o r.npy` for the sweep; without a sweep, `circuitrf sparam f.csch -o r.s2p` also writes the noise block / `analysis=sparam` |
| Oscillator: frequency, amplitude, phase noise | `osc` with an `OscProbe`, `PhaseNoise=yes` | `VCO_PhaseNoise` (a few seconds) | `circuitrf osc f.csch -o r.npy` / `analysis=osc` |
| Mixer: conversion gain, SSB NF, LO leakage | `hb` on the LO alone with `HbNoiseExpr: yes` and an IF sweep (`SsStartExpr`, `SsStopExpr`, `SsNptsExpr`), in an LO power sweep | `Mixer_24GHz` (about 1.5 min) | `circuitrf hb f.csch -a SW1 -o r.npy` / `analysis=hb name=SW1` |

Notes on these analyses:
- **No DC current source and no AC analysis.** Step VBE, or bias through a resistor. Use `sp` and take
  C = −1/(ω·Im Z11), with Z11 = 50·(1+S11)/(1−S11).
- **fT and fmax** (`HBT_fT_fmax`):
  - The HBT is biased through ideal tees (1 H, 1 F) at VCE = 1.5 V. f0 = 20 GHz sits in the −20 dB/decade region.
  - The measure lines are `h21 = -2*SP1.S(2,1)/((1-SP1.S(1,1))*(1+SP1.S(2,2))+SP1.S(1,2)*SP1.S(2,1))`,
    `fT_GHz = mag(h21)*freq/1e9`, `r = SP1.S(2,1)/SP1.S(1,2)`, `U = mag(r-1)^2/(2*(K(SP1.S)*mag(r)-real(r)))` and
    `fmax_GHz = sqrt(U)*freq/1e9`.
  - Plot against Jc = Ic/Nx from `HBT_Ic`, which runs the same grid at DC.
- **Load-pull** (`HBT_Loadpull`):
  - `Tuner` uses `BiasTee=on` and `Vbias` to bias the device.
  - In a `.csch` the grid path is workspace-relative (`HBT_Loadpull/schematic/load_grid.gam`).
  - VBE 0.74 V is near class B, so gain rises with drive before it compresses.
- **harmonicaRF** (interactive harmonic load-pull):
  - Open it from the GUI, Tools ▸ harmonicaRF.
  - It drives the whole-HBT devices `models/osdi/npn13G2{,l,v}.osdi` (b, c, e; parameters Nx, le, corner, temp),
    which `build-vbic.sh` builds when `PDKPATH` is set.
  - `generator/harmonica_ihp.py charm <out.charm> --device npn13G2 --nx 4 --vbe 0.8 --vce 1.6 --f 50e9` writes a
    document.
- **Noise** (`HBT_Noise`):
  - The cubes are `NF` (from port 1's Z0), `Fn`, `NFmin`, `Fmin`, `Sopt`, `Zopt`, `Rn`, `Te`, `Tmin` and each part's
    share, `NFpct`. Measurements: `nf(SP1.S, Γs)`, `te(...)`, `rn(SP1.S)`, `ns_circle(SP1.S, SP1.NFmin + 0.5)`.
  - A noise figure is referred to T0 = 290 K, while circuitRF's default ambient is 300 K, and each part is noisy at
    its own temperature. `--set temp=16.85` puts the whole design at T0. A kit HBT's `T` sets its own
    temperature (27 °C by default).
  - Ideal bias tees (L, C, Vdc) are noiseless. Use them for device noise parameters.
  - The HBT noise agrees with ngspice running the same compiled VBIC 1.3. ngspice's built-in VBIC, which the
    PDK's own cards name, misplaces rbp's thermal noise and reads Rn about 22 % higher. Do not use it as the
    reference for HBT noise. The MOSFETs run the PDK's psp103.osdi in both and agree exactly, the RF MOSFETs
    its psp103_nqs.osdi (NQS off).
- **Oscillators** (`VCO_PhaseNoise`):
  - Put an `OscProbe` across the tank (`Mode=shunt`) and give `Fguess`. The start-up search covers half to 1.5
    times it.
  - Bias the oscillator's transistor through a resistor with a decoupling capacitor, not with an ideal source
    directly on its node, so that the phase-noise solve converges.
  - `PNcorner` is NaN for the HBT cells, and the run warns. A compiled model reports one noise density, so
    the flicker part cannot be split off; `PN` includes it.
  - Results: `Fosc`, `Aosc`, the HB cubes at the oscillation, and `PN`, `AN`, `PNc`, `PNpct` against offset.
  - **Varactor tuning** (`VCO_Tuning`): sweep the tuning voltage around `osc` (`Var` + a sweep with
    `Inner=OSC1`) and set `Fguess` so that half to 1.5 times it covers the whole tuning range. Bias the
    cross-coupled pair through a tail resistor: with an ideal `Idc` tail the DC solve does not converge.
    Keep V(G,W) above about −0.75 V: deeper in depletion the harmonic-balance solve does not converge, because
    mosvar holds its inversion charge on an internal node with the PDK's 0.1 s time constant (TAU).
- **Mixers** (`Mixer_24GHz`):
  - Make the RF port a `TermG`. The noise analysis refuses a source tone that is not on the LO's grid.
  - `HbNoiseInExpr` and `HbNoiseOutExpr` name the RF and IF ports, and `HbNoiseSidebandExpr` the sideband (1: LO + IF).
    The cubes are `Gc` and `NF` (SSB) against `ssfreq`, and `NFdsb`.
  - Keep `SsMaxHarmExpr` small (5 there): circuitRF refuses a conversion matrix larger than 2000.
- **RF circuit templates:** `LNA_24GHz` (S-parameters with noise, µ, an HB drive sweep), `LNA_24GHz_IP3` (two tones,
  IM3 as `HB1.V("p2","(2,-1)")`), `PA_24GHz_Loadpull` and `PA_24GHz` (PAE from `HB1.I("IPC",0)`). Their inductors
  are `Srl` (L with the R for Q = 15): the kit has no inductor cell.
- **Reading results:** `read` a result with `only`, `at` (`VBE=0.9`, `freq=2GHz`) and `range`, or with
  `result=summary` for the shape only. On the CLI, add `--json` to get the values.

## EM on the SG13G2 stackup

**The technology:** the workspace's copy of `IHP_SG13G2.ctech`.
- It has all 378 KLayout layers with their GDS numbers.
- It has no DRC rules, so `check` notes that on every layout. For DRC, run the PDK's KLayout deck on circuitRF
  layouts: `python3 generator/drc_ihp.py <layout.clay or workspace folder>... --trust-kit
  <workspace>/ihp-sg13g2-pcells` (needs KLayout's Python module and `$PDKPATH`, as in the image). It lists the
  violations by rule and cell and exits 1 on any. Density rules are off (a whole chip meets them); `-- <option>`
  passes options to the deck's `run_drc.py`. A lone minimum MOS PCell reports `LU.a`/`LU.b` (no well tie) and
  `M1.d`/`Gat.e`: these clear once the device has its tie and its wiring.
- Layouts (`.clay`) name layers by GDS number. A port is a `Label` with `"IsPort": true`.
- IHP's PCells are drawn through KLayout. See `examples/inductor/inductor_from_pcell.py`
  (`klayout -b -r <script>`).

The stackup, top to bottom (oxide εr 4.1, with the oxide between levels not listed). It is open at the top and
grounded at the backside:

| Level | GDS | Thickness | Notes |
|---|---|---|---|
| Passivation | – | 0.4 µm SiN (εr 6.6) on 1.5 µm SiO2 | |
| TopMetal2 | 134/0 | 3.0 µm | 30.3 MS/m; TopVia2 133/0 to TopMetal1 |
| TopMetal1 | 126/0 | 2.0 µm | 27.8 MS/m; TopVia1 125/0 to Metal5 |
| MIM | 36/0 | 0.15 µm on a 40 nm film (εr 6.78) | Vmim 129/0 to TopMetal1 |
| Metal5…Metal2 | 67, 50, 30, 10 /0 | 0.49 µm each, 0.54 µm apart | 23.2 MS/m; Via4…Via1 66, 49, 29, 19 /0 |
| Metal1 | 8/0 | 0.42 µm | 21.7 MS/m; Cont 6/0 to Activ (1/0) |
| EPI, substrate | – | 3.75 µm at 20 Ω·cm, 750 µm at 50 Ω·cm | the backside is the ground |

| Solver | Use for | Ports | Cost (the example inductor) |
|---|---|---|---|
| Palace (3D FEM): `"Solver3D": "Palace"` | the reference | `Ports3D`: each lumped port returns to a drawn conductor (`"Return": "Metal1"`, a Metal1 ring under the terminals) | 1 h 18 min on 16 cores, 222k unknowns (second order, `Quality: Draft`) |
| EMerge (3D FEM): `"Solver3D": "Emerge"` | a quick check of Palace | as Palace | 1.5 min on 12 cores at `"Emerge": {"EdgeRefinement": 0.01, "ElementOrder": 1}`, within 0.5 % of Palace's L to 20 GHz. At circuitRF's default mesh it reads L about 25 % low and resonates early; set the edge refinement circuitRF's warning names |
| openEMS (FDTD): `"Solver3D": "OpenEms"` | not for µm features at GHz | as Palace | about 9 h estimated |
| circuitRF planar MoM (no `Solver3D`) | planar structures | an internal delta-gap port on chip, see below | 8 min on 12 cores, 5,428 unknowns, 0.4 GB per point (circuitRF 1.11.8) |

**Why the planar MoM needs a delta-gap port on chip.** The planar kernel returns every port to the stackup's
ground, which here is the backside, 750 µm down. It de-embeds an edge port with calibration lines whose feeds
must be clear of other metal by several substrate heights. On chip that is impossible, and on the inductor the
lines would also need 84–167 GB, so circuitRF refuses the run. An internal delta-gap port is a cut with metal on
both sides. It needs no calibration and is reported at the gap. How to use it:
- Join the two terminals with a bar.
- Put one port label on the bar with `"PortKind": "InternalDeltaGap"`, and a `PortDirection` across the cut.
  The run then measures the differential impedance.
- See `examples/inductor/layout/inductor_mom.clay` and `examples/inductor/em/inductor_mom.cem`.

Running EM:
- **Check the cost first:** `check` the `.cem` (it reports the mesh budget), then
  `circuitrf em <cem> --dry-run` (MCP: `run analysis=em dryRun=true`) for unknowns, memory and time.
- **Long runs** go in the background. Over MCP use `async=true`, then `job action=status|result`.
- **Results** go to `<workspace>/results/`, for example `inductor.palace.s2p` or `inductor_mom.s1p`, each with
  a `.cemr` and an `_em.npy`.
- **Using the results in a circuit:** place them with an `SnP` component (`examples/inductor_TB`).
  - Differential L and Q of a two-port: Zdiff = Z11 + Z22 − Z12 − Z21, L = Im Zdiff/ω, Q = Im Zdiff/Re Zdiff.
  - The inductor gives about 440 pH (Palace) to 585 pH (MoM) at 10 GHz. The 3D layout's Metal1 ring acts as a
    shorted turn.
- **Thick metal (planar MoM, circuitRF 1.11.8):** `check` notes when most lines or gaps on a level are narrower than 10
  metal thicknesses, as on TopMetal1 and TopMetal2 coils. `"AutoThickMetal": true` (written by a new EM setup)
  then solves those levels with current on both faces and the side walls; a `.cem` without it keeps sheets.

## circuitRF's MCP tools

circuitRF 1.11.9's server offers 25 tools: `find`, `reference`, `create`, `check`, `explain`, `netlist`, `run`,
`read`, `render`, `plot`, `job`, `batch`, `history`, `solver`, `remote`, `plugin`, `convert`, `import`, `lvs`,
`recognize`, `impedance`, `line`, `review`, `model` and `pcell`. A newer version may offer more: `solver list` and the
server's own tool list say what a given install has. No tool writes your text: write documents with your own file tools.

The flow:
1. `find` what is there.
2. Use `reference` for the format: topics `schematic`, `netlist`, `analyses`, `measurements`,
   `components` + `type`; `component-index` first.
3. Write the file.
4. `check` it (0 errors, and read the warnings).
5. `netlist` it.
6. `run` it.
7. `read` the results.
8. `render` or `plot` to look at it.

These calls were checked, with paths relative to a root that holds `my_ws/`:

```json
{"tool": "create",  "arguments": {"what": "cell", "workspace": "my_ws", "name": "ce_amp"}}
{"tool": "check",   "arguments": {"path": "my_ws/ce_amp"}}
{"tool": "netlist", "arguments": {"path": "my_ws/ce_amp/schematic/ce_amp.csch"}}
{"tool": "run",     "arguments": {"analysis": "dc", "path": "my_ws/ce_amp/schematic/ce_amp.csch", "only": ["Ic_mA"]}}
{"tool": "run",     "arguments": {"analysis": "hb", "name": "SW1", "path": "my_ws/ce_amp/schematic/ce_amp.csch", "output": "my_ws/results/ce_amp.npy", "result": "summary"}}
{"tool": "read",    "arguments": {"path": "my_ws/results/ce_amp.npy", "only": ["Ic_mA"], "at": ["VBE=0.9"]}}
{"tool": "render",  "arguments": {"path": "my_ws/ce_amp/schematic/ce_amp.csch", "output": "my_ws/ce_amp.png", "attachImage": true}}
{"tool": "reference", "arguments": {"topic": "components", "type": "Vdc"}}
```

Server behaviour to expect:
- **Outside the root:** a document may reference the kit outside the root, but an output path outside it is
  refused. The server creates `<root>/.circuitrf-scratch/` when it names that folder in a refusal.
- **Missing tools:** if the tools are not there, start a new session. Clients load MCP servers at session start.

## Known notes

- **The thermal note on HBT runs:** every HBT run notes that "the thermal node ... reaches its reference only
  through 1.14E+04 °C/W, which is not a thermal resistance". This is expected: the value is the PDK's own rth for
  a small SiGe HBT. Ignore it.
- **Expected warnings:** `check examples --trust-kit examples/ihp-sg13g2-pcells` gives 0 errors and 9 warnings
  (without `--trust-kit`, HBT_layout's PCell cells may be reported missing: their names depend on where the
  workspace sits on disk). Two schematics declare no analysis, and
  seven layouts have no DRC rules in the technology.
- **The missing VBIC model:** this is the error shown above, on a platform the kit has no build for. Run
  `generator/build-vbic.sh`.
- **Kit cells on the ngspice or VACASK route (`Solver=ngspice`/`vacask`, circuitRF 1.11.3 to 1.11.9):** simulate kit
  cells with circuitRF's own engine (no `Solver`) until circuitRF fixes these:
  - HBT and resistor cells give **wrong results while the run reports success**: the deck writers connect the
    Verilog-A devices to the wrong nodes, and the ngspice deck gives their temperature in °C where ngspice reads
    kelvin. npn13G2 at VBE = 0.8 V reads Ic = 6 pA instead of 0.144 mA on both routes; rsil reads 45.3 Ω instead
    of 74.15 Ω on ngspice. `VALIDATION` keeps the HBT case as a gap row.
  - The MOSFET cells are **refused** on both routes (their PSP parameter `TYPE` is read as circuitRF's `Type`),
    and on ngspice the `pdk://` parts are refused.
  - `cap_cmim` is correct on ngspice.
  - circuitRF's own ngspice (`solver install ngspice`, ngspice 41) reads OSDI 0.3 models only; the kit's and
    the PDK's are OSDI 0.4, which ngspice 47, as in the image, loads.
  - To check a device in ngspice itself, run the PDK's own models (`$PDKPATH/libs.tech/ngspice`). A deck
    circuitRF wrote reruns by hand only as `ngspice -b -r out.raw deck.cir`.
- **Subthreshold currents in a device bench (circuitRF 1.11.3 to 1.11.9):** native DC stops once the total current
  error is under 1e-6 A, so a bench where ideal sources fix every node and all currents are under 1 µA can read
  an unsolved current (a MOSFET below threshold reads its VGS = 0 leakage, 2.46e-10 A for the LV NMOS 1/0.13 µm
  at any VGS up to 0.35 V). Check the residual on the `DC: converged ... residual` line against the current you
  read. To read such a bench, run it as a one-step transient (`type=tran Stop=1p Step=1p`) and take the
  currents at Stop: its operating point converges per current to 1e-12 A. AC/SP/noise in the same bench and
  circuits with resistors to the supply were correct in every case tried.
- **`bondpad` draws circuitRF's pad, not IHP's:** circuitRF 1.11.1 and newer give a built-in PCell precedence
  over a kit's of the same name (case-insensitive), so IHP's `bondpad` draws circuitRF's own BONDPAD
  (100 × 100 µm, other layers). `PCELLS` lists it as the one known gap in circuitRF.
- **EMerge:** at circuitRF's default mesh it under-reads on-chip inductance; refine the mesh at the metal as its
  warning says (`EdgeRefinement`), with first-order elements if second order does not fit in memory.
- **Results:** `results/*` is git-ignored except the data displays (`*.cdd`). `inductor_TB` needs the EM runs
  first.

## Example benches

| Bench | Shows |
|---|---|
| `Kit_cells` | every cell with its default parameters (no analysis) |
| `HBT_IcVce` | npn13G2 output curves, VCE 0–1.5 V, VBE 0.80–0.90 V |
| `HBT_Ic` | Ic and Jc = Ic/Nx over Nx 1, 2, 4, 8, 10 and VBE |
| `HBT_fT_fmax` | fT and fmax against VBE and Jc |
| `Resistors` | rsil, rppd and rhigh at the wcs corner, V/I to 10 V |
| `MIM_Cap` | cap_cmim 70×70 µm, C and Q from 100 kHz to 300 GHz |
| `CE_10GHz_HB` | common emitter at 10 GHz: Pout, Gt, H2, H3 against drive |
| `HBT_Loadpull` | npn13G2 Nx=8 at 50 GHz, Pout and PAE contours at 1 dB compression |
| `HBT_Noise` | npn13G2 Nx=4 NFmin, NF from 50 Ω, Sopt and noise circles, 1–40 GHz, against VBE and Jc |
| `VCO_PhaseNoise` | Colpitts VCO at 10.46 GHz (npn13G2, cap_cmim): Fosc, phase noise, each part's share |
| `DiffPair_MC` | sg13_lv_nmos differential pair: offset Monte Carlo (PDK mismatch) and MOS-corner × temperature table |
| `LNA_24GHz` | npn13G2 cascode LNA at 24 GHz: S21 18.3 dB, NF 1.50 dB, µ, P1dB; ngspice check on the PDK models |
| `LNA_24GHz_IP3` | the same LNA with two tones: IM3, IIP3 and OIP3 |
| `Mixer_24GHz` | npn13G2 Gilbert cell, RF 24 / LO 22 / IF 2 GHz: Gc, SSB NF, LO leakage, port match against PLO |
| `PA_24GHz_Loadpull` | the PA core (2 × npn13G2 Nx=10, RC feedback) load-pulled at 24 GHz |
| `PA_24GHz` | that core matched to 20 Ω with 2f0 traps: Pout, Gt, PAE against drive, S-parameters, µ |
| `VCO_Tuning` | cross-coupled npn13G2 VCO tuned by sg13_hv_svaricap, Vtune 0–2.25 V: 11.25–14.17 GHz, Kvco, L(1 MHz) |
| `inductor` | a two-turn TopMetal2 coil from IHP's `inductor2` PCell, one EM setup per solver |
| `inductor_TB` | differential L and Q from every EM run |
| `lines` | TopMetal2 microstrip over Metal1 and a coplanar line, 10–100 GHz: Z0, εeff and loss by planar MoM beside the Line Calculator (`tech/IHP_SG13G2_Metal1_ground.ctech`) |
| `pad` | IHP's default bond pad by planar MoM, and `bondpad_em` fitted to it |
