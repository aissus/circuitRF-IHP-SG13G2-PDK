"""IHP's bondpad PCell at its defaults, written as a circuitRF layout for the planar MoM:

    ./kit.sh klayout -b -r examples/pad/pad_from_pcell.py

The PCell's default pad is an 80 um octagon: TopMetal2 over the whole pad and, under its rim, a ring on TopMetal1,
Metal5, Metal4 and Metal3 joined by via rings. Each via layer's 112 to 560 vias are written as one solid ring under
the metal ring they join (0.4 um inside it), which is what the planar kernel meshes as a wall; their resistance is
in series with the pad's tiny current to the substrate and does not show in its admittance.

layout/pad_mom.clay adds a 10 um TopMetal2 lead, 60 um long, with an edge port at its end whose De-embed distance
moves the reference plane to the pad's edge. The kernel returns the port through the stackup's ground, the backside
under the 750 um wafer, so the result is the pad's admittance to a substrate grounded at the backside.
"""
import json, os, sys, importlib
import pya

HERE = os.path.dirname(os.path.abspath(__file__))
k = os.path.join(os.environ['PDKPATH'], 'libs.tech', 'klayout', 'python')
sys.path += [k, os.path.join(k, 'pycell4klayout-api', 'source', 'python')]
importlib.import_module('sg13g2_pycell_lib')          # what the PDK's KLayout autorun does: registers SG13_dev

ly = pya.Layout()
ly.dbu = 0.001                                        # 1 nm, circuitRF's DBU too
ly.technology_name = 'sg13g2'
cell = ly.create_cell('bondpad', 'SG13_dev', {})      # the defaults: 80 um octagon, TopMetal2 down to Metal3


def region(layer):
    return pya.Region(cell.begin_shapes_rec(ly.layer(*layer))).merged()


def polys(layer, r):
    out = []
    for p in r.each():
        s = {'$type': 'Poly', 'Layer': {'Layer': layer[0], 'Datatype': layer[1]},
             'Xy': [v for q in p.each_point_hull() for v in (q.x, q.y)]}
        if p.holes():
            s['Holes'] = [[v for q in p.each_point_hole(h) for v in (q.x, q.y)] for h in range(p.holes())]
        out.append(s)
    return out


TM2, TM1, M5, M4, M3 = (134, 0), (126, 0), (67, 0), (50, 0), (30, 0)
shapes = polys(TM2, region(TM2))
for m in (TM1, M5, M4, M3):
    shapes += polys(m, region(m))
for v, lo, hi in (((133, 0), TM1, TM2), ((125, 0), M5, TM1), ((66, 0), M4, M5), ((49, 0), M3, M4)):
    assert not region(v).is_empty()                   # TopVia2, TopVia1, Via4, Via3: under both metals they join
    shapes += polys(v, (region(lo) & region(hi)).sized(-400))
ring = region(M3)

box = region(TM2).bbox()
lead, w = 60000, 10000
x0, y0 = box.left - lead, box.center().y
shapes.append({'$type': 'Rect', 'Layer': {'Layer': TM2[0], 'Datatype': TM2[1]},
               'X1': x0, 'Y1': y0 - w // 2, 'X2': box.left + 2000, 'Y2': y0 + w // 2})
shapes.append({'$type': 'Label', 'Layer': {'Layer': TM2[0], 'Datatype': TM2[1]}, 'X': x0, 'Y': y0, 'Text': '1',
               'Height': 4000, 'IsPort': True, 'PortDirection': 'R0', 'PortKind': 'Edge',
               'PortLayer': {'Layer': TM2[0], 'Datatype': TM2[1]}, 'PortDeembed': lead})
os.makedirs(os.path.join(HERE, 'layout'), exist_ok=True)
json.dump({'FormatVersion': 1, 'DbuPerMicron': 1000, 'DisplayUnit': 'Um', 'SnapDbu': 0, 'AngleMode': 'AnyAngle',
           'TechRef': '../../tech/IHP_SG13G2.ctech', 'Shapes': shapes, 'Instances': []},
          open(os.path.join(HERE, 'layout', 'pad_mom.clay'), 'w'), indent=1)
print('pad: TopMetal2 %.1f um2, rings %.1f um2; lead %d um' % (region(TM2).area() * 1e-6, ring.area() * 1e-6, lead // 1000))
