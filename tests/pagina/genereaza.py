"""Rulări sintetice trecute prin tot lanțul generatorului (update → hXX.js, mg, meta.js, runs.js), pentru testul paginii.
   python tests/pagina/genereaza.py <dosarul site-ului> <cod: alaro_harti.py de folosit> <fel> [rularea]
   fel: cumul | orar | mixt (ninsoarea ANM lipsește la unele ore) | pasi (cumul din 6 în 6 ore)"""
import importlib.util
import json
import os
import sys

import numpy as np

AICI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.dirname(os.path.dirname(AICI)); sys.path.insert(0, RAD)
site, cod, fel = sys.argv[1:4]; RUN = sys.argv[4] if len(sys.argv) > 4 else "2026122400"
s = importlib.util.spec_from_file_location("gen", cod); a = importlib.util.module_from_spec(s); s.loader.exec_module(a)
a.HERE = RAD; a.DATA = os.path.join(site, "data")
N = 30
ORE = [0.2, 0, 1.0, 0, 0.6, 2.0, 0.4, 0, 0, 3.0, 0.1, 0, 0, 0, 0.5, 0.5, 0, 0, 0, 1.2, 0, 0, 0.3, 0, 0, 0.8, 0, 0, 0, 0.4]      # mm în fiecare oră
T2 = [272.0 if h % 5 < 2 else 274.0 if h % 5 == 2 else 279.0 for h in range(1, N + 1)]                                          # K: ninsoare, amestec, ploaie
ZAP = [0.5 if t < 278 else 0 for t in T2]                                                                                        # partea de ninsoare „ANM”
forma = 0.5 + np.add.outer(np.linspace(0, 1, a.NJ), np.linspace(0, 1, a.NI)).astype(np.float32) / 2
CALC = {6, 7, 12} if fel == "mixt" else set()


def ora(run, h):
    c = lambda v: {"v": np.full((a.NJ, a.NI), v, np.float32), "p1": 0, "p2": 0}
    f = {n: c(0) for n in a.WANT.values()}
    g = 2 * np.pi * h / 11; u, w = 14 * np.cos(g), 14 * np.sin(g)                                                                 # vântul se rotește: factorul de relief diferă de la oră la oră
    for L in a.LEVELS:
        z = 8000 * np.log(1013.0 / L); f["t%d" % L] = c(288 - 0.0065 * z - 8); f["z%d" % L] = c(z * a.G0); f["rh%d" % L] = c(80); f["u%d" % L] = c(u); f["v%d" % L] = c(w)
    f["t850"] = c(268); f["t2m"] = c(T2[h - 1]); f["rh2m"] = c(90); f["u10"] = c(u / 3); f["v10"] = c(w / 3); f["ug"] = c(u / 2); f["vg"] = c(w / 2); f["mslp"] = c(101000); f["sp"] = c(98000); f["zsfc"] = c(150 * a.G0); f["tcc"] = c(80)
    p1 = h - 1 if fel == "orar" else 0
    lac = a.fill_missing if h in CALC else None
    for n, k in (("prectot", [1] * N), ("lssnow", ZAP), ("crain", [0.25] * N)):
        f[n] = {"v": (forma * sum(ORE[i] * k[i] for i in range(p1, h))).astype(np.float32), "p1": p1, "p2": h}
    if lac:
        del f["lssnow"]; lac(f, ["lssnow"])
    return f


a.latest_run = lambda: (RUN, list(range(6, N + 1, 6)) if fel == "pasi" else list(range(1, N + 1)))
a.fetch_hour = ora
a.update(True); a.hist_index()
json.dump({"ORE": ORE, "T2": T2, "ZAP": ZAP, "forma": float(forma[a.J0:a.J1 + 1, a.I0:a.I1 + 1].mean())}, open(os.path.join(site, "adevar.json"), "w"))
