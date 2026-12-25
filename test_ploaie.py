"""Precipitațiile ALARO pe interval: python -m unittest test_ploaie.py (fără rețea)"""
import unittest

import numpy as np

import alaro_harti as a

S = (a.J1 - a.J0 + 1, a.I1 - a.I0 + 1)


def ora(p, h, p1=0, sn=None, calc=False, lipsa=False, cr=None, t=280.0):
    """p, sn, cr: cantitățile de la p1 la h; calc: ninsoare calculată din temperatură; lipsa: câmpul nu a venit de la ANM"""
    c = lambda v: {"v": np.full(S, v, np.float32), "p1": p1, "p2": h}
    f = {"prectot": c(p), "t2m": c(t), "t850": c(268)}
    if sn is not None:
        f["lssnow"] = dict(c(sn), **({"calc": True} if calc else {}))
    if cr is not None or lipsa:
        f["crain"] = dict(c(cr or 0), **({"lipsa": True} if lipsa else {}))
    return f


class Interval(unittest.TestCase):
    def setUp(self):
        a.DERIVED.clear(); self.addCleanup(a.DERIVED.clear)

    def serie(self, L):
        br, out = None, []
        for f in L:
            br = a.pe_interval(br, f); out.append({k: (round(float(x["v"].mean()), 3), x["p1"], x["p2"]) for k, x in f.items() if k in a.CUMUL})
        return out

    def test_cumulul_devine_ploaia_orei(self):
        r = self.serie([ora(.2, 1), ora(.5, 2), ora(.5, 3), ora(2.5, 6)])
        self.assertEqual([x["prectot"] for x in r], [(.2, 0, 1), (.3, 1, 2), (0.0, 2, 3), (2.0, 3, 6)])

    def test_intervalele_obisnuite_raman(self):
        r = self.serie([ora(.2, 1, 0), ora(.5, 2, 1), ora(.4, 6, 3), ora(3, 12, 6)])
        self.assertEqual([x["prectot"] for x in r], [(.2, 0, 1), (.5, 1, 2), (.4, 3, 6), (3.0, 6, 12)])

    def test_scaderea_din_impachetare(self):
        """cumulul scade puțin și revine: ora ia 0, iar revenirea nu se numără încă o dată"""
        r = [x["prectot"][0] for x in self.serie([ora(1, 1), ora(.98, 2), ora(1, 3), ora(1.5, 4)])]; self.assertEqual(r, [1.0, 0.0, 0.0, .5])

    def test_totalul_se_pastreaza_cu_zgomot(self):
        """200 de ore-serii cu zgomot de împachetare de ±0,05 mm: suma orelor = maximul cumulului; efectul rămas la pragul de 0,1 mm"""
        rng = np.random.default_rng(3); ore = np.where(rng.random((24, *S)) < .2, rng.exponential(1, (24, *S)), 0); C = np.cumsum(ore, 0) + rng.uniform(-.05, .05, (24, *S)); st, out = None, []
        for h in range(24):
            f = {"prectot": {"v": C[h].astype(np.float32), "p1": 0, "p2": h + 1}}; st = a.pe_interval(st, f); out.append(np.clip(f["prectot"]["v"], 0, None))
        suma = np.sum(out, 0); self.assertLess(float(abs(suma - np.clip(C, 0, None).max(0)).max()), 1e-3); self.assertLess(float(abs(suma - ore.sum(0)).max()), .0501)
        vechi = np.clip(np.diff(np.clip(C, 0, None), axis=0, prepend=0), 0, None).sum(0); self.assertGreater(float((vechi - ore.sum(0)).mean()), .2)          # diferența simplă tăiată la 0 adăuga apă
        fals = float(((np.array(out) >= .1) & (ore == 0)).mean()); self.assertEqual(fals, 0.0)

    def test_ninsoarea(self):
        r = self.serie([ora(1, 1, sn=.4), ora(3, 2, sn=1.4)]); self.assertEqual(r[1]["lssnow"], (1.0, 1, 2))                       # câmp ANM, cumulat
        r = self.serie([ora(4, 1, sn=4, calc=True), ora(6, 2, sn=3, calc=True)]); self.assertEqual(r[1]["lssnow"], (1.0, 1, 2))    # calculată: jumătate din cei 2 mm, nu 3 − 4 < 0

    def test_felul_vine_din_camp_nu_din_starea_comuna(self):
        """auditul, runda 1: total 4 → 6, ninsoare ANM 1 → 3 = 2 mm, chiar dacă altă oră a marcat deja ninsoarea ca fiind calculată"""
        a.DERIVED.add("lssnow"); self.assertEqual(self.serie([ora(4, 1, sn=1), ora(6, 2, sn=3)])[1]["lssnow"], (2.0, 1, 2))

    def test_ninsoare_amestecata(self):
        """între un termen calculat și unul dat de ANM nu se scade: ora schimbării se calculează din temperatura ei"""
        br, out = None, []
        for f in (ora(2, 1, sn=1), ora(4, 2, sn=4, calc=True, t=270), ora(6, 3, sn=2, t=274.15), ora(8, 4, sn=3), ora(9, 5, sn=0, calc=True, t=280)):
            br = a.pe_interval(br, f); out.append((round(float(f["lssnow"]["v"].mean()), 3), bool(f["lssnow"].get("calc"))))
        self.assertEqual(out, [(1.0, False), (2.0, True), (1.0, True), (1.0, False), (0.0, True)])

    def test_averse_lipsa(self):
        r = [x["crain"][0] for x in self.serie([ora(1, 1, lipsa=True), ora(2, 2, lipsa=True), ora(4, 3, cr=2), ora(5, 4, cr=2.5)])]; self.assertEqual(r, [0, 0, 1.0, .5])

    def test_ordinea_firelor(self):
        """aceeași rulare mixtă, cu orele terminate în ordini diferite: același rezultat și aceleași intervale originale în meta"""
        import os, tempfile, time
        from unittest import mock
        CALC, rez = {3}, []
        for intarziate in ({1, 2}, {3}, {4, 5}):
            scrise = {}

            def aduce(run, h):
                time.sleep(.15 if h in intarziate else 0); f = ora(2.0 * h, h, sn=.5 * h, t=270.0)
                if h in CALC:
                    del f["lssnow"]; f = dict(f); f["lssnow"] = {"v": f["prectot"]["v"] * a.parte_ninsoare(f), "p1": 0, "p2": h, "calc": True}; a.DERIVED.add("lssnow")
                f["zsfc"] = {"v": np.zeros(S, np.float32), "p1": 0, "p2": 0}; return f
            with tempfile.TemporaryDirectory() as d, mock.patch.object(a, "DATA", os.path.join(d, "data")), mock.patch.object(a, "HERE", d), mock.patch.object(a, "latest_run", lambda: ("2026122400", [1, 2, 3, 4, 5, 6])), \
                    mock.patch.object(a, "fetch_hour", aduce), mock.patch.object(a, "derive", lambda f: f), mock.patch.object(a, "crop", lambda f: f), mock.patch.object(a, "refine_fields", lambda f: f), mock.patch.object(a, "MG_VARS", ["prectot", "lssnow"]), \
                    mock.patch.object(a, "write_hour", lambda t, h, f, *_: scrise.update({h: tuple(round(float(f[k]["v"].mean()), 3) for k in ("prectot", "lssnow"))})), mock.patch.object(a, "write_orog", lambda *x: None), mock.patch.object(a, "levels_in", lambda f: [850]):
                a.update(True); m = a._read_meta_file(os.path.join(d, "data", "2026122400", "meta.js"))
                mg = open(os.path.join(d, "data", "2026122400", "mg", "m_0_0.js"), encoding="utf-8").read()
            rez.append(scrise); self.assertEqual(m["pint_raw"], [[0, h] for h in range(1, 7)]); self.assertEqual(m["pint"], [[h - 1, h] for h in range(1, 7)]); self.assertEqual(m["sn_calc"], [3, 4]); self.assertIn('"pint":[[0,1],[1,2]', mg)
        self.assertEqual(rez[0], {1: (2.0, .5), 2: (2.0, .5), 3: (2.0, 2.0), 4: (2.0, 2.0), 5: (2.0, .5), 6: (2.0, .5)}); self.assertEqual(rez[1:], rez[:1] * 2)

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
