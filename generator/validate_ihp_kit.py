#!/usr/bin/env python3
"""Check the IHP SG13G2 circuitRF kit against the PDK's own models in ngspice.

    python3 validate_ihp_kit.py [--kit kit/IHP_SG13G2]

Each test places a kit cell in a schematic bench (the way the GUI does: a cell
reference into the library) and runs it with the circuitRF CLI; the same device
runs in ngspice from the PDK's model files. HBTs: Ic and Ib at two VBE, over
devices, Nx, le, corners and temperature. Resistors: R over w, l, b and
corners. MIM capacitor: C at 1 GHz. Small-signal noise (NF, NFmin, Rn, Sopt)
of the HBT and the NMOS against ngspice's .sp with noise, and an HBT Colpitts
oscillator against an ngspice transient; for the HBT, ngspice runs the same
compiled VBIC 1.3 with the kit cell's parameters. The RF MOS cells: Id, and
S-parameters and noise up to 100 GHz against the PDK's subckt at rfmode=1.
Exit code 1 if anything is off by more than the tolerance.

The same DC, MIM and noise cases also run on the PDK's own parts as circuitRF
imports them (pdk://ihp-sg13g2/<part>, rows marked pdk://; the NMOS noise runs
only there), with the kit's VBIC 1.3 declared to stand in for the built-in VBIC
the PDK's HBT cards name. One more row runs an HBT cell through circuitRF's
ngspice route (Solver=ngspice); it is a known gap while that route is wrong.
The MOSFETs' Id below threshold, where a one-device bench draws under 1 uA, are
gaps while circuitRF's native DC stops on a 1e-6 A residual.
"""
import argparse, cmath, json, math, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ihp2crf import Sheet, par

PDK = os.environ['PDKPATH']
CORNER_LIB = {'hbt': ('cornerHBT.lib', 'hbt'), 'res': ('cornerRES.lib', 'res'), 'cap': ('cornerCAP.lib', 'cap')}
CNAME = ('typ', 'bcs', 'wcs')
MOSC = ('tt', 'ff', 'ss', 'sf', 'fs')
STAND_IN = {"model": "npn", "level": "9", "module": "vbic13_5t",
            "parameters": {"dtemp": "trise", "vbe_max": None, "vbc_max": None, "vce_max": None}}
NGSPICE_ROW = 'npn13G2 Nx=1 typ 27C VBE=0.8  Ic Solver=ngspice'
# What circuitRF (its import, its ngspice route) does not yet do, by row: a gap, not a failure, while it is off.
GAPS = {'pdk:// sg13_lv_nmos w=1e-05 l=1.3e-07 ng=4 mos_tt  C':
        "the PDK picks a MOS's source/drain areas with .if on ng, which circuitRF's import settles once, at ng=1",
        NGSPICE_ROW: "the ngspice route wires a Verilog-A device to the wrong nets and gives its temperature in degrees C",
        'pdk:// sg13_lv_nmos w=1e-05 l=1.3e-07 ng=4 rfmode=1 SP 100 GHz  S21':
        "the PDK picks a MOS's RF card with .if on rfmode, which circuitRF's import settles once, at rfmode=0",
        'sg13_lv_rf_nmos w=1e-05 l=1.3e-07 ng=4 nqs=1 SP 100 GHz  S21':
        "circuitRF's small-signal solution of PSP 103's NQS equations differs from ngspice's (RF MOS cells: nqs=0)"}
# Below threshold every current in a one-device bench is under 1 uA, and circuitRF's native DC stops once the
# residual is under 1e-6 A in all: the drain's probe can keep the current of the first Newton step (about the
# VGS=0 leakage). The DC rows are gaps until circuitRF converges on more than that; the same benches as a 1 ps
# transient, whose operating point converges per row on ITol = 1e-12 A, check the cells themselves.
SUBVT = [('sg13_lv_nmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1}, (0.2, 0.3), 1.2),
         ('sg13_lv_pmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1}, (0.2, 0.3), 1.2),
         ('sg13_hv_nmos', {'w': 1e-6, 'l': 0.45e-6, 'ng': 1}, (0.4, 0.55), 3.3),
         ('sg13_hv_pmos', {'w': 1e-6, 'l': 0.4e-6, 'ng': 1}, (0.4, 0.55), 3.3)]
SUBVT_LABEL = '{} {} tt VGS={:g} VDS={:g}  Id below threshold'
GAPS.update({SUBVT_LABEL.format(c, ' '.join(f'{k}={v}' for k, v in p.items()), vgs, vds):
             "circuitRF's native DC stops on a 1e-6 A residual, so a bench whose currents are all under 1 uA can read "
             "an unsolved current" for c, p, vg, vds in SUBVT for vgs in vg})
# The 3.3 V NMOS at VGS = 0.55 V draws 0.37 uA, and its DC solves (circuitRF 1.11.8 and 1.11.9): a row that reads right
del GAPS[SUBVT_LABEL.format('sg13_hv_nmos', 'w=1e-06 l=4.5e-07 ng=1', 0.55, 3.3)]


def cell_pins(kit, cell):
    sym = json.load(open(f'{kit}/{cell}/symbol/{cell}.csym'))
    return {p['Name']: (p['LocalX'], p['LocalY']) for p in sym['Pins']}


def bench(ws, kit, cell, params, nets, analyses, extra=None):
    """A test-bench cell in workspace ws placing kit cell with params; nets: pin -> net."""
    name = 'B_' + re.sub(r'\W', '_', cell + '_' + '_'.join(f'{k}{v}' for k, v in params.items()))
    d = f'{ws}/{name}/schematic'
    os.makedirs(d, exist_ok=True)
    json.dump({"FormatVersion": 1, "Parameters": [], "IsTestBench": True, "Terminals": [], "NumPorts": 0},
              open(f'{ws}/{name}/.ccell', 'w'))
    s = Sheet(name)
    s.comps.append({"InstanceName": "X1", "Symbol": "Generic", "X": 0, "Y": 0, "Rotation": "R0",
                    "MirrorX": False, "Disable": "None",
                    "Parameters": [par(k, str(v), True) for k, v in params.items()],
                    "CellRef": os.path.relpath(f'{kit}/{cell}', d)})
    for pin, (x, y) in cell_pins(kit, cell).items():
        dx, dy = (100 if x > 0 else -100 if x < 0 else 0), (100 if y > 0 else -100 if y < 0 else 0)
        s.stub(x, y, dx, dy, nets[pin])
    if extra:
        extra(s)
    s.write(f'{d}/{name}.csch')
    doc = json.load(open(f'{d}/{name}.csch'))
    doc['Analyses'] = analyses
    json.dump(doc, open(f'{d}/{name}.csch', 'w'), indent=1)
    return f'{d}/{name}.csch'


def vsource(s, x, net, volts, probe):
    """Vdc from ground to net through an IProbe named probe (current into the DUT)."""
    s.comp('V' + probe, 'Vdc', x, 2000, [par('Vdc', str(volts), True)])
    s.stub(x, 2200, 0, 100, '0')
    s.stub(x, 1800, 0, -100, 's_' + probe)
    s.comp(probe, 'IProbe', x + 400, 1500, [])       # pins np (0,100) nm (100,100)
    s.stub(x + 400, 1600, 0, 100, 's_' + probe)
    s.stub(x + 500, 1600, 0, 100, net)


def crf(verb, path, *args):
    r = subprocess.run(['circuitrf', verb, path, *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout[-600:] + r.stderr[-600:])
    return r.stdout


def currents(out):
    return {m[0]: float(m[1]) for m in re.findall(r'^\s*(I\w+)\s+([-+0-9.eE]+)\s*$', out, re.M)}


def ngspice(lines):
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/n.cir', 'w').write('\n'.join(lines) + '\n.end\n')
        out = subprocess.run(['ngspice', '-b', f'{t}/n.cir'], capture_output=True, text=True, cwd=t).stdout
    return {m[0].lower(): complex(float(m[1]), float(m[2] or 0))
            for m in re.findall(r'^(\S+)\s*=\s*([-+0-9.eE]+)(?:,\s*([-+0-9.eE]+))?', out, re.M)}


def lib(kind, corner):
    f, p = CORNER_LIB[kind]
    return f'.lib {f} {p}_{CNAME[corner]}'


def check(label, got, ref, tol, rows, floor=0.0):
    err = abs(got - ref) / abs(ref)
    rows.append((label, got, ref, err, err <= tol or abs(got - ref) <= floor))


def caps_from_snp(path):
    """C at each port of a one-frequency Touchstone file whose ports are separate parts, from S_kk."""
    fmt = next(l for l in open(path) if l.startswith('#')).upper()
    v = [float(x) for l in open(path) if l.strip() and l[0] not in '!#' for x in l.split('!')[0].split()]
    n = round(math.sqrt((len(v) - 1) / 2))
    f = v[0] * {'HZ': 1, 'KHZ': 1e3, 'MHZ': 1e6, 'GHZ': 1e9}[fmt.split()[1]]
    caps = []
    for k in range(n):
        a, b = v[1 + 2 * (k * n + k)], v[2 + 2 * (k * n + k)]
        s = complex(a, b) if ' RI' in fmt else cmath.rect(10 ** (a / 20) if ' DB' in fmt else a, math.radians(b))
        caps.append(((1 - s) / (1 + s) / 50).imag / (2 * math.pi * f))
    return caps


def pdk_workspace(ws, kit):
    """A workspace on the PDK as circuitRF imports it. The PDK's HBT cards name ngspice's built-in
    VBIC (level 9); the kit's compiled VBIC 1.3 is declared to stand in for it."""
    json.dump({"FormatVersion": 2, "LibraryRefs": [], "KnownFiles": []}, open(f'{ws}/.cws', 'w'))
    crf('import', 'pdk', PDK, '--into', ws)
    cws = json.load(open(f'{ws}/.cws'))
    cws['PdkRefs'][0]['Settings']['standIns'] = [dict(STAND_IN, file=f'{kit}/models/osdi/vbic_1p3_5t.osdi')]
    json.dump(cws, open(f'{ws}/.cws', 'w'), indent=1)


def pdk_bench(ws, name, libs, insts, analysis, verb, *args):
    """The PDK's own parts (pdk://ihp-sg13g2/<part>) placed in one bench with the corners of the .lib
    lines `libs` selected, extracted, and wired. Each of insts is (part, parameters, nodes, lines):
    nodes are the extracted line's nodes in order (a substrate global after them goes to ground),
    lines the sources around it. One bench per corner and temperature: every extract and run loads
    the whole imported PDK, about 10 s."""
    os.makedirs(f'{ws}/{name}/schematic')
    json.dump({"FormatVersion": 1, "Parameters": [], "IsTestBench": True, "Terminals": [], "NumPorts": 0},
              open(f'{ws}/{name}/.ccell', 'w'))
    comps = [{"InstanceName": f"X{k}", "Symbol": "Generic", "X": 0, "Y": 400 * k, "Rotation": "R0",
              "MirrorX": False, "Disable": "None", "Parameters": [par(n, str(v), True) for n, v in p.items()],
              "CellRef": 'pdk://ihp-sg13g2/' + part} for k, (part, p, _, _) in enumerate(insts)]
    csch = f'{ws}/{name}/schematic/{name}.csch'
    json.dump({"FormatVersion": 2, "CellName": name, "GridSize": 100, "GridSnap": True, "AuthorGridDivisor": 20,
               "Components": comps, "Wires": [], "NetLabels": [], "Dots": [], "CanvasObjects": [],
               "View": {"PanX": 0, "PanY": 0, "Zoom": 1}, "Analyses": [],
               "CornerSelections": {'ihp-sg13g2|libs.tech/ngspice/models/' + l.split()[1]: l.split()[2] for l in libs}},
              open(csch, 'w'), indent=1)
    cnl = f'{ws}/{name}.cnl'
    crf('netlist', csch, '-o', cnl)
    s = open(cnl).read()
    for k, (_, _, nodes, lines) in enumerate(insts):
        m = re.search(rf'^(\S+:X{k})\s+(.*)$', s, re.M)
        tok = m.group(2).split()
        n = sum('=' not in t for t in tok)
        line = ' '.join([m.group(1)] + nodes + ['0'] * (n - len(nodes)) + [t for t in tok if '=' in t])
        s = s.replace(m.group(0), line + '\n' + '\n'.join(lines))
    open(cnl, 'w').write(s + '\n' + analysis + '\n')
    return crf(verb, cnl, *args)


def pdk_dc(ws, queue, rows):
    """The queued DC cases on the PDK's own parts, one bench per (corner, temperature). A case is
    (.lib line, part, parameters, nets, {net: volts}, [(label, net, reference, tol, floor, f)]):
    nets are the part's nodes in order; each source's probe gives the current into the part at that
    net, and f(current) is compared with the reference."""
    for (corner, temp), cases in queue.items():
        insts, todo = [], []
        for k, (libline, part, p, nets, volts, checks) in enumerate(cases):
            u = lambda n: n if n == '0' else f'{n}_{k}'
            insts.append((part, p, [u(n) for n in nets],
                          [f'Vdc:V{u(n)} s{u(n)} 0 Vdc={v} V\nIProbe:I{u(n)} s{u(n)} {u(n)}' for n, v in volts.items()]))
            todo += [(label, f'I{u(net)}', ref, tol, floor, f) for label, net, ref, tol, floor, f in checks]
        got = currents(pdk_bench(ws, f'P{corner}_{temp}', {c[0] for c in cases}, insts, 'analysis DC1 type=dc',
                                 'dc', '--set', f'temp={temp}'))
        for label, probe, ref, tol, floor, f in todo:
            check('pdk:// ' + label, f(got[probe]), ref, tol, rows, floor)


def run(kit, ws, pws):
    rows, queue = [], {}
    q = lambda corner, temp, *case: queue.setdefault((corner, temp), []).append(case)
    same = lambda i: i
    # ---- HBTs
    hbt_cases = [('npn13G2', {'Nx': 1}), ('npn13G2', {'Nx': 2}), ('npn13G2', {'Nx': 8}),
                 ('npn13G2l', {'Nx': 1}), ('npn13G2l', {'Nx': 4, 'le': 5e-6}),
                 ('npn13G2v', {'Nx': 1}), ('npn13G2v', {'Nx': 8}),
                 ('npn13G2', {'Nx': 2, 'corner': 1}), ('npn13G2', {'Nx': 2, 'corner': 2}),
                 ('npn13G2v', {'Nx': 8, 'corner': 2}),
                 ('npn13G2', {'Nx': 2, 'T': 85}), ('npn13G2', {'Nx': 2, 'selft': 0})]
    for cell, p in hbt_cases:
        for vbe in (0.80, 0.88):
            def ex(s, vbe=vbe):
                vsource(s, 1000, 'nb', vbe, 'IB'); vsource(s, 2000, 'nc', 1.5, 'IC')
            b = bench(ws, kit, cell, p, {'c': 'nc', 'b': 'nb', 'e': '0', 'bn': '0'},
                      [{"Type": "dc", "Name": "DC1", "Enabled": True}], ex)
            got = currents(crf('dc', b))
            corner, temp = p.get('corner', 0), p.get('T', 27)
            inst = ' '.join(f'{k}={v}' for k, v in p.items() if k not in ('corner', 'T'))
            ref = ngspice([f'* {cell}', lib('hbt', corner), f'.temp {temp}', f'VB b 0 {vbe}', 'VC c 0 1.5',
                           f'X1 c b 0 0 {cell} {inst}', '.control', 'op', 'print -i(VC)', 'print -i(VB)', '.endc'])
            tag = f'{cell} {inst} {CNAME[corner]} {temp}C VBE={vbe}'
            # 2 % or 10 nA: at sub-uA base currents with self-heating circuitRF's DC
            # differs from ngspice by a few nA (not the kit: the bare OSDI does the
            # same), and at high power the VBIC 1.3 source's temperature-dependent
            # rth differs from ngspice's built-in VBIC by up to ~1.5 %.
            check(tag + '  Ic', got['IC'], ref['-i(vc)'].real, 0.02, rows, 10e-9)
            check(tag + '  Ib', got['IB'], ref['-i(vb)'].real, 0.02, rows, 10e-9)
            q(corner, temp, lib('hbt', corner), cell, {k: v for k, v in p.items() if k not in ('corner', 'T')},
              ['nc', 'nb', '0', '0'], {'nb': vbe, 'nc': 1.5},
              [(tag + '  Ic', 'nc', ref['-i(vc)'].real, 0.02, 10e-9, same),
               (tag + '  Ib', 'nb', ref['-i(vb)'].real, 0.02, 10e-9, same)])
            if 'selft' in p:        # the compiled device keeps the PDK's selft=1
                continue
            # the same device compiled whole (harmonicaRF's DUT): only Nx (le), corner and temp
            ext = ' '.join(f'{k}={v}' for k, v in p.items() if k != 'T')
            open(f'{ws}/osdi.cnl', 'w').write(
                f'Vdc:VB sb 0 Vdc={vbe} V\nIProbe:IB sb nb\nVdc:VC sc 0 Vdc=1.5 V\nIProbe:IC sc nc\n'
                f'ExtDevice:DUT nb nc 0 Provider=VerilogA|{kit}/models/osdi/{cell}.osdi Type={cell} {ext} temp={temp}\n'
                'analysis DC1 type=dc\n')
            got = currents(crf('dc', f'{ws}/osdi.cnl'))
            check(tag + '  Ic .osdi', got['IC'], ref['-i(vc)'].real, 0.02, rows, 10e-9)
            check(tag + '  Ib .osdi', got['IB'], ref['-i(vb)'].real, 0.02, rows, 10e-9)
    # circuitRF's ngspice route on the same cell: a gap (GAPS) while it is wrong or refused
    b = bench(ws, kit, 'npn13G2', {'Nx': 1}, {'c': 'nc', 'b': 'nb', 'e': '0', 'bn': '0'},
              [{"Type": "dc", "Name": "DC1", "Enabled": True, "Solver": "ngspice"}],
              lambda s: (vsource(s, 1000, 'nb', 0.8, 'IB'), vsource(s, 2000, 'nc', 1.5, 'IC')))
    try:
        got = currents(crf('dc', b)).get('IC', math.nan)
    except RuntimeError:
        got = math.nan
    ref = ngspice(['* npn13G2', lib('hbt', 0), '.temp 27', 'VB b 0 0.8', 'VC c 0 1.5', 'X1 c b 0 0 npn13G2 Nx=1',
                   '.control', 'op', 'print -i(VC)', '.endc'])
    check(NGSPICE_ROW, got, ref['-i(vc)'].real, 0.02, rows, 10e-9)
    # ---- resistors
    res_cases = [('rsil', {'w': 0.5e-6, 'l': 0.5e-6}), ('rsil', {'w': 2e-6, 'l': 20e-6}),
                 ('rsil', {'w': 2e-6, 'l': 20e-6, 'corner': 1}),
                 ('rppd', {'w': 0.5e-6, 'l': 0.5e-6}), ('rppd', {'w': 1e-6, 'l': 10e-6, 'b': 2}),
                 ('rppd', {'w': 1e-6, 'l': 10e-6, 'corner': 2}),
                 ('rhigh', {'w': 0.5e-6, 'l': 0.96e-6}), ('rhigh', {'w': 1e-6, 'l': 10e-6, 'b': 1}),
                 ('rhigh', {'w': 1e-6, 'l': 10e-6, 'corner': 1})]
    for cell, p in res_cases:
        b = bench(ws, kit, cell, p, {'1': 'n1', '2': '0', 'bn': '0'},
                  [{"Type": "dc", "Name": "DC1", "Enabled": True}],
                  lambda s: vsource(s, 1000, 'n1', 0.1, 'IR'))
        got = 0.1 / currents(crf('dc', b))['IR']
        corner = p.get('corner', 0)
        inst = ' '.join(f'{k}={v}' for k, v in p.items() if k != 'corner')
        ref = ngspice([f'* {cell}', lib('res', corner), 'V1 n1 0 0.1', f'X1 n1 0 0 {cell} {inst}',
                       '.control', 'op', 'print -i(V1)', '.endc'])
        check(f'{cell} {inst} {CNAME[corner]}  R', got, 0.1 / ref['-i(v1)'].real, 0.01, rows)
        q(corner, 27, lib('res', corner), cell, {k: v for k, v in p.items() if k != 'corner'}, ['n1', '0'],
          {'n1': 0.1}, [(f'{cell} {inst} {CNAME[corner]}  R', 'n1', 0.1 / ref['-i(v1)'].real, 0.01, 0, lambda i: 0.1 / i)])
    # ---- MOSFETs: Id in saturation and in triode
    mos_cases = [('sg13_lv_nmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1}), ('sg13_lv_nmos', {'w': 10e-6, 'l': 0.13e-6, 'ng': 4}),
                 ('sg13_lv_nmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1, 'corner': 1}),
                 ('sg13_lv_nmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1, 'corner': 2}),
                 ('sg13_lv_nmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1, 'corner': 3}),
                 ('sg13_lv_nmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1, 'corner': 4}),
                 ('sg13_lv_pmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1}), ('sg13_lv_pmos', {'w': 4e-6, 'l': 0.5e-6, 'ng': 2, 'corner': 2}),
                 ('sg13_lv_pmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1, 'corner': 3}),
                 ('sg13_lv_pmos', {'w': 1e-6, 'l': 0.13e-6, 'ng': 1, 'corner': 4}),
                 ('sg13_hv_nmos', {'w': 1e-6, 'l': 0.45e-6, 'ng': 1}), ('sg13_hv_nmos', {'w': 4e-6, 'l': 0.45e-6, 'ng': 2, 'corner': 1}),
                 ('sg13_hv_pmos', {'w': 1e-6, 'l': 0.4e-6, 'ng': 1}), ('sg13_hv_pmos', {'w': 4e-6, 'l': 0.4e-6, 'ng': 2, 'corner': 2}),
                 ('sg13_hv_nmos', {'w': 4e-6, 'l': 0.45e-6, 'ng': 2, 'corner': 3}),
                 ('sg13_hv_pmos', {'w': 4e-6, 'l': 0.4e-6, 'ng': 2, 'corner': 4})]
    # the RF cells: the PDK's subckt at rfmode=1 in ngspice; circuitRF's import cannot pick that card (GAPS)
    mos_cases += [('sg13_lv_rf_nmos', {'w': 10e-6, 'l': 0.13e-6, 'ng': 4}), ('sg13_lv_rf_pmos', {'w': 4e-6, 'l': 0.13e-6, 'ng': 2}),
                  ('sg13_hv_rf_nmos', {'w': 4e-6, 'l': 0.45e-6, 'ng': 2}),
                  ('sg13_hv_rf_pmos', {'w': 4e-6, 'l': 0.4e-6, 'ng': 2, 'corner': 2}),
                  ('sg13_lv_rf_nmos', {'w': 10e-6, 'l': 0.13e-6, 'ng': 4, 'corner': 3}),
                  ('sg13_hv_rf_pmos', {'w': 4e-6, 'l': 0.4e-6, 'ng': 2, 'corner': 4})]
    for cell, p in mos_cases:
        sg, vdd, fam = (-1 if 'pmos' in cell else 1), (1.2 if '_lv_' in cell else 3.3), cell[5:7]
        corner = p.get('corner', 0)
        inst = ' '.join(f'{k}={v}' for k, v in p.items() if k != 'corner')
        rf = ' rfmode=1' if '_rf_' in cell else ''
        for vgs, vds in ((vdd / 2, vdd), (vdd, 0.1)):
            def ex(s, vgs=vgs, vds=vds):
                vsource(s, 1000, 'ng', sg * vgs, 'IG'); vsource(s, 2000, 'nd', sg * vds, 'ID')
            b = bench(ws, kit, cell, p, {'d': 'nd', 'g': 'ng', 's': '0', 'b': '0'},
                      [{"Type": "dc", "Name": "DC1", "Enabled": True}], ex)
            got = currents(crf('dc', b))['ID']
            ref = ngspice([f'* {cell}', f'.lib cornerMOS{fam}.lib mos_{MOSC[corner]}',
                           f'VG g 0 {sg * vgs}', f'VD d 0 {sg * vds}', f'X1 d g 0 0 {cell.replace("_rf_", "_")} {inst}{rf}',
                           '.control', 'op', 'print -i(VD)', '.endc'])
            check(f'{cell} {inst} {MOSC[corner]} VGS={vgs:g} VDS={vds:g}  Id', got,
                  ref['-i(vd)'].real, 0.01, rows, 1e-9)
            if rf:
                continue
            q(corner, 27, f'.lib cornerMOS{fam}.lib mos_{MOSC[corner]}', cell,
              {k: v for k, v in p.items() if k != 'corner'}, ['nd', 'ng', '0', '0'], {'ng': sg * vgs, 'nd': sg * vds},
              [(f'{cell} {inst} {MOSC[corner]} VGS={vgs:g} VDS={vds:g}  Id', 'nd',
                ref['-i(vd)'].real, 0.01, 1e-9, same)])
    # ---- MOSFETs below threshold: Id against ngspice, 1 % with no floor, from DC (rows in GAPS while circuitRF's
    # DC is loose) and from the operating point of a 1 ps transient (the drain current at Stop, as tran prints it)
    tran = {"Type": "tran", "Name": "TR1", "Enabled": True, "TranStop": "1p", "TranStep": "1p"}
    for cell, p, vgs_list, vds in SUBVT:
        sg, fam, inst = (-1 if 'pmos' in cell else 1), cell[5:7], ' '.join(f'{k}={v}' for k, v in p.items())
        for vgs in vgs_list:
            def ex(s, vgs=vgs):
                vsource(s, 1000, 'ng', sg * vgs, 'IG'); vsource(s, 2000, 'nd', sg * vds, 'ID')
            ref = ngspice([f'* {cell}', f'.lib cornerMOS{fam}.lib mos_tt', f'VG g 0 {sg * vgs}', f'VD d 0 {sg * vds}',
                           f'X1 d g 0 0 {cell} {inst}', '.control', 'op', 'print -i(VD)', '.endc'])['-i(vd)'].real
            label = SUBVT_LABEL.format(cell, inst, vgs, vds)
            nets = {'d': 'nd', 'g': 'ng', 's': '0', 'b': '0'}
            check(label, currents(crf('dc', bench(ws, kit, cell, p, nets, [{"Type": "dc", "Name": "DC1",
                                                                            "Enabled": True}], ex)))['ID'], ref, 0.01, rows)
            out = crf('tran', bench(ws, kit, cell, p, nets, [tran], ex))
            check(label + ' tran', float(re.search(r'^\s*ID\s+(\S+)\s', out, re.M)[1]), ref, 0.01, rows)
    # ---- C at 1 GHz from S11: the MIM capacitor, and the MOS drain (its junction and overlap
    # capacitance, from the subckt's geometry formulas, for odd and even ng)
    caps = [('cap_cmim', p, {'PLUS': 'n1', 'MINUS': '0'}, lib('cap', p.get('corner', 0)))
            for p in ({'w': 7e-6, 'l': 7e-6}, {'w': 20e-6, 'l': 30e-6}, {'w': 20e-6, 'l': 30e-6, 'corner': 2})]
    caps += [(c, p, {'d': 'n1', 'g': '0', 's': '0', 'b': '0'}, f'.lib cornerMOS{c[5:7]}.lib mos_tt')
             for c, p in (('sg13_lv_nmos', {'w': 10e-6, 'l': 0.13e-6, 'ng': 1}),
                          ('sg13_lv_nmos', {'w': 10e-6, 'l': 0.13e-6, 'ng': 4}),
                          ('sg13_hv_pmos', {'w': 10e-6, 'l': 0.4e-6, 'ng': 3}))]
    capq = {}
    for cell, p, nets, libline in caps:
        def ex(s):
            s.comp('P1', 'TermG', 1000, 2000, [par('Num', '1', True), par('Z', '50', True)])
            s.stub(1000, 1800, 0, -100, 'n1'); s.stub(1000, 2200, 0, 100, '0')
        b = bench(ws, kit, cell, p, nets,
                  [{"Type": "sp", "Name": "SP1", "Enabled": True,
                    "Sweeps": [{"StartExpr": "1", "StopExpr": "1", "NumPoints": 1, "Mode": "PointCount",
                                "Kind": "Linear", "StartUnit": "GHz", "StopUnit": "GHz"}]}], ex)
        with tempfile.TemporaryDirectory() as t:
            crf('sparam', b, '-o', f'{t}/c.s1p')
            got, = caps_from_snp(f'{t}/c.s1p')
        corner = p.get('corner', 0)
        inst = ' '.join(f'{k}={v}' for k, v in p.items() if k != 'corner')
        ref = ngspice([f'* {cell}', libline, 'V1 n1 0 dc 0 ac 1', f'X1 {" ".join(nets.values())} {cell} {inst}',
                       '.control', 'ac lin 1 1e9 1e9', 'print i(V1)', '.endc'])
        cref = -ref['i(v1)'].imag / (2 * math.pi * 1e9)
        check(f'{cell} {inst} {libline.split()[-1]}  C', got, cref, 0.01, rows)
        capq.setdefault(corner, []).append((libline, cell, {k: v for k, v in p.items() if k != 'corner'},
                                            list(nets.values()), f'{cell} {inst} {libline.split()[-1]}  C', cref))
    # the same cases on the PDK's own parts: DC, then C with a port on each part of a corner
    pdk_dc(pws, queue, rows)
    for corner, cs in capq.items():
        u = lambda n, k: n if n == '0' else f'{n}_{k}'
        insts = [(cell, p, [u(n, k) for n in nets], [f'Port:P{k + 1} {u(nets[0], k)} 0 Num={k + 1} Z=50 Ohm'])
                 for k, (_, cell, p, nets, _, _) in enumerate(cs)]
        with tempfile.TemporaryDirectory() as t:
            out = f'{t}/c.s{len(cs)}p'
            pdk_bench(pws, f'C{corner}', {c[0] for c in cs}, insts,
                      'analysis SP1 type=sparam start=1 stop=1 npts=1 Unit=GHz', 'sparam', '-o', out)
            for (_, _, _, _, label, cref), got in zip(cs, caps_from_snp(out)):
                check('pdk:// ' + label, got, cref, 0.01, rows)
    extras(kit, ws, rows)
    hb(kit, ws, rows)
    noise(kit, ws, pws, rows)
    rf_mos(kit, ws, pws, rows)
    osc(kit, ws, rows)
    statistics(kit, ws, pws, rows)
    varactor(kit, ws, rows)
    return rows


def extras(kit, ws, rows):
    """The cells made of SPICE primitives (ESD and antenna diodes, Schottky, pnpMPA, taps) and the five-terminal HBTs,
    against the PDK's subcircuits in ngspice: DC currents at a forward bias, a diode's C at 1 GHz under reverse bias,
    and each _5t HBT's Ic, Ib and temperature rise V(t) with t open (as the four-terminal cell), and its Ic with t
    grounded (no self-heating)."""
    terms = lambda cell: [t['Name'] for t in json.load(open(f'{kit}/{cell}/.ccell'))['Terminals']]
    inst = lambda p: ' '.join(f'{k}={v}' for k, v in p.items() if k != 'corner')
    DIO = ('.lib cornerDIO.lib dio_' + c for c in ('tt', 'ff', 'ss'))
    DIO = dict(enumerate(DIO))

    def ng(cell, p):          # the PDK's pnpMPA takes its emitter area and perimeter, the kit cell w and l
        if cell != 'pnpMPA' or 'w' not in p:
            return inst(p)
        return f"a={p['w'] * p['l']:g} p={2 * (p['w'] + p['l']):g}"

    def dc_case(cell, p, libline, nets, src, checks, tol=0.01, floor=1e-12, vt=None):
        """src: net -> volts, each through a probe I<net>; checks: nets whose current into the cell is compared."""
        def ex(s):
            for k, (n, v) in enumerate(src.items()):
                vsource(s, 1000 * (k + 1), n, v, 'I' + n)
        out = crf('dc', bench(ws, kit, cell, p, nets, [{"Type": "dc", "Name": "DC1", "Enabled": True}], ex))
        got = currents(out)
        ref = ngspice([f'* {cell}', libline] + [f'V{n} {n} 0 {v}' for n, v in src.items()] +
                      [f'X1 {" ".join(nets[t] for t in terms(cell))} {cell} {ng(cell, p)}', '.control', 'op'] +
                      [f'print -i(V{n})' for n in checks] + ([f'print v({vt})'] if vt else []) + ['.endc'])
        tag = f'{cell} {inst(p)} {libline.split()[-1]} ' + ' '.join(f'{n}={v:g}' for n, v in src.items() if v)
        for n in checks:
            check(f'{tag}  I({n})', got['I' + n], ref[f'-i(v{n})'].real, tol, rows, floor)
        if vt:
            sec = out.split('Node voltages:')[1].split('Probe currents')[0]
            v = float(re.search(rf'^\s*{vt}\s+(\S+)\s*$', sec, re.M)[1])
            check(f'{tag}  dT K', v, ref[f'v({vt})'].real, tol, rows)

    def c_case(cell, p, libline, nets, src):
        """C at 1 GHz at the net n1 (a 50-ohm port, 0 V DC) with the other nets held at src."""
        def ex(s):
            s.comp('P1', 'TermG', 500, 2000, [par('Num', '1', True), par('Z', '50', True)])
            s.stub(500, 1800, 0, -100, 'n1'); s.stub(500, 2200, 0, 100, '0')
            for k, (n, v) in enumerate(src.items()):
                vsource(s, 1000 * (k + 1), n, v, 'I' + n)
        b = bench(ws, kit, cell, p, nets, [{"Type": "sp", "Name": "SP1", "Enabled": True, "Sweeps": [
            {"StartExpr": "1", "StopExpr": "1", "NumPoints": 1, "Mode": "PointCount", "Kind": "Linear",
             "StartUnit": "GHz", "StopUnit": "GHz"}]}], ex)
        with tempfile.TemporaryDirectory() as t:
            crf('sparam', b, '-o', f'{t}/c.s1p')
            got, = caps_from_snp(f'{t}/c.s1p')
        ref = ngspice([f'* {cell}', libline, 'V1 n1 0 dc 0 ac 1'] + [f'V{n} {n} 0 {v}' for n, v in src.items()] +
                      [f'X1 {" ".join(nets[t] for t in terms(cell))} {cell} {inst(p)}',
                       '.control', 'ac lin 1 1e9 1e9', 'print i(V1)', '.endc'])
        check(f'{cell} {inst(p)} {libline.split()[-1]} ' + ' '.join(f'{n}={v:g}' for n, v in src.items()) + '  C 1 GHz',
              got, -ref['i(v1)'].imag / (2 * math.pi * 1e9), 0.01, rows)

    # Forward current, 5 %: circuitRF's Diode has neither ngspice's high-injection knee (ikf, which divides the
    # current by 1 + sqrt(I/(ikf*area))) nor the factor ((1 - V/vj)^2 + 0.005)^(m/2) ngspice puts on the
    # recombination current (isr). The ESD diodes have both, and come out 2.5 % (to VDD) and 4.3 % (to VSS) high at
    # 0.7 V; the antenna diodes' knee is so low (14 uA for 100 um2) that they are compared at 0.5 V, in the nA.
    # The Schottky's knee is 22 mA for its default anode: 0.3 % at 0.2 V, 1.5 % at 0.35 V (20 uA).
    for cell in ('diodevdd_2kv', 'diodevdd_4kv', 'diodevss_2kv', 'diodevss_4kv'):
        s = 1 if 'vdd' in cell else -1          # PAD forward: above VDD, or below VSS
        dc_case(cell, {}, DIO[0], {'VDD': '0', 'PAD': 'np', 'VSS': '0'}, {'np': s * 0.7}, ['np'], 0.05)
        rail = {'VDD': 'nr', 'PAD': 'n1', 'VSS': '0'} if s > 0 else {'VDD': '0', 'PAD': 'n1', 'VSS': 'nr'}
        c_case(cell, {}, DIO[0], rail, {'nr': s * 1.2})
    for cell in ('dantenna', 'dpantenna'):
        p = {'w': 10e-6, 'l': 10e-6}
        dc_case(cell, p, DIO[0], {'1': 'na', '2': '0'}, {'na': 0.5}, ['na'], 0.05)
        c_case(cell, p, DIO[0], {'1': 'nr', '2': 'n1'}, {'nr': -1.0})
    for p, v, c in (({}, 0.2, 0), ({}, 0.35, 0), ({'Nx': 2, 'Ny': 2}, 0.3, 0), ({}, 0.3, 1), ({}, 0.3, 2)):
        dc_case('schottky_nbl1', dict(p, corner=c), DIO[c], {'A': 'na', 'C': '0', 'S': '0'}, {'na': v}, ['na'], 0.05)
    c_case('schottky_nbl1', {'Nx': 2}, DIO[0], {'A': 'n1', 'C': 'nr', 'S': '0'}, {'nr': 1.0})
    for p in ({}, {'w': 2e-6, 'l': 4e-6}, {'corner': 1}, {'corner': 2}):
        dc_case('pnpMPA', p, lib('hbt', p.get('corner', 0)), {'c': 'nc', 'b': 'nb', 'e': 'ne'},
                {'nc': -1.0, 'nb': 0, 'ne': 0.75}, ['nc', 'nb'])
    for cell in ('ntap1', 'ptap1'):
        dc_case(cell, {}, lib('res', 0), {'1': 'n1', '2': '0'}, {'n1': 0.1}, ['n1'])
    # the five-terminal HBTs: t open (the PDK's 1 GOhm to ground) as the four-terminal cell, with its temperature
    # rise; and t grounded. 2 %: the VBIC 1.3 source's temperature-dependent rth (see the HBT rows).
    for cell, p in (('npn13G2_5t', {'Nx': 1}), ('npn13G2l_5t', {'Nx': 2}), ('npn13G2v_5t', {'Nx': 2})):
        nets = {'c': 'nc', 'b': 'nb', 'e': '0', 'bn': '0', 't': 'nt'}
        dc_case(cell, p, lib('hbt', 0), nets, {'nb': 0.88, 'nc': 1.5}, ['nc', 'nb'], 0.02, 10e-9, vt='nt')
    dc_case('npn13G2_5t', {'Nx': 1}, lib('hbt', 0), {'c': 'nc', 'b': 'nb', 'e': '0', 'bn': '0', 't': '0'},
            {'nb': 0.88, 'nc': 1.5}, ['nc', 'nb'], 0.02, 10e-9)


def sparams_from_s2p(path):
    """(f in Hz, [S11, S21, S12, S22]) per row of a two-port Touchstone file's network block."""
    opt = next(l for l in open(path) if l.startswith('#')).upper().split()
    hz = next({'HZ': 1, 'KHZ': 1e3, 'MHZ': 1e6, 'GHZ': 1e9}[t] for t in opt if t in ('HZ', 'KHZ', 'MHZ', 'GHZ'))
    cx = (lambda a, b: complex(a, b)) if 'RI' in opt else \
        (lambda a, b: cmath.rect(10 ** (a / 20) if 'DB' in opt else a, math.radians(b)))
    v = [[float(x) for x in l.split('!')[0].split()] for l in open(path) if l.strip() and l[0] not in '!#']
    return [(x[0] * hz, [cx(x[1 + 2 * k], x[2 + 2 * k]) for k in range(4)]) for x in v if len(x) == 9]


def rf_mos(kit, ws, pws, rows):
    """The RF MOS cells between two 50-ohm ports through ideal bias tees (gate port 1, drain port 2), 1 to
    100 GHz at 16.85 C: S11 and S21 of each, and the noise parameters of the 1.2 V NMOS, against ngspice's
    .sp with donoise on the PDK's subckt at rfmode=1 (the same compiled PSP 103 NQS), its card's swnqs set
    to 0 as the cells' default nqs=0 does. Two gaps: the 1.2 V NMOS at nqs=1 against the PDK's full model,
    and the PDK's own part at rfmode=1 as circuitRF imports it (pdk://), whose .if on rfmode circuitRF's
    import settles once, giving it the plain card. Errors are complex: |got - ref| / |ref|."""
    f = (1e9, 34e9, 67e9, 100e9)
    ports = ['Vp1 p1 0 dc 0 ac 1 portnum 1 z0 50', 'Vp2 p2 0 dc 0 ac 0 portnum 2 z0 50']
    tees = lambda vg, vd: ['C1 p1 nb 1u', 'L1 nb sb 1u', f'VB sb 0 {vg}', 'C2 p2 nc 1u', 'L2 sc nc 1u', f'VC sc 0 {vd}']
    crf_tees = lambda vg, vd: ['Port:P1 p1 0 Num=1 Z=50 Ohm', 'Port:P2 p2 0 Num=2 Z=50 Ohm',
                               'C:CB1 p1 nb C=1 uF', 'L:LB1 nb sb L=1 uH', f'Vdc:VB sb 0 Vdc={vg} V',
                               'C:CB2 nc p2 C=1 uF', 'L:LC nc sc L=1 uH', f'Vdc:VC sc 0 Vdc={vd} V']
    sp = f'analysis SP1 type=sparam start=1 stop=100 npts={len(f)} Unit=GHz Noise=yes'
    cases = [('sg13_lv_rf_nmos', {'w': 10e-6, 'l': 0.13e-6, 'ng': 4}, 0.6, 1.2),
             ('sg13_lv_rf_pmos', {'w': 10e-6, 'l': 0.13e-6, 'ng': 4}, -0.6, -1.2),
             ('sg13_hv_rf_nmos', {'w': 10e-6, 'l': 0.45e-6, 'ng': 4}, 1.5, 3.0),
             ('sg13_hv_rf_pmos', {'w': 10e-6, 'l': 0.4e-6, 'ng': 4}, -1.5, -3.0)]
    cx = lambda tag, got, ref: rows.append((tag, abs(got), abs(ref), abs(got - ref) / abs(ref), abs(got - ref) <= 1e-3 * abs(ref)))
    with tempfile.TemporaryDirectory() as t:
        for cell, p, vg, vd in cases:
            pdk, fam = cell.replace('_rf_', '_'), cell[5:7]
            inst = ' '.join(f'{k}={v}' for k, v in p.items())
            b = bench(ws, kit, cell, dict(p, T=16.85), {'d': 'nc', 'g': 'nb', 's': '0', 'b': '0'}, [])
            crf('netlist', b, '-o', f'{t}/k.cnl')
            open(f'{t}/k.cnl', 'a').write('\n' + '\n'.join(crf_tees(vg, vd) + [sp]) + '\n')
            crf('sparam', f'{t}/k.cnl', '-o', f'{t}/k.s2p', '--set', 'temp=16.85')
            deck = [f'* {cell}', f'.lib cornerMOS{fam}.lib mos_tt', '.temp 16.85',
                    f'X1 nc nb 0 0 {pdk} {inst} rfmode=1'] + ports + tees(vg, vd)
            card = 'x1:' + pdk.replace('sg13_', 'sg13g2_') + '_psp_rf'
            ng = ngspice_sp(deck, f, [f'altermod {card} swnqs=0'])
            got = sparams_from_s2p(f'{t}/k.s2p')
            if [round(g[0]) for g in got] != [round(x) for x in f]:
                raise RuntimeError(f'{cell}: S-parameters at {[g[0] for g in got]} Hz, not at {f}')
            for k, (fk, s) in enumerate(got):
                for name, i in (('S11', 0), ('S21', 1)):
                    cx(f'{cell} {inst} SP {fk / 1e9:g} GHz  {name}', s[i], ng[f's_{name[1]}_{name[2]}'][k])
            if cell == 'sg13_lv_rf_nmos':
                for k, (fk, nfmin, gopt, rn, r) in enumerate(noise_from_snp(f'{t}/k.s2p')):
                    tag = f'{cell} {inst} SP noise {fk / 1e9:g} GHz'
                    check(tag + '  NFmin dB', nfmin, ng['nfmin'][k].real, 1e-3, rows)
                    check(tag + '  Rn ohm', rn * r, ng['rn'][k].real, 1e-3, rows)
                    cx(tag + '  Sopt', gopt, ng['sopt'][k])
                ref100 = ngspice_sp(deck, f)['s_2_1'][-1]        # the PDK's full model: NQS on
                b = bench(ws, kit, cell, dict(p, T=16.85, nqs=1), {'d': 'nc', 'g': 'nb', 's': '0', 'b': '0'}, [])
                crf('netlist', b, '-o', f'{t}/q.cnl')
                open(f'{t}/q.cnl', 'a').write('\n' + '\n'.join(crf_tees(vg, vd) + [sp]) + '\n')
                crf('sparam', f'{t}/q.cnl', '-o', f'{t}/q.s2p', '--set', 'temp=16.85')
                cx(f'{cell} {inst} nqs=1 SP 100 GHz  S21', sparams_from_s2p(f'{t}/q.s2p')[-1][1][1], ref100)
        # the PDK's own part at rfmode=1, as circuitRF imports it
        pdk_bench(pws, 'RF_nmos', {'.lib cornerMOSlv.lib mos_tt'},
                  [('sg13_lv_nmos', {'w': 1e-5, 'l': 1.3e-7, 'ng': 4, 'rfmode': 1}, ['nc', 'nb', '0', '0'], crf_tees(0.6, 1.2))],
                  sp, 'sparam', '-o', f'{t}/p.s2p', '--set', 'temp=16.85')
        cx('pdk:// sg13_lv_nmos w=1e-05 l=1.3e-07 ng=4 rfmode=1 SP 100 GHz  S21', sparams_from_s2p(f'{t}/p.s2p')[-1][1][1], ref100)


# ---- corners and statistics: corner=-1 (the workspace's kit corner), and Monte Carlo against ngspice's own
MC_TRIALS = 400
SP1 = [{"Type": "sp", "Name": "SP1", "Enabled": True,
        "Sweeps": [{"StartExpr": "1", "StopExpr": "1", "NumPoints": 1, "Mode": "PointCount",
                    "Kind": "Linear", "StartUnit": "GHz", "StopUnit": "GHz"}]}]
DC1 = [{"Type": "dc", "Name": "DC1", "Enabled": True}]


def select(b, axis, section):
    """Bench b with section chosen on the workspace's kit corner axis (a PDK corner file)."""
    d = json.load(open(b))
    d['CornerSelections'] = {'ihp-sg13g2|libs.tech/ngspice/models/' + axis: section}
    json.dump(d, open(b, 'w'), indent=1)
    return b


def ngspice_mc(lines, probe, analysis, n):
    """n runs of an ngspice deck on the PDK's models, a seed each (reset alone keeps the draws): the values printed."""
    run = [f'setseed {k + 1}\nreset\n{analysis}\nprint {probe}' for k in range(n)]
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/n.cir', 'w').write('\n'.join(['* mc'] + lines + ['.control'] + run + ['.endc', '.end']) + '\n')
        out = subprocess.run(['ngspice', '-b', f'{t}/n.cir'], capture_output=True, text=True, cwd=t).stdout
    return [complex(float(m[0]), float(m[1] or 0))
            for m in re.findall(r'^\S+\s*=\s*([-+0-9.eE]+)(?:,\s*([-+0-9.eE]+))?', out, re.M)]


def crf_mc(b, goal):
    """circuitrf yield mc of bench b, MC_TRIALS Latin-hypercube trials: each trial's value of goal (an expression of the
    DC run), or each trial's S11 when goal is None."""
    import numpy as np
    cnl = b[:-5] + '.cnl'
    crf('netlist', b, '-o', cnl)
    open(cnl, 'a').write('\n' + (f'goal Q = {goal} analysis=DC1 in -1e9 1e9\n' if goal else '') +
                         f'statistics trials={MC_TRIALS} seed=1 sampling=lhs\n')
    crf('yield', 'mc', cnl, '-o', cnl[:-4] + '.yield.npy', '-q')
    a = np.load(cnl[:-4] + '.yield.npy', allow_pickle=True)[0]
    return list(a['goal:Q:worst'] if goal else a['S'].ravel())


def statistics(kit, ws, pws, rows):
    def mos(s, sg=1, vg=0.6, vd=1.2):
        vsource(s, 1000, 'ng', sg * vg, 'IG'); vsource(s, 2000, 'nd', sg * vd, 'ID')
    hvb = lambda s: mos(s, 1, 1.65, 3.3)
    def npn(s):
        vsource(s, 1000, 'nb', 0.8, 'IB'); vsource(s, 2000, 'nc', 1.5, 'IC')
    def port(s):
        s.comp('P1', 'TermG', 1000, 2000, [par('Num', '1', True), par('Z', '50', True)])
        s.stub(1000, 1800, 0, -100, 'n1'); s.stub(1000, 2200, 0, 100, '0')
    mosn, npnn = {'d': 'nd', 'g': 'ng', 's': '0', 'b': '0'}, {'c': 'nc', 'b': 'nb', 'e': '0', 'bn': '0'}
    resn, capn = {'1': 'n1', '2': '0', 'bn': '0'}, {'PLUS': 'n1', 'MINUS': '0'}
    nmos, pmos = {'w': 1e-6, 'l': 0.13e-6, 'ng': 1}, {'w': 1e-6, 'l': 0.13e-6, 'ng': 1}
    hvn, q1 = {'w': 1e-6, 'l': 0.45e-6, 'ng': 1}, {'Nx': 1}
    rsil, cmim = {'w': 2e-6, 'l': 20e-6}, {'w': 7e-6, 'l': 7e-6}
    mosx = lambda c, p, sg=1: f'X1 d g 0 0 {c} ' + ' '.join(f'{k}={v}' for k, v in p.items())
    vmos = lambda sg=1, vg=0.6, vd=1.2: [f'VG g 0 {sg * vg}', f'VD d 0 {sg * vd}']
    vnpn = ['VB b 0 0.8', 'VC c 0 1.5']
    vres, vcap = ['V1 n1 0 0.1'], ['V1 n1 0 dc 0 ac 1']
    res_r, cap_c = (lambda i: 0.1 / i), (lambda y: y.imag / (2 * math.pi * 1e9))
    s2c = lambda s: ((1 - s) / (1 + s) / 50).imag / (2 * math.pi * 1e9)
    # the RF MOSFETs share the plain cards' corner globals and mismatch sigmas; pnpMPA and the Schottky have process
    # statistics (hbt_*_stat, dio_*_stat) and no mismatch draw; the ESD and antenna diodes and the taps have neither
    pnpn, schn = {'c': 'nc', 'b': '0', 'e': 'ne'}, {'A': 'na', 'C': '0', 'S': '0'}
    def pnp(s):
        vsource(s, 1000, 'nc', -1.0, 'IC'); vsource(s, 2000, 'ne', 0.75, 'IE')
    sch = lambda s: vsource(s, 1000, 'na', 0.3, 'IA')
    vpnp, vsch = ['VC c 0 -1.0', 'VE e 0 0.75'], ['VA a 0 0.3']
    # the varactor: both gates on the port (0 V), the well at 1.5 V, at the cell's default size (the PDK subckt's own
    # default, 3 x 0.6 um, differs); its corner globals (sg13g2_hv_svaricap_*) are in the MOS HV corner file, its
    # mismatch (each gate's w and l) in the PDK's *_mismatch sections
    varn, vvar = {'G1': 'n1', 'W': 'nw', 'G2': 'n1', 'bn': '0'}, vcap + ['VW w 0 1.5']
    def varx(s):
        port(s); vsource(s, 2000, 'nw', 1.5, 'IW')

    # corner=-1: the cell reads the corner globals the workspace binds from the corner file chosen there
    follow = [('sg13_lv_nmos', nmos, mosn, mos, 'cornerMOSlv.lib', 'mos_sf', vmos(), mosx('sg13_lv_nmos', nmos), '-i(VD)', 'ID'),
              ('sg13_hv_nmos', hvn, mosn, hvb, 'cornerMOShv.lib', 'mos_fs', vmos(1, 1.65, 3.3), mosx('sg13_hv_nmos', hvn), '-i(VD)', 'ID'),
              ('npn13G2', q1, npnn, npn, 'cornerHBT.lib', 'hbt_wcs', vnpn, 'X1 c b 0 0 npn13G2 Nx=1', '-i(VC)', 'IC'),
              ('rsil', rsil, resn, lambda s: vsource(s, 1000, 'n1', 0.1, 'IR'), 'cornerRES.lib', 'res_bcs', vres,
               'X1 n1 0 0 rsil w=2e-6 l=20e-6', '-i(V1)', 'IR'),
              ('sg13_lv_rf_nmos', nmos, mosn, mos, 'cornerMOSlv.lib', 'mos_sf', vmos(),
               mosx('sg13_lv_nmos', nmos) + ' rfmode=1', '-i(VD)', 'ID'),
              ('pnpMPA', {}, pnpn, pnp, 'cornerHBT.lib', 'hbt_wcs', vpnp, 'X1 c 0 e pnpMPA', '-i(VC)', 'IC'),
              # at 0.2 V, below the high-injection knee circuitRF's Diode does not have (0.3 % at tt, 1.2 % at 0.3 V)
              ('schottky_nbl1', {}, schn, lambda s: vsource(s, 1000, 'na', 0.2, 'IA'), 'cornerDIO.lib', 'dio_ss',
               ['VA a 0 0.2'], 'X1 a 0 0 schottky_nbl1', '-i(VA)', 'IA')]
    for cell, p, nets, ex, axis, sec, src, x, probe, ip in follow:
        b = select(bench(pws, kit, cell, dict(p, corner=-1), nets, DC1, ex), axis, sec)
        got = currents(crf('dc', b))[ip]
        ref = ngspice([f'* {cell}', f'.lib {axis} {sec}'] + src + [x, '.control', 'op', f'print {probe}', '.endc'])
        check(f'{cell} corner=-1, workspace {sec}  I', got, ref[probe.lower()].real, 0.01, rows, 1e-9)
    b = select(bench(pws, kit, 'cap_cmim', dict(cmim, corner=-1), capn, SP1, port), 'cornerCAP.lib', 'cap_wcs')
    with tempfile.TemporaryDirectory() as t:
        crf('sparam', b, '-o', f'{t}/c.s1p')
        got, = caps_from_snp(f'{t}/c.s1p')
    ref = ngspice(['* cap_cmim', '.lib cornerCAP.lib cap_wcs'] + vcap +
                  ['X1 n1 0 cap_cmim w=7e-6 l=7e-6', '.control', 'ac lin 1 1e9 1e9', 'print i(V1)', '.endc'])
    check('cap_cmim corner=-1, workspace cap_wcs  C', got, -ref['i(v1)'].imag / (2 * math.pi * 1e9), 0.01, rows)
    b = select(bench(pws, kit, 'sg13_hv_svaricap', {'corner': -1}, varn, SP1, varx), 'cornerMOShv.lib', 'mos_ss')
    with tempfile.TemporaryDirectory() as t:
        crf('sparam', b, '-o', f'{t}/v.s1p')
        got, = caps_from_snp(f'{t}/v.s1p')
    ref = ngspice(['* svaricap', '.lib cornerMOShv.lib mos_ss'] + vvar +
                  ['X1 n1 w n1 0 sg13_hv_svaricap w=3.74e-6 l=3e-7 Nx=1', '.control', 'ac lin 1 1e9 1e9', 'print i(V1)', '.endc'])
    check('sg13_hv_svaricap corner=-1, workspace mos_ss  C', got, -ref['i(v1)'].imag / (2 * math.pi * 1e9), 0.01, rows)

    # Monte Carlo: process (the PDK's *_stat section chosen in the workspace, corner=-1, mm_ok=0) and mismatch
    # (corner 0, mm_ok=1; ngspice: the *_mismatch section, mm_ok=1), each against ngspice's own over as many runs
    N = MC_TRIALS
    cases = [  # label, cell, kit params, nets, sources, ngspice section, element, probe, analysis, kit goal, f(ng), f(kit)
        ('Id', 'sg13_lv_nmos', dict(nmos, corner=-1, mm_ok=0), mosn, mos, ('cornerMOSlv.lib', 'mos_tt_stat'),
         vmos(), mosx('sg13_lv_nmos', nmos), '-i(VD)', 'op', 'DC1.I("ID")', None, None),
        ('Id', 'sg13_lv_nmos', dict(nmos, mm_ok=1), mosn, mos, ('cornerMOSlv.lib', 'mos_tt_mismatch'),
         vmos(), mosx('sg13_lv_nmos', dict(nmos, mm_ok=1)), '-i(VD)', 'op', 'DC1.I("ID")', None, None),
        ('Id', 'sg13_lv_pmos', dict(pmos, corner=-1, mm_ok=0), mosn, lambda s: mos(s, -1), ('cornerMOSlv.lib', 'mos_tt_stat'),
         vmos(-1), mosx('sg13_lv_pmos', pmos), '-i(VD)', 'op', 'DC1.I("ID")', None, None),
        ('Id', 'sg13_hv_nmos', dict(hvn, mm_ok=1), mosn, hvb, ('cornerMOShv.lib', 'mos_tt_mismatch'),
         vmos(1, 1.65, 3.3), mosx('sg13_hv_nmos', dict(hvn, mm_ok=1)), '-i(VD)', 'op', 'DC1.I("ID")', None, None),
        ('Ic', 'npn13G2', dict(q1, corner=-1, mm_ok=0), npnn, npn, ('cornerHBT.lib', 'hbt_typ_stat'),
         vnpn, 'X1 c b 0 0 npn13G2 Nx=1', '-i(VC)', 'op', 'DC1.I("IC")', None, None),
        ('Ic', 'npn13G2', dict(q1, mm_ok=1), npnn, npn, ('cornerHBT.lib', 'hbt_typ_mismatch'),
         vnpn, 'X1 c b 0 0 npn13G2 Nx=1 mm_ok=1', '-i(VC)', 'op', 'DC1.I("IC")', None, None),
        ('R', 'rsil', dict(rsil, corner=-1, mm_ok=0), resn, lambda s: vsource(s, 1000, 'n1', 0.1, 'IR'),
         ('cornerRES.lib', 'res_stat'), vres, 'X1 n1 0 0 rsil w=2e-6 l=20e-6', '-i(V1)', 'op', 'DC1.I("IR")', res_r, res_r),
        ('R', 'rsil', dict(rsil, mm_ok=1), resn, lambda s: vsource(s, 1000, 'n1', 0.1, 'IR'),
         ('cornerRES.lib', 'res_typ_mismatch'), vres, 'X1 n1 0 0 rsil w=2e-6 l=20e-6 mm_ok=1', '-i(V1)', 'op',
         'DC1.I("IR")', res_r, res_r),
        ('C', 'cap_cmim', dict(cmim, corner=-1, mm_ok=0), capn, port, ('cornerCAP.lib', 'cap_typ_stat'),
         vcap, 'X1 n1 0 cap_cmim w=7e-6 l=7e-6', 'i(V1)', 'ac lin 1 1e9 1e9', None, lambda i: -cap_c(i), s2c),
        ('C', 'cap_cmim', dict(cmim, mm_ok=1), capn, port, ('cornerCAP.lib', 'cap_typ_mismatch'),
         vcap, 'X1 n1 0 cap_cmim w=7e-6 l=7e-6 mm_ok=1', 'i(V1)', 'ac lin 1 1e9 1e9', None, lambda i: -cap_c(i), s2c),
        ('Id', 'sg13_lv_rf_nmos', dict(nmos, mm_ok=1), mosn, mos, ('cornerMOSlv.lib', 'mos_tt_mismatch'),
         vmos(), mosx('sg13_lv_nmos', dict(nmos, mm_ok=1)) + ' rfmode=1', '-i(VD)', 'op', 'DC1.I("ID")', None, None),
        ('Ic', 'pnpMPA', {'corner': -1}, pnpn, pnp, ('cornerHBT.lib', 'hbt_typ_stat'),
         vpnp, 'X1 c 0 e pnpMPA', '-i(VC)', 'op', 'DC1.I("IC")', None, None),
        ('I', 'schottky_nbl1', {'corner': -1}, schn, sch, ('cornerDIO.lib', 'dio_tt_stat'),
         vsch, 'X1 a 0 0 schottky_nbl1', '-i(VA)', 'op', 'DC1.I("IA")', None, None),
        ('C', 'sg13_hv_svaricap', {'corner': -1, 'mm_ok': 0}, varn, varx, ('cornerMOShv.lib', 'mos_tt_stat'),
         vvar, 'X1 n1 w n1 0 sg13_hv_svaricap w=3.74e-6 l=3e-7 Nx=1', 'i(V1)', 'ac lin 1 1e9 1e9', None, lambda i: -cap_c(i), s2c),
        ('C', 'sg13_hv_svaricap', {'mm_ok': 1}, varn, varx, ('cornerMOShv.lib', 'mos_tt_mismatch'),
         vvar, 'X1 n1 w n1 0 sg13_hv_svaricap w=3.74e-6 l=3e-7 Nx=1 mm_ok=1', 'i(V1)', 'ac lin 1 1e9 1e9', None, lambda i: -cap_c(i), s2c)]
    for q, cell, p, nets, ex, (axis, sec), src, x, probe, an, goal, fng, fkit in cases:
        process = p.get('corner') == -1
        b = bench(pws if process else ws, kit, cell, p, nets, SP1 if goal is None else DC1, ex)
        if process:
            select(b, axis, sec)
        got = [(fkit or (lambda v: v))(v) for v in crf_mc(b, goal)]
        ref = [(fng or (lambda v: v))(v if goal is None else v.real)
               for v in ngspice_mc([f'.lib {axis} {sec}'] + src + [x], probe, an, N)]
        mean = lambda v: sum(v) / len(v)
        sd = lambda v: math.sqrt(sum((a - mean(v)) ** 2 for a in v) / (len(v) - 1))
        tag = f'MC {cell} {" ".join(f"{k}={v}" for k, v in p.items())} {sec} N={N}'
        check(f'{tag}  mean {q}', mean(got), mean(ref), 0.02, rows)
        check(f'{tag}  sigma {q}', sd(got), sd(ref), 0.10, rows)


def varactor(kit, ws, rows):
    """sg13_hv_svaricap: C at 1 GHz and Q at 1 and 10 GHz from the admittance into one node, against an ngspice AC
    run of the PDK's subckt: over V(G,W) with the well at 1.5 V, at the corners, a large size and 85 C, one gate
    alone, and from the well (where the well-substrate diode shows). circuitRF feeds the port node's bias through
    1 H behind a 1 uF block (a resistor would add its conductance, and the gate current would move the bias); in
    ngspice the AC source carries it."""
    g2 = {'G1': 'g', 'W': 'w', 'G2': 'g', 'bn': '0'}
    cases = [({}, g2, {'g': 1.5 + v, 'w': 1.5}, 'g', f'G1+G2 V(G,W)={v:g}') for v in (-1.5, -0.5, 0, 0.5, 1.5)]
    cases += [(p, g2, {'g': 1.5, 'w': 1.5}, 'g', 'G1+G2 V(G,W)=0') for p in
              ({'corner': 1}, {'corner': 2}, {'Nx': 4, 'w': 9.74e-6, 'l': 0.8e-6}, {'T': 85})]
    cases += [({}, {'G1': 'g', 'W': 'w', 'G2': 'g2', 'bn': '0'}, {'g': 1.5, 'g2': 1.5, 'w': 1.5}, 'g', 'G1 alone'),
              ({}, {'G1': '0', 'W': 'w', 'G2': '0', 'bn': '0'}, {'w': 1.5}, 'w', 'W, gates at 0 V')]
    for p, nets, dc, port, what in cases:
        def ex(s):
            for k, (n, v) in enumerate(dc.items()):
                x = 1000 + 800 * k
                s.comp(f'V{k}', 'Vdc', x, 2000, [par('Vdc', str(v), True)])
                s.stub(x, 2200, 0, 100, '0')
                s.stub(x, 1800, 0, -100, 'sf' if n == port else n)
            s.two_pin('LF', 'Inductor', 4000, 2000, par('L', '1', True), 'sf', port)
            s.two_pin('CB', 'Capacitor', 4500, 2000, par('C', '1e-6', True), 'p', port)
            s.comp('P1', 'TermG', 5000, 2000, [par('Num', '1', True), par('Z', '50', True)])
            s.stub(5000, 1800, 0, -100, 'p'); s.stub(5000, 2200, 0, 100, '0')
        b = bench(ws, kit, 'sg13_hv_svaricap', p, nets,
                  [{"Type": "sp", "Name": "SP1", "Enabled": True,
                    "Sweeps": [{"StartExpr": "1", "StopExpr": "10", "NumPoints": 2, "Mode": "PointCount",
                                "Kind": "Linear", "StartUnit": "GHz", "StopUnit": "GHz"}]}], ex)
        with tempfile.TemporaryDirectory() as t:
            crf('sparam', b, '-o', f'{t}/v.s1p')
            fmt = next(l for l in open(f'{t}/v.s1p') if l.startswith('#')).upper()
            got = []
            for l in open(f'{t}/v.s1p'):
                if l.strip() and l[0] not in '!#':
                    f, a, c = map(float, l.split()[:3])
                    s11 = complex(a, c) if ' RI' in fmt else cmath.rect(10 ** (a / 20) if ' DB' in fmt else a, math.radians(c))
                    got.append((1 - s11) / (1 + s11) / 50)
        corner, temp = p.get('corner', 0), p.get('T', 27)
        inst = {'w': 3.74e-6, 'l': 3e-7, 'Nx': 1} | {k: v for k, v in p.items() if k not in ('corner', 'T')}
        ref = ngspice([f'* svaricap', f'.lib cornerMOShv.lib mos_{("tt", "ff", "ss")[corner]}', f'.temp {temp}',
                       f'X1 {" ".join(nets.values())} sg13_hv_svaricap ' + ' '.join(f'{k}={v}' for k, v in inst.items())] +
                      [f'V1 {n} 0 dc {v} ac 1' if n == port else f'V{n} {n} 0 {v}' for n, v in dc.items()] +
                      ['.control', 'ac lin 1 1e9 1e9', 'let y1 = -v1#branch', 'print y1',
                       'ac lin 1 10e9 10e9', 'let y10 = -v1#branch', 'print y10', '.endc'])
        tag = f'sg13_hv_svaricap {" ".join(f"{k}={v}" for k, v in p.items() if k != "corner")} ' \
              f'{("tt", "ff", "ss")[corner]} {what}'.replace('  ', ' ')
        check(tag + '  C 1 GHz', got[0].imag / (2 * math.pi * 1e9), ref['y1'].imag / (2 * math.pi * 1e9), 0.01, rows)
        check(tag + '  Q 1 GHz', got[0].imag / got[0].real, ref['y1'].imag / ref['y1'].real, 0.01, rows)
        check(tag + '  Q 10 GHz', got[1].imag / got[1].real, ref['y10'].imag / ref['y10'].real, 0.01, rows)


def osc(kit, ws, rows):
    """The VCO_PhaseNoise example's circuit (npn13G2 Nx=4 common-base Colpitts, 1 nH and 4 ohm tank,
    each MIM capacitor as its 436.2 fF and 55 mOhm): circuitRF's oscillator analysis against an ngspice
    transient on the same compiled VBIC 1.3, for the frequency and the collector's fundamental."""
    b = bench(ws, kit, 'npn13G2', {'Nx': 4}, {'c': 'c', 'b': 'vb', 'e': 'e', 'bn': '0'}, [])
    parts = [('Vdc:VCC vcc 0 Vdc=2.0 V', 'VCC vcc 0 2.0'), ('Vdc:VB sb 0 Vdc=1.6 V', 'VB sb 0 1.6'),
             ('R:RB sb vb R=1k', 'RB sb vb 1k'), ('C:CBB vb 0 C=10 pF', 'CBB vb 0 10p'),
             ('L:L1 vcc t L=1 nH', 'L1 vcc t 1n'), ('R:R1 t c R=4', 'R1 t c 4'), ('R:RE e 0 R=1k', 'RE e 0 1k'),
             ('R:RC1 c m1 R=0.055', 'RC1 c m1 0.055'), ('C:C1 m1 e C=436.2 fF', 'C1 m1 e 436.2f'),
             ('R:RC2 e m2 R=0.055', 'RC2 e m2 0.055'), ('C:C2 m2 0 C=436.2 fF', 'C2 m2 0 436.2f')]
    with tempfile.TemporaryDirectory() as t:
        crf('netlist', b, '-o', f'{t}/o.cnl')
        cnl = open(f'{t}/o.cnl').read()
        open(f'{t}/o.cnl', 'w').write(cnl + '\n'.join([p for p, _ in parts] + [
            'OscProbe:OP1 c 0 Mode=shunt', 'analysis OSC1 type=osc Fguess=10 Unit=GHz MaxHarm=9']) + '\n')
        crf('osc', f'{t}/o.cnl', '-o', f'{t}/o.txt')
        txt = open(f'{t}/o.txt').read()
        fosc = float(re.search(r'^# OSC1\.Fosc\nvalue\n(\S+)', txt, re.M)[1])
        vsec = re.search(r'^# OSC1\.V\n(.*?)(?=\n# |\Z)', txt, re.M | re.S)[1]
        v1 = abs(complex(*map(float, re.search(r'^c\t1\t(\S+)\t(\S+)$', vsec, re.M).groups())))
        deck = ['* vco', '.temp 27'] + define_to_ngspice(cnl, ['c', 'vb', 'e', '0'], {'Nx': 4, 'temp': 27}) + \
               [n for _, n in parts] + ['.ic v(c)=1.95', '.control', 'tran 0.05p 40n 0 0.05p',
                                        'meas tran t1 when v(c)=2 rise=300', 'meas tran t2 when v(c)=2 rise=380',
                                        'let f0 = 80/(t2-t1)', 'print f0', 'fourier $&f0 v(c)', '.endc', '.end']
        open(f'{t}/n.cir', 'w').write('\n'.join(deck) + '\n')
        out = subprocess.run(['ngspice', '-b', 'n.cir'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, cwd=t).stdout
    f0 = float(re.search(r'^f0\s*=\s*(\S+)', out, re.M)[1])
    a1 = float(re.search(r'^\s*1\s+\S+\s+(\S+)', out.split('Fourier analysis for v(c)')[1], re.M)[1])
    check('OSC npn13G2 Nx=4 Colpitts  Fosc Hz', fosc, f0, 5e-4, rows)
    check('OSC npn13G2 Nx=4 Colpitts  |V(c)| fundamental', v1, a1, 0.01, rows)


def noise_from_snp(path):
    """(f in Hz, NFmin dB, Gamma_opt, Rn/R, R) per row of a two-port Touchstone file's noise block."""
    opt = next(l for l in open(path) if l.startswith('#')).upper().split()
    v = [[float(x) for x in l.split('!')[0].split()] for l in open(path) if l.strip() and l[0] not in '!#']
    units = {'HZ': 1, 'KHZ': 1e3, 'MHZ': 1e6, 'GHZ': 1e9}
    r, hz = float(opt[opt.index('R') + 1]), next(units[t] for t in opt if t in units)
    return [(f * hz, nf, cmath.rect(m, math.radians(a)), rn, r) for f, nf, m, a, rn in (x for x in v if len(x) == 5)]


def ngspice_sp(lines, f, pre=()):
    """ngspice's .sp with donoise on lines at the frequencies f: NF, NFmin (dB), Rn (ohm) and SOpt. pre: control
    commands before it."""
    n = len(f)
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/n.cir', 'w').write('\n'.join(lines + ['.control', *pre, f'sp lin {n} {f[0]:g} {f[-1]:g} 1',
                                                         'set filetype=ascii', 'write o.raw all', '.endc', '.end']) + '\n')
        subprocess.run(['ngspice', '-b', 'n.cir'], capture_output=True, cwd=t)
        txt = open(f'{t}/o.raw').read()
    names = [m.lower() for m in re.findall(r'^\t\d+\t(\S+)\t', txt.split('Values:')[0], re.M)]
    nums = [complex(float(a), float(b)) for a, b in re.findall(r'(\S+),(\S+)', txt.split('Values:')[1])]
    return {nm: [nums[k * len(names) + i] for k in range(n)] for i, nm in enumerate(names)}


def nominal(e):
    """e with each agauss(nom, dev, k) as nom, its value outside a Monte Carlo trial."""
    while (i := e.find('agauss(')) >= 0:
        d = 0
        for j in range(i + 6, len(e)):
            d += {'(': 1, ')': -1}.get(e[j], 0)
            if d == 0:
                break
        e = e[:i] + '(' + e[i + 7:j].split(',')[0] + ')' + e[j + 1:]
    return e


def define_to_ngspice(cnl, nodes, inst):
    """A kit cell's definition, as circuitRF extracts it, in ngspice: its VerilogA device as an OSDI
    instance of the same file, its R and C as they are, the pins renamed to nodes. Parameters are
    evaluated at the typical corner (a ?: assignment takes its last value); internal nodes get an x_ prefix.
    inst holds temp, the deck's .temp: the cell gives its model T as an offset from it."""
    pins, body = re.search(r'^define \S+ \(([^)]*)\)\n(.*?)^end', cnl, re.M | re.S).groups()
    ren = dict(zip(pins.split(), nodes))
    env = dict(t.split('=') for t in re.search(r'^\s*parameters (.*)$', body, re.M).group(1).split())
    env = {k: float(v) for k, v in env.items()} | inst
    ev = lambda v: eval(nominal(v).replace('^', '**'), {}, env)
    lines = []
    for l in body.splitlines():
        if m := re.match(r'^\s*(\w+) = (.*)$', l):
            env[m[1]] = float(re.findall(r'[-0-9.eE]+', m[2])[-1]) if '?' in m[2] else ev(m[2])
            continue
        tok = l.split()
        if not tok or ':' not in tok[0]:
            continue
        kind, name = tok[0].split(':')
        nets = ' '.join(ren.get(t, t if t == '0' else 'x_' + t) for t in tok[1:] if '=' not in t)
        kv = dict(t.split('=', 1) for t in tok[1:] if '=' in t)
        if kind == 'VerilogA':
            osdi = kv.pop('File').strip('"')
            card = ' '.join(f'{k}={ev(v):.10g}' for k, v in kv.items() if k not in ('Pins', 'Temp'))
            lines += ['.control', f'pre_osdi {osdi}', '.endc', f'.model m{name} {STAND_IN["module"]} {card}',
                      f'N{name} {nets} m{name}']
        elif kind in ('R', 'C'):
            lines.append(f'{kind}{name} {nets} {ev(kv[kind]):.10g}')
    return lines


def noise(kit, ws, pws, rows):
    """Small-signal noise between two 50-ohm ports through ideal bias tees, at 16.85 C = T0 (where
    ngspice's noise figure, referred to the circuit temperature, is the IEEE one), against ngspice's
    .sp donoise. The MOSFET is the PDK's own part on both sides (pdk://, PSP 103). The HBT, as the
    kit cell and as the PDK's part with the VBIC 1.3 stand-in, is compared with ngspice running the
    same compiled VBIC 1.3: ngspice's built-in VBIC, which the PDK's cards name, stamps rbp's thermal
    noise across re (vbicnoise.c, ngspice 47), and reads NFmin about 0.05 dB and Rn about 22 % higher."""
    f = (2e9, 8e9, 14e9, 20e9)
    ports = ['Vp1 p1 0 dc 0 ac 1 portnum 1 z0 50', 'Vp2 p2 0 dc 0 ac 0 portnum 2 z0 50']
    tees = lambda vin, vout: ['C1 p1 nb 1u', 'L1 nb sb 1u', f'VB sb 0 {vin}', 'C2 p2 nc 1u', 'L2 sc nc 1u', f'VC sc 0 {vout}']
    crf_tees = lambda vin, vout: ['Port:P1 p1 0 Num=1 Z=50 Ohm', 'Port:P2 p2 0 Num=2 Z=50 Ohm',
                                  'C:CB1 p1 nb C=1 uF', 'L:LB1 nb sb L=1 uH', f'Vdc:VB sb 0 Vdc={vin} V',
                                  'C:CB2 nc p2 C=1 uF', 'L:LC nc sc L=1 uH', f'Vdc:VC sc 0 Vdc={vout} V']
    sp = f'analysis SP1 type=sparam start=2 stop=20 npts={len(f)} Unit=GHz Noise=yes'
    runs = []
    with tempfile.TemporaryDirectory() as t:
        # the HBT: kit cell (its T is its own temperature) and pdk:// part, one ngspice reference
        b = bench(ws, kit, 'npn13G2', {'Nx': 1, 'T': 16.85}, {'c': 'nc', 'b': 'nb', 'e': '0', 'bn': '0'}, [])
        crf('netlist', b, '-o', f'{t}/k.cnl')
        cnl = open(f'{t}/k.cnl').read()
        open(f'{t}/k.cnl', 'w').write(cnl + '\n'.join(crf_tees(0.85, 1.5) + [sp]) + '\n')
        crf('sparam', f'{t}/k.cnl', '-o', f'{t}/k.s2p', '--set', 'temp=16.85')
        ng = ngspice_sp(['* npn13G2', '.temp 16.85'] + define_to_ngspice(cnl, ['nc', 'nb', '0', '0'],
                                                                          {'Nx': 1, 'T': 16.85, 'temp': 16.85}) + ports + tees(0.85, 1.5), f)
        runs.append(('npn13G2 Nx=1', noise_from_snp(f'{t}/k.s2p'), ng))
        pdk_bench(pws, 'N_npn13G2', {lib('hbt', 0)}, [('npn13G2', {'Nx': 1}, ['nc', 'nb', '0', '0'], crf_tees(0.85, 1.5))],
                  sp, 'sparam', '-o', f'{t}/p.s2p', '--set', 'temp=16.85')
        runs.append(('pdk:// npn13G2 Nx=1', noise_from_snp(f'{t}/p.s2p'), ng))
        mos, libline = 'w=1e-05 l=1.3e-07 ng=5', '.lib cornerMOSlv.lib mos_tt'
        pdk_bench(pws, 'N_nmos', {libline}, [('sg13_lv_nmos', {'w': 1e-5, 'l': 1.3e-7, 'ng': 5}, ['nc', 'nb', '0', '0'],
                                             crf_tees(0.6, 1.2))], sp, 'sparam', '-o', f'{t}/m.s2p', '--set', 'temp=16.85')
        runs.append((f'pdk:// sg13_lv_nmos {mos}', noise_from_snp(f'{t}/m.s2p'),
                     ngspice_sp(['* nmos', libline, '.temp 16.85', f'X1 nc nb 0 0 sg13_lv_nmos {mos}'] + ports + tees(0.6, 1.2), f)))
    for label, got, ng in runs:
        if len(got) != len(f) or any(abs(g[0] - fk) > 1 for g, fk in zip(got, f)):
            raise RuntimeError(f'{label}: noise block at {[g[0] for g in got]} Hz, not at {f}')
        for k, (fk, nfmin, gopt, rn, r) in enumerate(got):
            # NF from a 50-ohm source, from the file's noise parameters (Gamma_s = 0)
            nf = 10 * math.log10(10 ** (nfmin / 10) + 4 * rn * abs(gopt) ** 2 / abs(1 + gopt) ** 2)
            tag = f'{label} SP noise {fk / 1e9:g} GHz'
            check(tag + '  NF50 dB', nf, ng['nf'][k].real, 1e-3, rows)
            check(tag + '  NFmin dB', nfmin, ng['nfmin'][k].real, 1e-3, rows)
            check(tag + '  Rn ohm', rn * r, ng['rn'][k].real, 1e-3, rows)
            so = ng['sopt'][k]       # compared as complex; the columns show magnitudes
            err = abs(gopt - so) / abs(so)
            rows.append((tag + '  Sopt', abs(gopt), abs(so), err, err <= 1e-3))


def hb(kit, ws, rows):
    """npn13G2 Nx=1 common emitter at 10 GHz: Pout over a drive sweep, kit vs Xyce (PDK model)."""
    pins = list(range(-30, -1, 4))
    def ex(s):
        s.comp('VAR2', 'Var', -2000, -2000, [par('Pin', str(pins[0]))])
        s.comps.append({"InstanceName": "P1", "Symbol": "P1Tone", "X": -1500, "Y": 2000, "Rotation": "R0",
                        "MirrorX": False, "Disable": "None", "Parameters": [
                            {"Name": "Freq", "Expression": "10", "Unit": "GHz", "ShowOnSchematic": True, "Dimension": "Frequency"},
                            {"Name": "Pavl", "Expression": "Pin", "Unit": "dBm", "ShowOnSchematic": True, "Dimension": "Power"},
                            {"Name": "Z", "Expression": "50", "Unit": "", "ShowOnSchematic": True, "Dimension": "Resistance"}]})
        s.stub(-1500, 1800, 0, -100, 'n1'); s.stub(-1500, 2200, 0, 100, '0')
        s.comp('VB', 'Vdc', -800, 2000, [par('Vdc', '0.88', True)])
        s.stub(-800, 1800, 0, -100, 'nb'); s.stub(-800, 2200, 0, 100, 'n1')
        s.two_pin('RL', 'Resistor', 800, 2000, par('R', '50', True), 'vcc', 'nc')
        s.comp('VC', 'Vdc', 1500, 2000, [par('Vdc', '1.5', True)])
        s.stub(1500, 1800, 0, -100, 'vcc'); s.stub(1500, 2200, 0, 100, '0')
        s.comp('M1', 'Meas', 2500, -2000, [par(f'V{k}{c}', f'{c}(HB1.V("nc",{k}))') for k in (1, 2, 3) for c in ('real', 'imag')])
    b = bench(ws, kit, 'npn13G2', {'Nx': 1}, {'c': 'nc', 'b': 'nb', 'e': '0', 'bn': '0'},
              [{"Type": "hb", "Name": "HB1", "Enabled": True, "ToneExpr": "10e9", "ToneExprs": ["10e9"],
                "ToneUnits": ["Hz"], "NumFreqsExpr": "1", "MaxMixOrderExpr": "1", "MaxHarmonicExpr": "11",
                "FFTOverSampleExpr": "1", "TolExpr": "1e-8", "DriveSteppingExpr": "IfNecessary",
                "GuardHarmonicExpr": "0", "LambdaExpr": "1", "MaxIterExpr": "100"},
               {"Type": "sweep", "Name": "SW", "Enabled": True, "PsaVarName": "Pin", "PsaInnerName": "HB1",
                "PsaMode": "StepSize", "PsaStart": pins[0], "PsaStop": pins[-1], "PsaStepOrCount": 4,
                "PsaKind": "Linear"}], ex)
    import numpy as np
    with tempfile.TemporaryDirectory() as t:
        crf('hb', b, '-o', f'{t}/h.npy')
        a = np.load(f'{t}/h.npy')[0]
        kit_pout = [10 * math.log10(abs(complex(a['V1real'][i], a['V1imag'][i])) ** 2 / 100 / 1e-3) for i in range(len(pins))]
        amp = ' '.join('%.6g' % math.sqrt(8 * 50 * 10 ** ((p - 30) / 10)) for p in pins)
        open(f'{t}/x.cir', 'w').write(f"""* HB reference
.lib '{PDK}/libs.tech/xyce/models/cornerHBT.lib' hbt_typ
.param A=0.01
V1 in 0 SIN(0.88 {{A}} 10e9)
R1 in b 50
X1 c b 0 0 npn13G2 Nx=1
VCC vcc 0 1.5
RL vcc c 50
.HB 10e9
.options hbint numfreq=12
.step A list {amp}
.print HB_FD FORMAT=CSV V(c)
.end
""")
        subprocess.run(['Xyce', 'x.cir'], cwd=t, capture_output=True, check=True)
        rr = [l.split(',') for l in open(f'{t}/x.cir.HB.FD.csv')][1:]
        xy = [2 * abs(complex(float(r[1]), float(r[2]))) for r in rr if abs(float(r[0]) - 10e9) < 1]
    for p, k, x in zip(pins, kit_pout, xy):
        xp = 10 * math.log10(x ** 2 / 100 / 1e-3)
        rows.append((f'HB npn13G2 Nx=1 10 GHz Pavs={p} dBm  Pout dBm', k, xp, abs(k - xp) / abs(xp), abs(k - xp) <= 0.2))
    # the same bench with harmonicaRF's DUT: the kit's compiled npn13G2 (Nx only) wired the way
    # harmonicaRF wires an external model (ExtDevice gate drain source = base collector emitter)
    osdi = f'{kit}/models/osdi/npn13G2.osdi'
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/h.cnl', 'w').write(f"""Pin = {pins[0]}
RFfreq = 10 GHz
P1Tone:P1  n1  0  Num=1  Pavl=Pin dBm  Z=50 Ohm  Freq=RFfreq  Phase=0 deg
Vdc:VB  nb  n1  Vdc=0.88 V
ExtDevice:DUT  nb nc 0  Provider=VerilogA|{osdi} Type=npn13G2  Nx=1
R:RL  vcc  nc  R=50 Ohm
Vdc:VC  vcc  0  Vdc=1.5 V
analysis HB1 type=hb Tone="RFfreq" ToneUnit=GHz MaxHarm=11
analysis SW type=parametric_sweep Var=Pin Start={pins[0]} Stop={pins[-1]} Step=4 Inner=HB1
measure V1re = real(HB1.V("nc",1))
measure V1im = imag(HB1.V("nc",1))
""")
        crf('hb', f'{t}/h.cnl', '-o', f'{t}/h.npy')
        a = np.load(f'{t}/h.npy')[0]
    for i, (p, x) in enumerate(zip(pins, xy)):
        k = 10 * math.log10(abs(complex(a['V1re'][i], a['V1im'][i])) ** 2 / 100 / 1e-3)
        xp = 10 * math.log10(x ** 2 / 100 / 1e-3)
        rows.append((f'harmonicaRF DUT npn13G2.osdi Pavs={p} dBm  Pout', k, xp, abs(k - xp) / abs(xp), abs(k - xp) <= 0.2))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kit', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit', 'IHP_SG13G2'))
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as ws, tempfile.TemporaryDirectory() as pws:
        json.dump({"FormatVersion": 2, "LibraryRefs": [a.kit], "KnownFiles": []}, open(f'{ws}/.cws', 'w'))
        pdk_workspace(pws, os.path.abspath(a.kit))
        rows = run(os.path.abspath(a.kit), ws, pws)
    bad, gaps = 0, []
    for label, got, ref, err, ok in rows:
        gap = not ok and GAPS.get(label)
        bad += not ok and not gap
        gaps += [gap] if gap else []
        print(f"{'ok ' if ok else 'gap' if gap else 'BAD'} {label:52s} kit {got:11.4e}  PDK {ref:11.4e}  {100 * err:6.2f} %")
    print(f'{len(rows) - bad - len(gaps)}/{len(rows)} within tolerance'
          + ''.join(f'; known gap in circuitRF: {g}' for g in gaps))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
