"""Z0, effective permittivity and loss of the example lines, from their EM results:

    cd examples && python3 lines/lines.py            # after circuitrf em lines/em/{msline,cpw_300,cpw_600}.cem

msline: its ports are de-embedded, so its own S gives the line: cosh(gamma L) = (A + D)/2 and Z0 = sqrt(B/C) of its
ABCD. cpw: its ports are internal and stay in each result, the same at both lengths, so the 300 um difference is the
line: N = ABCD(600) ABCD(300)^-1 is the 300 um line seen through one port, and its eigenvalues are exp(+-gamma 300 um).
Each port is a delta gap and a 10 um stub of signal, a series element [[1, Zs], [0, 1]], which leaves N's C element as
the line's own, sinh(gamma 300 um) / Z0.
"""
import math
import numpy as np

C0 = 299792458.0


def touchstone(path):
    rows = [l.split('!')[0].split() for l in open(path)]
    head = next(r for r in rows if r and r[0] == '#')
    unit = {'hz': 1, 'khz': 1e3, 'mhz': 1e6, 'ghz': 1e9}[head[1].lower()]
    assert head[2:4] == ['S', 'RI'], 'expects S in RI, as circuitRF writes it'
    z0 = float(head[5])
    data = np.array([[float(v) for v in r] for r in rows if r and r[0] != '#'])
    s = (data[:, 1::2] + 1j * data[:, 2::2]).reshape(-1, 2, 2)
    return data[:, 0] * unit, s, z0


def abcd(s, z0):
    s11, s12, s21, s22 = s[:, 0, 0], s[:, 0, 1], s[:, 1, 0], s[:, 1, 1]
    d = 2 * s21
    return np.array([[((1 + s11) * (1 - s22) + s12 * s21) / d, z0 * ((1 + s11) * (1 + s22) - s12 * s21) / d],
                     [((1 - s11) * (1 - s22) - s12 * s21) / (z0 * d), ((1 - s11) * (1 + s22) + s12 * s21) / d]]
                    ).transpose(2, 0, 1)


def report(name, f, gamma, z0):
    eeff = (gamma.imag * C0 / (2 * math.pi * f)) ** 2
    print('%s\n  f (GHz)  Z0 (Ohm)   eps_eff   loss (dB/mm)' % name)
    for k in range(0, len(f), 3):
        print('  %6.0f  %8.2f  %8.3f  %10.3f' % (f[k] / 1e9, abs(z0[k]), eeff[k], 8.686 * gamma.real[k] / 1e3))


def from_eigen(lam, length):
    """gamma from exp(gamma L), following the phase continuously from the lowest frequency."""
    g = np.log(lam)
    phase = np.unwrap(-g.imag)                                   # beta L, growing with frequency
    return (-g.real + 1j * phase) / length


f, s, z0 = touchstone('results/msline.s2p')
m = abcd(s, z0)
lam = (m[:, 0, 0] + m[:, 1, 1]) / 2
lam = lam + np.sqrt(lam ** 2 - 1)                                # exp(gamma L), one root
lam = np.where(abs(lam) < 1, 1 / lam, lam)                       # the decaying wave: |exp(-gamma L)| < 1
report('msline: 16 um TopMetal2 over Metal1, 1 mm, de-embedded edge ports', f, from_eigen(1 / lam, 1e-3),
       np.sqrt(m[:, 0, 1] / m[:, 1, 0]))

f, s3, z0 = touchstone('results/cpw_300.s2p')
f6, s6, _ = touchstone('results/cpw_600.s2p')
assert np.allclose(f, f6)
n = abcd(s6, z0) @ np.linalg.inv(abcd(s3, z0))
ev = np.linalg.eigvals(n)
lam = np.where(abs(ev[:, 0]) < abs(ev[:, 1]), ev[:, 0], ev[:, 1])  # exp(-gamma 300 um)
gamma = from_eigen(lam, 300e-6)
report('cpw: 10 um signal, 10.6 um gaps on TopMetal2 over the silicon, 600 um - 300 um', f, gamma,
       np.sinh(gamma * 300e-6) / n[:, 1, 0])
