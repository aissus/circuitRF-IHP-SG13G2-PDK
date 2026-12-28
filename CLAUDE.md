# circuitRF-IHP-SG13G2-PDK

The IHP SG13G2 device kit for [circuitRF](https://github.com/potatobeanradio/circuitRF): the generator that
builds it from the IHP Open PDK, its validation against ngspice and Xyce, and an example workspace.
To design or simulate with the kit, use the skill in `.claude/skills/ihp-sg13g2-kit/SKILL.md`.

## Layout

| Path | Contents |
|---|---|
| `generator/` | `build.sh` runs the whole build: `ihp2va.py`, `ihp2crf.py` (cells, technology, the kit's `.cws`), `qucs2csym.py` (symbols), `build-vbic.sh` (VBIC 1.3 from `vbic/` to OSDI, and harmonicaRF's devices through `harmonica_ihp.py`), `validate_ihp_kit.py`. `circuitrf-ihp-workspace` starts a workspace on the kit. |
| `osdi/` | PSP 103 (and its NQS module), R3 and VBIC 1.3 compiled for each platform (`osdi/<platform>/`), made by `generator/build-osdi.sh`, which says what each platform needs; `osdi/SOURCES` holds the checksums of the PDK sources, which `build.sh` checks. Rerun it when the PDK commit changes. |
| `kit/IHP_SG13G2/` | Build output, git-ignored: the cells, `tech/IHP_SG13G2.ctech`, `models/`, `VALIDATION`, `BUILD`. Never edit it; change the generator and rebuild. |
| `examples/` | One circuitRF workspace on the kit (`examples/.cws` references `../kit/IHP_SG13G2`) and on the IHP PDK as circuitRF imports it (`PdkRefs`, and the PCell declaration in `ihp-sg13g2-pcells/`, both written by `circuitrf import pdk`). `tech/`, `harmonica/` and `results/*` (except `*.cdd`) are written by the build and the runs. The EM black-boxing examples `inductor_coupling/` and `hbt_core_matching/` are workspaces of their own (shared code in `blackbox_common/`); their `.cws`, `tech/` and `ihp-sg13g2-pcells/` carry machine paths, so the build makes them and git ignores them. |
| `generator/` (PCells, overview) | `check_ihp_pcells.py` (each of the PDK's PCells, drawn by circuitRF from its import, against KLayout), `drc_ihp.py` (the PDK's KLayout DRC on circuitRF layouts), `qucs2csch.py` (the Qucs-S gallery as `examples/Kit_cells`), `qucs_cells.json` (what works, with notes). |
| `docs/` | `make-figures.sh`, `white.ccolor`, `images/` (the pages use `images/white/`). |
| `ci/build-release.sh`, `.github/workflows/release.yml` | The release zip, built and validated in the base image. |
| `release/` | The `README.md`, `CLAUDE.md` and `.mcp.json` placed at the top of the release zip. |
| `kit.def`, `kit.sh` | The image (`hpretl/iic-osic-tools` plus circuitRF 1.11.8) and its launcher. |
| `.github/workflows/canary.yml` | A weekly build and validation on circuitRF's newest release; publishes nothing. |

## Running tools

Run everything in the image, through `./kit.sh <command...>` from the top folder. The image has ngspice, Xyce,
OpenVAF, the IHP PDK (`$PDKPATH`) and circuitRF 1.11.8.

- Build the image once: `apptainer build --fakeroot kit.sif kit.def`.
- `kit.sh` always starts in the top folder and uses `.home/` as HOME. Both `.home/` and `kit.sif` are git-ignored,
  so put scratch files under `.home/`. To run from another folder, use `./kit.sh bash -c 'cd examples && ...'`.
- circuitRF's command line puts the verb first: `./kit.sh circuitrf check <path>`, `circuitrf hb <file> -a <sweep>`.
- `.mcp.json` starts circuitRF's MCP server in the image with `./kit.sh circuitrf serve --root examples`. Tool
  paths are relative to `examples/`, and outputs must stay inside it.

## Checks

- `./kit.sh generator/build.sh` (about 8 min) must end with `kit built`, with `475/486 within tolerance` and
  11 known-gap rows in circuitRF in `kit/IHP_SG13G2/VALIDATION`: its import's even-`ng` MOS drain area and its
  `rfmode` (both a `.if` settled once), PSP 103's NQS in small signal (the RF MOS cells at `nqs=1`), its
  ngspice route on a kit HBT (`Solver=ngspice`: wrong nets and a temperature in °C, so Ic reads 6 pA), and
  its native DC below 1 µA (seven subthreshold `Id below threshold` rows; their `tran` twins must pass),
  `all identical to KLayout where it has the cell; known gap in circuitRF: bondpad` at the end of `PCELLS`,
  and 0 errors from `circuitrf check`. A failed build restores the previous kit. Rows marked `pdk://` run the
  PDK's own parts as circuitRF imports them; a `gap` row is a difference in circuitRF (its import or its
  ngspice route), listed in `GAPS` in `validate_ihp_kit.py`, and turns into `ok` once circuitRF fixes it. The
  canary's summary prints both result lines, so a gap that disappears there was fixed upstream. `bondpad` is
  the PCell check's gap (`GAPS` in `check_ihp_pcells.py`): circuitRF 1.11.1 and newer draw their built-in
  BONDPAD in its place.
- `./kit.sh circuitrf check examples --summary --trust-kit examples/ihp-sg13g2-pcells` must report 0 errors.
  The 9 warnings are expected: `Kit_cells` and `inductor/schematic` declare no analysis, and the technology
  states no DRC rules (seven layouts). `--trust-kit` is needed in every clone: circuitRF names a generated PCell
  cell by a hash that includes the path from the workspace to the PDK's scripts, so the names `HBT_layout.clay`
  holds match only a clone at the depth where it was saved, and elsewhere the check must draw the cells itself.
  On a fresh clone, before a build, the check also reports the black-boxing examples' cells, until their
  workspaces exist.
- After changing a layout, `./kit.sh python3 generator/drc_ihp.py examples --trust-kit examples/ihp-sg13g2-pcells
  --trust-kit examples/inductor_coupling/ihp-sg13g2-pcells --trust-kit examples/hbt_core_matching/ihp-sg13g2-pcells`
  runs the PDK's KLayout DRC on the 13 example layouts (about 20 min): 8 are clean; `inductor`, `PAIR`, `CORE`
  and `msline` report `Slt.c` (and `CORE` its 1 µm via squares), and `pad_mom` its merged via rings, as the
  README says. `ci/build-release.sh` runs it too, as a
  report that never fails the build.
- After changing a bench, run it with the commands in `examples/README.md`. If a picture changes, regenerate
  the figures with `./kit.sh docs/make-figures.sh`.
- Before committing, search the diff for absolute paths, user names and host names.

## circuitRF version

- `kit.def` pins the circuitRF release the kit is built, validated and its benches run on: 1.11.8. It is the
  one place the version is set; `ci/build-release.sh` and the release notes read it from there. The documents
  give it as the kit's minimum (README badge and requirements, the skill, `release/`, `docs/guide.md`).
- The kit follows circuitRF's newest release. `canary.yml` builds on it every Monday. When it passes on a new
  release, move `kit.def` to it, rebuild `kit.sif` and the kit (the checks above), rerun the benches and the
  EM examples whose solver changed, and `git grep` the old version to update the documents; keep sentences
  that say where a feature or a past number came from. When it fails, list the difference as a known gap in
  circuitRF (`GAPS`) or fix the generator first.

## Conventions

- Benches place kit cells as `ws://IHP_SG13G2/<cell>`, through the `ReferencedWorkspaces` alias in the `.cws`.
  Never use a raw relative `CellRef`.
- A workspace gets the IHP PDK (its parts, corners and PCells) from `circuitrf import pdk <PDK> --into <ws>`,
  which records `PdkRefs` in the `.cws` and declares the PCells in `ihp-sg13g2-pcells/`. Do not write either
  by hand. The PDK's HBTs need the kit's VBIC 1.3 declared as `standIns` in that `PdkRefs` entry's
  `Settings` (`generator/circuitrf-ihp-workspace` adds it); its `file` is an absolute path to the built
  `vbic_1p3_5t.osdi`, so it is never committed, and a later import drops it.
- Statistics: `agauss` stays in the cells (circuitRF evaluates it to its nominal outside a Monte Carlo trial), so
  the nominal `VALIDATION` rows do not move when statistics change; check that they stay byte-identical. corner=-1
  reads the PDK's corner globals through cell variables `crn_<name> = corner<0 ? <global> : (<corner chain>)`, and
  `mm_ok` gates the mismatch draws. The `MC` rows run 400 trials against ngspice's Monte Carlo (`setseed` before
  each `reset`). A σ estimate from 400 samples scatters by about 3.5 %, so a σ row just past its 10 % tolerance
  is sampling first: rerun with more trials before suspecting the model.
- A kit cell's status and note live in `generator/qucs_cells.json`. Update it when a cell is added or fixed;
  the build prints it on `examples/Kit_cells`.
- Use relative paths only. The kit is relocatable because its cells name `models/osdi/<model>.osdi` relative to
  the kit's own `.cws`. `.cem` `LayoutRef` and load-pull grid paths are workspace-relative. The one machine path
  in a user-facing file is `PdkRefs` `/foss/pdks/ihp-sg13g2` in `examples/.cws`. The image's `/foss/...` paths
  in `kit.def` and `generator/` are expected.
- No absolute machine paths, user names or host names in committed files or pictures. circuitRF's Messages
  pane shows paths, so keep it out of screenshots.
- Figures come from `docs/make-figures.sh`. It writes `docs/images/<name>.png` and a white-background copy in
  `docs/images/white/`, which is the one the pages use.
- EM runs are long. The inductor takes 1 h 18 min on Palace (16 cores). On circuitRF 1.11.8 with 12 cores it takes
  8 min on the planar MoM and 2 min on EMerge at the setup's refined mesh. openEMS is estimated at about 9 h.
  Run these in the background or as a batch job, and check the cost first with `circuitrf check <cem>` or
  `circuitrf em <cem> --dry-run`. `kit.sh` passes `PALACE_NP` (Palace ranks, 16 by default) and
  `OMP_NUM_THREADS` through to the image. EMerge installs into `.home/` with `./kit.sh circuitrf solver install emerge --yes`.
- The documents are written in a professional tone. They state results, not process notes.

## Licensing

- The repository and its release are Apache-2.0, like the IHP PDK. `NOTICE` lists the sources.
- VBIC builds ship: `osdi/<platform>/` and, flat, the kit and the release hold `vbic_1p3*.osdi` and
  `npn13G2*.osdi` (harmonicaRF's devices). VBIC is public domain. `generator/vbic/` is a verbatim copy of
  Dietmar Warning's VA-Models at the commit NOTICE names. Never patch it in place: move the pin and update
  NOTICE. NOTICE must keep the VBIC credits (the public-domain statement, VA-Models, the CMC macros, the
  Accellera headers).
- These files are fine to ship: `r3_cmc.osdi` (the PDK's own R3 CMC build), `psp103.osdi` and `psp103_nqs.osdi`
  (the PDK's PSP 103 builds; NOTICE carries their CMC statement, which a binary release must reproduce), the same
  sources compiled for each platform (`osdi/<platform>/`), and `models/ihp/*.va` (PDK parameter values, not model code).
- Each compiled model in the kit has its Verilog-A source beside it (`models/osdi/<name>.va`), which circuitRF's
  VACASK route compiles. The PDK's `psp103` and `r3_cmc` folders are copied whole into `models/va/` (PSP's
  release notes carry the CMC statement that source must keep; R3 has its `LICENSE.txt` and `NOTICE.txt`), and
  VBIC's into `models/va/vbic/`. Never copy only the model files out of those folders.
- No GPL-3.0 material. The PDK's `libs.tech/palace` is GPL-3.0. The EM stackup comes from the Apache-2.0 ITF and
  process specification.

## Commits

- Commit only when asked. Use author `aissus <21298498+aissus@users.noreply.github.com>` and end the message with
  `Co-Authored-By: Claude Opus 5.5 (claude-opus-5-5)` (no email).
- Work forward only. Never amend, rebase or force-push pushed history.
- Record the numbers a change was checked with (validation rows, run results, times) in the commit message.
