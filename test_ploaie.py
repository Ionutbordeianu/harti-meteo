"""Precipitațiile ALARO pe interval: python -m unittest test_ploaie.py (fără rețea)"""
import unittest

import numpy as np

import alaro_harti as a

S = (a.J1 - a.J0 + 1, a.I1 - a.I0 + 1)


def ora(p, h, p1=0, sn=None):
    f = {"prectot": {"v": np.full(S, p, np.float32), "p1": p1, "p2": h}}
    if sn is not None:
        f["lssnow"] = {"v": np.full(S, sn, np.float32), "p1": p1, "p2": h}
    return f


class Interval(unittest.TestCase):
    def setUp(self):
        a.DERIVED.clear(); self.addCleanup(a.DERIVED.clear)

    def serie(self, L):
        br, out = None, []
        for f in L:
            br = a.pe_interval(br, f); out.append({k: (round(float(x["v"].mean()), 3), x["p1"], x["p2"]) for k, x in f.items()})
        return out

    def test_cumulul_devine_ploaia_orei(self):
        r = self.serie([ora(.2, 1), ora(.5, 2), ora(.5, 3), ora(2.5, 6)])
        self.assertEqual([x["prectot"] for x in r], [(.2, 0, 1), (.3, 1, 2), (0.0, 2, 3), (2.0, 3, 6)])

    def test_intervalele_obisnuite_raman(self):
        r = self.serie([ora(.2, 1, 0), ora(.5, 2, 1), ora(.4, 6, 3), ora(3, 12, 6)])
        self.assertEqual([x["prectot"] for x in r], [(.2, 0, 1), (.5, 1, 2), (.4, 3, 6), (3.0, 6, 12)])

    def test_scaderea_din_impachetare_nu_da_ploaie_negativa(self):
        self.assertEqual([x["prectot"][0] for x in self.serie([ora(1, 1), ora(.98, 2), ora(1.5, 3)])], [1.0, 0.0, .52])

    def test_ninsoarea(self):
        r = self.serie([ora(1, 1, sn=.4), ora(3, 2, sn=1.4)]); self.assertEqual(r[1]["lssnow"], (1.0, 1, 2))      # câmp ANM, cumulat
        a.DERIVED.add("lssnow")                                                                               # calculată: toată cantitatea × partea de zăpadă a orei
        r = self.serie([ora(4, 1, sn=4), ora(6, 2, sn=3)]); self.assertEqual(r[1]["lssnow"], (1.0, 1, 2))        # jumătate din cei 2 mm, nu 3 − 4 < 0

    def test_vantul_schimbat_nu_muta_ploaia_cazuta(self):
        """fără ploaie nouă, oricare ar fi vântul, ora are 0; regula veche dădea și ploaie, și scăderi"""
        rng = np.random.default_rng(1)

        def camp(p, h, u, w):
            c = lambda v: {"v": np.full(S, v, np.float32), "p1": 0, "p2": 0}
            f = {"t2m": c(280), "rh2m": c(90), "u10": c(u), "v10": c(w), "ug": c(u), "vg": c(w), "sp": c(95000), "mslp": c(101000), "zsfc": c(300 * a.G0), "z850": c(1500 * a.G0), "z700": c(3000 * a.G0),
                 "t850": c(272), "t700": c(264), "u850": c(u), "v850": c(w), "u700": c(u), "v700": c(w), "tcc": c(100), "lcc": c(100), "mcc": c(50), "hcc": c(0), "crain": c(0), "lssnow": c(0)}
            f["prectot"] = {"v": p.astype(np.float32), "p1": 0, "p2": h}
            for k in ("crain", "lssnow"):
                f[k].update(p1=0, p2=h)
            return f
        P = rng.uniform(5, 15, S); A, B = camp(P, 1, 15, 0), camp(P, 2, -5, 12)
        vechi = a.refine_fields({k: dict(x) for k, x in B.items()})["prectot"]["v"] - a.refine_fields({k: dict(x) for k, x in A.items()})["prectot"]["v"]
        self.assertGreater(vechi.max(), 1); self.assertLess(vechi.min(), -1)
        br = a.pe_interval(None, A); a.pe_interval(br, B); nou = a.refine_fields(B)["prectot"]; self.assertEqual((float(abs(nou["v"]).max()), nou["p1"], nou["p2"]), (0.0, 1, 2))


if __name__ == "__main__":
    unittest.main()
