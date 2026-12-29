# circuitRF-IHP-SG13G2-PDK: plan

Drafted 2026-11-05 (set aside). Revised 2026-11-07:
- the upstream fixes the kit depends on were released in circuitRF 1.7.3;
- the kit gets an image of its own;
- the inductor is also checked with circuitRF's planar MoM;
- the README documents the flow.

## Status (2026-12-29): circuitRF 1.11.9, kit v0.14.0

v0.14.0 names circuitRF 1.11.9 in `kit.def` and as its minimum; the kit itself is v0.13.0's. On 1.11.9 the built
kit and technology are byte-identical to 1.11.8's (only `BUILD` differs), `VALIDATION` (475/486) and `PCELLS` are
identical line for line, `check` gives the same 0 errors (59 warnings on the kit, 9 on `examples`), DRC the same
report, and every bench is identical to v0.13.0's in every `.npy` field: the nine original benches and the twelve
new runs (LNA, mixer, PA, load-pull, `MOS_RF_fT_fmax`, `DiffPair_MC` corners and yield, `VCO_Tuning`). The EM runs
reproduce too: the inductor's EMerge setup (same 184,558-tetrahedron mesh, S within 1e-11), the planar mesh of every
setup, the black-boxing coils and `core_i` (no difference), the lines' tables and the pad's fit. 1.11.9 changes
nothing the kit's gaps depend on: the ngspice and VACASK routes, the native DC residual, `pdk://` and the band
mesher behave as on 1.11.8, so every gap stays.

## Status (2026-12-28): kit v0.13.0, devices, statistics, RF and EM

v0.13.0, still on circuitRF 1.11.8, adds in one integration:
- **Devices:** the RF MOSFETs (`sg13_{lv,hv}_rf_{nmos,pmos}`, the PDK's RF cards at `rfmode = 1` on PSP 103 NQS,
  `nqs = 0` by default), the MOS varactor `sg13_hv_svaricap` (mosvar 1.3), the HBTs with their thermal node
  (`npn13G2*_5t`), the ESD and antenna diodes, `schottky_nbl1`, `pnpMPA`, the taps, and `bondpad_em`, the bond pad
  fitted to a planar MoM run (Cox 40.55 fF, Rsub 1986 Ω, Csub 19.74 fF, 1–25 GHz);
- **Statistics:** the PDK's process and mismatch draws in every cell that has them, `corner=-1` to follow the
  workspace's corner, and the MOS sf and fs corners;
- **Models for every platform:** all nine (PSP 103 and its NQS module, R3, mosvar, VBIC 1.3, harmonicaRF's HBTs)
  for `linux-x64`, `linux-arm64`, `osx-x64`, `osx-arm64`, `win-x64` and, new, `win-arm64`, each loaded on its
  own hardware by `osdi.yml`;
- **EM:** `tech/IHP_SG13G2_Metal1_ground.ctech` (Metal1 as the ground reference), `examples/lines` and
  `examples/pad`, and the stack compared with IHP's own EM stackup;
- **Benches:** `MOS_RF_fT_fmax`, `DiffPair_MC`, the 24 GHz LNA, mixer and PA with its load-pull, and `VCO_Tuning`;
- **DRC:** `generator/drc_ihp.py` runs the PDK's KLayout deck on circuitRF layouts, a report in the release build;
- **A circuitRF DC limit, documented:** its native DC stops on a 1e-6 A total residual, so a bench whose currents
  are all under 1 µA (a MOSFET below threshold) can read an unsolved current. A one-step transient
  (`Stop=1p Step=1p`) converges per current to 1e-12 A and reads it right: 8 `tran` rows pass within 0.11 %,
  and 7 of the 8 DC rows are gaps until circuitRF converges on more.

Checked on the merged branch: `VALIDATION` 475/486 within tolerance, with 11 known-gap rows (ngspice route,
even-`ng` drain C, `nqs = 1`, `pdk://` at `rfmode = 1`, and seven MOSFET rows below threshold from DC); `PCELLS` 50 of 50, known gap `bondpad`; `check` 0 errors on the
kit and on `examples` (9 warnings: two schematics with no analysis, seven layouts with no DRC rules); the nine
original benches identical to v0.12.0's in every `.npy` field; the new benches reproduce their READMEs (LNA S21
18.32 dB, NF 1.50 dB, 4.61 mA; mixer Gc 14.27 dB; PA load-pull 12.83 dBm and 35.1 % PAE; matched PA Gt 11.37 dB;
`VCO_Tuning` 11.246–14.166 GHz; `DiffPair_MC` σ(Vos) 6.93 mV; the RF cell's fmax 111.2 GHz; the lines' Z0 and
εeff; the pad's fit, Cox 40.55 fF, Rsub 1986 Ω, Csub 19.74 fF). DRC: 8 of the 13 example layouts clean.

Next: drop each gap once circuitRF fixes it, and move to each newer release the canary passes on.

## Status (2026-12-28): circuitRF 1.11.8, kit v0.12.0

As v0.12.0, the kit:
- names circuitRF 1.11.8 in `kit.def` and as its minimum. On 1.11.8 the built kit and technology, the 276
  validation rows, `PCELLS`, the nine benches (every `.npy` field), the limit margins and the inductor's planar
  MoM and EMerge results are identical to 1.11.3's; the planar MoM takes 8 min 24 s on 12 cores (12 min 25 s on
  1.11.3). Solved again, the black-boxing coils move by up to 1.1 pH (`ind_big`) and 0.3 pH (`ind_small`) from
  1.11.3 on the same meshes, and stay within 2.7 and 2.0 pH of the stored 1.8.4 results. The thick-metal note now
  fires below 10 metal thicknesses, and the MCP server offers 25 tools (the new one is `line`, the Line
  Calculator);
- validates circuitRF's ngspice route on a kit HBT as a gap row (`Solver=ngspice`; 275/277 with two gaps), and
  the canary's summary prints the `VALIDATION` and `PCELLS` lines, so a gap that circuitRF fixes shows there;
- documents what the ngspice and VACASK routes do with kit cells: wrong nets and, on ngspice, a temperature in
  °C for the HBT and resistor cells, reported as success; the MOSFETs refused for their PSP `TYPE`; `pdk://`
  parts refused on ngspice; `cap_cmim` right; circuitRF's own ngspice 41 reading OSDI 0.3 models only;
- documents the PDK's RF parts on the `pdk://` route: `cap_rfcmim` works and matches ngspice, `rfmode=1` is
  ignored, and `sg13_svaricap` and `diodevss_2kv` are refused.

The gaps in circuitRF 1.11.8 are documented in the README and the skill: `bondpad`, the ngspice and VACASK
routes, the PDK's `.if` settled once (even-`ng` drain area, `rfmode`), the varicap's `m` and the ESD diodes'
model cell.

Next: move to each newer release the canary passes on, and drop each gap once circuitRF fixes it.

## Status (2026-12-23): circuitRF 1.11.3, kit v0.10.0

The kit follows circuitRF's newest release: `canary.yml` builds it on that release every week, and once it
passes, `kit.def` moves there (CLAUDE.md, "circuitRF version"). As v0.10.0, the kit:
- names circuitRF 1.11.3 in `kit.def` and as its minimum, and is built, validated and its benches run on it.
  The release notes read the version from `kit.def`, so a later move edits that file and the documents only;
- drops the documents' "1.9.4 or newer", "1.10.2 or newer" and "1.10.3 or newer" qualifiers, which the
  minimum covers; the skill lists 1.11.3's MCP tools (24, the same as 1.11.2's);
- has the PCell check list `bondpad` as a known gap in circuitRF (`GAPS` in `check_ihp_pcells.py`).

Two gaps in circuitRF 1.11.3 remain, both documented in the README and the skill:
- `bondpad`: circuitRF 1.11.1 and newer give a built-in PCell precedence over a kit's of the same name
  (case-insensitive), so IHP's `bondpad` draws circuitRF's own BONDPAD (100 × 100 µm, other layers);
- the VACASK and ngspice routes connect a kit cell's devices to the wrong nodes (their deck writers take the
  first pins of a node list that interleaves node and reference), and the run reports success. Kit cells run
  on circuitRF's own engine until this is fixed upstream; with the node order fixed, VACASK matches it.

Next: move to each newer release the canary passes on, and drop each gap once circuitRF fixes it.

## Status (2026-11-20): kit cells in layout

v0.8.2 adds the getting-started guide (`docs/guide.md`), and names in each cell the IHP PCell that draws it and its
pin map (`LayoutGenerator`, `Terminals`), so a circuitRF release newer than 1.9.3 places the cells in layout and
pairs them in LVS. Older circuitRF versions ignore those fields.

## Status (2026-11-16): PSP 103, R3 and VBIC 1.3 for each platform

v0.8.1 adds harmonicaRF's HBTs (`vbic_1p3_bce`, `npn13G2{,l,v}`) to each platform folder: `build-osdi.sh` builds
them through `harmonica_ihp.py`, and `osdi.yml` checks out the PDK's HBT library for it.

As the circuitRF maintainer recommended (upstream issue #69), the kit ships its compiled models in the
platform folders circuitRF looks in first (`models/osdi/<platform>/`); the flat `models/osdi/<name>.osdi` stays
for older circuitRF versions. `generator/build-osdi.sh` compiles the PDK's `psp103.va` and `r3_cmc.va` with the
PDK's own options, and VBIC 1.3 from `generator/vbic/`, for a generic processor into `osdi/<platform>/`, and
`build.sh` copies them into the kit after checking `osdi/SOURCES` against the PDK.

| Platform | OpenVAF target | Status |
|---|---|---|
| `linux-x64` | `x86_64-unknown-linux` | shipped; byte-identical to the PDK's own builds |
| `win-x64` | `x86_64-pc-windows` | shipped; built on Windows with MSVC's `link.exe` by `osdi.yml` and loaded there (needs `VCRUNTIME140.dll`). MinGW-w64 links it here, but puts GCC's runtime library (GPL-3.0) into the DLL, which the kit does not ship |
| `linux-arm64`, `osx-arm64` | `aarch64-unknown-linux`, `aarch64-apple-darwin` | shipped; cross-built with OpenVAF-reloaded osdi_0.5_20261222, the first published build with LLVM's AArch64 target (OSDI 0.5, which circuitRF 1.11.8 reads: the x64 builds from it validate identically), and lld (`ld.lld`, `ld64.lld`, which signs the macOS build ad hoc; macOS 11 or newer). Loaded on `ubuntu-24.04-arm` and `macos-15` by `osdi.yml` (2026-12-28) |
| `win-arm64` | `aarch64-pc-windows` | shipped (v0.13.0); built on Windows with MSVC's `link.exe` by `osdi.yml` and loaded on `windows-11-arm` (OSDI 0.5). circuitRF 1.11.8 resolves `models/osdi/win-arm64/` from the process architecture |
| `osx-x64` | `x86_64-apple-darwin` | shipped; cross-linked with `ld64.lld` by `osdi.yml` and loaded on an Intel Mac |
| `win-x86` | none | OpenVAF has no 32-bit Windows target |

`.github/workflows/osdi.yml` (run by hand) builds `win-x64`, `win-arm64`, `osx-x64`, `osx-arm64` and
`linux-arm64` with the OpenVAF release from its author's site (MSVC's `link.exe` for Windows, lld for the rest),
and loads each on its own system and processor (`ci/osdi-load.py`). VBIC ships too: it is public domain, and
`generator/vbic/` is a verbatim copy of Dietmar Warning's VA-Models at a pinned commit (NOTICE). `build-vbic.sh`
stays for a platform with no build in its folder.

Next: a job per OS that runs `circuitrf check` on the release (the arm64 builds and `win-arm64` were loaded
on their own hardware by `osdi.yml` on 2026-12-28).

## Status (2026-11-14): circuitRF 1.8.4, kit v0.6.0

circuitRF 1.8.4 cuts placed cells out of an EM run as component ports and puts their models back in a
co-simulation netlist (upstream issue #69). The kit, as v0.6.0:
- names circuitRF 1.8.4 in `kit.def` and as its minimum;
- documents EM black-boxing on SG13G2 in the README, with two examples built and run on 1.8.4:
  `examples/inductor_coupling` (two coils in the EM against both cut) and `examples/hbt_core_matching` (an
  npn13G2 stage with Q1 and its MIMs cut, then its coils too). Both mesh on the plain tensor grid
  (`"LocalGrid": false`), because 1.8.4's default local grid moves a coil's L with the sweep's top frequency;
- has `circuitrf-ihp-workspace` make the `Settings` entry when the import writes none, and work without
  `realpath --relative-to`; `HBT_layout`'s PCell snapshots name their technology.

The release workflow numbers the next push to `main` v0.6.0; no file holds the version.

Next: rebuild `kit.sif` and the kit on 1.8.4 and check that `VALIDATION` is unchanged; rerun both examples
on circuitRF's component-port fixes once they are released.

## Status (2026-11-10): circuitRF 1.8.0

circuitRF 1.8.0 adds noise to the simulator, starting from the kit's upstream pull request #50 (S-parameter
noise): noise in harmonic balance, load-pull and envelope runs, and an oscillator analysis with phase noise.
The kit now:
- runs on 1.8.0 (`kit.def`); every existing bench gives the same numbers on 1.8.0 as on 1.7.5;
- validates circuitRF's small-signal noise (NF from 50 Ω, NFmin, Rn, complex Sopt at 2–20 GHz) on npn13G2 as
  a cell and as the PDK's part, and on the PDK's sg13_lv_nmos, against ngspice's `.sp` with noise. All 48 rows
  agree to within 3·10⁻⁶. The HBT rows run ngspice on the kit's netlist, the same compiled VBIC 1.3 with the
  kit cell's parameters, because ngspice 47's built-in VBIC stamps rbp's thermal noise across re
  (`vbicnoise.c`) and reads Rn about 22 % higher; the NMOS rows run the PDK's PSP 103 in both;
- validates circuitRF's oscillator analysis (npn13G2 Colpitts at 10.46 GHz) against an ngspice transient on
  the kit's netlist: 0.0007 % in frequency, 0.18 % in amplitude. In all, 275/276 pass, with the same one
  known gap;
- has two new example benches: `HBT_Noise` (noise parameters and circles against bias) and `VCO_PhaseNoise`
  (a Colpitts VCO on npn13G2 and two MIM cells, and its phase noise).

Next: an LNA on the kit (noise and gain match, stability), checked against ngspice, and phase noise against
bias or tuning.

## Status (2026-11-09): circuitRF 1.7.5

circuitRF 1.7.5 carries the kit's upstream pull requests #47 to #49: an OpenPDK kit's devices simulate
straight from import, a CNI PCell library runs unmodified, and a kit's settings can declare a compiled
stand-in for a built-in model card. The kit now:
- runs on 1.7.5 (`kit.def`);
- takes IHP's PCells from circuitRF's own import of the PDK (`examples/ihp-sg13g2-pcells/`, written by
  `circuitrf import pdk`), without its own patched entry: still 50 of 50 identical to KLayout;
- validates the PDK's imported parts as well as its cells, the HBTs on the kit's VBIC 1.3 declared as
  `standIns`: 225/226, plus one known gap in the import (an imported MOSFET with even `ng` gets the odd-`ng`
  drain and source areas, because circuitRF settles the PDK's `.if` on `ng` once, at `ng = 1`);
- has `generator/circuitrf-ihp-workspace` import the PDK and declare the stand-in.

The kit's own 143 rows are as on 1.7.4, except the resistors, now 0.00 % from ngspice (0.08 % before):
1.7.5's OSDI worker no longer answers `$simparam("shrink")`, which R3 read as a 1 % shrink.

## Status (2026-11-07)

Steps 0–5 and 7 are done, and step 6 (the inductor) is running; see the git log. README.md is the
record. Where the work went differently from the plan below:
- **The kit has a `.cws`.** A relative `File=` in a library cell resolves against the nearest `.cws`,
  so the cells name `models/osdi/<model>.osdi`, not `../../models/...`.
- **The examples place kit cells as `ws://IHP_SG13G2/<cell>`**, through a `ReferencedWorkspaces` alias,
  which is circuitRF's documented form. Raw relative paths are not.
- **The `.charm` check came out "regenerate".** An External DUT is identified by its absolute
  `Provider`, so `build.sh` writes the 8 documents (git-ignored).
- **The wafer is the specification's 750 µm**, not the GPL XML's 180 µm.
- **Palace:** circuitRF's own install builds from source. The image therefore wraps the base's Palace
  (the validated commit). The wrapper runs the binary under the launcher, because the base's scripts
  nest `mpirun`.
- **The inductor** is the `inductor2` PCell at its minimum opening for 5.4/4.1 µm and 2 turns (92.5 µm,
  where the old drawing was 88 µm). It keeps the old example's Metal1 ring, which was a ring, not a plane.
- **Planar MoM:** edge ports are always de-embedded, and on this substrate the calibration standards
  need 84–167 GB and an isolation the two terminals cannot have. The MoM layout therefore joins the
  terminals with a bar and drives one internal delta-gap port: differential L and Q. The test bench
  reports differential L and Q for every solver, so all four compare.

## Background

The IHP SG13G2 kit for circuitRF and its example workspaces, as a repository of their own, published as
github.com/aissus/circuitRF-IHP-SG13G2-PDK. Nothing is copied in yet. Today the kit lives beside an IIC-OSIC-TOOLS-based
Apptainer image (IIC-OSIC-TOOLS plus circuitRF):
- **Sources:** `circuitrf-kit/`.
- **Built kit:** `kits/IHP_SG13G2/`, built 2026-10-30 on a patched circuitRF 1.6.0, validation 120/120.
- **Examples:** `designs/IHP_kit_examples` and `designs/IHP_kit_demo`.

## Why a repository of its own, not a circuitRF pull request

circuitRF's `CLAUDE.md` bans the names of any PDK that does not come built into circuitRF. Its PDK guide
(`docs/user/src/reference/pdk-integration.md`) says real kits don't ship with circuitRF. The generic fixes found
while building the kit went upstream separately and are released (below).

circuitRF can already import the IHP Open PDK tree itself (File ▸ Manage Libraries: 216 parts from IHP's xschem
symbols and ngspice models). It cannot run those HBTs, though: they use ngspice's built-in VBIC, which circuitRF
does not have. This kit fills that gap. Its cells bind the PDK's own model expressions to VBIC 1.3 compiled with
OpenVAF. It also adds the IHP technology with an EM stackup.

## What changed since the first draft

- **circuitRF 1.7.3 (released 2026-11-07) carries every fix the kit needed**, so no patched build is needed:
  - `da4ede6f0`: the OSDI worker installs the `$limit` table and state vectors.
  - `a74026d68`, `0e38b41fa`, `5f6edb207` and `5cac1b02f`: the 3D view draws without GPU interop.

  Checked on main the day before the release: a VBIC operating point with the kit's `vbic_1p3_5t.osdi` converges at
  the expected V(c) = 2.731 V. The pre-merge worker dies on it. 1.7.3 is the kit's minimum.
- **Relative references resolve upstream** (traced in the source):
  - A `.cws` `LibraryRefs` / `PdkRefs` entry resolves against the workspace root (`WorkspaceRefs.Resolve`).
    `LibraryRefs` also takes `${VAR}` (`PathTokens`).
  - A VerilogA `File=` is rebased onto the document's own folder (`FileReferences.Rebase`).
  - A `.charm` names its model files document-relative (`DocumentFileRefs`).
  - Headless runs take `--kits <dir>`.

  So the files users open can carry relative paths.
- **The command line takes the verb first** (`circuitrf check …`). `circuitrf cli <verb>` was that image's own
  wrapper and does not exist upstream.

## The kit's own image

The IIC-OSIC-TOOLS-based image stays untouched, since other work uses it. The kit gets an image of its own from the **same public
base**, `hpretl/iic-osic-tools:2026.09`. That base already holds everything the generator calls:
- ngspice, Xyce and OpenVAF;
- the IHP PDK at `/foss/pdks/ihp-sg13g2`, commit `c271a7e97`. That is the commit the kit was built and validated
  from: the sandbox's `PDKs/` is a copy of this base's PDK.

So the image only adds circuitRF 1.7.3 from the release tarball, which ships its `osdi-worker` beside the app.
`kit.def`, in this repo:

```text
Bootstrap: docker
From: hpretl/iic-osic-tools:2026.09

%environment
    export HWLOC_COMPONENTS=-gl                       # MPI tools hang probing X displays
    export CRF_VERILOGA_COMPILER=/foss/tools/bin/openvaf

%post
    set -eux
    # The kit is generated from, and validated against, this PDK commit.
    test "$(cat /foss/pdks/ihp-sg13g2/COMMIT)" = c271a7e97a7bab201c1d0a399215969d2ee19573
    curl -fsSL https://github.com/potatobeanradio/circuitRF/releases/download/1.7.3/circuitRF-1.7.3-linux-x64.tar.gz \
        | tar -xz -C /opt
    ln -s /opt/circuitRF-1.7.3/app-1.7.3/circuitRF /usr/local/bin/circuitrf
    circuitrf --version                                # fails the build if the runtime is short of a library
```

- **Building it:** `APPTAINER_CACHEDIR=<own cache> apptainer build --fakeroot kit.sif kit.def`, the way the IIC-OSIC-TOOLS-based
  image is built. The image is about 5 GB (git-ignored).
- **`kit.sh <cmd…>`:** a launcher in the style of `dev.sh`. It runs `apptainer exec --cleanenv` on `kit.sif`, with
  the repo bound and a `.home/` of its own (git-ignored).
- **Before the first build, check** that `PDKPATH` is set under `--cleanenv`, as `run.sh` relies on. If not,
  `kit.sh` exports it.
- **Bumping circuitRF or the PDK** means editing this def: one URL, or the base tag plus the `COMMIT` check. Then
  rebuild and revalidate.
- **Inductor step only:** circuitRF's 3D EM wants the Palace it validated. The IIC-OSIC-TOOLS-based image wraps the base's
  Palace for that (its recipe's `$C/palace` script), and the kit image takes the same wrapper only if that step
  needs it. openEMS is in the base; EMerge installs into `.home` with `circuitrf solver install emerge`.

## Layout

```text
generator/   <- circuitrf-kit/* (build.sh, ihp2crf.py, ihp2va.py, qucs2csym.py, harmonica_ihp.py,
                validate_ihp_kit.py, va2cnl.py, circuitrf-ihp-workspace)
examples/    <- ONE workspace: designs/IHP_kit_examples + the CE_10GHz_HB cell from designs/IHP_kit_demo
kit/         <- build output of generator/build.sh, git-ignored (holds compiled .osdi, see Licensing)
kit.def  kit.sh  README.md  LICENSE (Apache-2.0)  NOTICE  .gitignore  PLAN.md
```

`.gitignore`: `kit/`, `*.sif`, `.home/`, `results/`, `.generated-cells/`, `.cwsuser`.

Examples to keep:
- **Qucs-S ports:** HBT_Ic, HBT_IcVce, HBT_fT_fmax, Resistors, MIM_Cap.
- **Load-pull:** HBT_Loadpull, plus the 8 harmonica `.charm` documents.
- **EM:** inductor (EM) and inductor_TB (L/Q from all solvers).
- **From the demo:** CE_10GHz_HB.

Leave out (not sources, machine-local, or duplicates):
- **Machine-local:** `results/`, `.generated-cells/`, `.cwsuser`.
- **One-off script:** `compare_Nx8.py` (container-only).
- **Duplicate:** `inductor/3d/inductor2.c3d` (a copy of `inductor.c3d`).
- **GPL-3.0 output:** `inductor/gds2palace/`.
- **From the demo:** the stray cell `hhhh/`, the bare `netlist.cnl`, and the duplicate `tech/` and `harmonica/`.

## Paths

The generator runs only in `kit.sif`, so its `/foss/...` tool and PDK paths are the image's own and stay. What
changes is every path that ends up in a file a user opens, plus the output location:

| What | Today | Becomes |
|---|---|---|
| kit cells' model `File=` (`npn13G2{,l,v}`, `rsil`/`rppd`/`rhigh`) | `/foss/tools/circuitrf/kits/…/models/osdi/*.osdi` | `ihp2crf.py` writes it relative to the cell, e.g. `../../models/osdi/vbic_1p3_5t.osdi`. The `--osdi` argument goes; the built kit is then relocatable. |
| `.cws` `LibraryRefs` (`IHP_kit_examples/.cws:4`, demo `.cws:4`) | `/foss/tools/circuitrf/kits/IHP_SG13G2` | `../kit/IHP_SG13G2` |
| example `CellRef`s (`HBT_*`, `MIM_Cap`, `Resistors.csch:77,140,203`, `CE_10GHz_HB.csch:25`) | absolute, or ten `../` | relative to `../kit/IHP_SG13G2` (a `CellRef` never takes `${VAR}`, by design) |
| `.charm` `ModelFile` (line 8) and `Provider` (line 6) | absolute | `harmonica_ihp.py charm` writes `ModelFile` relative. **Check first:** `Provider` is `VerilogA\|<absolute path>`. If circuitRF re-derives it from `ModelFile` on open, the 8 documents are committed; if not, they are regenerated by `build.sh` and git-ignored. |
| `.cws` `PdkRefs` | `/foss/pdks/ihp-sg13g2` | Stays: the PDK's path in both images, documented as the one machine path. `PdkRefs` takes no `${VAR}`. Only `HBT_layout` and the palette need it. |
| `build.sh:12` `K=` | `/foss/tools/circuitrf/kits/IHP_SG13G2` | `<repo>/kit/IHP_SG13G2`; the "kits/ is not mounted" check goes |
| `circuitrf cli <verb>` (`build.sh` check and `--version`, `validate_ihp_kit.py:62`) | that image's wrapper form | `circuitrf <verb>` |
| usage text: `ihp2crf.py:4`, `validate_ihp_kit.py:4,251`, `circuitrf-ihp-workspace:14-15`, `build.sh:2-8` | `run.sh` and `/foss/tools/circuitrf/kits` | `./kit.sh …` and repo paths |
| examples `README.md:3,25,36,62,172` | `/foss/...` and `run.sh` | repo-relative, and `./kit.sh` |

## Licensing

- **Repository:** Apache-2.0, the same as the IHP PDK.
- **NOTICE** credits:
  - the IHP PDK Authors (Apache-2.0): model expressions, layer table, ITF stackup, inductor PCell geometry;
  - the Qucs-S `user_lib` symbols (Mike Brinson);
  - R3 CMC (ECL-2.0, Si2), in the built kit only;
  - VBIC 1.3: public domain, its Verilog-A source from VA-Models (Dietmar Warning) in `generator/vbic/`, with
    the CMC macros and the Accellera headers it includes.
- **VBIC builds ship** (`osdi/<platform>/`, the kit, the release), as PSP 103 and R3 do. `generator/vbic/` is
  never patched in place.
- **No GPL-3.0 material.** The PDK's `libs.tech/palace` is GPL-3.0. Today it supplies the `.ctech` EM stackup
  (`workflow/SG13G2_200um.xml`), the inductor GDS and the gds2palace `.s2p`. Both get replaced:
  - **Stackup:** `ihp2crf.py`'s tech step (`ihp2crf.py:408-467`) reads `libs.tech/parasitics/itf/sg13g2_typ.itf`.
    That file is Apache-2.0 and gives per-layer THICKNESS, ER and RPSQ; σ = 1/(RPSQ·t). Substrate and EPI values
    come from `libs.doc/doc/SG13G2_os_process_spec.pdf`, cited in a comment. Print the old and new z-positions
    side by side once as a sanity check.
  - **Inductor:** drawn from IHP's Apache KLayout PCell (`sg13g2_pycell_lib/ihp/inductors_code.py`) at the old
    500 pH geometry:
    1. Write a GDS with the base's KLayout.
    2. `circuitrf import` it into `examples/inductor/layout`, and redraw the two ports.
    3. Run Palace, openEMS and EMerge once, Palace as a batch job if it is slow. L should agree with the old run within
       a few %. No tuning.
    4. **circuitRF's own planar MoM** on the same layout and stackup. Planar is the `.cem` default, so the setup
       is the 3D one without `Solver3D`; `check` says whether it wants planar ports instead of `Ports3D`.
       - It takes seconds per point, so it covers the whole sweep.
       - Its L and Q go in the same table as the 3D solvers. It reads the stackup layer by layer, so it is also a
         check of the ITF-derived stackup.
       - Where it disagrees with Palace, the MoM reference's limits (a sheet conductor model, laterally infinite
         layers) are named rather than tuned away.
- **`kit.def`** names a public base and a public release; nothing from either is committed.

## Steps

0. **GitHub (user):** create an empty `aissus/circuitRF-IHP-SG13G2-PDK`, with no README or license so the first
   push is clean. Locally, the folder is already `circuitRF-IHP-SG13G2-PDK`, and it holds one commit (this plan).
   Commits are `aissus <>` with the model-name trailer.
1. **Image:**
   - write `kit.def` and `kit.sh`, and build `kit.sif`;
   - `./kit.sh circuitrf --version` prints 1.7.3;
   - `./kit.sh bash -c 'echo $PDKPATH'` prints the PDK.
2. **Generator as-is:** copy `circuitrf-kit/*` into `generator/` unchanged. Commit, so history shows the starting
   point.
3. **Generator in the repo:**
   - the path table's generator rows: output to `kit/`, relative model `File=`, verb-first CLI;
   - `./kit.sh generator/build.sh`;
   - the cells must pass `circuitrf check` from a second location, which proves the relative `File=`.
4. **Stackup from the ITF.** Apache-2.0 replaces the GPL XML. Check the z-positions once.
5. **Examples:**
   - copy the kept ones, with the relative `LibraryRefs` and `CellRef`s;
   - do the `.charm` `Provider` check (commit or regenerate);
   - write `.gitignore`.
6. **Inductor redrawn** from the Apache PCell, with one run each of Palace, openEMS, EMerge and circuitRF's planar
   MoM.
7. **README, LICENSE, NOTICE.** The README documents the flow end to end:
   - image, generator scripts in order, `kit/`, validation, examples;
   - what each script reads from the PDK and what it writes;
   - what is checked, and against what;
   - what the kit is;
   - circuitRF ≥ 1.7.3;
   - build the image, then the kit (two commands);
   - the `PdkRefs` machine path;
   - opening the examples with any circuitRF ≥ 1.7.3.
8. **Verify** (below), then the user pushes: `git -c credential.helper= push -u origin main`.

## Verification

All of it runs in `kit.sif`:
- `generator/build.sh`: validation 120/120 against ngspice and Xyce, and `circuitrf check` on every cell, on 1.7.3.
- `circuitrf check --kits kit` on every example bench.
- The VBIC operating point from 2026-11-06 (V(c) = 2.731 V) through a kit cell.
- CE_10GHz_HB once, compared with the sandbox's `designs/IHP_kit_demo/results`.
- The inductor's L and Q from the planar MoM against Palace and the old gds2palace numbers.
- A search of the committed tree for absolute paths (home and project directories, host names, `/foss` outside
  `kit.def` and `generator/`) finds only the documented `PdkRefs`.

## Not in this plan

- **In the IIC-OSIC-TOOLS-based image, at its next rebuild** (see `docs/iic-osic-tools-integration.md`):
  - move it to circuitRF ≥ 1.7.3 and drop the two `recipe/circuitRF/*.patch`;
  - if wanted, build the kit from this repo instead of `circuitrf-kit/`.
- **Repackaging as a vendor model library** (`library.clib` / `part.cpart`, per-platform `models/<rid>/`): the cell
  kit works and validates. Revisit only if a non-Linux user needs it.
- **Noise analysis** and **native VBIC:** not now (OSDI is upstream's way).
