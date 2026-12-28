#!/usr/bin/env python3
"""Build a circuitRF device library (cells) from the IHP SG13G2 PDK's ngspice models.

    python3 ihp2crf.py --pdk $PDKPATH --out <libdir>

One cell per device, parameterised like the PDK subcircuit it comes from:

  npn13G2, npn13G2l, npn13G2v   Nx (and le), corner, T, dtemp, selft, mm_ok
  rsil, rppd, rhigh             w, l (and b), m, corner, T, trise, mm_ok
  cap_cmim                      w, l, corner, T, mm_ok
  sg13_{lv,hv}_{nmos,pmos}      w, l, ng, m, corner, T, trise, pre_layout, mm_ok
  sg13_{lv,hv}_rf_{nmos,pmos}   the same at rfmode 1: the PDK's RF cards (PSP 103 NQS), mm_ok, nqs
  sg13_hv_svaricap              w, l, Nx, corner, T, trise, mm_ok

Every model parameter is written as the PDK's own expression, translated to
circuitRF syntax, so the cell scales with its parameters exactly as the PDK
subcircuit does; nothing is resolved here. The compact models run as OSDI
(VBIC 1.3 five-terminal, CMC R3). Each thermal node goes to ground through the
PDK's own resistor (1e9 ohm), with every terminal of the model declared
(Pins=5 / Pins=4): with fewer, circuitRF builds a different device.

corner: 0 = typ, 1 = bcs, 2 = wcs (the PDK's *_typ/_bcs/_wcs .LIB sections; MOSFETs
0 tt, 1 ff, 2 ss, 3 sf, 4 fs); -1 = the workspace's kit corner: the cell reads the
PDK's own corner globals, which circuitRF binds from the corner file chosen in the
workspace (its first section when none is), so a _stat section brings the PDK's
process draws. Mismatch: the PDK's *_mod_mismatch draws (agauss), per instance,
switched by mm_ok (1 here; the PDK's 0). Outside a Monte Carlo trial every draw is
its nominal value.
"""
import argparse, json, os, re

# ---------------------------------------------------------------- PDK reading

def read(path):
    with open(path, 'rb') as f:                     # the IHP libs are ISO-8859-1
        return f.read().decode('iso-8859-1')


def logical_lines(text):
    """ngspice lines with '+' continuations joined and comments removed."""
    out = []
    for raw in text.splitlines():
        line = raw.split('$')[0]
        line = re.sub(r"\s;.*$", '', line)           # inline ; comments
        s = line.strip()
        if not s or s.startswith('*'):
            continue
        if s.startswith('+') and out:
            out[-1] += ' ' + s[1:].strip()
        else:
            out.append(s)
    return out


def assignments(s):
    """name=value pairs in order; a value is a quoted '...' or a bare token."""
    return [(n, v.strip("'")) for n, v in re.findall(r"(\w+)\s*=\s*('[^']*'|[^\s']+)", s)]


def subckt(lines, name):
    """(ports, body lines) of .subckt name, excluding .if/.else alternatives."""
    for i, l in enumerate(lines):
        t = l.split()
        if t[0].lower() == '.subckt' and t[1].lower() == name.lower():
            body, skip = [], False
            for b in lines[i + 1:]:
                low = b.lower()
                if low.startswith('.ends'):
                    break
                if low.startswith('.if'):            # cap_cmim: keep the plain branch
                    continue
                if low.startswith('.else'):
                    skip = True; continue
                if low.startswith('.endif'):
                    skip = False; continue
                if not skip:
                    body.append(b)
            return t[2:], body
    raise KeyError(name)


def model_card(lines, name):
    for l in lines:
        t = l.split()
        if t[0].lower() == '.model' and t[1].lower() == name.lower():
            rest = (l.split(None, 3)[3] if len(t) > 3 else '').strip()
            if rest.startswith('(') and rest.endswith(')'):   # .model x c (A=1 B=2)
                rest = rest[1:-1]
            return t[2].lower(), assignments(rest)
    raise KeyError(name)


def corner_section(lines, section):
    out, inside = {}, False
    for l in lines:
        low = l.lower()
        if low.startswith('.lib ') and len(l.split()) == 2:
            inside = low.split()[1] == section.lower(); continue
        if low.startswith('.endl'):
            inside = False; continue
        if inside and low.startswith('.param'):
            out.update(assignments(l[6:]))
    return out

# ---------------------------------------------------------------- translation

SI = {'t': 12, 'g': 9, 'meg': 6, 'k': 3, 'm': -3, 'u': -6, 'n': -9, 'p': -12, 'f': -15}   # suffix -> decimal exponent


def _replace_call(expr, fname, fn):
    """Replace fname(args) by fn(list of arg strings), paren-aware."""
    while True:
        m = re.search(r'\b%s\s*\(' % fname, expr)
        if not m:
            return expr
        i, depth, args, start = m.end(), 1, [], m.end()
        while depth:
            c = expr[i]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    args.append(expr[start:i])
            elif c == ',' and depth == 1:
                args.append(expr[start:i]); start = i + 1
            i += 1
        expr = expr[:m.start()] + '(' + fn([a.strip() for a in args]) + ')' + expr[i:]


def translate(expr, names):
    """One ngspice expression in circuitRF syntax. names: lowercase -> spelling to use."""
    e = expr.strip().strip("'")
    # agauss stays: circuitRF reads it as the PDK does, its nominal outside a Monte Carlo trial
    e = re.sub(r'(?<![\w.])(\d+\.?\d*(?:[eE][-+]?\d+)?)(meg|[tgkmunpf])(?![\w])',
               lambda m: repr(float('%se%d' % (m.group(1), SI[m.group(2).lower()]))), e, flags=re.I)   # 0.34u: 3.4e-07
    e = e.replace('**', '^')
    # A comparison used as a number, as in (postsim>0)*w: circuitRF wants if(...)
    e = re.sub(r'\(([^()?:]*(?:>=|<=|==|!=|>|<)[^()?:]*)\)(?=\s*\*)', r'if(\1,1,0)', e)
    e = re.sub(r'\*\s*\(([^()?:]*(?:>=|<=|==|!=|>|<)[^()?:]*)\)', r'*if(\1,1,0)', e)
    def ident(m):
        w = m.group(0)
        if w.lower() == 'temper':
            return 'T'
        return names.get(w.lower(), w)
    return re.sub(r'(?<![\w.])[A-Za-z_]\w*', ident, e)

# ---------------------------------------------------------------- cell writing

def par(name, expr, show=False):
    return {"Name": name, "Expression": expr, "Unit": "", "ShowOnSchematic": show, "Dimension": "None"}


class Sheet:
    """A cell schematic built from components and labelled wire stubs."""

    def __init__(self, name):
        self.name, self.comps, self.wires, self.labels = name, [], [], []

    def comp(self, inst, symbol, x, y, params, rot='R0'):
        self.comps.append({"InstanceName": inst, "Symbol": symbol, "X": x, "Y": y,
                           "Rotation": rot, "MirrorX": False, "Disable": "None", "Parameters": params})

    def stub(self, x, y, dx, dy, net):
        """A wire from a pin at (x, y) to (x+dx, y+dy), labelled with the net."""
        self.wires.append({"Points": [[x, y], [x + dx, y + dy]]})
        if net == '0':                               # ground: a GND symbol at the stub's end
            self.comp('GND%d' % len(self.wires), 'Ground', x + dx, y + dy, [])
        else:
            self.labels.append({"X": x + dx // 2, "Y": y + dy // 2, "Name": net,
                                "OwnerWireIndex": len(self.wires) - 1, "SegmentIndex": 0,
                                "AlongT": 0.5, "OffsetX": 0, "OffsetY": 0})

    def two_pin(self, inst, symbol, x, y, value_par, n1, n2):
        """R or C, vertical: pin 1 at (x, y-200), pin 2 at (x, y+200)."""
        self.comp(inst, symbol, x, y, [value_par])
        self.stub(x, y - 200, 0, -100, n1)
        self.stub(x, y + 200, 0, 100, n2)

    def write(self, path):
        doc = {"FormatVersion": 2, "CellName": self.name, "GridSize": 100, "GridSnap": True,
               "AuthorGridDivisor": 20, "Components": self.comps, "Wires": self.wires,
               "NetLabels": self.labels, "Dots": [], "CanvasObjects": [],
               "View": {"PanX": 0, "PanY": 0, "Zoom": 1}}
        json.dump(doc, open(path, 'w'), indent=1)


def verilog_a(sheet, x, y, osdi, nets, params, inst='Q1'):
    """A VerilogA instance with every model terminal declared, pins labelled.
    Pin layout (circuitRF's generic device): (n+1)//2 on the left, the rest on the right."""
    n = len(nets)
    left = (n + 1) // 2
    sheet.comp(inst, 'VerilogA', x, y,
               [par('File', osdi), par('Pins', str(n))] + [par(k, v) for k, v in params])
    for i, net in enumerate(nets):
        on_left, row = i < left, (i if i < left else i - left)
        count = left if on_left else n - left
        py = y + int((row - (count - 1) / 2) * 200)
        px = x - 200 if on_left else x + 200
        sheet.stub(px, py, -100 if on_left else 100, 0, net)


def terminals(sheet, ports, x0, y0):
    for i, p in enumerate(ports):                     # Pin symbol: its pin is at (+100, 0)
        y = y0 + 200 * i
        sheet.comp('P%d' % (i + 1), 'Pin', x0, y, [par('Num', str(i + 1), True), par('Name', p)])
        sheet.stub(x0 + 100, y, 100, 0, p)


def symbol(path, kind, ports):
    """A small schematic symbol: an HBT, a resistor or a capacitor, pins on the 100 grid."""
    L = lambda x1, y1, x2, y2: {"$type": "Line", "ColorRole": "SymbolLine", "StrokeTier": "Normal",
                                "X1": x1, "Y1": y1, "X2": x2, "Y2": y2}
    T = lambda s, x, y, al='Left': {"$type": "Text", "Content": s, "AnchorX": x, "AnchorY": y,
                                    "FontSize": 16, "FontStyle": "Regular", "Align": al,
                                    "VAlign": "Middle", "Rotation": "R0", "ForceReadable": True,
                                    "ColorRole": "SymbolLine"}
    if kind == 'npn':          # c top, b left, e bottom, bn right
        pos = {'c': (0, -200), 'b': (-200, 0), 'e': (0, 200), 'bn': (200, 0)}
        prims = [L(-200, 0, -40, 0), L(-40, -80, -40, 80), L(-40, -40, 0, -100), L(0, -100, 0, -200),
                 L(-40, 40, 0, 100), L(0, 100, 0, 200), L(0, 100, -26, 92), L(0, 100, -12, 76),
                 L(200, 0, 60, 0), T('bn', 70, -20), T('c', 10, -170), T('e', 10, 170), T('b', -190, -20)]
    elif kind == 'res':        # 1 top, 2 bottom, bn right
        pos = {'1': (0, -200), '2': (0, 200), 'bn': (200, 0), 'PLUS': (0, -200), 'MINUS': (0, 200)}
        zig = [(0, -100), (30, -80), (-30, -40), (30, 0), (-30, 40), (30, 80), (0, 100)]
        prims = [L(0, -200, 0, -100), L(0, 100, 0, 200)] + \
                [L(a[0], a[1], b[0], b[1]) for a, b in zip(zig, zig[1:])] + [L(200, 0, 60, 0), T('bn', 70, -20)]
    elif kind == 'npn5':       # npn, and the thermal node t top right
        pos = {'c': (0, -200), 'b': (-200, 0), 'e': (0, 200), 'bn': (200, 0), 't': (200, -200)}
        prims = [L(-200, 0, -40, 0), L(-40, -80, -40, 80), L(-40, -40, 0, -100), L(0, -100, 0, -200),
                 L(-40, 40, 0, 100), L(0, 100, 0, 200), L(0, 100, -26, 92), L(0, 100, -12, 76),
                 L(200, 0, 60, 0), T('bn', 70, -20), T('c', 10, -170), T('e', 10, 170), T('b', -190, -20),
                 L(200, -200, 120, -200), T('t', 130, -170)]
    elif kind == 'var':        # two varactors G1 left and G2 right on the well W (top), bn bottom
        pos = {'G1': (-200, 0), 'G2': (200, 0), 'W': (0, -200), 'bn': (0, 200)}
        prims = [L(-200, 0, -60, 0), L(-60, -60, -60, 60), L(-30, -60, -30, 60), L(-30, 0, 30, 0),
                 L(30, -60, 30, 60), L(60, -60, 60, 60), L(60, 0, 200, 0), L(0, 0, 0, -200), L(0, 200, 0, 120),
                 T('G1', -190, -20), T('G2', 120, -20), T('W', 10, -170), T('bn', 10, 170)]
    elif kind == 'mos':        # d top, g left, s bottom, b right
        pos = {'d': (0, -200), 'g': (-200, 0), 's': (0, 200), 'b': (200, 0)}
        prims = [L(-200, 0, -60, 0), L(-60, -80, -60, 80), L(-30, -80, -30, 80), L(-30, -60, 0, -60),
                 L(0, -60, 0, -200), L(-30, 60, 0, 60), L(0, 60, 0, 200), L(-30, 0, 200, 0),
                 T('d', 10, -170), T('s', 10, 170), T('g', -190, -20), T('b', 120, -20)]
    elif kind == 'box':        # a box, pins down its left side (the Qucs-S symbol replaces it where there is one)
        pos = {p: (-200, 200 * i) for i, p in enumerate(ports)}
        prims = [{"$type": "Rect", "ColorRole": "SymbolLine", "StrokeTier": "Normal", "Filled": False,
                  "Cx": 0, "Cy": 100 * (len(ports) - 1), "W": 200, "H": 200 * len(ports)}] + \
                [L(-200, 200 * i, -100, 200 * i) for i in range(len(ports))] + \
                [T(p, -80, 200 * i) for i, p in enumerate(ports)]
    else:                      # capacitor: PLUS top, MINUS bottom
        pos = {'PLUS': (0, -200), 'MINUS': (0, 200), 'PAD': (0, -200), 'SUB': (0, 200)}
        prims = [L(0, -200, 0, -20), L(-60, -20, 60, -20), L(-60, 20, 60, 20), L(0, 20, 0, 200), T('+', 20, -70)]
    pins = []
    for i, p in enumerate(ports):
        x, y = pos[p]
        pins.append({"LocalX": x, "LocalY": y, "PortIndex": i, "Name": p})
    json.dump({"FormatVersion": 6, "GridSize": 100, "PortCount": len(ports),
               "Primitives": prims, "Pins": pins}, open(path, 'w'), indent=1)


# Each cell's layout: IHP's own PCell (sg13g2_pycell_lib, imported with the PDK), and which of its pins each of the
# cell's ports is. The substrate or bulk port has no pin in the PCell's artwork (''). The cells' parameters already
# carry the PCell's names (Nx, le, w, l, b, ng), so they reach it as they are.
BJT, RES, MOS = {'c': 'C', 'b': 'B', 'e': 'E', 'bn': ''}, {'1': 'PLUS0', '2': 'MINUS0', 'bn': ''}, \
    {'d': 'D', 'g': 'G', 's': 'S', 'b': ''}
RFMOS = {'d': 'D', 'g': 'G', 's': 'S', 'b': 'TIE'}              # the RF PCells' guard ring is the bulk
LAYOUT = {'npn13G2': ('npn13G2', BJT), 'npn13G2l': ('npn13G2L', BJT), 'npn13G2v': ('npn13G2V', BJT),
          'rsil': ('rsil', RES), 'rppd': ('rppd', RES), 'rhigh': ('rhigh', RES),
          'cap_cmim': ('cmim', {'PLUS': 'PLUS', 'MINUS': 'MINUS'}),
          'sg13_lv_nmos': ('nmos', MOS), 'sg13_lv_pmos': ('pmos', MOS),
          'sg13_hv_nmos': ('nmosHV', MOS), 'sg13_hv_pmos': ('pmosHV', MOS),
          'sg13_lv_rf_nmos': ('rfnmos', RFMOS), 'sg13_lv_rf_pmos': ('rfpmos', RFMOS),
          'sg13_hv_rf_nmos': ('rfnmosHV', RFMOS), 'sg13_hv_rf_pmos': ('rfpmosHV', RFMOS),
          'sg13_hv_svaricap': ('SVaricap', {'G1': 'G1', 'W': 'W', 'G2': 'G2', 'bn': ''})}
# The devices made of SPICE primitives (native_cell). IHP's ESD PCell names no pins, and pnpMPA's emitter, base and
# collector are its PLUS, MINUS and TIE; the antenna diodes pin only their diffusion (the cathode of dantenna, the
# anode of dpantenna); the taps pin nothing.
BJT5 = dict(BJT, t='')
LAYOUT.update({'npn13G2_5t': ('npn13G2', BJT5), 'npn13G2l_5t': ('npn13G2L', BJT5), 'npn13G2v_5t': ('npn13G2V', BJT5),
               'pnpMPA': ('pnpMPA', {'c': 'TIE', 'b': 'MINUS', 'e': 'PLUS'}),
               'schottky_nbl1': ('schottky', {'A': 'PLUS', 'C': 'MINUS', 'S': 'TIE1'}),
               'dantenna': ('dantenna', {'1': '', '2': 'MINUS'}), 'dpantenna': ('dpantenna', {'1': 'MINUS', '2': ''}),
               'ntap1': ('ntap1', {'1': '', '2': ''}), 'ptap1': ('ptap1', {'1': '', '2': ''})})
LAYOUT.update({n: ('esd', {'VDD': '', 'PAD': '', 'VSS': ''})
               for n in ('diodevdd_2kv', 'diodevdd_4kv', 'diodevss_2kv', 'diodevss_4kv')})
# circuitRF draws its built-in BONDPAD under the PCell's name (a known gap, see PCELLS); its pin is 1, IHP's is PAD.
LAYOUT['bondpad_em'] = ('bondpad', {'PAD': '1', 'SUB': ''})


def write_cell(lib, name, ports, cell_params, sheet, kind, doc, **ccell):
    d = os.path.join(lib, name)
    os.makedirs(os.path.join(d, 'schematic'), exist_ok=True)
    os.makedirs(os.path.join(d, 'symbol'), exist_ok=True)
    generator, pins = LAYOUT[name]
    json.dump({"FormatVersion": 1,
               "Parameters": [{"Name": n, "DefaultExpression": v, "Unit": "", "Dimension": "None",
                               "ShowOnSchematic": show} for n, v, show in cell_params],
               "IsTestBench": False, "LayoutGenerator": generator,
               "Terminals": [{"Port": i + 1, "Name": p, "LayoutPin": pins[p]} for i, p in enumerate(ports)],
               "NumPorts": len(ports), **ccell}, open(os.path.join(d, '.ccell'), 'w'), indent=1)
    sheet.write(os.path.join(d, 'schematic', name + '.csch'))
    symbol(os.path.join(d, 'symbol', name + '.csym'), kind, ports)
    open(os.path.join(d, 'README.md'), 'w').write(doc)


def card_limits(card):
    """A card's v<p><q>_max ratings as circuitRF device limits (the .ccell's Limits), written as circuitRF's own
    card import writes them: a card states a rating as a magnitude, so vce_max=1.6 bounds both signs,
    Vce_max=1.6 V Vce_min=-1.6 V."""
    return ' '.join('V{0}_max={1} V V{0}_min=-{1} V'.format(m[1].lower(), v)
                    for m, v in ((re.fullmatch(r'v([a-z]{2})_max', k, re.I), v) for k, v in card) if m)


def inline(expr, defs):
    """expr with every name defs defines replaced by its definition, recursively: an estimate is evaluated over the
    cell's parameters alone, without the schematic's VAR."""
    return re.sub(r'(?<![\w.])[A-Za-z_]\w*',
                  lambda m: '(%s)' % inline(defs[m[0]], defs) if m[0] in defs else m[0], expr)


def r3_estimate(p, defs):
    """R3's zero-bias resistance from terminal to terminal, from the instance's parameters p (as the cell passes them):
    the body rsh*L/(W+xw) and the end resistances rc/c1 and rc/c2, each with its temperature coefficients, over m.
    Self-heating is off (sw_et=0), as in the PDK's subcircuits."""
    g = lambda k: '(%s)' % p.get(k, '0')
    dt = '(T+trise-%s)' % p.get('tnom', '27')
    body = '%s*%s/(%s+%s*1e-6)*(1+%s*(%s+%s*%s))' % (g('rsh'), g('l'), g('w'), g('xw'), dt, g('tc1'), dt, g('tc2'))
    ends = '(%s/%s+%s/%s)*(1+%s*(%s+%s*%s))' % (g('rc'), g('c1'), g('rc'), g('c2'), dt, g('tc1rc'), dt, g('tc2rc'))
    return {"Name": "R", "Expression": inline('(%s+%s)/(%s)' % (body, ends, p.get('m', '1')), defs), "Unit": "Ohm",
            "Description": "Zero-bias resistance from the PDK's R3 parameters: the body and both contacts, at the "
                           "corner and temperature, divided by m."}

# ---------------------------------------------------------------- devices

CORNERS = ('typ', 'bcs', 'wcs')
MOS_CORNERS = ('tt', 'ff', 'ss', 'sf', 'fs')


def corner_vars(cornerlib, prefix, wanted, sections=CORNERS):
    """name -> circuitRF expression selecting the corner's value; wanted: lowercase names."""
    secs = [corner_section(cornerlib, '%s_%s' % (prefix, c)) for c in sections]
    out = {}
    for name in secs[0]:
        if name.lower() not in wanted:
            continue
        v = [s.get(name, secs[0][name]) for s in secs]
        e = v[0]
        if any(x != v[0] for x in v):
            for i in range(len(v) - 1, 0, -1):
                e = 'corner==%d ? %s : %s' % (i, v[i], e if i == len(v) - 1 else '(%s)' % e)
        out[name] = e
    return out


# corner < 0: the PDK's own name, a global circuitRF binds from the workspace's kit corner. The cell's variable
# takes another name (crn_<name>), since a cell's own variable hides a global of the same name.
CRN = 'crn_'


def corner_locals(cvars, tr):
    return [(CRN + n, 'corner<0 ? %s : (%s)' % (n, tr(v))) for n, v in cvars.items()]


MM_OK = '(mm_ok != 1 ? 0 : 1)'     # the PDK's own switch of a mismatch draw: no spread unless mm_ok is 1


def device_cell(lib, osdi_dir, lines, cornerlib, corner_prefix, name, user, kind, doc,
                drop=(), instance_extra=()):
    """One PDK subckt holding one compact-model instance plus R/C parasitics."""
    ports, body = subckt(lines, name)
    sub_pars = []
    for l in body:
        if l.lower().startswith('.param'):
            sub_pars += assignments(l[6:])
    sub_pars = [(n, v) for n, v in sub_pars if n.lower() != 'mm_ok']     # a cell parameter here (user)
    sub_names = {n.lower() for n, _ in sub_pars}
    user_l = {u.lower(): u for u in user}

    inst = next(l for l in body if l[0].upper() in 'QN' and not l.lower().startswith('.'))
    toks = inst.split()
    # the instance: name, nets..., model, key=value...
    nets_and_model = [t for t in toks[1:] if '=' not in t]
    model_name, inst_nets = nets_and_model[-1], nets_and_model[:-1]
    inst_pars = assignments(inst.split(model_name, 1)[1])
    mtype, card = model_card(lines, model_name)

    wanted = set()
    for _, v in sub_pars + card + inst_pars:
        wanted |= {w.lower() for w in re.findall(r'[A-Za-z_]\w*', v)}
    cvars = corner_vars(cornerlib, corner_prefix, wanted)

    names = {n.lower(): n for n, _ in sub_pars}
    names.update({n.lower(): CRN + n for n in cvars})
    names.update({k: v for k, v in user_l.items()})
    names.update({'corner': 'corner', 't': 'T'})
    tr = lambda e: translate(e, names)

    sheet = Sheet(name)
    terminals(sheet, ports, -1400, -300)

    # VAR: corner multipliers first, then the subckt's own derived parameters
    var = corner_locals(cvars, tr)
    var += [(n, tr(v)) for n, v in sub_pars if n.lower() not in user_l]
    sheet.comp('VAR1', 'Var', -1400, -1400, [par(n, v) for n, v in var])

    osdi = {'npn': 'vbic_1p3_5t.osdi', 'r3_cmc': 'r3_cmc.osdi'}[mtype]
    params = [(k.lower(), tr(v)) for k, v in card if k.lower() not in drop]
    # The PDK's m stays m, circuitRF's own multiplier, which the native engine, VACASK ($mfactor) and ngspice (m)
    # all apply. Written as $mfactor it reached the model directly, and ended an ngspice .model line, where $
    # starts a comment.
    params += [(k.lower(), tr(v)) for k, v in inst_pars if k.lower() not in drop]
    params += list(instance_extra)
    nets = list(inst_nets)
    therm = nets[-1]                                    # t / dt: the thermal node
    verilog_a(sheet, 0, 0, os.path.join(osdi_dir, osdi), nets, params)

    x = 800
    for l in body:                                     # the parasitics around the model
        t = l.split()
        if t[0][0].upper() in 'RC' and not l.startswith('.'):
            kv = dict(assignments(l))
            val = kv.get('R') or kv.get('r') or kv.get('C') or kv.get('c') or t[3]
            sym = 'Resistor' if t[0][0].upper() == 'R' else 'Capacitor'
            sheet.two_pin(t[0], sym, x, 0, par(t[0][0].upper(), tr(val), True), t[1], t[2])
            x += 400
    if not any(l.split()[0][0].upper() == 'R' and therm in l.split()[1:3] for l in body):
        sheet.two_pin('Rt', 'Resistor', x, 0, par('R', '1e9', True), therm, '0')   # PDK: Rt t 0 1e9

    cell_params = [(user_l[u.lower()], dict((n.lower(), v) for n, v in sub_pars).get(u.lower(), d), u != 'mm_ok')
                   for u, d in user.items()]
    extra, limits = {}, card_limits(card)
    if limits:
        extra['Limits'] = limits
    if mtype == 'r3_cmc':
        extra['Estimates'] = [r3_estimate(dict(params), dict(var))]
    write_cell(lib, name, ports, cell_params, sheet, kind, doc.replace('{limits}', limits), **extra)
    return ports


def cap_cell(lib, lines, cornerlib, mm_lines, name='cap_cmim'):
    ports, body = subckt(lines, name)
    sub = []
    for l in body:
        if l.lower().startswith('.param'):
            sub += assignments(l[6:])
    _, card = model_card(lines, 'cmim_core')
    card = {k.lower(): v for k, v in card}
    cvars = corner_vars(cornerlib, 'cap', {'cap_carea'})
    names = {'w': 'w', 'l': 'l', 'cap_carea': CRN + 'cap_carea', 't': 'T', 'corner': 'corner'}
    tr = lambda e: translate(e, names)
    sheet = Sheet(name)
    terminals(sheet, ports, -1400, -300)
    # ngspice C model: C = CJ*W*L + CJSW*2*(W+L) with W, L in um here (the PDK passes l/sf,
    # sf=1e-6), times the temperature polynomial around TNOM.
    dt = '(T-%s)' % card['tnom']
    # mismatch, as the PDK's capacitors_mod_mismatch.lib: cap_carea_mm, and C scaled by 1 + (cap_carea_mm-1)/sqrt(area)
    _, mbody = subckt(mm_lines, name)
    mm = dict(kv for l in mbody if l.lower().startswith('.param') for kv in assignments(l[6:]))
    scale = next(dict(assignments(l))['scale'] for l in mbody if l.upper().startswith('C1 '))
    var = corner_locals(cvars, tr) + [
           ('Cmim', '(%scap_carea*(w*1e6)*(l*1e6) + %s*2*(w*1e6+l*1e6))*(1 + %s*%s + %s*%s^2)'
            % (CRN, tr(card['cjsw']), tr(card['tc1']), dt, tr(card['tc2']), dt)),
           ('cap_carea_mm', tr(mm['cap_carea_mm']))]
    sheet.comp('VAR1', 'Var', -1400, -1400, [par(n, v) for n, v in var])
    r1 = next(l for l in body if l.upper().startswith('R1'))
    sheet.two_pin('R1', 'Resistor', 0, 0, par('R', tr(dict(assignments(r1))['r']), True), ports[0], 'n1')
    sheet.two_pin('C1', 'Capacitor', 400, 0, par('C', 'Cmim*%s' % tr(scale), True), 'n1', ports[1])
    defaults = dict(sub)
    write_cell(lib, name, ports, [('w', tr(defaults['w']), True), ('l', tr(defaults['l']), True),
                                  ('corner', '0', False), ('T', '27', False), ('mm_ok', '1', False)], sheet, 'cap',
               DOCS['cap_cmim'], Estimates=[{
                   "Name": "C", "Expression": inline('Cmim', dict(var)), "Unit": "F",
                   "Description": "The PDK's C model: area and perimeter terms at the corner and temperature, "
                                  "without the 55 mOhm series resistance."}])


# ---------------------------------------------------------------- devices made of SPICE primitives
# The diodes, the ESD clamps, the Schottky, pnpMPA and the taps are ngspice D, Q, R and C elements on .model cards,
# not compact models. Each element becomes circuitRF's own Diode, PNP, Resistor or Capacitor, its card's parameters
# under the names circuitRF's own card import gives them (SpiceModelCardTranslation), and a parameter the card does
# not state at ngspice's default where circuitRF's differs. What circuitRF's Diode and PNP do not read is left out
# and named in the cell's README (NOT_READ).
DIODE_KEYS = {'is': 'Is', 'js': 'Is', 'rs': 'Rs', 'n': 'N', 'tt': 'Tt', 'cjo': 'Cj0', 'cj0': 'Cj0', 'cj': 'Cj0',
              'vj': 'Vj', 'pb': 'Vj', 'm': 'M', 'mj': 'M', 'fc': 'Fc', 'bv': 'Bv', 'ibv': 'Ibv', 'isr': 'Isr',
              'nr': 'Nr', 'nbv': 'Nbv', 'xti': 'Xti', 'eg': 'Eg', 'tnom': 'Tnom', 'kf': 'Kf', 'af': 'Af'}
DIODE_DEFAULTS = {'Xti': '3', 'Eg': '1.11', 'Tnom': '27'}
BJT_DEFAULTS = {'Is': '1e-16', 'Bf': '100', 'Nf': '1', 'Vaf': '0', 'Ikf': '0', 'Ise': '0', 'Ne': '1.5', 'Br': '1',
                'Nr': '1', 'Var': '0', 'Ikr': '0', 'Isc': '0', 'Nc': '2', 'Rb': '0', 'Irb': '0', 'Rbm': '0', 'Re': '0',
                'Rc': '0', 'Cje': '0', 'Vje': '0.75', 'Mje': '0.33', 'Cjc': '0', 'Vjc': '0.75', 'Mjc': '0.33',
                'Xcjc': '1', 'Fc': '0.5', 'Tf': '0', 'Xtf': '0', 'Vtf': '0', 'Itf': '0', 'Tr': '0', 'Xti': '3',
                'Xtb': '0', 'Eg': '1.11', 'Tnom': '27', 'Kf': '0', 'Af': '1'}     # 0: none (Vaf, Ikf, Vtf...)
BJT_KEYS = dict({k.lower(): k for k in BJT_DEFAULTS}, va='Vaf', ik='Ikf', vb='Var', pe='Vje', me='Mje', pc='Vjc', mc='Mjc')
NOT_READ = {'ik': "a diode's high-injection knee (ikf)", 'ikf': "a diode's high-injection knee",
            'cjsw': 'a sidewall junction (zero on every card here)', 'tcv': "breakdown voltage's temperature coefficient",
            'trs': "Rs's temperature coefficient", 'trs2': "Rs's temperature coefficient",
            'tlev': 'the temperature model selector', 'tlevc': 'the temperature model selector',
            'cta': "the junction capacitance's temperature coefficient",
            'trm1': "the resistances' temperature coefficients", 'trm2': '', 'trc1': '', 'trc2': '', 'tre1': '',
            'tre2': '', 'cjs': 'a substrate junction (zero on the card)', 'vjs': '', 'mjs': ''}


def lib_params(lines):
    """name -> value of the .param lines outside any .subckt (pnpMPA's ccb0, isc0, ...)."""
    out, inside = {}, False
    for l in lines:
        low = l.lower()
        inside = (inside or low.startswith('.subckt')) and not low.startswith('.ends')
        if not inside and low.startswith('.param'):
            out.update(assignments(l.split(None, 1)[1]))
    return out


def native_cell(lib, lines, name, user, kind, doc, cvars=(), override=(), hidden=()):
    """A PDK subckt of D, Q, R and C elements as circuitRF's own components. user: cell parameter -> default (None:
    the subckt's own), shown; hidden: cell parameters only the layout reads; cvars: corner variables; override: subckt
    parameters given as expressions of the cell's (pnpMPA's area from w and l)."""
    ports, body = subckt(lines, name)
    sub = [(n, v) for l in body if l.lower().startswith('.param') for n, v in assignments(l.split(None, 1)[1])]
    sub = [(n, dict(override).get(n, v)) for n, v in sub]
    glob = lib_params(lines)
    names = {n.lower(): n for n in list(dict(sub)) + list(dict(cvars)) + list(glob) + list(user)}
    names.update({'corner': 'corner', 't': 'T'})
    names.update({n.lower(): CRN + n for n in dict(cvars)})
    tr = lambda e: translate(e, names)
    elems = [l for l in body if not l.startswith('.')]
    used = {w.lower() for l in elems for w in re.findall(r'[A-Za-z_]\w*', l)}
    cards = {}
    for l in elems:
        if l[0].upper() in 'DQ':
            m = re.sub(r"(\w+)\s*=\s*('[^']*'|[^\s']+)", '', l).split()[-1]
            cards[m] = model_card(lines, m)
            used |= {w.lower() for _, v in cards[m][1] for w in re.findall(r'[A-Za-z_]\w*', v)}
    for _ in range(3):                                  # what the subckt's own parameters refer to
        used |= {w.lower() for n, v in sub if n.lower() in used for w in re.findall(r'[A-Za-z_]\w*', v)}

    sheet = Sheet(name)
    terminals(sheet, ports, -1400, -300)
    var = corner_locals(dict(cvars), tr) + [(n, tr(v)) for n, v in glob.items() if n.lower() in used]
    var += [(n, tr(v)) for n, v in sub if n.lower() not in {u.lower() for u in user} and n.lower() in used]
    if var:
        sheet.comp('VAR1', 'Var', -1400, -1400, [par(n, v) for n, v in var])
    net = lambda n: n if n in ports or n == '0' else 'n_' + n     # the subckt's own nodes (1, 2) get a prefix
    left, x = set(), 0
    for l in elems:
        t, kv = l.split(), {k.lower(): v for k, v in assignments(l)}
        nodes = re.sub(r"(\w+)\s*=\s*('[^']*'|[^\s']+)", '', l).split()[1:]
        if t[0][0].upper() in 'DQ':
            mname, nodes = nodes[-1], nodes[:-1]
            mtype, card = cards[mname]
            keys, p = (DIODE_KEYS, dict(DIODE_DEFAULTS)) if mtype == 'd' else (BJT_KEYS, dict(BJT_DEFAULTS))
            for k, v in card:
                if k.lower() in keys:
                    p[keys[k.lower()]] = tr(v)
                elif k.lower() != 'level' and translate(v, {}) not in ('0', '0.0'):
                    left.add(k.lower())
            p['Area'] = '(%s)*(%s)' % (tr(kv.get('area', '1')), tr(kv.get('m', '1')))
            p['Temp'] = 'T'
            params = [par(k, v) for k, v in p.items()]
            if mtype == 'd':
                sheet.comp(t[0], 'Diode', x, 0, params)
                sheet.stub(x, -200, 0, -100, net(nodes[0])); sheet.stub(x, 200, 0, 100, net(nodes[1]))
            else:                                       # PNP: base left, collector top, emitter bottom
                sheet.comp(t[0], {'pnp': 'BjtPnp', 'npn': 'BjtNpn'}[mtype], x, 0, params)
                sheet.stub(x, -200, 0, -100, net(nodes[0])); sheet.stub(x - 200, 0, -100, 0, net(nodes[1]))
                sheet.stub(x, 200, 0, 100, net(nodes[2]))
        else:                                           # R or C: R=, C= or the fourth token
            k = t[0][0].upper()
            val = tr(kv.get(k.lower()) or t[3])
            params = [par(k, val, True)]
            if k == 'R' and 'tc1' in kv:                # ngspice's tc1, tc2 around its tnom, 27 degC
                params += [par('TC1', tr(kv['tc1'])), par('TC2', tr(kv.get('tc2', '0'))), par('Tnom', '27'),
                           par('Temp', 'T')]
            sheet.comp(t[0], 'Resistor' if k == 'R' else 'Capacitor', x, 0, params)
            sheet.stub(x, -200, 0, -100, net(nodes[0])); sheet.stub(x, 200, 0, 100, net(nodes[1]))
        x += 600
    defaults = dict((n.lower(), v) for n, v in sub)
    cell_params = [(u, tr(d if d is not None else defaults[u.lower()]), True) for u, d in user.items()]
    cell_params += [('T', '27', False)] + [(u, d, False) for u, d in hidden]
    notes = sorted(left)
    note = ('Card parameters circuitRF\'s Diode and PNP do not read, and so left out: %s. They matter only at high '
            'forward current or away from 27 degC.\n\n' % ', '.join(
                '`%s`%s' % (k, ' (%s)' % NOT_READ[k] if NOT_READ.get(k) else '') for k in notes)) if notes else ''
    write_cell(lib, name, ports, cell_params, sheet, kind, doc.replace('{notread}', note))
    return notes


NATIVE_DOC = """# {name}

IHP SG13G2 {name} as in the PDK (`{src}`): {what}. Each element of the PDK
subcircuit is circuitRF's own {prims}, with its card's parameters as the PDK
states them.

| Parameter | Meaning |
|---|---|
{rows}| T | device temperature, degC (PDK default 27) |

{{notread}}Terminals: {terms}. Generated by ihp2crf.py; do not edit, regenerate.
"""


def native_devices(lib, m):
    """The ESD diodes, the antenna diodes, the Schottky, pnpMPA and the taps (native_cell); returns cell -> the card
    parameters left out."""
    left = {}
    esd = logical_lines(read(os.path.join(m, 'sg13g2_esd.lib')))
    for n in ('diodevdd_2kv', 'diodevdd_4kv', 'diodevss_2kv', 'diodevss_4kv'):
        to = 'VDD' if 'vdd' in n else 'VSS'
        left[n] = native_cell(lib, esd, n, {'m': None}, 'box', NATIVE_DOC.format(
            name=n, src='sg13g2_esd.lib', prims='Diode',
            what='an ESD diode from PAD to %s (%s kV HBM), and the substrate diode from VSS to VDD' % (to, n[-3]),
            rows='| m | parallel devices |\n', terms='VDD, PAD, VSS'), hidden=[('model', '"%s"' % n)])
    dio = logical_lines(read(os.path.join(m, 'diodes.lib')))
    for n, what in (('dantenna', 'n+ diffusion to substrate'), ('dpantenna', 'p+ diffusion to n-well')):
        left[n] = native_cell(lib, dio, n, {'w': None, 'l': None}, 'box', NATIVE_DOC.format(
            name=n, src='diodes.lib', prims='Diode', what='an antenna diode, %s: area, perimeter and corner diodes' % what,
            rows='| w, l | diffusion width and length, m |\n', terms='1 (anode), 2 (cathode)'))
    cdio = logical_lines(read(os.path.join(m, 'cornerDIO.lib')))
    sch = logical_lines(read(os.path.join(m, 'sg13g2_dschottky_nbl1_mod.lib')))
    cv = corner_vars(cdio, 'dio', {'schottky_nbl1_is', 'schottky_nbl1_kf'}, ('tt', 'ff', 'ss'))
    left['schottky_nbl1'] = native_cell(lib, sch, 'schottky_nbl1', {'w': None, 'l': None, 'Nx': None, 'Ny': None,
                                                                     'corner': '0'}, 'box', NATIVE_DOC.format(
        name='schottky_nbl1', src='sg13g2_dschottky_nbl1_mod.lib', prims='Diode, PNP, Resistor and Capacitor',
        what='a Schottky diode on NBL with its reverse leakage, its substrate diode and PNP, and its series and '
             'substrate network',
        rows='| w, l | anode width and length, m |\n| Nx, Ny | anode columns and rows |\n'
             '| corner | 0 tt, 1 ff, 2 ss (cornerDIO.lib); -1 the workspace\'s kit corner (a `_stat` section there: process Monte Carlo) |\n', terms='A (anode), C (cathode), S (substrate)'),
        cvars=list(cv.items()))
    hbt = logical_lines(read(os.path.join(m, 'sg13g2_hbt_mod.lib')))
    cv = corner_vars(logical_lines(read(os.path.join(m, 'cornerHBT.lib'))), 'hbt',
                     {'sgp_mpa_' + k for k in ('is', 'bf', 're', 'rb', 'rc', 'cje', 'cjc')})
    left['pnpMPA'] = native_cell(lib, hbt, 'pnpMPA', {'w': '1e-06', 'l': '2e-06', 'ac': None, 'corner': '0'}, 'box',
                                 NATIVE_DOC.format(
        name='pnpMPA', src='sg13g2_hbt_mod.lib', prims='PNP (Gummel-Poon)',
        what='a vertical PNP: p+ emitter, n-well base, substrate collector',
        rows='| w, l | emitter width and length, m (area a = w*l; 1 um x 2 um is the PDK\'s a = 2p) |\n'
             '| ac | collector area, m2 |\n| corner | 0 typ, 1 bcs, 2 wcs (cornerHBT.lib); -1 the workspace\'s kit corner (a `_stat` section there: process Monte Carlo) |\n',
        terms='c (collector, substrate), b (base, n-well), e (emitter)'),
        cvars=list(cv.items()), override=[('a', 'w*l'), ('p', '2*(w+l)')])
    res = logical_lines(read(os.path.join(m, 'resistors_mod.lib')))
    for n, what in (('ntap1', 'n-well'), ('ptap1', 'p-substrate')):
        left[n] = native_cell(lib, res, n, {'R': None, 'w': None, 'l': None}, 'box', NATIVE_DOC.format(
            name=n, src='resistors_mod.lib', prims='Resistor', what='a %s tie, a fixed resistance' % what,
            rows='| R | resistance, Ohm |\n| w, l | tap width and length, m (layout only) |\n', terms='1, 2'))
    return left


# The bond pad: the PDK models it with an empty subcircuit. examples/pad solves IHP's default bondpad PCell (80 um
# octagon, TopMetal2 down to Metal3) on the kit's stackup with the planar MoM, and pad/fit_pad.py fits this network to
# its admittance up to 25 GHz: Cox, the oxide between the pad and the silicon, then the silicon down to the grounded backside.
PAD_FIT = {'Cox': '40.55e-15', 'Rsub': '1986', 'Csub': '19.74e-15'}


def pad_cell(lib, name='bondpad_em'):
    ports = ['PAD', 'SUB']
    sheet = Sheet(name)
    terminals(sheet, ports, -1400, -300)
    sheet.two_pin('C1', 'Capacitor', 0, 0, par('C', 'Cox', True), 'PAD', 'n1')
    sheet.two_pin('R1', 'Resistor', 0, 600, par('R', 'Rsub', True), 'n1', 'SUB')
    sheet.two_pin('C2', 'Capacitor', 400, 600, par('C', 'Csub', True), 'n1', 'SUB')
    write_cell(lib, name, ports, [(k, v, True) for k, v in PAD_FIT.items()], sheet, 'cap', DOCS[name])


# A cell's T is its device's temperature. It reaches the model as part of the model's own offset from the
# ambient (VBIC's and R3's trise, PSP's DTA), the ambient being circuitRF's temp, and not as an instance
# temperature (Temp), which VACASK's dialect cannot state for a Verilog-A device: the device runs at T whatever
# the ambient, as before.
DEVICE_TEMP = '(T-temp)'

# The PDK's MOS subckt (rfmode 0, as = 0) computes the junction areas and perimeters from w, ng, z1 and z2,
# one formula for odd ng and one for even; circuitRF's expressions have no floor, so cos(pi*ng) tells them apart.
WG, ODD = 'max(w/ng,wmin)', 'cos(pi*ng)<0'
MOS_GEO = [('asx', f'{ODD}?{WG}*(z1+((ng-1)/2)*z2):{WG}*(2*z1+max(0,(ng-2)/2)*z2)'),
           ('adx', f'{ODD}?{WG}*(z1+((ng-1)/2)*z2):{WG}*z2/2*ng'),
           ('psx', f'{ODD}?2*({WG}*((ng-1)/2+1)+z1+(ng-1)/2*z2):2*({WG}*(2+max(ng-2,0)/2)+2*z1+max(ng-2,0)/2*z2)'),
           ('pdx', f'{ODD}?2*({WG}*((ng-1)/2+1)+z1+(ng-1)/2*z2):({WG}+z2)*ng')]


def mos_cell(lib, osdi_dir, mod, parm, cornerlib, mmlib, name):
    """A PDK MOSFET (sg13g2_mos*_mod.lib): its PSP 103 card on the PDK's psp103.osdi, the subckt's geometry.
    An RF cell (sg13_lv_rf_nmos, ...) is the PDK's subckt at rfmode=1: the same geometry, the _psp_rf card on
    psp103_nqs.osdi (PSP 103 with non-quasi-static channel charge), whose expressions add the gate, bulk, well
    and junction resistances by rfmode. Its nqs (default 0) scales the card's swnqs: circuitRF's small-signal
    solution of PSP 103's NQS equations differs from ngspice's (the gate capacitance 13 % low at 1 GHz, where
    NQS should vanish), so the RF cells run quasi-static unless asked. Mismatch as the PDK's
    sg13g2_mos*_mod_mismatch.lib draws it on the instance (the RF cells share the plain device's sigmas: the PDK
    applies them to its subckt at either rfmode)."""
    rf = '_rf_' in name
    pdk = name.replace('_rf_', '_')
    hdr = next(l for l in mod if l.lower().startswith('.subckt %s ' % pdk))
    ports, sp = [t for t in hdr.split()[2:] if '=' not in t], dict(assignments(hdr))
    _, card = model_card(parm, pdk.replace('sg13_', 'sg13g2_') + ('_psp_rf' if rf else '_psp'))
    wanted = {w.lower() for _, v in card for w in re.findall(r'[A-Za-z_]\w*', v)}
    cvars = corner_vars(cornerlib, 'mos', wanted, MOS_CORNERS)
    names = {n.lower(): v for l in mod if l.lower().startswith('.param') for n, v in assignments(l[6:])}
    names.update({n.lower(): n for n in ['w', 'l', 'ng', 'm', 'pre_layout', 'corner', 'mm_ok']})
    names.update({n.lower(): CRN + n for n in cvars})
    tr = lambda e: translate(e, names)
    sheet = Sheet(name)
    terminals(sheet, ports, -1400, -300)
    var = corner_locals(cvars, tr) + [(n, tr(sp[n])) for n in ('z1', 'z2', 'wmin')] + MOS_GEO
    var += [('rfmode', '1')] if rf else []
    sheet.comp('VAR1', 'Var', -1400, -1400, [par(n, v) for n, v in var])
    # circuitRF names PSP's parameters as the module does, in capitals; level only picks ngspice's model.
    # The instance's DTA (trise, plus T: DEVICE_TEMP) replaces the card's, as the PDK's instance does.
    params = [('Model', 'PSPNQS103VA' if rf else 'PSP103VA')] + \
        [(k.upper(), f'nqs*({tr(v)})' if rf and k.lower() == 'swnqs' else tr(v))
         for k, v in card if k.lower() not in ('level', 'dta')]
    # mismatch as the PDK's sg13g2_mos*_mod_mismatch.lib draws it on the instance, with its *_mismatch.lib sigmas
    mm = lambda k: tr(mmlib[pdk.replace('sg13_', 'sg13g2_') + '_' + k + '_mm'])
    area = '/sqrt(m*l*w*1e12)'
    params += [('W', 'agauss(w, %s, %s)' % (mm('dw'), MM_OK)), ('L', 'agauss(l, %s, %s)' % (mm('dl'), MM_OK)),
               ('NF', 'ng'), ('MULT', 'm'), ('AS', 'asx'), ('AD', 'adx'), ('PS', 'psx'),
               ('PD', 'pdx'), ('DTA', 'trise+' + DEVICE_TEMP), ('NGCON', '2'),
               ('DELVTO', 'agauss(0, %s%s, %s)' % (mm('delvto'), area, MM_OK)),
               ('FACTUO', 'agauss(1, %s%s, %s)' % (mm('factuo'), area, MM_OK))]
    verilog_a(sheet, 0, 0, os.path.join(osdi_dir, 'psp103_nqs.osdi' if rf else 'psp103.osdi'), ports, params)
    user = [('w', tr(sp['w']), True), ('l', tr(sp['l']), True), ('ng', sp['ng'], True), ('m', sp['m'], False),
            ('corner', '0', False), ('T', '27', False), ('trise', sp['trise'], False),
            ('pre_layout', sp['pre_layout'], False), ('mm_ok', '1', False)] + ([('nqs', '0', False)] if rf else [])
    limits = card_limits(card)
    write_cell(lib, name, ports, user, sheet, 'mos', (RFMOS_DOC if rf else MOS_DOC).format(name=name, pdk=pdk,
               limits=limits), Limits=limits)


def varactor_cell(lib, osdi_dir, lines, cornerlib, hv_parm, mmlib, name='sg13_hv_svaricap'):
    """The PDK's MOS varactor (sg13g2_svaricaphv_mod.lib) element by element: two mosvar devices (the PDK's mosvar.osdi)
    on one well, the well resistance, the well-substrate diode and its resistance, and the G1-G2 coupling. Each
    device draws its own w and l mismatch, as sg13g2_svaricaphv_mod_mismatch.lib does, with sg13g2_moshv_mismatch.lib's
    sigmas; its corner globals (sg13g2_hv_svaricap_*) follow the workspace's kit corner at corner=-1."""
    ports, body = subckt(lines, name)
    sp = [kv for l in body if l.lower().startswith('.param') for kv in assignments(l[6:])]
    spd = {n.lower(): v for n, v in sp}
    # The well resistance's bias terms (v(2, 4), sensed through the 0.1 mOhm rdummy1/rdummy2) are zero in the PDK; the
    # cell drops them and the two sense resistors, and stops the build if the PDK ever gives them a value.
    if any(float(spd[k]) for k in ('rwellvw', 'rwellwvw', 'rwellnxvw')):
        raise ValueError(f'{name}: the well resistance depends on bias in this PDK; the kit cell does not model that')
    _, card = model_card(lines, name)
    wanted = {w.lower() for _, v in card for w in re.findall(r'[A-Za-z_]\w*', v)}
    cvars = corner_vars(cornerlib, 'mos', wanted, ('tt', 'ff', 'ss'))
    user = [('w', '3.74e-06', True), ('l', '3e-07', True), ('Nx', spd['nx'], True), ('corner', '0', False),
            ('T', '27', False), ('trise', spd['trise'], False), ('mm_ok', '1', False)]
    names = {n.lower(): n for n, _ in sp}
    names.update({n.lower(): CRN + n for n in cvars})
    names.update({u.lower(): u for u, _, _ in user})
    names.update({'corner': 'corner', 't': 'T'})
    tr = lambda e: translate(re.sub(r'v\(\s*2\s*,\s*4\s*\)', '0', e), names)
    sheet = Sheet(name)
    terminals(sheet, ports, -1400, -300)
    skip = {u.lower() for u, _, _ in user} | {'mm_ok', 'ic_'}      # ic_ only picks the .if branch, kept by subckt()
    var = corner_locals(cvars, tr) + [(n, tr(v)) for n, v in sp if n.lower() not in skip]
    sheet.comp('VAR1', 'Var', -1400, -1400, [par(n, v) for n, v in var])
    # PSP's parameters are capitals in mosvar.va too. level only picks ngspice's model; TYPE is the module's default
    # (-1, n-type), dropped because circuitRF reads a TYPE as its own type selector on its ngspice and VACASK routes.
    mpar = [(k.upper(), tr(v)) for k, v in card if k.lower() not in ('level', 'type')]
    dio = {k.lower(): tr(v) for k, v in model_card(lines, 'dsubw')[1]}
    x, y = 800, 0
    for l in body:
        t = l.split()
        el = t[0][0].upper()
        kv = dict((k.lower(), v) for k, v in assignments(l))
        if el == 'N':                                   # a mosvar device: g, bi, b
            mm = lambda k, v: 'agauss(%s, %s, %s)' % (tr(v), tr(mmlib['sg13g2_hv_svaricap_d%s_mm' % k]), MM_OK)
            ip = [('m' if k == 'm' else k.upper(), mm(k, v) if k in ('w', 'l') else
                   tr(v) + ('+' + DEVICE_TEMP if k == 'dta' else '')) for k, v in assignments(l.split(t[4], 1)[1])]
            verilog_a(sheet, 0, y, os.path.join(osdi_dir, 'mosvar.osdi'), t[1:4], mpar + ip, inst=t[0])
            y += 1000
        elif el in 'RC' and not {'2', '4'} & set(t[1:3]):
            sheet.two_pin(t[0], 'Resistor' if el == 'R' else 'Capacitor', x, 0, par(el, tr(kv[el.lower()]), True),
                          t[1], t[2])
            x += 400
        elif el == 'D':
            # circuitRF's diode has no sidewall terms: the PDK's diode is its area diode and its perimeter
            # (sidewall) diode side by side, at the cell's T, with ngspice's TNOM and EG.
            a, pj = tr(kv['area']), tr(kv['pj'])
            for k, (i_s, n, cj, vj, m) in enumerate(((f"{dio['is']}*({a})", dio['n'], f"{dio['cjo']}*({a})", dio['vj'], dio['m']),
                                                     (f"{dio['jsw']}*({pj})", dio['ns'], f"{dio['cjp']}*({pj})", dio['php'], dio['mjsw']))):
                sheet.comp(t[0] + 'ap'[k], 'Diode', x, 0, [par('Is', i_s), par('N', n), par('Cj0', cj), par('Vj', vj),
                                                          par('M', m), par('Fc', dio['fc']), par('Temp', 'T'),
                                                          par('Tnom', '27'), par('Eg', '1.11')])
                sheet.stub(x, -200, 0, -100, t[1]); sheet.stub(x, 200, 0, 100, t[2])
                x += 400
    # The PDK states no ratings for the varactor; it is built on the 3.3 V gate oxide, so the cell carries the
    # HV PMOS card's gate-to-bulk rating (its bulk is the same n-well) for each gate against the well.
    _, pcard = model_card(hv_parm, 'sg13g2_hv_pmos_psp')
    vgb = dict((k.lower(), v) for k, v in pcard)['vgb_max']
    limits = ' '.join(f'V{g}W_max={vgb} V V{g}W_min=-{vgb} V' for g in ('G1', 'G2'))
    write_cell(lib, name, ports, user, sheet, 'var', VAR_DOC.format(name=name, limits=limits), Limits=limits)


VAR_DOC = """# {name}

IHP SG13G2 MOS varactor as in the PDK (`sg13g2_svaricaphv_mod.lib`): two
accumulation-mode MOS varactors, G1 and G2, on one n-well W, each the PDK's
mosvar 1.3 card on the PDK's mosvar.osdi, with the subckt's well resistance,
well-to-substrate diode and substrate resistance, and the coupling between the
two gates. The capacitance is set by V(G,W): tune it from the well.

| Parameter | Meaning |
|---|---|
| w | gate width, m (layout: 3.74u or 9.74u) |
| l | gate length, m (layout: 0.3u or 0.8u) |
| Nx | gate columns, 1 to 10 |
| corner | 0 tt, 1 ff, 2 ss (cornerMOShv.lib); -1 the workspace's kit corner (a `_stat` section there: process Monte Carlo) |
| mm_ok | 1 mismatch draws (w, l of each gate) in a Monte Carlo trial (kit default; the PDK's 0), 0 none |
| T | ambient temperature, degC (PDK default 27) |
| trise | temperature offset of the varactors, K |

The defaults are the PCell's (w 3.74u, l 0.3u). The well-to-substrate diode is
written as two circuitRF diodes, its area and its sidewall part.

Device limits (the cell's `Limits`): `{limits}`.
The PDK states none for the varactor; these are the HV PMOS card's vgb_max
(the same 3.3 V gate oxide over n-well), each bounding both signs.

Terminals: G1, W (well), G2, bn (substrate). Generated by ihp2crf.py; do not
edit, regenerate.
"""


MOS_DOC = """# {name}

IHP SG13G2 {name} as in the PDK (`sg13g2_mos*_mod.lib`, rfmode 0): PSP 103.6
(the PDK's psp103.osdi) with the PDK's card and corner factors, source and
drain junctions from w, ng and the subckt's z1, z2.

| Parameter | Meaning |
|---|---|
| w, l | total gate width and length, m |
| ng | gate fingers |
| m | parallel devices |
| corner | 0 tt, 1 ff, 2 ss, 3 sf, 4 fs (cornerMOS*.lib); -1 the workspace's kit corner (a `_stat` section there: process Monte Carlo) |
| mm_ok | 1 mismatch draws in a Monte Carlo trial (kit default; the PDK's 0), 0 none |
| T | ambient temperature, degC (PDK default 27) |
| trise | temperature offset, K |
| pre_layout | 1 pre-layout (PDK default), 0 post-layout |

Device limits (the cell's `Limits`): `{limits}`.
They are the PDK card's vgs_max, vgd_max, vgb_max, vds_max, vdb_max and
vsb_max, each bounding both signs, as circuitRF imports a card's ratings.
circuitRF checks every instance against them on each run, warns when one is
exceeded, and writes LimitPeak and LimitMargin.

Terminals: d, g, s, b. Generated by ihp2crf.py; do not edit, regenerate.
"""
RFMOS_DOC = """# {name}

IHP SG13G2 {pdk} at rfmode 1 (`sg13g2_mos*_mod.lib`), the PDK's RF model:
the `_psp_rf` card on PSP 103.6 with non-quasi-static channel charge (the
PDK's psp103_nqs.osdi, module PSPNQS103VA). Beside the plain card it has the
gate resistance (rshg, rgo), the bulk and well resistances (rbulko, rwello),
the junction resistances (rjunso, rjundo), NQS (swnqs 5) and the RF overlap
and fringe terms, all as the PDK scales them with w, l and ng. Use it for a
MOS at RF and mmWave (LNA, switch, mixer, PA): the plain cell has none of
these resistances, so its input match, fmax and noise read optimistic there.
DC is the same as the plain cell's.

NQS is off by default (nqs 0): circuitRF's small-signal solution of PSP
103's NQS equations differs from ngspice's, by 13 % in the gate capacitance
at 1 GHz, where NQS should vanish. Quasi-static, the cell is exact against
the PDK's RF model with NQS off, and within 2 % (S11) and 4 % (S21) of the
full model in ngspice at 100 GHz (w 10 um, ng 4), where the plain cell's S21
is 34 % off. nqs 1 is the PDK's swnqs 5.

| Parameter | Meaning |
|---|---|
| w, l | total gate width and length, m |
| ng | gate fingers |
| m | parallel devices |
| corner | 0 tt, 1 ff, 2 ss, 3 sf, 4 fs (cornerMOS*.lib); -1 the workspace's kit corner (a `_stat` section there: process Monte Carlo) |
| mm_ok | 1 mismatch draws in a Monte Carlo trial (kit default; the PDK's 0), 0 none |
| T | ambient temperature, degC (PDK default 27) |
| trise | temperature offset, K |
| pre_layout | 1 pre-layout (PDK default), 0 post-layout |
| nqs | 0 quasi-static (default), 1 the PDK's NQS (swnqs 5) |

Device limits (the cell's `Limits`): `{limits}`.

Layout: IHP's RF PCell, its guard ring the bulk pin (TIE).

Terminals: d, g, s, b. Generated by ihp2crf.py; do not edit, regenerate.
"""
HBT_DOC = """# {name}

IHP SG13G2 {name} as in the PDK (`sg13g2_hbt_mod.lib`): VBIC 1.3 (OSDI,
five terminals), every model parameter the PDK's own expression of the cell
parameters, substrate network and thermal node as in the PDK subcircuit.

| Parameter | Meaning |
|---|---|
| Nx | number of emitters |{le}
| corner | 0 typ, 1 bcs, 2 wcs (cornerHBT.lib); -1 the workspace's kit corner (a `_stat` section there: process Monte Carlo) |
| mm_ok | 1 mismatch draws in a Monte Carlo trial (kit default; the PDK's 0), 0 none |
| T | ambient temperature, degC (PDK default 27) |
| dtemp | device temperature offset, K |
| selft | 1 self-heating (PDK default), 0 off |

Device limits (the cell's `Limits`): `{{limits}}`.
They are the PDK card's vbe_max, vbc_max and vce_max, each bounding both signs,
as circuitRF imports a card's ratings. circuitRF checks every instance against
them on each run, warns when one is exceeded, and writes LimitPeak and
LimitMargin.

Terminals: c, b, e, bn (substrate){t}. Generated by ihp2crf.py; do not edit,
regenerate.
"""
T5_DOC = """, t (thermal node). The voltage at t is the device's temperature
rise in K: left open, the PDK's 1 GOhm to ground holds it at the self-heated
value, as in the four-terminal cell; tied to ground, the device stays at T;
wired to another device's t, the two share one temperature"""
RES_DOC = """# {name}

IHP SG13G2 {name} as in the PDK (`resistors_mod.lib`): CMC R3 (OSDI), every
parameter the PDK's own expression of w, l{b} and the corner.

| Parameter | Meaning |
|---|---|
| w, l | drawn width and length, m |{bdoc}
| m | parallel devices |
| corner | 0 typ, 1 bcs, 2 wcs (cornerRES.lib); -1 the workspace's kit corner (a `_stat` section there: process Monte Carlo) |
| mm_ok | 1 mismatch draws in a Monte Carlo trial (kit default; the PDK's 0), 0 none |
| T | ambient temperature, degC (PDK default 27) |
| trise | temperature offset, K |

Component Parameters shows R (the cell's `Estimates`) at the placed values:
the zero-bias resistance from terminal to terminal, from the same R3
parameters, with no simulation.

Terminals: 1, 2, bn (body). Generated by ihp2crf.py; do not edit, regenerate.
"""
DOCS = {'cap_cmim': """# cap_cmim

IHP SG13G2 MIM capacitor as in the PDK (`capacitors_mod.lib`): 55 mOhm in
series with C = cap_carea*W*L + 40 aF/um * perimeter (W, L in um), with the
model's temperature coefficients around 27 degC.

| Parameter | Meaning |
|---|---|
| w, l | plate width and length, m |
| corner | 0 typ, 1 bcs, 2 wcs (cornerCAP.lib); -1 the workspace's kit corner (a `_stat` section there: process Monte Carlo) |
| mm_ok | 1 mismatch draws in a Monte Carlo trial (kit default; the PDK's 0), 0 none |
| T | temperature, degC |

Component Parameters shows C (the cell's `Estimates`) at the placed values,
from the same expression, with no simulation.

Terminals: PLUS (top plate), MINUS. Plate parasitics come from extraction,
as in the PDK. Generated by ihp2crf.py; do not edit, regenerate.
""", 'bondpad_em': """# bondpad_em

The IHP SG13G2 bond pad as the PDK's `bondpad` PCell draws it at its defaults
(80 um octagon on TopMetal2, rings on TopMetal1, Metal5, Metal4 and Metal3
under its edge), as a lumped model fitted to a planar EM (MoM) run of that
drawing on the kit's stackup from 1 to 25 GHz (`examples/pad`):
PAD - Cox - n1, then Rsub in parallel with Csub from n1 to SUB.

| Parameter | Meaning | Fitted |
|---|---|---|
| Cox | oxide capacitance, pad to the silicon | 40.55 fF |
| Rsub | resistance through the silicon to SUB | 1986 Ohm |
| Csub | capacitance through the silicon to SUB | 19.74 fF |

The model matches the EM admittance within 15.4 % from 1 to 25 GHz; above
that the EM run is not passive, so the model is not checked there. SUB is the
backside of the 750 um wafer at 50 Ohm cm, with nothing tying the substrate
near the pad. A substrate contact or guard ring close to the pad lowers Rsub,
and a thinned die changes Rsub and Csub: rerun `examples/pad` on that stack.
Cox scales with the plate area (5303 um2 here).

No corner and no Monte Carlo: the PDK has no statistics for the pad (its
`bondpad` subcircuit is empty), and the fit is at the nominal stack.

ESD: place the kit's ESD cells (diodevdd_2kv, diodevdd_4kv, diodevss_2kv,
diodevss_4kv) with their PAD on this cell's PAD and their VDD and VSS on the
rails. They sit in parallel with this cell, and their bias-dependent junction
capacitance adds to the load at PAD. This cell holds only the pad metal over
the substrate; the diodes and their layout are separate.

Terminals: PAD, SUB. The layout is the PDK's `bondpad` PCell; circuitRF 1.11.1
and newer draw their own BONDPAD under that name (a known gap). Generated by
ihp2crf.py; do not edit, regenerate.
"""}


# The cross-section of SG13G2_os_process_spec.pdf (Rev. 1.2, Fig. 1.1.1 and table 2.16), top down, in um: what the
# ITF does not give (passivation, the gaps between metals, the MIM, the silicon). Conductor thicknesses and
# resistances, and the vias, come from the ITF.
SPEC_PASSIVATION = (0.4, 6.6, 1.5)          # TPASS2 SiN, its eR; TPASS1 oxide over TopMetal2
SPEC_GAP = {('TopMetal2', 'TopMetal1'): 2.8, ('TopMetal1', 'Metal5'): 0.85, ('Metal5', 'Metal4'): 0.54,
            ('Metal4', 'Metal3'): 0.54, ('Metal3', 'Metal2'): 0.54, ('Metal2', 'Metal1'): 0.54}
SPEC_ILD0 = (0.64, 0.62)                    # Metal1 to Activ: 640 nm of oxide and nitride, modelled as 620 nm at eR 4.1
SPEC_MIM = (0.04, 0.15, 1.5e-3)             # TISMIM dielectric, TMIMTOP plate, CMIMA 1.5 fF/um2 (F/m2), on Metal5
SPEC_STI = 0.4                              # TSTI, the Activ slab
SPEC_SILICON = ((3.75, 20.0), (750.0, 50.0))   # EPI and bulk: thickness um, resistivity Ohm cm
EPS_OX = 4.1
# Neither the ITF nor the process specification states these two; they are the values IHP's EM workflow uses.
MIM_PLATE_SIGMA, VMIM_SIGMA = 5.0e5, 2.191e6


def read_itf(path):
    """CONDUCTOR name -> (thickness um, RPSQ ohm/sq); VIA name -> (from, to, area um2, ohm per via)."""
    text = open(path).read()
    kv = lambda body: dict(re.findall(r'(\w+)=([\w.+-]+)', body))
    conds = {n: (float(p['THICKNESS']), float(p['RPSQ']))
             for n, p in ((m[1], kv(m[2])) for m in re.finditer(r'^CONDUCTOR\s+(\w+)\s*\{([^}]*)\}', text, re.M))}
    vias = {n: (p['FROM'], p['TO'], float(p['AREA']), float(p['RPV']))
            for n, p in ((m[1], kv(m[2])) for m in re.finditer(r'^VIA\s+(\w+)\s*\{([^}]*)\}', text, re.M))}
    return conds, vias


def make_tech(pdk, path):
    """IHP SG13G2 technology: KLayout's layer table, and an EM stackup from the PDK's Apache-2.0 sources: the ITF
    (libs.tech/parasitics/itf/sg13g2_typ.itf) for the metals and vias, the process specification for the rest."""
    import xml.etree.ElementTree as ET
    lyp = ET.parse(os.path.join(pdk, 'libs.tech/klayout/tech/sg13g2.lyp')).getroot()
    # The layer table's stipples, named as circuitRF's own .lyp import names them: by <name>, or pattern<order>;
    # a repeated name becomes <name>-<order>. A layer refers to one by its <order>. Masks that are not square
    # (at most 32 a side) are skipped.
    patterns, by_order, used, nxt = [], {}, set(), 0
    for d in lyp.iter('custom-dither-pattern'):
        o = (d.findtext('order') or '').strip()
        order = int(o) if re.fullmatch(r'[+-]?\d+', o) else nxt
        nxt = order + 1
        rows = [(l.text or '').strip() for l in d.findall('pattern[1]/line')]
        if not rows or len(rows) > 32 or any(len(r) != len(rows) for r in rows):
            continue
        base = (d.findtext('name') or '').strip() or 'pattern%d' % order
        name, k = base, 1
        while name.lower() in used:
            name, k = '%s-%d' % (base, order) + ('-%d' % k if k > 1 else ''), k + 1
        used.add(name.lower())
        patterns.append({"Name": name, "Rows": rows})
        by_order[order] = name

    layers, seen, gds = [], set(), {}
    for i, p in enumerate(lyp.iter('properties')):
        src, name = (p.findtext('source') or '').strip(), (p.findtext('name') or '').strip()
        m = re.match(r'(\d+)/(\d+)', src)
        if not m or (int(m[1]), int(m[2])) in seen:
            continue
        seen.add((int(m[1]), int(m[2])))
        gds.setdefault(name, {"Layer": int(m[1]), "Datatype": int(m[2])})
        c = (p.findtext('fill-color') or '#808080').lstrip('#')
        # The fill, as circuitRF resolves it: C<n> paints through pattern <n> at full opacity (the mask is what
        # lets the layer beneath show), I1 is hollow, anything else is a solid 35 % wash. With the pattern, a
        # via reads as a via on the metal it lands on, though the PDK gives both one colour.
        f = re.fullmatch(r'([CI])\s*([+-]?\d+)', (p.findtext('dither-pattern') or '').strip(), re.I)
        kind, n = (f[1].upper(), int(f[2])) if f else ('', 0)
        fill = {"FillOpacity": 0.35}
        if kind == 'C' and n in by_order:
            fill = {"FillOpacity": 1.0, "FillPattern": by_order[n]}
        elif (kind, n) == ('I', 1):
            fill = {"FillOpacity": 0.0}
        layers.append(dict({"Key": {"Layer": int(m[1]), "Datatype": int(m[2])}, "Name": name,
                            "Color": {"r": int(c[0:2], 16), "g": int(c[2:4], 16), "b": int(c[4:6], 16), "a": 255}},
                           **fill, ZOrder=i, Purpose=name.split('.')[-1] if '.' in name else 'drawing'))
    named = {l.get('FillPattern') for l in layers}
    patterns = [q for q in patterns if q['Name'] in named]          # only those a layer names

    conds, vias = read_itf(os.path.join(pdk, 'libs.tech/parasitics/itf/sg13g2_typ.itf'))
    dbu = lambda um: int(round(um * 1000))                         # 1 DBU = 1 nm

    def dielectric(name, t_um, epsr, sigma=0.0):
        return {"Kind": "Dielectric", "Name": name, "ThicknessDbu": dbu(t_um), "Epsr": round(epsr, 4), "TanD": 0.0,
                "Mur": 1, "SigmaSm": sigma, "DrawingLayers": [], "IsGroundReference": False}

    def conductor(name, t_um, sigma, layer=None, ground=False):
        return {"Kind": "Conductor", "Name": name, "ThicknessDbu": dbu(t_um), "Epsr": 1, "TanD": 0, "Mur": 1,
                "SigmaSm": float('%.4g' % sigma), "DrawingLayers": [gds[layer + '.drawing']] if layer else [],
                "IsGroundReference": ground}

    def metal(name):                                               # sigma = 1 / (RPSQ * t)
        t, rpsq = conds[name]
        return conductor(name, t, 1 / (rpsq * t * 1e-6), name)

    t_sin, eps_sin, t_pass_ox = SPEC_PASSIVATION
    t_mim, t_plate, c_mim = SPEC_MIM
    eps_mim = c_mim * t_mim * 1e-6 / 8.8541878128e-12             # the permittivity that gives CMIMA at TISMIM
    stack = [dielectric('Passive', t_sin, eps_sin), dielectric('SiO2 1', t_pass_ox, EPS_OX), metal('TopMetal2'),
             dielectric('SiO2 2', SPEC_GAP['TopMetal2', 'TopMetal1'], EPS_OX), metal('TopMetal1'),
             dielectric('SiO2 3', SPEC_GAP['TopMetal1', 'Metal5'] - t_plate - t_mim, EPS_OX),
             conductor('MIM', t_plate, MIM_PLATE_SIGMA, 'MIM'), dielectric('MIM dielectric', t_mim, eps_mim)]
    lower = ['Metal5', 'Metal4', 'Metal3', 'Metal2', 'Metal1']
    for k, name in enumerate(lower):
        stack.append(metal(name))
        if k + 1 < len(lower):
            stack.append(dielectric('SiO2 %d' % (k + 4), SPEC_GAP[name, lower[k + 1]], EPS_OX))
    t_ild0, t_eff = SPEC_ILD0
    stack.append(dielectric('ILD0', t_ild0, EPS_OX * t_ild0 / t_eff))
    t_act, rpsq_act = conds['Activ']
    stack.append(conductor('Activ', SPEC_STI, 1 / (rpsq_act * t_act * 1e-6), 'Activ'))
    for name, (t, rho) in zip(('EPI', 'Substrate'), SPEC_SILICON):
        stack.append(dielectric(name, t, 11.9, 100.0 / rho))       # Ohm cm -> S/m
    stack.append(conductor('Backside', 1.0, 5.8e7, ground=True))

    # A via's sigma = h / (RPV * AREA), h the gap it crosses. The ITF calls the contact to Activ ContIntActiv.
    thick = {l['Name']: l['ThicknessDbu'] / 1000 for l in stack}
    order = [l['Name'] for l in stack]
    def gap(lo, hi):                                               # from the top of lo to the bottom of hi
        return sum(thick[n] for n in order[order.index(hi) + 1:order.index(lo)])
    def via(name, layer, lo, hi, sigma):
        return {"Kind": "Via", "Name": name, "ThicknessDbu": 0, "Epsr": 1, "TanD": 0, "Mur": 1,
                "SigmaSm": float('%.4g' % sigma), "DrawingLayers": [gds[layer + '.drawing']],
                "IsGroundReference": False, "Fill": "Solid", "SpanFromLayer": lo, "SpanToLayer": hi}
    for itf_name, name in (('TopVia2', 'TopVia2'), ('TopVia1', 'TopVia1'), ('Via4', 'Via4'), ('Via3', 'Via3'),
                           ('Via2', 'Via2'), ('Via1', 'Via1'), ('ContIntActiv', 'Cont')):
        lo, hi, area, rpv = vias[itf_name]
        stack.append(via(name, name, lo, hi, gap(lo, hi) * 1e-6 / (rpv * area * 1e-12)))
    stack.append(via('Vmim', 'Vmim', 'MIM', 'TopMetal1', VMIM_SIGMA))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tech = {"FormatVersion": 1, "Name": "IHP SG13G2 (from the PDK's ITF and process specification)",
            "DefaultDisplayUnit": "Um", "DefaultSnapDbu": 5, "Layers": layers, "FillPatterns": patterns,
            "Stackup": {"Top": "Open", "Bottom": "Ground", "Layers": stack}, "DrcRules": []}
    json.dump(tech, open(path, 'w'), indent=1)
    # The same stack with Metal1 as the ground reference: a line or a pad over a Metal1 plane, the usual return
    # on chip. circuitRF takes the nearest ground-reference conductor below a line for its return (the Line
    # Calculator, a placed line, a planar port), and the planar MoM's Green's function puts its infinite plane
    # there; on the main file that is the backside, 760 um down through the silicon.
    for l in stack:
        if l['Name'] == 'Metal1':
            l['IsGroundReference'] = True
    tech['Name'] = "IHP SG13G2, Metal1 as the ground plane (from the PDK's ITF and process specification)"
    json.dump(tech, open(path.replace('.ctech', '_Metal1_ground.ctech'), 'w'), indent=1)


KIT_DOC = """# IHP SG13G2 kit for circuitRF

Generated from the IHP SG13G2 PDK (commit {commit}) by `ihp2crf.py`; checked
against the PDK's own models in ngspice and Xyce by `validate_ihp_kit.py`.
Both are in `generator/` of github.com/aissus/circuitRF-IHP-SG13G2-PDK, the
repository this kit is built in (`./kit.sh generator/build.sh` redoes all of
it). `BUILD` names the circuitRF version it was built and validated on, the
oldest it supports. Do not edit; regenerate.

Start a project on it:

    generator/circuitrf-ihp-workspace my_project      # then open my_project in circuitRF

The workspace references this folder as a library (Workspace > Libraries >
IHP_SG13G2) and gets its own copy of the technology. It also imports the IHP
Open PDK itself, whose own parts simulate as imported; the HBTs among them run
on this kit's VBIC 1.3, which the workspace declares to stand in for ngspice's
built-in VBIC. `VALIDATION` checks those parts too (the rows marked pdk://).

| Cell | Device | Parameters |
|---|---|---|
| npn13G2 | HBT, high fT | Nx, corner, T, dtemp, selft |
| npn13G2l | HBT, long emitter | Nx, le, corner, T, dtemp, selft |
| npn13G2v | HBT, high breakdown | Nx, le, corner, T, dtemp, selft |
| rsil | silicided poly resistor | w, l, m, corner, T, trise |
| rppd | p+ poly resistor | w, l, b, m, corner, T, trise |
| rhigh | high-ohmic poly resistor | w, l, b, m, corner, T, trise |
| cap_cmim | MIM capacitor | w, l, corner, T |
| sg13_lv_nmos, sg13_lv_pmos | 1.2 V MOSFETs | w, l, ng, m, corner, T, trise, pre_layout |
| sg13_hv_nmos, sg13_hv_pmos | 3.3 V MOSFETs | w, l, ng, m, corner, T, trise, pre_layout |
| sg13_lv_rf_nmos, sg13_lv_rf_pmos, sg13_hv_rf_nmos, sg13_hv_rf_pmos | the same at rfmode 1: the PDK's RF cards (gate, bulk and junction resistances; PSP 103 NQS, off unless nqs=1) | w, l, ng, m, corner, T, trise, pre_layout, nqs |
| npn13G2_5t, npn13G2l_5t, npn13G2v_5t | the HBTs with their thermal node t as a terminal | as the HBT |
| diodevdd_2kv, diodevdd_4kv, diodevss_2kv, diodevss_4kv | ESD diodes, PAD to VDD or VSS | m, T |
| dantenna, dpantenna | antenna diodes | w, l, T |
| schottky_nbl1 | Schottky diode | w, l, Nx, Ny, corner, T |
| pnpMPA | vertical PNP | w, l, ac, corner, T |
| ntap1, ptap1 | well and substrate ties | R, w, l |
| sg13_hv_svaricap | MOS varactor (mosvar 1.3) | w, l, Nx, corner, T, trise, mm_ok |
| bondpad_em | bond pad, C and substrate loss from planar EM | Cox, Rsub, Csub |

The HBT and MOSFET cells carry the PDK cards' voltage ratings (vbe_max, vce_max, vgs_max, vds_max, ...) as
device limits, each bounding both signs: circuitRF warns when a run takes an instance past one and writes
LimitPeak and LimitMargin. The varactor, for which the PDK states no rating, carries the HV PMOS card's
vgb_max for each gate against the well. The resistors and the MIM capacitor state their R and C as estimates, which
Component Parameters shows at the placed values without a simulation.

The diodes, the Schottky, pnpMPA and the taps are the PDK's ngspice diode, Gummel-Poon and R/C elements as
circuitRF's own Diode, PNP, Resistor and Capacitor; each cell's README names the card parameters circuitRF does
not read (a diode's high-injection knee, temperature coefficients), which matter only at high forward current
or away from 27 degC.

corner: 0 typ, 1 bcs, 2 wcs (MOSFETs: 0 tt, 1 ff, 2 ss, 3 sf, 4 fs; the varactor and the Schottky: 0 tt, 1 ff, 2 ss). T in degC (27 is the PDK's nominal; circuitRF's
own default would be 26.85). Lengths in metres, as in the PDK.

**Statistics.** Every cell also takes corner=-1 and mm_ok. With corner=-1 a cell follows the workspace's kit
corner: it reads the PDK's own corner globals, which circuitRF binds from the section chosen for that device's
corner file (cornerMOSlv.lib, cornerMOShv.lib, cornerHBT.lib, cornerRES.lib, cornerCAP.lib; the first section
when none is chosen), so the corner panel and `circuitrf yield corners` sweep it. Choosing the PDK's
`_stat` section (mos_tt_stat, hbt_typ_stat, res_stat, cap_typ_stat) there brings the PDK's process draws
into `circuitrf yield mc`: shared by every instance, except the resistors', which the PDK draws in each
instance's card and the kit does too. mm_ok=1 (the default here; the PDK's is 0) adds the PDK's
mismatch draws, per instance: MOSFET w, l, Vth and mobility by area, HBT emitter area, resistor sheet
resistance and geometry, MIM capacitance by area. Outside a Monte Carlo trial every draw is its nominal value,
so a nominal run is unchanged. `VALIDATION` checks the mean and sigma of each against ngspice's Monte Carlo on
the PDK's own libraries (the rows marked MC).

Symbols are IHP's Qucs-S ones (qucs2csym.py, from the PDK's qucs-s/user_lib).

**harmonicaRF** (interactive harmonic load-pull, Tools > harmonicaRF in
circuitRF) takes a single compiled device, not a subcircuit cell, so the HBTs
are also compiled whole: `models/osdi/npn13G2.osdi`, `npn13G2l.osdi` and
`npn13G2v.osdi` (and each platform's in `models/osdi/<platform>/`) are VBIC 1.3 as base, collector, emitter (what harmonicaRF
connects as gate, drain, source), thermal node internal, the PDK substrate
network built in, and every VBIC parameter set inside from the PDK's own
expressions. Their only parameters are Nx (and le on npn13G2l/v), corner and
temp. A build of the repository writes ready-to-pull documents into its
examples/harmonica; make others with `generator/harmonica_ihp.py charm <out> --device npn13G2v --nx 4 ...`.

**Layout.** IHP's own KLayout PCells (`sg13g2_pycell_lib`: HBTs, MOS,
resistors, MIM, inductors, diodes, ESD, pads, seal ring, ...) come with the
PDK import: circuitRF declares them in the workspace's `ihp-sg13g2-pcells/`
and draws them through its CNI bridge. `PCELLS` lists each one, drawn by
circuitRF and compared with KLayout's own drawing. circuitRF runs the PDK's
scripts once you allow them (it asks; headless, `--trust-kit <that folder>`).
The PDK declares most parameters as text: write lengths as `0.9u` or `9e-07`
and counts such as `ng` and `b` as `2`. A bare number in a text field is
ignored, and the cell keeps its default. Each kit cell names the PCell that
draws it (`LayoutGenerator`) and its pin map (`Terminals`): Update Layout
from Schematic places a kit cell as its PCell at the instance's values, and
LVS pairs the two. `bondpad` is a known gap in circuitRF: from 1.11.1 its own
BONDPAD takes the name, so placing it draws circuitRF's pad, not IHP's.

`tech/IHP_SG13G2.ctech`: all 378 KLayout layers with their GDS numbers and
the PDK's colours and fill patterns, so a via reads as a via on the metal it
lands on, and an EM stackup from the PDK's ITF (metal thickness and sheet
resistance, vias) and process specification (passivation, the oxide between
the metals, the MIM, EPI 3.75 um at 20 Ohm cm, a 750 um wafer at 50 Ohm cm,
ground at the backside).
A workspace gets its own copy, so a thinned die is a change to that copy's
Substrate row. No DRC rules: use KLayout's IHP decks.
`tech/IHP_SG13G2_Metal1_ground.ctech` is the same stack with Metal1 as the
ground reference, for a line over a Metal1 plane: against the main
technology's backside ground the Line Calculator sizes a 50 Ohm line on
TopMetal2 at 610 um.

Accuracy against the PDK (validate_ihp_kit.py): resistors and MIM capacitor
within 0.1 %; HBT currents within 0.1 % at moderate current, up to ~1.5 % at
high power with self-heating (the VBIC 1.3 source has a temperature-dependent
rth, ngspice's built-in VBIC does not), and a few nA off at sub-uA base
currents. Harmonic balance, npn13G2 at 10 GHz into compression: within
0.015 dB of Xyce, as a kit cell and as the harmonicaRF DUT.
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--pdk', default=os.environ.get('PDKPATH'))
    # As the cells name their models. circuitRF resolves a relative reference in a library cell against the
    # library's root, the folder holding its .cws (written below), so the kit can be moved or copied whole.
    ap.add_argument('--osdi', default='models/osdi')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    m = os.path.join(a.pdk, 'libs.tech', 'ngspice', 'models')
    os.makedirs(a.out, exist_ok=True)

    hbt = logical_lines(read(os.path.join(m, 'sg13g2_hbt_mod.lib')))
    hbt_mm = logical_lines(read(os.path.join(m, 'sg13g2_hbt_mod_mismatch.lib')))
    chbt = logical_lines(read(os.path.join(m, 'cornerHBT.lib')))
    # each HBT, and its five-terminal version, whose thermal node t is a terminal (the PDK's *_5t)
    for name in [d + t for d in ('npn13G2', 'npn13G2l', 'npn13G2v') for t in ('', '_5t')]:
        _, body = subckt(hbt, name)
        sp = dict((k.lower(), v) for l in body if l.lower().startswith('.param') for k, v in assignments(l[6:]))
        user = {'Nx': sp['nx'], 'corner': '0', 'T': '27', 'dtemp': sp.get('dtemp', '0'), 'selft': sp.get('selft', '1')}
        if not name.startswith('npn13G2_') and name != 'npn13G2':
            user['le'] = sp['le']
        five = name.endswith('_5t')
        user['mm_ok'] = '1'
        # mismatch: the PDK draws the VBIC area factor, area=qarea; VBIC 1.3 has no area, and its m (circuitRF's own
        # multiplier) scales every current, charge and noise source, as area does
        _, mbody = subckt(hbt_mm, name)
        qarea = next(v for l in mbody if l.lower().startswith('.param') for k, v in assignments(l[6:]) if k.lower() == 'qarea')
        device_cell(a.out, a.osdi, hbt, chbt, 'hbt', name, user, 'npn5' if five else 'npn',
                    HBT_DOC.format(name=name, le='\n| le | emitter length, m |' if 'le' in user else '',
                                   t=T5_DOC if five else ''),
                    drop={'level', 'vbe_max', 'vbc_max', 'vce_max', 'dtemp', 'm'},
                    instance_extra=[('trise', 'dtemp+' + DEVICE_TEMP), ('m', translate(qarea, {}))])

    res = logical_lines(read(os.path.join(m, 'resistors_mod.lib')))
    res_mm = logical_lines(read(os.path.join(m, 'resistors_mod_mismatch.lib')))
    cres = logical_lines(read(os.path.join(m, 'cornerRES.lib')))
    for name in ('rsil', 'rppd', 'rhigh'):
        src = res if any(l.lower().startswith('.subckt %s ' % name) for l in res) else res_mm
        _, body = subckt(src, name)
        sp = dict((k.lower(), v) for l in body if l.lower().startswith('.param') for k, v in assignments(l[6:]))
        user = {'w': sp['w'], 'l': sp['l'], 'm': sp.get('m', '1'), 'corner': '0', 'T': '27', 'trise': sp.get('trise', '0')}
        if 'b' in sp:
            user['b'] = sp['b']
        user['mm_ok'] = '1'
        # mismatch as resistors_mod_mismatch.lib: R3's own (sw_mman=1), the instance's nsmm_* draws and the card's
        # smm_* sigmas, which cornerRES.lib's *_mismatch sections state
        _, mbody = subckt(res_mm, name)
        minst = next(l for l in mbody if l[0].upper() == 'N')
        mmodel = re.split(r'\s\w+\s*=', minst, 1)[0].split()[-1]     # nets, then the model, then key=value
        mm_names = {k.lower(): v for k, v in corner_section(cres, 'res_typ_mismatch').items()}
        mm = [(k.lower(), translate(v, mm_names)) for k, v in assignments(minst.split(mmodel, 1)[1])
              if k.lower().startswith('nsmm_')]
        mm += [(k.lower(), translate(v, mm_names)) for k, v in model_card(res_mm, mmodel)[1] if k.lower().startswith('smm_')]
        device_cell(a.out, a.osdi, src, cres, 'res', name, user, 'res',
                    RES_DOC.format(name=name, b=', b' if 'b' in user else '',
                                   bdoc='\n| b | number of bends |' if 'b' in user else ''),
                    drop={'level', 'trise', 'sw_mman'},
                    instance_extra=[('trise', 'trise+' + DEVICE_TEMP), ('sw_mman', '1')] + mm)

    native_devices(a.out, m)
    cap = logical_lines(read(os.path.join(m, 'capacitors_mod.lib')))
    cap_cell(a.out, cap, logical_lines(read(os.path.join(m, 'cornerCAP.lib'))),
             logical_lines(read(os.path.join(m, 'capacitors_mod_mismatch.lib'))))
    for v in ('lv', 'hv'):
        lib = [logical_lines(read(os.path.join(m, f))) for f in
               ('sg13g2_mos%s_mod.lib' % v, 'sg13g2_mos%s_parm.lib' % v, 'cornerMOS%s.lib' % v)]
        mmlib = {n.lower(): val for l in logical_lines(read(os.path.join(m, 'sg13g2_mos%s_mismatch.lib' % v)))
                 if l.lower().startswith('.param') for n, val in assignments(l[6:])}
        for t in ('nmos', 'pmos', 'rf_nmos', 'rf_pmos'):
            mos_cell(a.out, a.osdi, *lib, mmlib, 'sg13_%s_%s' % (v, t))
    varactor_cell(a.out, a.osdi, logical_lines(read(os.path.join(m, 'sg13g2_svaricaphv_mod.lib'))),
                  *[logical_lines(read(os.path.join(m, f))) for f in ('cornerMOShv.lib', 'sg13g2_moshv_parm.lib')],
                  {n.lower(): val for l in logical_lines(read(os.path.join(m, 'sg13g2_moshv_mismatch.lib')))
                   if l.lower().startswith('.param') for n, val in assignments(l[6:])})
    pad_cell(a.out)
    make_tech(a.pdk, os.path.join(a.out, 'tech', 'IHP_SG13G2.ctech'))
    commit = open(os.path.join(a.pdk, 'COMMIT')).read().strip() if os.path.exists(os.path.join(a.pdk, 'COMMIT')) else '?'
    open(os.path.join(a.out, 'README.md'), 'w').write(KIT_DOC.format(commit=commit))
    # The kit is a library workspace: a workspace's LibraryRefs names it, and its .cws makes it the root its
    # cells' relative model paths resolve against.
    json.dump({'FormatVersion': 2, 'LibraryRefs': [], 'KnownFiles': [], 'DefaultTechRef': 'tech/IHP_SG13G2.ctech'},
              open(os.path.join(a.out, '.cws'), 'w'), indent=2)
    print('cells and tech/IHP_SG13G2.ctech written to', a.out)


if __name__ == '__main__':
    main()
