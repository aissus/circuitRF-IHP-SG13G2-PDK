#!/usr/bin/env python3
"""The PDK's own DRC on circuitRF layouts:

    python3 generator/drc_ihp.py <layout.clay | layout.gds | folder>... [--trust-kit DIR]... [--out DIR] [-- <run_drc.py options>]

Each .clay (every */layout/*.clay under a folder) is written to GDSII with `circuitrf convert` (--trust-kit lets it
run a PCell declaration's scripts, e.g. examples/ihp-sg13g2-pcells, as `circuitrf check` takes it), and each layout
is checked by the PDK's KLayout rule deck (libs.tech/klayout/tech/drc/run_drc.py: the main rules and the extra
ones) without the density rules, which a whole chip meets and a single cell cannot (`-- --density_only` checks
only those). One line per layout, then one per violated rule with its count and the cells it is in. The GDSII,
logs and KLayout report databases (.lyrdb, which KLayout's Marker Browser opens) stay in DIR, by default a new
folder in the system's temporary one. circuitRF's technology carries no design rules, so this is the kit's DRC.
Needs circuitrf, the PDK at $PDKPATH and KLayout's Python module. Exit 0 when every layout is clean, 1 when
one has violations, 2 when one could not be checked.
"""
import glob, os, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from collections import Counter, defaultdict


def layouts(paths):
    for p in paths:
        yield from sorted(glob.glob(os.path.join(p, '**', 'layout', '*.clay'), recursive=True)) if os.path.isdir(p) else [p]


def violations(rdb):
    """rule -> (count, cells, description) from a KLayout report database."""
    root = ET.parse(rdb).getroot()
    desc = {c.findtext('name'): (c.findtext('description') or '').strip() for c in root.iter('category')}
    n, cells = Counter(), defaultdict(set)
    for it in root.iter('item'):
        rule = (it.findtext('category') or '').strip("'")
        n[rule] += 1
        cells[rule].add((it.findtext('cell') or '').strip("'"))
    return {r: (k, sorted(cells[r]), desc.get(r, '')) for r, k in n.items()}


def check(path, out, extra, trust):
    name = os.path.splitext(os.path.basename(path))[0]
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    log = os.path.join(d, 'drc.log')
    gds = path
    if path.endswith('.clay'):
        gds = os.path.join(d, name + '.gds')
        r = subprocess.run(['circuitrf', 'convert', path, '-o', gds, *trust], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True)
        if r.returncode or not os.path.isfile(gds):
            print('%s: not exported: %s' % (name, r.stdout.strip().splitlines()[-1:] or ''))
            return 2
    deck = os.path.join(os.environ['PDKPATH'], 'libs.tech', 'klayout', 'tech', 'drc', 'run_drc.py')
    opts = extra if any(o.startswith('--density') for o in extra) else ['--no_density', *extra]
    with open(log, 'w') as f:
        subprocess.run([sys.executable, deck, '--path=' + os.path.abspath(gds), '--run_dir=' + d, *opts],
                       stdout=f, stderr=subprocess.STDOUT, cwd=d)
    rdbs = glob.glob(os.path.join(d, '*.lyrdb'))
    if not rdbs:
        print('%s: not checked, see %s' % (name, log))
        return 2
    found = {}
    for f in rdbs:
        found.update(violations(f))
    if not found:
        print('%s: clean' % name)
        return 0
    print('%s: %d violation(s) of %d rule(s)' % (name, sum(v[0] for v in found.values()), len(found)))
    for rule, (k, cells, desc) in sorted(found.items(), key=lambda x: -x[1][0]):
        print('  %-14s %5d  in %s%s' % (rule, k, ', '.join(cells[:4]) + (' ...' if len(cells) > 4 else ''),
                                       '  (%s)' % desc[:80] if desc else ''))
    return 1


if __name__ == '__main__':
    args = sys.argv[1:]
    extra = args[args.index('--') + 1:] if '--' in args else []
    args = args[:args.index('--')] if '--' in args else args
    out, trust = None, []
    while '--out' in args or '--trust-kit' in args:
        i = args.index('--out') if '--out' in args else args.index('--trust-kit')
        if args[i] == '--out':
            out = os.path.abspath(args[i + 1])
        else:
            trust += ['--trust-kit', os.path.abspath(args[i + 1])]
        del args[i:i + 2]
    if not args or 'PDKPATH' not in os.environ:
        sys.exit(__doc__)
    out = out or tempfile.mkdtemp(prefix='drc_ihp_')
    status = max([check(os.path.abspath(p), out, extra, trust) for p in layouts(args)] or [2])
    print('reports in %s' % out)
    sys.exit(status)
