"""Test-side helpers for milestone I6: the F8 prototype grid and an independent semi-discrete reference.

The grid is rebuilt exactly as tcad-plan `figures/src/F8_rannacher.py` builds it (own calculation, Vol I ch03
Fig F8 caption): D = 1, domain -0.5..0.5, box C0 = 1 for |x| < 0.02 on 20 cells of h_min 0.002, geometric
growth 1.12 away from both box edges, T = 0.001. In the package units (x um, t s, D cm^2/s) the same
dimensionless problem is D = 1e-8 cm^2/s (1 um^2/s) and T = 1e-3 s.

The reference is exp(T L) C0 for the FVM operator L = M^-1 A (M = cell widths, A the face conductances),
assembled here from the grid without the package code, through the symmetric form M^-1/2 A M^-1/2 (eigh).
"""
import numpy as np

F8_D_ARB, F8_BOX_WIDTH, F8_DOMAIN, F8_HMIN, F8_RATIO, F8_T = 1.0, 0.04, 1.0, 0.002, 1.12, 0.001
D_UM2_PER_S_IN_CM2_S = 1e-8          # 1 um^2/s in cm^2/s


def f8_faces_um():
    nb = int(round(F8_BOX_WIDTH / F8_HMIN))
    box = np.linspace(-F8_BOX_WIDTH / 2, F8_BOX_WIDTH / 2, nb + 1)
    r = [F8_BOX_WIDTH / 2]
    h = F8_HMIN
    while r[-1] < F8_DOMAIN / 2:
        h *= F8_RATIO
        r.append(r[-1] + h)
    return np.concatenate([-np.array(r[1:][::-1]), box, np.array(r[1:])])


def f8_box(centres_um):
    return (np.abs(centres_um) < F8_BOX_WIDTH / 2).astype(float)


def semi_discrete_exact(faces_um, c0, d_cm2s, t_s):
    """exp(t L) c0 for constant D, zero flux at both ends, cell-centred FVM (Vol I ch03 eq for F)."""
    xf = np.asarray(faces_um, float) * 1e-4
    xc = 0.5 * (xf[1:] + xf[:-1])
    hc = np.diff(xf)
    g = d_cm2s / np.diff(xc)
    n = len(xc)
    a = np.zeros((n, n))
    for i in range(n - 1):
        a[i, i] -= g[i]
        a[i, i + 1] += g[i]
        a[i + 1, i + 1] -= g[i]
        a[i + 1, i] += g[i]
    s = 1.0 / np.sqrt(hc)
    lam, v = np.linalg.eigh(s[:, None] * a * s[None, :])
    y = v @ (np.exp(t_s * lam) * (v.T @ (np.sqrt(hc) * c0)))
    return s * y
