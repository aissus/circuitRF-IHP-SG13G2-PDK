# IHP SG13G2 Kit for circuitRF

A device kit for [circuitRF](https://github.com/potatobeanradio/circuitRF) on the
[IHP SG13G2](https://github.com/IHP-GmbH/IHP-Open-PDK) open 130 nm SiGe BiCMOS process, with an example
workspace. Built and validated from the PDK by
[circuitRF-IHP-SG13G2-PDK](https://github.com/aissus/circuitRF-IHP-SG13G2-PDK); `kit/IHP_SG13G2/BUILD` names
the PDK commit, the circuitRF version and the validation result.

> [!IMPORTANT]
> Requires **circuitRF 1.11.8 or newer**, the version the kit is built and validated on. On a platform the
> kit has no VBIC build for, the HBT cells also need their VBIC model compiled once (step 2), which takes
> **OpenVAF**. The [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS) container has OpenVAF and the PDK.

**New to the kit?** Start with `docs/guide.md` in this archive (also
[online](https://github.com/aissus/circuitRF-IHP-SG13G2-PDK/blob/main/docs/guide.md)). It covers installing,
running the examples and starting a design of your own, step by step with pictures.

## Contents

```text
kit/IHP_SG13G2/       the kit: cells, technology (tech/IHP_SG13G2.ctech), compiled R3, PSP 103 and VBIC models
examples/             an example workspace on the kit (open examples/.cws)
generator/            the generator; build-vbic.sh compiles the VBIC models from generator/vbic/
docs/guide.md         the getting-started guide
.claude/, CLAUDE.md   instructions and a skill for AI coding agents
.mcp.json             circuitRF's MCP server, for agents that use it
LICENSE, NOTICE       Apache-2.0, as the IHP PDK
```

| Cell | Device | Parameters |
|---|---|---|
| `npn13G2`, `npn13G2l`, `npn13G2v` | SiGe HBTs | Nx, (le), corner, T, dtemp, selft |
| `rsil`, `rppd`, `rhigh` | poly resistors | w, l, (b), m, corner, T, trise |
| `cap_cmim` | MIM capacitor | w, l, corner, T |
| `sg13_lv_nmos`, `sg13_lv_pmos` | 1.2 V MOSFETs | w, l, ng, m, corner, T, trise, pre_layout |
| `sg13_hv_nmos`, `sg13_hv_pmos` | 3.3 V MOSFETs | w, l, ng, m, corner, T, trise, pre_layout |
| `sg13_lv_rf_nmos`, `sg13_lv_rf_pmos`, `sg13_hv_rf_nmos`, `sg13_hv_rf_pmos` | the same MOSFETs on the PDK's RF model, for RF and mmWave | w, l, ng, m, corner, T, trise, pre_layout, nqs |

The corner parameter is 0 for typ, 1 for bcs and 2 for wcs (MOSFETs: tt, ff, ss).

## Getting started

1. Unpack the archive anywhere. The kit is relocatable: its cells name their models relative to
   `kit/IHP_SG13G2/.cws`.
2. Only if your platform has no VBIC build (below), compile the VBIC models once:

   ```bash
   generator/build-vbic.sh          # needs openvaf on PATH (or OPENVAF=/path/to/openvaf)
   ```

   It writes `kit/IHP_SG13G2/models/osdi/vbic_1p3_5t.osdi` from VBIC 1.3's Verilog-A source in
   `generator/vbic/`. With the IHP PDK at `$PDKPATH`, as in IIC-OSIC-TOOLS, it also builds the harmonicaRF
   devices.
3. Open `examples/.cws` in circuitRF, or start a workspace of your own:

   ```bash
   generator/circuitrf-ihp-workspace my_project
   ```

The resistors, the MIM capacitor, the MOSFETs and the technology work without step 2. The MOSFETs' PSP 103,
the resistors' R3, the HBTs' VBIC 1.3 and harmonicaRF's HBTs come compiled for x86-64 Linux, Windows and Intel macOS,
and for Arm Linux and Apple silicon macOS
(`kit/IHP_SG13G2/models/osdi/{linux-x64,win-x64,osx-x64,linux-arm64,osx-arm64}/`; on Windows they need Microsoft's
Visual C++ runtime, `VCRUNTIME140.dll`, which most installs have). The Arm builds are cross-compiled and not yet
run on Arm hardware. There is no build for Windows on Arm yet.

IHP's KLayout PCells (38 devices; `kit/IHP_SG13G2/PCELLS`) come with circuitRF's import of the IHP PDK,
which `examples/` records at `/foss/pdks/ihp-sg13g2`, the IIC-OSIC-TOOLS location (with the PDK elsewhere:
`circuitrf import pdk <PDK> --into examples`). They need Python 3.10 or newer, and circuitRF asks once before
it runs them (headless: `--trust-kit examples/ihp-sg13g2-pcells`).

A workspace of your own from `generator/circuitrf-ihp-workspace` imports the PDK too: the PDK's own parts
(`pdk://ihp-sg13g2/<part>`) simulate there, its HBTs on the kit's VBIC 1.3, which the script
declares to stand in for ngspice's built-in VBIC.

## License

Apache-2.0, as the IHP Open PDK; see LICENSE and NOTICE. VBIC 1.3 is public domain; NOTICE credits its
Verilog-A source (VA-Models) and the CMC and Accellera files that source includes.
