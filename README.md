# circuitRF-IHP-SG13G2-PDK: IHP SG13G2 Device Kit for circuitRF

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Kit build](https://github.com/aissus/circuitRF-IHP-SG13G2-PDK/actions/workflows/release.yml/badge.svg)](https://github.com/aissus/circuitRF-IHP-SG13G2-PDK/actions/workflows/release.yml)
![circuitRF 1.11.9+](https://img.shields.io/badge/circuitRF-1.11.9%2B-informational.svg)
![PDK: IHP SG13G2](https://img.shields.io/badge/PDK-IHP_SG13G2-lightgrey.svg)

## Description

**circuitRF-IHP-SG13G2-PDK** provides the devices of the [IHP SG13G2](https://github.com/IHP-GmbH/IHP-Open-PDK)
open 130 nm SiGe BiCMOS process as a device kit for [circuitRF](https://github.com/potatobeanradio/circuitRF),
together with the generator that builds it from the PDK and an example workspace.

**New to the kit?** Start with the [getting-started guide](docs/guide.md). It covers installing, running the
examples and starting a design of your own, step by step with pictures.

circuitRF imports the IHP Open PDK directly: its parts simulate as imported, and its KLayout PCells
draw unmodified. The PDK's bipolar transistors are the exception, because they are written for ngspice's
built-in VBIC model, which circuitRF does not have. This kit compiles VBIC 1.3 and declares it to stand in,
so that the imported HBTs simulate too. It also provides each device as a parameterised circuitRF cell
that evaluates the PDK's own model expressions with compiled Verilog-A models (VBIC 1.3 for the HBTs,
PSP 103 for the MOSFETs, with its NQS module for the RF MOSFETs, R3 (CMC) for the resistors, mosvar 1.3 for
the varactor) or circuitRF's own diode and bipolar models (the ESD and antenna diodes, the Schottky, pnpMPA),
with IHP's Qucs-S symbols, corner and temperature
parameters, and harmonicaRF devices. Every build validates the kit's cells and the PDK's imported parts
against the PDK's models in ngspice and Xyce (DC, capacitance, harmonic balance, and S-parameters and noise for
the RF MOSFETs), and circuitRF's noise and
oscillator analyses against ngspice on the same netlist (for the HBT, the compiled VBIC 1.3 with the kit
cell's parameters; for the MOSFET, the PDK's PSP 103): 486 comparisons in all.

| Cell | Device | Parameters |
|---|---|---|
| `npn13G2` | SiGe HBT, high fT | Nx, corner, T, dtemp, selft |
| `npn13G2l` | SiGe HBT, long emitter | Nx, le, corner, T, dtemp, selft |
| `npn13G2v` | SiGe HBT, high breakdown | Nx, le, corner, T, dtemp, selft |
| `rsil`, `rppd`, `rhigh` | poly resistors | w, l, (b), m, corner, T, trise |
| `cap_cmim` | MIM capacitor | w, l, corner, T |
| `sg13_lv_nmos`, `sg13_lv_pmos` | 1.2 V MOSFETs | w, l, ng, m, corner, T, trise, pre_layout |
| `sg13_hv_nmos`, `sg13_hv_pmos` | 3.3 V MOSFETs | w, l, ng, m, corner, T, trise, pre_layout |
| `sg13_lv_rf_nmos`, `sg13_lv_rf_pmos`, `sg13_hv_rf_nmos`, `sg13_hv_rf_pmos` | the same MOSFETs on the PDK's RF model (rfmode 1): gate, bulk and junction resistances, for RF and mmWave | w, l, ng, m, corner, T, trise, pre_layout, nqs |
| `npn13G2_5t`, `npn13G2l_5t`, `npn13G2v_5t` | the HBTs with their thermal node as a fifth terminal | as the HBT |
| `diodevdd_2kv`, `diodevdd_4kv`, `diodevss_2kv`, `diodevss_4kv` | ESD diodes, PAD to VDD or VSS | m, T |
| `dantenna`, `dpantenna` | antenna diodes | w, l, T |
| `schottky_nbl1` | Schottky diode | w, l, Nx, Ny, corner, T |
| `pnpMPA` | vertical PNP | w, l, ac, corner, T |
| `ntap1`, `ptap1` | well and substrate ties | R, w, l |
| `sg13_hv_svaricap` | MOS varactor (3.3 V) | w, l, Nx, corner, T, trise |
| `bondpad_em` | bond pad (IHP's `bondpad` PCell at its defaults): oxide capacitance and substrate loss fitted to planar EM, 1–25 GHz | Cox, Rsub, Csub |

The corner parameter is 0 for typical, 1 for best case and 2 for worst case (MOSFETs: tt, ff, ss, then 3 sf and
4 fs; the varactor and the Schottky: tt, ff, ss), and -1 follows the workspace's corner
([Statistics and corners](#statistics-and-corners)). The diodes, the Schottky, pnpMPA and the taps are the PDK's ngspice diode, Gummel-Poon and R/C elements
as circuitRF's own Diode, PNP, Resistor and Capacitor. Their capacitance matches the PDK exactly; circuitRF's
diode has no high-injection knee (ikf) and no voltage factor on its recombination current, so a diode's
forward current is within 5 % at moderate bias and higher than the PDK's at high current. Each cell's README
names the card parameters it leaves out. A `_5t` HBT's fifth terminal is its thermal node: its voltage is the
temperature rise in K, and wiring two of them together gives the two devices one temperature. The HBT,
MOSFET and varactor cells carry the PDK cards' voltage ratings (vbe_max, vce_max, vgs_max, vds_max, ...) as device limits:
circuitRF warns when a run takes an instance past one and records how far (LimitPeak, LimitMargin). The
resistors and the MIM capacitor state their R and C, which Component Parameters shows at the placed values
without a simulation. The kit further provides:

- **Technology** (`tech/IHP_SG13G2.ctech`): the PDK's layer table and an EM stackup for circuitRF's
  planar method-of-moments solver and its 3D solvers (Palace, EMerge, openEMS).
- **Layout (PCells)**: IHP's own KLayout PCells, all 38 devices, drawn by circuitRF from its import of the
  PDK and checked against KLayout.
- **harmonicaRF devices**: the three HBTs compiled as single devices for harmonicaRF, circuitRF's
  interactive harmonic load-pull.
- **Example workspace**: device characterisation benches (I-V, fT/fmax, load-pull, harmonic balance, noise
  parameters and noise circles), a 10 GHz VCO with its phase noise, a varactor-tuned VCO swept over its tuning
  voltage, a two-turn inductor from IHP's PCell, solved with four EM solvers, and two EM black-boxing
  examples.
- **AI agent support**: instructions, a Claude Code skill and an MCP configuration, so that coding agents
  can design and simulate with the kit through circuitRF's MCP server.

<p align="center">
  <img src="docs/images/white/Kit_cells.png" alt="The kit's cells" width="85%"><br>
  <em>The kit's cells with their default parameters (<code>examples/Kit_cells</code>).</em>
</p>

Every component of the PDK's Qucs-S library, and whether the kit has it (`generator/qucs_cells.json`,
also printed on the overview). Validation counts the comparisons with the PDK's models that pass; the noise
and oscillator rows, which compare circuitRF's analyses with ngspice on the kit's own netlist, are not
counted here.

| Qucs-S component | Works | Note | Validation |
|---|---|---|---|
| `cap_cmim` | yes | MIM capacitor: area and fringe C, series R | 8/8 |
| `dantenna` | yes | antenna diode, n+ to substrate: circuitRF Diodes (area, perimeter, corner); C exact | 2/2 |
| `diodevdd_2kv` | yes | ESD diode, PAD to VDD: circuitRF Diodes, with the substrate diode; C exact, forward current within 5 % (no high-injection knee) | 2/2 |
| `diodevdd_4kv` | yes | ESD diode, PAD to VDD: circuitRF Diodes, with the substrate diode; C exact, forward current within 5 % (no high-injection knee) | 2/2 |
| `diodevss_2kv` | yes | ESD diode, PAD to VSS: circuitRF Diodes, with the substrate diode; C exact, forward current within 5 % (no high-injection knee) | 2/2 |
| `diodevss_4kv` | yes | ESD diode, PAD to VSS: circuitRF Diodes, with the substrate diode; C exact, forward current within 5 % (no high-injection knee) | 2/2 |
| `dpantenna` | yes | antenna diode, p+ to n-well: circuitRF Diodes (area, perimeter, corner); C exact | 2/2 |
| `npn13G2` | yes | SiGe HBT: VBIC 1.3 with the PDK's scaling; DC, HB, noise and oscillation; npn13G2_5t brings out the thermal node | 78/78 |
| `npn13G2l` | yes | SiGe HBT, long emitter: VBIC 1.3; npn13G2l_5t brings out the thermal node | 19/19 |
| `npn13G2v` | yes | SiGe HBT, high voltage: VBIC 1.3; npn13G2v_5t brings out the thermal node | 27/27 |
| `ntap1` | yes | n-well tap: the PDK's fixed resistor | 1/1 |
| `pnpMPA` | yes | vertical PNP: circuitRF's Gummel-Poon PNP; w and l give the PDK's emitter area | 11/11 |
| `ptap1` | yes | p-substrate tap: the PDK's fixed resistor | 1/1 |
| `rhigh` | yes | high-ohmic poly resistor: CMC R3 | 3/3 |
| `rppd` | yes | poly resistor: CMC R3 | 3/3 |
| `rsil` | yes | silicided poly resistor: CMC R3 (the PDK's r3_cmc.osdi) | 8/8 |
| `schottky_nbl1` | yes | Schottky diode with its parasitic PNP and substrate network: circuitRF Diode, PNP, R and C | 9/9 |
| `sg13_hv_nmos` | yes | 3.3 V NMOS: PSP 103.6 | 12/12 |
| `sg13_hv_pmos` | yes | 3.3 V PMOS: PSP 103.6 | 9/9 |
| `sg13_lv_nmos` | yes | 1.2 V NMOS: PSP 103.6 (the PDK's psp103.osdi) | 21/21 |
| `sg13_lv_pmos` | yes | 1.2 V PMOS: PSP 103.6 | 12/12 |
| `svaricap` | yes | MOS varactor (kit cell `sg13_hv_svaricap`): mosvar 1.3 (the PDK's mosvar.osdi), well and substrate network | 38/38 |
| `sg13_lv_rf_nmos` | yes | 1.2 V NMOS on the PDK's RF model (the Qucs-S `sg13_lv_nmos` at rfmode 1): PSP 103 NQS | 27/27 |
| `sg13_lv_rf_pmos` | yes | 1.2 V PMOS, RF model | 10/10 |
| `sg13_hv_rf_nmos` | yes | 3.3 V NMOS, RF model | 10/10 |
| `sg13_hv_rf_pmos` | yes | 3.3 V PMOS, RF model | 12/12 |
| `cap_rfcmim` | no | RF MIM (skin L/R, oxide, substrate network): not a kit cell; the PDK's part works (`pdk://ihp-sg13g2/cap_rfcmim`) | - |
| `idiodevdd_2kv` | no | ESD diode to VDD, inverted: not ported yet | - |
| `idiodevdd_4kv` | no | ESD diode to VDD, inverted: not ported yet | - |
| `idiodevss_2kv` | no | ESD diode to VSS, inverted: not ported yet | - |
| `idiodevss_4kv` | no | ESD diode to VSS, inverted: not ported yet | - |
| `isolbox` | no | isolation box, two ngspice diodes: not ported yet | - |
| `nmoscl_2` | no | ESD clamp NMOS (PSP 103): not ported yet | - |
| `nmoscl_4` | no | ESD clamp NMOS (PSP 103): not ported yet | - |

### Statistics and corners

The cells carry the PDK's process and mismatch statistics, for circuitRF's Monte Carlo, yield and corner tools.

- **corner=-1** makes a cell follow the workspace's kit corner. The cell reads the PDK's own corner globals, which
  circuitRF binds from the section chosen for that device's corner file (`cornerMOSlv.lib`, `cornerMOShv.lib`,
  `cornerHBT.lib`, `cornerRES.lib`, `cornerCAP.lib`, `cornerDIO.lib`): in the corner panel, in a schematic's `CornerSelections`, or
  in a corner's kit selections, which `circuitrf yield corners --generate "cornerMOSlv=mos_tt,mos_ss;temp=-40,125"`
  writes. With nothing chosen, circuitRF binds the file's first section, the typical one. This needs a workspace
  that imports the PDK, as `examples/` and `generator/circuitrf-ihp-workspace` do.
- **Process statistics:** choose the PDK's `_stat` section for that file (`mos_tt_stat`, `hbt_typ_stat`,
  `res_stat`, `cap_typ_stat`) with corner=-1, and `circuitrf yield mc` draws the PDK's process parameters, shared
  by every instance. The resistors are the exception: the PDK draws their sheet resistance and geometry in each
  instance's model card, and the kit does too.
- **Mismatch:** `mm_ok=1`, the kit's default, adds the PDK's per-instance mismatch draws. These are the MOSFETs'
  W, L, Vth and mobility scaled by gate area, the varactor's gate W and L, the HBTs' emitter area, the resistors'
  sheet resistance and geometry, and the MIM capacitance scaled by area. `mm_ok=0` turns them off. The PDK's own
  default is 0.
- **No statistics** where the PDK has none: the ESD and antenna diodes, the taps and `bondpad_em` (the PDK's
  `bondpad` subcircuit is empty). pnpMPA and the Schottky have process statistics but no mismatch draw, as in the
  PDK.
- Outside a Monte Carlo trial every draw takes its nominal value, so ordinary runs give the same numbers as
  before.

`VALIDATION` checks each of these against ngspice's own Monte Carlo on the PDK's libraries. Its `MC` rows
compare the mean and σ of MOS Id, HBT Ic, rsil R and MIM C over 400 trials, process and mismatch each. The
`corner=-1` rows compare a cell that follows a chosen section with that section run in ngspice.
[`examples/DiffPair_MC`](examples/DiffPair_MC/README.md) runs a differential pair's offset Monte Carlo and a
corner table over the five MOS sections and three temperatures.

### Layout: IHP's PCells

IHP's own KLayout PCells (`sg13g2_pycell_lib`) come with circuitRF's import of the PDK: `circuitrf import pdk`
declares them in the workspace's `ihp-sg13g2-pcells/`, and circuitRF draws them unmodified through its CNI
bridge. The build draws each one in circuitRF and compares it, layer by layer, with KLayout's own drawing of
the same cell (`kit/IHP_SG13G2/PCELLS`): all 38 device generators draw, and every cell KLayout also has is
identical (49 of 50 comparisons, defaults and 12 parameter sets) except `bondpad`, a known gap in circuitRF.
circuitRF 1.11.1 and newer give a built-in PCell precedence over a kit's of the same name (case-insensitive),
so placing IHP's `bondpad` draws circuitRF's own BONDPAD, a 100 µm square whose shapes differ from IHP's on
11 layers.

| Group | PCells |
|---|---|
| HBTs, BJT | npn13G2, npn13G2L, npn13G2V, pnpMPA |
| MOS | nmos, pmos, nmosHV, pmosHV, rfnmos, rfpmos, rfnmosHV, rfpmosHV, moscap_n, moscap_p, SVaricap |
| Resistors | rsil, rppd, rhigh |
| Capacitors | cmim, rfcmim, cmomf, cmomi |
| Inductors | inductor2, inductor3 |
| Diodes, ESD, taps | dantenna, dpantenna, schottky, schottky_nbl1, esd, ntap1, ptap1, isolbox, guard_ring |
| Other | bondpad, sealring, via_stack, chipText, NoFillerStack |

The PCells need Python 3.10 or newer; circuitRF runs them once you allow the PDK (headless:
`--trust-kit <workspace>/ihp-sg13g2-pcells`). Most parameters are text: write lengths as `0.9u` or `9e-07`.
Each kit cell names the PCell that draws it (`LayoutGenerator`) and its pin map (`Terminals`):
**Update Layout from Schematic** places a kit cell as its PCell at the instance's values, and LVS pairs the
two ([guide, section 4](docs/guide.md#4-from-schematic-to-layout)).

**DRC.** The kit's technology states no design rules (circuitRF's own DRC checks the rules a `.ctech` states, and
reads a KLayout deck's width and spacing rules only through the GUI's technology import), so the kit runs the PDK's
own KLayout rule deck instead: `generator/drc_ihp.py <layout.clay | folder>... --trust-kit
<workspace>/ihp-sg13g2-pcells` writes each layout to GDSII with `circuitrf convert`, checks it with
`libs.tech/klayout/tech/drc/run_drc.py` (main and extra rules; density off, as a whole chip meets it) and lists the
violations by rule and cell; KLayout's Marker Browser opens the `.lyrdb` it keeps. Of the 13 example layouts,
`HBT_layout`, `inductor_mom`, the coupling and core-matching coils and the coplanar lines are clean; five EM layouts
are not: `inductor`, `PAIR`, `CORE` and `msline` have a metal wider than 30 µm without slits (`Slt.c`; `msline`'s
Metal1 ground plane), `CORE` draws some vias as single 1 µm and 3 µm squares where the rules fix a via's size
(`V1.a`–`TV1.a`), and `pad_mom`, the bond pad as its EM run draws it, has its via rings as single polygons, off
grid and with 45° edges, and their enclosures (`TV1.d`, `TV2.c`, `*_Offgrid`, `*_Angle90`). Of the 50 PCell cases of the PCell
check, 38 are clean; the other 12 are IHP's PCells as KLayout draws them too: a lone minimum MOS has no well tie
(`LU.a`, `LU.b`) and too little Metal1 and poly (`M1.d`, `Gat.e`), `dantenna` and `dpantenna` miss `M1.c1` at their
defaults, and the inductors' backside-etch window (`subE` = true, which only the check sets) is below `LBE.a` and
`LBE.b2`.

<p align="center">
  <img src="docs/images/gui/hbt_layout_window.png" alt="npn13G2 PCells in circuitRF's layout editor" width="85%"><br>
  <em>IHP's npn13G2 PCell at Nx = 1, 4 and 8 in circuitRF's layout editor (<code>examples/HBT_layout</code>).</em>
</p>

<p align="center">
  <img src="docs/images/gui/hbt_3d_window.png" alt="The same transistors in circuitRF's 3D view" width="85%"><br>
  <em>The same transistors on the SG13G2 stack in circuitRF's 3D view.</em>
</p>

<p align="center">
  <img src="docs/images/gui/inductor_3d_window.png" alt="The example inductor in circuitRF's 3D view" width="85%"><br>
  <em>The example inductor (IHP <code>inductor2</code> PCell) on the SG13G2 stack in circuitRF's 3D view.</em>
</p>

## Directory Structure

```text
📁 circuitRF-IHP-SG13G2-PDK/
├─ 📁 .claude/skills/ihp-sg13g2-kit/  Claude Code skill: designing with the kit
├─ 📁 .github/workflows/              release.yml: build, validate and publish; osdi.yml: the other platforms' models
├─ 📁 ci/                             build-release.sh: the release build
├─ 📁 docs/
│  ├─ 📁 images/                      figures (white/: as used on these pages; gui/: circuitRF window)
│  ├─ iic-osic-tools-integration.md   using the kit in an IIC-OSIC-TOOLS-based image
│  ├─ make-figures.sh                 regenerates the figures
│  ├─ plan.md                         development plan and status
│  └─ white.ccolor                    white-canvas theme for exported figures
├─ 📁 examples/                       example workspace (examples/README.md)
├─ 📁 generator/                      builds the kit from the PDK
│  ├─ build.sh                        the complete build: generate, compile, validate, check
│  ├─ build-osdi.sh                   compiles PSP 103, R3 and VBIC 1.3 for each platform
│  ├─ build-vbic.sh                   compiles the VBIC models with OpenVAF
│  ├─ 📁 vbic/                        VBIC 1.3 Verilog-A source, from VA-Models (see NOTICE)
│  ├─ ihp2crf.py                      cells, technology and the kit's .cws
│  ├─ ihp2va.py                       VBIC parameter files per HBT and Nx
│  ├─ qucs2csym.py                    symbols from the PDK's Qucs-S library
│  ├─ qucs2csch.py                    the kit overview from the PDK's Qucs-S symbol gallery
│  ├─ qucs_cells.json                 every Qucs-S component: works or not, with a note
│  ├─ check_ihp_pcells.py             each of the PDK's PCells drawn by circuitRF against KLayout
│  ├─ harmonica_ihp.py                harmonicaRF devices and documents
│  ├─ validate_ihp_kit.py             validation against ngspice and Xyce
│  ├─ va2cnl.py                       a parameter file as .cnl instance parameters
│  └─ circuitrf-ihp-workspace         creates a workspace on the kit and the imported PDK
├─ 📁 kit/                            build output (not tracked)
├─ 📁 osdi/                           PSP 103, R3 and VBIC 1.3 compiled for each platform
├─ 📁 release/                        README, CLAUDE.md and .mcp.json of the release archive
├─ CITATION.cff
├─ CLAUDE.md                          instructions for AI coding agents in this repository
├─ .mcp.json                          circuitRF's MCP server, run in the build image
├─ kit.def                            the build image: IIC-OSIC-TOOLS and circuitRF
├─ kit.sh                             runs a command in the build image
├─ LICENSE                            Apache-2.0
├─ NOTICE
└─ README.md
```

## How to Use

The kit needs **circuitRF 1.11.9 or newer**. It is built, validated and its benches run on circuitRF 1.11.9,
which `kit.def` names, and it follows circuitRF's newest release: a weekly build on the newest release
(`.github/workflows/canary.yml`) shows when the kit can move to it.

### From a release

Each [release](https://github.com/aissus/circuitRF-IHP-SG13G2-PDK/releases) provides
`circuitRF-IHP-SG13G2-<version>.zip`: the kit, the example workspace and the agent files.

1. **Unpack** the archive anywhere. The kit is relocatable: its cells name their models relative to
   `kit/IHP_SG13G2/.cws`.
2. **Compile the VBIC models**, only if your platform has no VBIC build (below): `generator/build-vbic.sh`
   (OpenVAF on `PATH`, or `OPENVAF=`). With the PDK at `$PDKPATH`, as in IIC-OSIC-TOOLS, it also builds the
   harmonicaRF devices.
3. **Open** `examples/.cws` in circuitRF, or create a workspace of your own (below).

The resistors, the MIM capacitor, the MOSFETs and the technology can be used without step 2.

The MOSFETs run PSP 103 and the resistors R3 (CMC), both compiled from the PDK's sources, and the HBTs
VBIC 1.3, which is public domain (see NOTICE). The kit ships the three, the RF MOSFETs' PSP 103 NQS, the
varactor's mosvar and harmonicaRF's HBTs, for Linux, Windows and macOS on both x86-64 and Arm, in
`kit/IHP_SG13G2/models/osdi/{linux-x64,win-x64,osx-x64,linux-arm64,osx-arm64,win-arm64}/`, where circuitRF looks for the
running platform's build first. The Windows builds need Microsoft's Visual C++ runtime (`VCRUNTIME140.dll`),
which most Windows installs already have. The Arm builds are cross-compiled; `osdi.yml` loads each on Arm
hardware.

### From source

```bash
git clone https://github.com/aissus/circuitRF-IHP-SG13G2-PDK.git
cd circuitRF-IHP-SG13G2-PDK
apptainer build --fakeroot kit.sif kit.def   # the build image, once (about 6 GB)
./kit.sh generator/build.sh                  # the kit, in kit/IHP_SG13G2: about six minutes
./kit.sh circuitrf examples/.cws             # the example workspace in circuitRF
```

`kit.sh <command>` runs a command in the build image from the repository folder, with the image's tools
on `PATH` and `.home/` as its home directory.

### A workspace of your own

```bash
generator/circuitrf-ihp-workspace my_project      # IHP_KIT= names the kit if it is elsewhere
```

The workspace references the kit and holds its own copy of the technology. Placed kit cells are stored as
`ws://IHP_SG13G2/<cell>`, resolved through the workspace's `.cws`, so moving the kit means editing one path.

It also imports the IHP Open PDK with circuitRF (`IHP_PDK=` or `$PDKPATH` names it): the PDK's own 216
parts, placed as `pdk://ihp-sg13g2/<part>`, with their corners and IHP's PCells. They simulate as imported.
For the HBTs among them, which name ngspice's built-in VBIC, the script declares the kit's compiled VBIC 1.3
as a stand-in (`standIns` in the `.cws`). The build validates those parts against ngspice as well.

On circuitRF 1.11.9 three of the PDK's RF parts do not simulate as the PDK means them:

- **RF MOS:** the MOSFETs ignore `rfmode=1`. circuitRF's import settles the PDK's `.if` on it once, as on
  `ng`, so the part gets the plain card, without the RF card's gate, bulk and well resistances and NQS. Use the kit's
  RF cells (`sg13_lv_rf_nmos` and the others) instead.
- **Varicap:** `sg13_svaricap` is refused: its subcircuit sets `m` on a device whose cell does not declare it.
  Use the kit cell `sg13_hv_svaricap` instead.
- **ESD diodes:** `diodevss_2kv` is refused: circuitRF finds no cell `diodevss_mod`. Use the kit cells
  (`diodevdd_*`, `diodevss_*`) instead.

`cap_rfcmim`, the RF MIM, is not a kit cell but works as imported: 10 × 10 µm reads 0.563 − j1049.7 Ω at
1 GHz and 0.766 − j12.44 Ω at 60 GHz, as ngspice does with the PDK's model.

### With AI coding agents

`CLAUDE.md`, the skill in `.claude/skills/ihp-sg13g2-kit/` and `.mcp.json` let an AI coding agent such as
Claude Code use the kit through circuitRF's MCP server: create a workspace, place the cells, write test
benches, and check, run and read results. The release archive carries the same files, configured for a
local circuitRF installation.

> [!TIP]
> `circuitrf serve --root <folder>` starts circuitRF's MCP server for any folder holding workspaces.

## Build Flow

```mermaid
flowchart LR
    subgraph image["kit.sif: IIC-OSIC-TOOLS 2026.09 + circuitRF 1.11.9"]
        PDK["IHP SG13G2 PDK<br/>ngspice models, corner libraries,<br/>Qucs-S symbols, KLayout .lyp, ITF"]
        TOOLS["OpenVAF · ngspice · Xyce"]
    end
    VA["generator/vbic/<br/>VBIC 1.3 Verilog-A source"]
    PDK --> V["ihp2va.py"] --> PF["models/ihp/*.va"]
    PDK --> C["ihp2crf.py"] --> CELLS["cells, technology, .cws"]
    PDK --> Q["qucs2csym.py"] --> SYM["symbols"]
    VA --> B["build-vbic.sh"] --> OSDI["models/osdi/*.osdi"]
    CELLS & SYM & OSDI --> KIT["kit/IHP_SG13G2"]
    PDK --> IMP["circuitrf import pdk<br/>the PDK's own parts and PCells"]
    KIT & IMP --> VAL["validate_ihp_kit.py<br/>vs ngspice and Xyce"] --> CHK["circuitrf check"]
    IMP --> PC["check_ihp_pcells.py<br/>vs KLayout"]
```

`generator/build.sh` runs these steps in order. It builds into a fresh folder and keeps the previous kit
until every step and check has passed. `BUILD` in the kit records the date, the PDK commit, the circuitRF
version and the validation result.

| Step | Reads | Writes |
|---|---|---|
| R3, PSP 103 and VBIC 1.3 models | the PDK's `r3_cmc.osdi`, `psp103.osdi` and `psp103_nqs.osdi`; `osdi/<platform>/`, made by `build-osdi.sh` from the PDK's `psp103.va` and `r3_cmc.va` and from `generator/vbic/`; the PDK's `libs.tech/verilog-a/{psp103,r3_cmc}` | `models/osdi/`, `models/osdi/<platform>/`; each model's source, `models/osdi/<name>.va` (with `models/va/`), which circuitRF's VACASK route compiles |
| `ihp2va.py` | `sg13g2_hbt_mod.lib`, `cornerHBT.lib` | `models/ihp/<hbt>_nx<N>.va`: VBIC parameter files |
| `ihp2crf.py` | the PDK's model and corner libraries, `sg13g2.lyp`, the ITF | one cell per device; `tech/IHP_SG13G2.ctech`; the kit's `.cws` and `README.md` |
| `qucs2csym.py` | the PDK's Qucs-S `user_lib` | each cell's symbol, pins in the PDK's terminal order |
| `build-vbic.sh` | `generator/vbic/`; the PDK's HBT library | `vbic_1p3_5t.osdi`; harmonicaRF's `vbic_1p3_bce.osdi` and `npn13G2{,l,v}.osdi`; the source of each beside it |
| `validate_ihp_kit.py` | the kit; the PDK as circuitRF imports it; ngspice, Xyce | `VALIDATION` |
| `circuitrf check` | the kit | stops the build on an error |
| `check_ihp_pcells.py` | IHP's KLayout PCells as circuitRF imports them; KLayout | `PCELLS`: each PCell against KLayout |
| `qucs2csch.py` | the PDK's Qucs-S `symbols.sch`, `qucs_cells.json` | `examples/Kit_cells`: the gallery with the kit's cells and the status table |

## EM Stackup

`tech/IHP_SG13G2.ctech` is generated from the PDK's Apache-2.0 sources:

- **ITF** (`libs.tech/parasitics/itf/sg13g2_typ.itf`): metal thickness and sheet resistance
  (σ = 1/(R□·t)), via resistance and area (σ = h/(R·A)).
- **Process specification** (`SG13G2_os_process_spec.pdf`, Rev. 1.2): passivation (1.5 µm oxide,
  0.4 µm SiN, εr 6.6), inter-metal oxide (εr 4.1), the 40 nm MIM dielectric at the εr that gives
  1.5 fF/µm², 3.75 µm EPI at 20 Ω·cm, and a 750 µm wafer at 50 Ω·cm grounded at the backside.
- The MIM top plate and Vmim conductivities, which neither source states, follow IHP's EM workflow.

A workspace holds its own copy of the technology, so a thinned die is modelled by editing that copy's
Substrate layer.

### Metal1 as the ground plane

`tech/IHP_SG13G2_Metal1_ground.ctech` is the same technology with Metal1 marked as the ground reference.
circuitRF returns a line, and every planar port, through the nearest ground reference below it, and the planar
MoM puts its infinite plane there. On `IHP_SG13G2.ctech` that is the backside, 760 µm down through the
silicon, so the Line Calculator (`circuitrf line --tech …`) puts a 50 Ω TopMetal2 microstrip at 610 µm wide.
For a line over a Metal1 plane, the usual return on chip, name this technology instead: in the Line
Calculator's Import .ctech, with `--tech`, or as a layout's own technology (its `TechRef`), as
`examples/lines` does. A placed MLIN or CPWG can instead name its ground on the main technology
(GroundReference = Metal1).

The Line Calculator and a placed line take the dielectric between the line and its ground as the sum of the
dielectric rows. They leave out the metal levels in between, which on a chip are oxide wherever nothing is drawn.
From TopMetal2 down to Metal1 they read 5.66 µm instead of 9.77 µm, and a 16 µm line reads 36 Ω where the
planar MoM reads 48–50 Ω. With `--set H=9.77um` the Line Calculator's Z0 is 2–4 % above the MoM's and its εeff
4–6 % below (`examples/lines`). On the main technology they also ignore the silicon's conductivity: they show
tanδ 0 and only the metal's loss.

### Compared with IHP's own EM stackup

IHP's EM workflow for Palace (`libs.tech/palace` in the PDK, GPL-3.0, so not used here) describes the same
process with its own stackup. The metals, their conductivities and heights, the via conductivities (except the
contact), the oxide and passivation, and the silicon (3.75 µm EPI at 5 S/m over 2 S/m) are the same as here.
It differs in these places:

| | This kit | IHP's Palace stackup | Effect |
|---|---|---|---|
| Activ | 2.51e6 S/m, from the ITF's RPSQ = 1 Ω/□ | 0.357e6 S/m (7 Ω/□ over 0.4 µm) | only on drawn Activ (substrate contacts) in an EM run |
| Contact to Activ | 1.47e6 S/m, from the ITF's 17 Ω per 0.16 µm contact | 2.39e6 S/m | the same |
| Silicon under the EPI | 750 µm, the wafer | 180 µm, a 200 µm thinned chip | substrate loss and coupling through it; edit the Substrate row of a workspace's copy for a thinned die |
| Localised backside etch (LBE, layer 157) | not in the stack | air through the silicon where drawn | an LBE under a coil is not modelled |
| Resistor layers | not in the stack | sheet layers for the poly resistors, in one example | poly resistors are not in an EM model; place the kit's resistor cells beside it |

<p align="center">
  <img src="docs/images/gui/stackup.png" alt="The SG13G2 EM stackup" width="70%"><br>
  <em>The EM stackup in circuitRF's technology editor (drawn for legibility, not to scale).</em>
</p>

<p align="center">
  <img src="docs/images/gui/inductor_3d_stack_window.png" alt="The back-end stack, edge-on" width="85%"><br>
  <em>The back-end stack edge-on in circuitRF's 3D view: the TopMetal2 coil, TopVia2, the TopMetal1
  underpass, the lumped ports to Metal1, the layers below Metal1 and the silicon.</em>
</p>

## EM Black-Boxing with Component Ports

Since circuitRF 1.8.4, an EM setup can cut placed cells out of the layout it solves. You list the instances
under `ComponentPorts` in the `.cem` (in the GUI: Component ports ▸ Cell instances). Each cut instance leaves a
port at each pin face that the layout's metal meets, and the run writes a co-simulation netlist that puts the
instance's own model back on those ports. The transistor stays a compact model, and the EM covers everything around it: lines, coils and
the ground.

What works on SG13G2:

- **Ground reference.** Every port, drawn or cut, returns to the stackup's ground, which is the backside. A
  local ground such as a TopMetal1 plane reaches it only through a port of its own. Draw a tie port on the
  plane's edge and short it in the bench.
- **Uncalibrated drawn ports.** Mark drawn ports next to devices `"PortUncalibrated": true`. A calibrated
  port needs its feed clear of other metal, which a port beside a transistor never is.
- **Planar, not 3D.** In a 3D setup, each cut port becomes a lumped sheet from the cut face down to the
  backside, about 755 µm tall. Use the planar solver on this die.
- **Bias at the device pins.** An EM result has no 0 Hz row. The bench holds the bias at the cut device's
  pins through large inductors, not through the EM block.

Two things about the PDK's cells:

- The npn13G2 PCell has its emitter pin on Metal2 and its base and collector pins on Metal1. The setup has to
  solve those levels, and the routes have to reach the pins there.
- `inductor2` has no schematic model in the PDK. The examples solve each coil on its own and use that 2-port
  as the coil's model when it is cut.

The examples:

- [`examples/inductor_coupling`](examples/inductor_coupling/README.md) solves two coils in a ground plane twice,
  once with the coils in the EM and once with both cut. The difference is the coupling that a black box cannot
  see.
- [`examples/hbt_core_matching`](examples/hbt_core_matching/README.md) cuts a single-finger npn13G2 stage and its
  MIM capacitors, then its matching coils as well, and compares the stage's gain and stability.

## Validation

`validate_ihp_kit.py` places each cell in a test bench and runs it in circuitRF, and runs the same device
from the PDK's model files in ngspice, or in Xyce for harmonic balance. It runs the DC and MIM cases a
second time on the PDK's own parts as circuitRF imports them (`pdk://ihp-sg13g2/<part>`, at the same
corners and temperatures), with the kit's VBIC 1.3 declared as the stand-in for the HBTs. The noise cases
run circuitRF's S-parameter noise against ngspice's `.sp` with noise, between 50 Ω ports through ideal
bias tees at 16.85 °C (T0 = 290 K), and the oscillator runs circuitRF's oscillator analysis against an
ngspice transient.

| Quantity | Reference | Tolerance | Rows | Largest deviation |
|---|---|---|---|---|
| HBT Ic and Ib at two VBE, all devices, Nx, le, corners and temperatures, as cells and as harmonicaRF devices | ngspice | 2 % or 10 nA | 92 | 6.5 nA on a 0.12 µA base current |
| Resistance over w, l, bends and corners | ngspice | 1 % | 9 | 0.00 % (0.08 % before circuitRF 1.7.5) |
| MIM capacitance at 1 GHz, corners | ngspice | 1 % | 3 | 0.00 % |
| HBTs with the thermal node as a terminal (npn13G2_5t, npn13G2l_5t, npn13G2v_5t): Ic, Ib and the temperature rise V(t), t open and grounded | ngspice | 2 % or 10 nA | 11 | 0.98 % |
| MOSFET Id in saturation and in triode, all four devices and corners (tt, ff, ss, sf, fs), and the four RF cells; drain C at 1 GHz, odd and even ng | ngspice | 1 % or 1 nA | 47 | 0.00 % |
| MOSFET Id below threshold, the four plain cells at two VGS each (at most 0.37 µA): from DC, and from the operating point of a one-step transient | ngspice | 1 % | 16 | transient 0.11 %; DC: seven known gaps (below) |
| RF MOSFETs (w = 10 µm, ng = 4) at 1, 34, 67 and 100 GHz: complex S11 and S21 of all four, and the 1.2 V NMOS's NFmin, Rn and complex Sopt | ngspice `.sp` with noise on the PDK's subckt at rfmode 1, the same psp103_nqs.osdi, NQS off as in the cells (`altermod … swnqs=0`) | 0.1 % | 46 | 0.00 %; two known gaps (below): `nqs = 1`, and the imported part at `rfmode = 1` |
| npn13G2 common emitter at 10 GHz, Pout into compression, as a cell and as a harmonicaRF device | Xyce | 0.2 dB | 16 | 0.015 dB |
| The PDK's imported parts: HBT Ic and Ib, R, MOS Id, MIM and MOS drain C, as above | ngspice | as above | 95 | as the kit's cells; one known gap (below) |
| corner=-1: lv_nmos and lv_rf_nmos at mos_sf, hv_nmos at mos_fs, npn13G2 and pnpMPA at hbt_wcs, rsil at res_bcs, cap_cmim at cap_wcs, schottky_nbl1 at dio_ss, sg13_hv_svaricap at mos_ss, chosen in the workspace | ngspice on that section | 1 % | 9 | 0.25 % |
| Monte Carlo, 400 trials: mean and σ of Id (lv_nmos, lv_pmos, hv_nmos, lv_rf_nmos), Ic (npn13G2, pnpMPA), I (schottky_nbl1), R (rsil) and C (cap_cmim, sg13_hv_svaricap), process (`_stat` sections) and mismatch | ngspice Monte Carlo, 400 runs, on the PDK's statistical sections | mean 2 %, σ 10 % | 30 | mean 1.76 %, σ 7.6 % |
| sg13_hv_svaricap: C at 1 GHz and Q at 1 and 10 GHz over V(G,W), at the corners, a large size and 85 °C, one gate alone, and from the well | ngspice AC on the PDK's subckt (mosvar.osdi) | 1 % | 33 | 0.00 % |
| ESD and antenna diodes, schottky_nbl1, pnpMPA, ntap1 and ptap1: forward current (diodes over their corners) and C at 1 GHz | ngspice | 5 % (diode current: no high-injection knee in circuitRF's Diode), 1 % or 1 pA (pnpMPA, taps, C) | 28 | 4.3 % (diodevss forward current) |
| Small-signal noise at 2, 8, 14 and 20 GHz (NF from 50 Ω, NFmin, Rn, complex Sopt): npn13G2 Nx = 1 as a cell and as the PDK's part | ngspice `.sp` with noise on the kit's netlist: the compiled VBIC 1.3 with the kit cell's parameters | 0.1 % | 32 | 0.0003 % |
| The same for the PDK's sg13_lv_nmos (w = 10 µm, l = 0.13 µm, ng = 5) | ngspice `.sp` with noise; the PDK's PSP 103 in both | 0.1 % | 16 | 0.00003 % |
| npn13G2 Nx = 4 Colpitts at 10.46 GHz: the oscillation frequency and the collector's fundamental | ngspice transient on the kit's netlist (compiled VBIC 1.3) | 0.05 %, 1 % | 2 | 0.0007 %, 0.18 % |
| npn13G2 Nx = 1 Ic at VBE = 0.8 V through circuitRF's ngspice route (`Solver=ngspice`) | ngspice | 2 % | 1 | a known gap in circuitRF (below) |

> [!NOTE]
> The remaining differences come from the models themselves. The VBIC 1.3 source has a
> temperature-dependent thermal resistance that ngspice's built-in VBIC lacks (up to about 1.5 % in
> current at high power), and the two differ by a few nA at sub-µA base currents. circuitRF reports a
> thermal resistance of about 10⁴ °C/W on the HBT benches as unusual; for a minimum-size SiGe HBT it is
> the PDK's value and expected.
>
> One difference is circuitRF's import, not the models: the PDK chooses a MOSFET's source and drain areas
> with a netlist `.if` on `ng`, and circuitRF's import settles it once, at `ng = 1`. An imported MOSFET with
> an even `ng` therefore gets the odd-`ng` areas, and its drain capacitance is off (6.6 % at `ng = 4`);
> its currents are not affected. `VALIDATION` lists the row as a gap, and it passes once circuitRF
> evaluates the `.if` per instance. The kit's MOSFET cells handle both cases.
>
> Two more gaps concern the RF MOSFETs. The PDK picks its RF model with a `.if` on `rfmode` too, which
> circuitRF's import settles at `rfmode = 0`, so an imported MOSFET with `rfmode = 1` runs the plain model:
> its S21 at 100 GHz is 34 % off. Use the kit's RF cells. And circuitRF's small-signal solution of PSP 103's
> non-quasi-static (NQS) equations differs from ngspice's: the gate capacitance is 13 % low at 1 GHz, where
> NQS should vanish (VACASK differs from both, ngspice's moves by 1.4 %). The RF cells therefore run
> quasi-static by default (`nqs = 0`): exact against the PDK's RF model with NQS off, and within 2 % (S11)
> and 4 % (S21) of the full model at 100 GHz, where the plain MOSFET is 25 % and 34 % off. The `nqs = 1` row
> is a gap until circuitRF's NQS matches.
>
> Three more gaps are in circuitRF itself (1.11.3 to 1.11.9). The first is its ngspice and VACASK routes
> (`Solver=ngspice` or `vacask` on an analysis); simulate kit cells with circuitRF's own engine, as the
> validation does, until they are fixed upstream:
>
> - **Wrong results, reported as success:** the deck writers connect a kit cell's Verilog-A devices to the
>   wrong nodes (they take the first pins of a node list that interleaves node and reference), and the ngspice
>   deck gives the device's temperature in °C where ngspice reads kelvin. npn13G2 at VBE = 0.8 V reads
>   Ic = 6 pA on both routes instead of 0.144 mA; on ngspice rsil, rppd and rhigh read 45.3, 8357 and
>   40150 Ω instead of 74.15, 8475 and 30280 Ω. `VALIDATION` keeps the HBT case as a gap row, which turns
>   into `ok` once the ngspice route matches.
> - **Refused, with a message:** the MOSFET cells, whose PSP parameter `TYPE` both routes read as circuitRF's
>   own `Type` and cannot write, and on ngspice the `pdk://` parts.
> - **Correct:** `cap_cmim`, a subcircuit of plain R and C, on ngspice.
> - **circuitRF's own ngspice** (`circuitrf solver install ngspice`, ngspice 41) reads OSDI 0.3 models only;
>   the kit's and the PDK's are OSDI 0.4, which ngspice 47, as in the image, loads.
>
> To run a device in ngspice itself, use the PDK's own models (`libs.tech/ngspice`), as the validation does.
> A deck circuitRF wrote (`results/ngspice/<run>/deck.cir`) reruns by hand only with a raw file:
> `ngspice -b -r out.raw deck.cir`; without `-r` ngspice simulates nothing.
>
> The second is its native DC below 1 µA. circuitRF declares a DC solve converged once the total current
> error is under 1e-6 A, so in a bench where ideal sources fix every node and every current is under 1 µA, a
> probe can keep a current that was never solved: an LV NMOS (1/0.13 µm, VDS = 1.2 V) reads 2.46e-10 A at
> VGS = 0.2, 0.3 and 0.35 V, its VGS = 0 leakage, where the PDK gives 6.15e-9, 9.80e-8 and 3.79e-7 A; the PMOS
> and the 3.3 V cells do the same below threshold. A bench with any current above 1 µA (a bias network, a
> second device, a resistor to a supply) keeps the solver iterating and reads correctly. The DC line circuitRF
> prints gives the residual: when it is not far below the smallest current you read, that current is not
> solved. To read such a bench, run it as a transient of one step (`analysis TR1 type=tran Stop=1p Step=1p`):
> its operating point converges on each current to 1e-12 A, and the currents it prints at Stop are the DC
> ones (the LV NMOS at VGS = 0.3 V: 9.7993e-8 A, ngspice 9.7992e-8 A). AC, S-parameter and noise runs are
> not affected in such a bench, since the device is evaluated at the right voltages (gm at VGS = 0.3 V:
> 2.6934e-6 S, ngspice 2.6935e-6 S). `VALIDATION` has eight subthreshold rows (LV and HV, NMOS and PMOS)
> from DC, seven of them gaps that turn into `ok` once circuitRF converges on more than the 1 µA total (the
> 3.3 V NMOS at VGS = 0.55 V, 0.37 µA, solves already), and the same eight from the one-step transient, which
> pass within 0.11 %.
>
> The third is `bondpad`, which draws circuitRF's own BONDPAD ([Layout](#layout-ihps-pcells)).
>
> The HBT noise rows are compared with ngspice running the same compiled VBIC 1.3, not ngspice's built-in
> VBIC. ngspice 47's built-in VBIC places the thermal noise of the parasitic base resistance RBP across the
> emitter resistance instead (`vbicnoise.c`), so for npn13G2 Nx = 1 it reads Rn about 22 % and NFmin about
> 0.05 dB higher, and its Rn grows without bound as RBP goes to zero. With the compiled VBIC 1.3 in both,
> circuitRF and ngspice agree to the sixth digit.

## Examples

The example workspace and its results are described in [examples/README.md](examples/README.md).

<p align="center">
  <img src="docs/images/white/HBT_fT_fmax.png" alt="fT and fmax of npn13G2" width="85%"><br>
  <em>npn13G2 fT and fmax against VBE and against collector current density, for Nx = 1 to 10.</em>
</p>

<p align="center">
  <img src="docs/images/white/HBT_Noise.png" alt="Noise parameters of npn13G2" width="85%"><br>
  <em>npn13G2 (Nx = 4) noise: NFmin and the noise figure from 50 Ω, Sopt with two noise circles, and NFmin
  against collector current density at 10 to 40 GHz.</em>
</p>

## Releases

Pushes and pull requests build and validate the kit in the IIC-OSIC-TOOLS image
(`.github/workflows/release.yml`). Every push to `main` that passes is published as the next release,
numbered `v0.1.0`, `v0.2.0`, ... in sequence, with the archive and its checksum. The
figures on these pages are regenerated with `./kit.sh docs/make-figures.sh`.

## Using the Kit in IIC-OSIC-TOOLS-Based Images

[docs/iic-osic-tools-integration.md](docs/iic-osic-tools-integration.md) describes how an image built from the
IIC-OSIC-TOOLS Docker image (`hpretl/iic-osic-tools`) can take the released kit.

## Acknowledgements

- The [IHP Open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK) and its authors, whose models, layer data,
  stackup data, symbols and parametric cells this kit is derived from.
- [circuitRF](https://github.com/potatobeanradio/circuitRF) and its maintainer, including the integration of
  the upstream changes this kit depends on, released in circuitRF 1.7.3 and 1.7.5, and the noise analysis of
  circuitRF 1.8.0.
- [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS), Institute for Integrated Circuits and Quantum
  Computing, Johannes Kepler University Linz, the environment in which the kit is built and validated.
- The VBIC developers (C. C. McAndrew and co-authors), who made the model public domain, and Dietmar
  Warning's [VA-Models](https://github.com/dwarning/VA-Models), the source of the kit's VBIC 1.3 Verilog-A
  code with his ngspice changes.
- [VACASK](https://codeberg.org/arpadbuermen/VACASK), whose copy of the VBIC 1.3 source the kit first used,
  and OpenVAF, the Verilog-A compiler.

Parts of this repository, including code, documentation and figures, were developed with the assistance of
an AI coding agent (Claude Code, Anthropic). All contributions were reviewed by the maintainer, and the
reported results can be reproduced with the scripts provided.

## Citation

Citation metadata is provided in [CITATION.cff](CITATION.cff).

## License

Licensed under the Apache License, Version 2.0, as the IHP Open PDK; see [LICENSE](LICENSE) and
[NOTICE](NOTICE). VBIC 1.3, which the kit ships compiled, is public domain; NOTICE credits its Verilog-A
source (VA-Models) and the CMC and Accellera files that source includes.
