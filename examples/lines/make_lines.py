"""Layouts and EM setups of the line example, on the SG13G2 stack:

    python3 examples/lines/make_lines.py

- msline: a 16 um TopMetal2 microstrip, 1 mm long, over a Metal1 ground plane (about 50 Ohm), with an edge port at
  each end. Its layout names tech/IHP_SG13G2_Metal1_ground.ctech, where Metal1 is the ground reference, so the planar
  MoM puts its infinite plane there and de-embeds both ports on calibration lines over it.
- cpw_300, cpw_600: a coplanar line on TopMetal2 over the silicon (tech/IHP_SG13G2.ctech): a 10 um signal, 10.6 um
  gaps, 20 um grounds, 300 and 600 um long. An edge port cannot return through drawn metal, so a TopMetal2 bar
  shorts each end of the signal to both grounds, and an internal delta gap cuts the signal 10 um inside it. Such a
  port is not de-embedded; the two lengths share the same ends, so their difference is the line (lines.py).
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
TM2, TM1, TV2, M1 = (134, 0), (126, 0), (133, 0), (8, 0)
um = lambda v: int(round(v * 1000))                   # 1 DBU = 1 nm


def rect(layer, x1, y1, x2, y2):
    return {'$type': 'Rect', 'Layer': {'Layer': layer[0], 'Datatype': layer[1]},
            'X1': um(min(x1, x2)), 'Y1': um(min(y1, y2)), 'X2': um(max(x1, x2)), 'Y2': um(max(y1, y2))}


def port(n, x, y, direction, **kind):
    return dict({'$type': 'Label', 'Layer': {'Layer': TM2[0], 'Datatype': TM2[1]}, 'X': um(x), 'Y': um(y),
                 'Text': str(n), 'Height': 4000, 'IsPort': True, 'PortDirection': direction,
                 'PortLayer': {'Layer': TM2[0], 'Datatype': TM2[1]}}, **kind)


def write(name, tech, shapes, ghz=(10, 100, 19), **em):
    for d in ('layout', 'em'):
        os.makedirs(os.path.join(HERE, d), exist_ok=True)
    json.dump({'FormatVersion': 1, 'DbuPerMicron': 1000, 'DisplayUnit': 'Um', 'SnapDbu': 0, 'AngleMode': 'AnyAngle',
               'TechRef': '../../tech/%s.ctech' % tech, 'Shapes': shapes, 'Instances': []},
              open(os.path.join(HERE, 'layout', name + '.clay'), 'w'), indent=1)
    json.dump({'FormatVersion': 1, 'Name': name, 'LayoutRef': 'lines/layout/%s.clay' % name,
               'Frequency': {'StartExpr': str(ghz[0]), 'StopExpr': str(ghz[1]), 'NumPoints': ghz[2],
                             'Mode': 'PointCount', 'Kind': 'Linear', 'StartUnit': 'GHz', 'StopUnit': 'GHz'},
               'DispersionCorrection': True, 'AdaptiveSampling': False, 'AnalysisKind': 'Planar', **em},
              open(os.path.join(HERE, 'em', name + '.cem'), 'w'), indent=1)


L, W = 1000, 16
write('msline', 'IHP_SG13G2_Metal1_ground',
      [rect(TM2, 0, -W / 2, L, W / 2), rect(M1, 0, -100, L, 100),
       port(1, 0, 0, 'R0', PortKind='Edge'), port(2, L, 0, 'R180', PortKind='Edge')], AutoThickMetal=True)

w, g, wg = 10, 10.6, 20
for L in (300, 600):
    wb, cut = 10, 20                                  # the end bar's width; the ports' station, 10 um inside it
    shapes = [rect(TM2, 0, -w / 2, L, w / 2)]
    for s in (-1, 1):
        shapes.append(rect(TM2, 0, s * (w / 2 + g), L, s * (w / 2 + g + wg)))
    for x in (0, L - wb):                             # each end of the signal shorted to both grounds
        shapes.append(rect(TM2, x, -(w / 2 + g + wg), x + wb, w / 2 + g + wg))
    shapes += [port(1, cut, 0, 'R0', PortKind='InternalDeltaGap'), port(2, L - cut, 0, 'R180', PortKind='InternalDeltaGap')]
    write('cpw_%d' % L, 'IHP_SG13G2', shapes, AutoThickMetal=True)
