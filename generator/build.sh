#!/bin/bash
# Build the IHP SG13G2 kit for circuitRF from this folder and the image's PDK:
#     ./kit.sh generator/build.sh                 (from the repository's top folder)
# The kit lands in kit/IHP_SG13G2 (K= overrides it). Its cells name their models
# relative to themselves, so the built kit can be copied or moved anywhere. The
# old kit is set aside while the new one builds: if any step or check fails, the
# old kit is put back, so a mismatch never ships.
set -euo pipefail
S=$(dirname "$(readlink -f "$0")")
K=${K:-$(dirname "$S")/kit/IHP_SG13G2}
M=$PDKPATH/libs.tech/ngspice/models
mkdir -p "${K%/*}"

# The old kit is set aside under a name of its own: a circuitRF still running keeps its .osdi files
# open, and NFS cannot delete those (they linger as .nfs* until it exits), so removing old
# copies is best-effort and must not stop the build.
P=$K.prev.$$
rm -rf "$K".prev* 2>/dev/null || true
[ -e "$K" ] && mv "$K" "$P"
trap 'echo "kit build FAILED; the previous kit is kept" >&2; rm -rf "$K"; [ -e "$P" ] && mv "$P" "$K"' ERR

mkdir -p "$K/models/osdi" "$K/models/ihp"
# The compact models the cells run: CMC R3, PSP 103 (and PSP 103 NQS, the RF cells') and mosvar 1.3 (the varactor), the PDK's
# own builds,
# and VBIC 1.3, compiled here by build-vbic.sh (with harmonicaRF's devices); and the same built for each
# platform (osdi/<platform>/, made by build-osdi.sh), which circuitRF loads first.
cp "$PDKPATH"/libs.tech/ngspice/osdi/{r3_cmc,psp103,psp103_nqs,mosvar}.osdi "$K/models/osdi/"
(cd "$PDKPATH/libs.tech/verilog-a" && sha256sum --quiet -c "$S/../osdi/SOURCES") ||
    { echo "the PDK's PSP 103, R3, mosvar or HBT source differs from osdi/SOURCES: rerun generator/build-osdi.sh" >&2; false; }
cp -r "$S"/../osdi/*/ "$K/models/osdi/"
# Each model's Verilog-A source beside its build, <name>.va, which circuitRF's VACASK route compiles instead of
# loading the .osdi: the PDK's PSP 103, R3 and mosvar folders, unchanged (with the CMC statement and licence files
# that must travel with the source, see NOTICE), in models/va/, and a wrapper with the PDK's compile option. The
# VBIC sources come from build-vbic.sh.
mkdir -p "$K/models/va"
for m in psp103 r3_cmc mosvar; do
    cp -r "$PDKPATH/libs.tech/verilog-a/$m" "$K/models/va/"
    printf '%s\n' "// the PDK's $m.va as the PDK builds $m.osdi (libs.tech/verilog-a/openvaf-compile-va.sh)" \
        '`define __NGSPICE__' "\`include \"../va/$m/$m.va\"" > "$K/models/osdi/$m.va"
done
printf '%s\n' "// the PDK's psp103_nqs.va as the PDK builds psp103_nqs.osdi (libs.tech/verilog-a/openvaf-compile-va.sh)" \
    '`define __NGSPICE__' '`include "../va/psp103/psp103_nqs.va"' > "$K/models/osdi/psp103_nqs.va"
for d in npn13G2 npn13G2l npn13G2v; do for n in 1 2 4 8; do
    python3 "$S/ihp2va.py" "$M/sg13g2_hbt_mod.lib" $d --nx $n \
        --cornerlib "$M/cornerHBT.lib" -o "$K/models/ihp/${d}_nx$n.va"
done; done
python3 "$S/ihp2crf.py" --pdk "$PDKPATH" --out "$K"
python3 "$S/qucs2csym.py" --kit "$K"
"$S/build-vbic.sh" "$K"
# against the PDK's own models in ngspice and Xyce (the kit's cells, and the PDK's parts as circuitRF
# imports them), then as circuitRF reads it
python3 "$S/validate_ihp_kit.py" --kit "$K" | tee "$K/VALIDATION"
circuitrf check "$K" --summary
# each of the PDK's PCells, drawn by circuitRF from its own import, against the same cell drawn by KLayout
python3 "$S/check_ihp_pcells.py" --kit "$K" | tee "$K/PCELLS"

# The examples' own copy of the technology (a workspace owns its technology), and their harmonicaRF
# documents: a .charm names its compiled DUT by absolute path, so they are made for this kit, here.
E=$(dirname "$S")/examples
mkdir -p "$E/tech" "$E/harmonica"
cp "$K"/tech/*.ctech "$E/tech/"
# The cells HBT_layout places: the PDK's PCells, which circuitRF's import declared in ihp-sg13g2-pcells/,
# generated into the git-ignored .generated-cells/, where a check or an open that may not run the
# PDK's scripts finds them. circuitRF's names for them depend on the path from the workspace to the PDK, so
# HBT_layout.clay's match only at the depth where it was saved; a check elsewhere passes --trust-kit.
g=$(mktemp --suffix=.gds) && circuitrf convert "$E/HBT_layout/layout/HBT_layout.clay" -o "$g" \
    --trust-kit "$E/ihp-sg13g2-pcells" >/dev/null && rm -f "$g"
# The black-boxing examples are workspaces of their own, made once, as their READMEs make them. Their .cws
# names this machine's paths, so it is never committed; without it, a check of examples/ descends into them.
for w in inductor_coupling hbt_core_matching; do
    [ -e "$E/$w/.cws" ] || IHP_KIT=$K "$S/circuitrf-ihp-workspace" "$E/$w" >/dev/null
done
for d in npn13G2 npn13G2v; do for n in 1 2 4 8; do
    python3 "$S/harmonica_ihp.py" charm "$E/harmonica/${d}_Nx${n}_50GHz.charm" --device $d --nx $n \
        --osdi "$K/models/osdi/$d.osdi"
done; done
# The kit's overview: the PDK's Qucs-S symbol gallery with the kit's cells, and what works (qucs_cells.json)
python3 "$S/qucs2csch.py" "$PDKPATH/libs.tech/qucs-s/examples/symbols.sch" "$E/Kit_cells/schematic/Kit_cells.csch" --kit "$K"

{ echo "built $(date -Iseconds) by generator/build.sh"
  echo "PDK commit $(cat "$PDKPATH/COMMIT" 2>/dev/null || echo '?')"
  echo "circuitRF $(circuitrf --version)"
  echo "validation: $(tail -1 "$K/VALIDATION")"
  echo "PCells: $(tail -1 "$K/PCELLS")"; } > "$K/BUILD"
trap - ERR
rm -rf "$P" 2>/dev/null || true
echo "kit built: $K"
