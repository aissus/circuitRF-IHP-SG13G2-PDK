"""The bond pad's admittance from its EM result, and the three-element model bondpad_em is built from:

    cd examples && python3 pad/fit_pad.py            # after circuitrf em pad/em/pad_mom.cem

    PAD --- Cox ---+--- Rsub ---+--- SUB
                   +--- Csub ---+

Cox is the oxide between the pad and the silicon, Rsub and Csub the silicon from under the pad to where it is
grounded. For each trial Cox, what is left of Z = 1/Y is fitted as Rsub parallel Csub, and the Cox with the least
error over the band is kept. The fit uses the points up to FMAX: above it the run is not passive (its
de-embedding peels a 612 um lead on the lossy silicon), and they are printed without being fitted.
"""
import numpy as np

rows = [l.split('!')[0].split() for l in open('results/pad_mom.s1p')]
head = next(r for r in rows if r and r[0] == '#')
assert head[1].lower() == 'ghz' and head[2:4] == ['S', 'RI']
d = np.array([[float(v) for v in r] for r in rows if r and r[0] != '#'])
f, s11, z0 = d[:, 0] * 1e9, d[:, 1] + 1j * d[:, 2], float(head[5])
w = 2 * np.pi * f
z = z0 * (1 + s11) / (1 - s11)
y = 1 / z
FMAX = 26e9
fit = f <= FMAX


def rest(cox):
    """Rsub, Csub fitted to what Cox leaves, and the model's relative error in Y at each frequency."""
    ysub = 1 / (z - 1 / (1j * w * cox))
    g = np.mean(ysub.real[fit])                                          # least squares on G + j w C
    c = np.sum((ysub.imag * w)[fit]) / np.sum((w * w)[fit])
    model = 1 / (1 / (1j * w * cox) + 1 / (g + 1j * w * c))
    return 1 / g, c, abs(model - y) / abs(y)


cox = min(np.geomspace(5e-15, 500e-15, 4001), key=lambda c: np.max(rest(c)[2][fit]))
rsub, csub, err = rest(cox)
print('  f (GHz)   C = Im(Y)/w (fF)   G = Re(Y) (mS)   model error')
for k in range(len(f)):
    print('  %7.2f   %14.2f   %14.4f   %9.1f %%%s' % (f[k] / 1e9, y[k].imag / w[k] * 1e15, y[k].real * 1e3, 100 * err[k],
                                                  '' if fit[k] else '   (not fitted)'))
print('Cox = %.2f fF, Rsub = %.0f Ohm, Csub = %.2f fF; largest error %.1f %% up to %.0f GHz'
      % (cox * 1e15, rsub, csub * 1e15, 100 * err[fit].max(), FMAX / 1e9))
