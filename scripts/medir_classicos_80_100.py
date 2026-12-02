"""Os clássicos nas linhas das redes: opção (a) ou (b)? Medida para a orientação.

Orientação, 25/11/2026: os clássicos entregam o modelo ajustado nas mesmas
linhas das redes (as 4 folds sem a de parada, `cv_folds[0][0]`), com o de
100% ao lado. Duas leituras, para o hiperparâmetro já escolhido na busca:
  (a) as bandas do modelo de 100%, só o PLS reajustado nas 4 folds;
  (b) a seleção refeita nas 4 folds, e o PLS nelas.

Para cada braço clássico, na `seed_split` 0 e `seed_algo` 0, mede:
- o R² de teste dos modelos de 100%, (a) e (b), e o número de bandas;
- o Jaccard entre as bandas de 100% e as da (b);
- o tempo e os ajustes de refazer a seleção da (b);
- se a seleção da (b) é a mesma que a busca já fez na fold 0 (para o
  hiperparâmetro escolhido): se for, a (b) não precisa de seleção nova.
  No GA-PLS e no CARS a fold 0 usa a semente da fold 0, então a (b) é
  refeita com essa semente para a comparação; com a semente do ajuste
  final, a seleção seria outra execução do mesmo algoritmo.
Confere também que o modelo de 100% dá o R² dos CSVs das 30 partições.

Piloto: decisão de método, nada daqui entra no texto.

Uso: python -B medir_classicos_80_100.py [conjunto ...]
"""

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import csv
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.metrics import r2_score

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from tcc.arms.base import Budget  # noqa: E402
from tcc.arms.cars import CARSArm, _centered_pls, run_cars  # noqa: E402
from tcc.arms.gapls import GAPLSArm  # noqa: E402
from tcc.arms.ipls import IPLSArm, _fit_pls, _inner_folds, _segments_from_folds, _select_intervals  # noqa: E402
from tcc.arms.pls import PLSArm  # noqa: E402
from tcc.arms.vip import VIPArm, _select, vip_scores  # noqa: E402
from tcc.data import load  # noqa: E402
from tcc.metrics import jaccard  # noqa: E402
from tcc.preprocessing import SNVPreprocessor  # noqa: E402
from tcc.protocol import _make_cv_folds, _split_train_test  # noqa: E402
from sklearn.cross_decomposition import PLSRegression  # noqa: E402

SAIDA = RAIZ / "results" / "medida_classicos_80_100.csv"
CSV_NOME = {"pls_full": "pls", "ipls": "ipls", "ipls(scale=False, tie_break=smallest_int_num)": "ipls", "ga_pls": "gapls", "cars": "cars",
            "cars_fiel": "cars_fiel"}


def preparar(ds, seed_split=0):
    """A mesma partição, SNV e folds do `evaluate`."""
    split_seed, cv_seed = np.random.SeedSequence(seed_split).spawn(2)
    tr, te = _split_train_test(ds.X.shape[0], 0.25, np.random.default_rng(split_seed),
                               groups=ds.groups)
    pre = SNVPreprocessor().fit(ds.X[tr])
    folds = _make_cv_folds(len(tr), 5, np.random.default_rng(cv_seed),
                           groups=None if ds.groups is None else ds.groups[tr])
    return pre.transform(ds.X[tr]), ds.y[tr], pre.transform(ds.X[te]), ds.y[te], folds


def r2(model, cols, X, y):
    Xc = X if cols is None else X[:, cols]
    return float(r2_score(y, np.asarray(model.predict(Xc)).ravel()))


def medir(arm, Xtr, ytr, Xte, yte, folds):
    fit_idx = folds[0][0]
    inner = _inner_folds(folds, 0)
    X8, y8 = Xtr[fit_idx], ytr[fit_idx]
    b = Budget()
    t = time.perf_counter()
    f = arm.fit(Xtr, ytr, folds, np.random.default_rng(0), b)
    t_full = time.perf_counter() - t
    h = f.hyperparams
    linha = {"braco": arm.name, "t_100_s": f"{t_full:.1f}", "ajustes_100": b.n_fits}

    if isinstance(arm, PLSArm):
        m100 = f._model
        ma = PLSRegression(n_components=h["n_components"]).fit(X8, y8)
        linha.update(r2_100=r2(m100, None, Xte, yte), r2_a=r2(ma, None, Xte, yte),
                     r2_b=r2(ma, None, Xte, yte), bandas_100="", bandas_b="", jaccard_100_b="",
                     t_b_s="0.0", ajustes_b=1, b_igual_fold0="")
        return linha

    cols100 = f._columns
    s100 = {int(j) for j in cols100}
    nc = h["n_components"]
    fiel = isinstance(arm, CARSArm) and h["mode"] == "fiel"
    pls = (lambda X, y, c, n: _centered_pls(X[:, c], y, n)) if fiel else \
          (lambda X, y, c, n: _fit_pls(X, y, set(c.tolist()), n)[0])
    ma = pls(X8, y8, cols100, nc)

    bb = Budget()
    t = time.perf_counter()
    if isinstance(arm, IPLSArm):
        segs = _segments_from_folds(len(fit_idx), inner)
        s80, n, _ = _select_intervals(X8, y8, segs, h["int_num"], h["glob_ncomp"], scale=False)
        bb.increment(n)
        nc_b = h["glob_ncomp"]
    elif isinstance(arm, VIPArm):
        v = vip_scores(PLSRegression(n_components=h["vip_ncomp"]).fit(X8, y8))
        bb.increment()
        s80 = _select(v, h["threshold"])
        nc_b = h["vip_ncomp"]
    elif isinstance(arm, GAPLSArm):
        seeds = [int(s) for s in np.random.default_rng(0).integers(1, 2**31 - 1, size=len(folds) + 1)]
        s80 = arm._run_ga(X8, y8, inner, h["ga_ncomp"], (h["pop_size"], h["max_iter"]), seeds[0], bb)
        nc_b = h["ga_ncomp"]
    else:
        seeds = np.random.default_rng(0).integers(0, 2**63 - 1, size=len(folds) + 1)
        run = run_cars(X=X8, y=y8, folds=inner, n_runs=h["n_runs"], ratio=h["ratio"],
                       max_ncomp=h["ncomp_ceiling"], rng=np.random.default_rng(seeds[0]), budget=bb)
        s80 = run.selection
        nc_b = int(run.n_components[run.best])
    t_b = time.perf_counter() - t
    cols80 = np.sort(np.fromiter(s80, dtype=int))
    mb = pls(X8, y8, cols80, nc_b)
    bb.increment()

    linha.update(r2_100=r2(f._model, cols100, Xte, yte), r2_a=r2(ma, cols100, Xte, yte),
                 r2_b=r2(mb, cols80, Xte, yte), bandas_100=len(s100), bandas_b=len(s80),
                 jaccard_100_b=f"{jaccard(s100, s80):.3f}", t_b_s=f"{t_b:.1f}",
                 ajustes_b=bb.n_fits, b_igual_fold0=(set(s80) == set(f.cv_selections[0])))
    return linha


def main():
    conjuntos = sys.argv[1:] or ["tecator", "gasoline", "mango"]
    linhas = []
    for c in conjuntos:
        ds = load(c)
        Xtr, ytr, Xte, yte, folds = preparar(ds)
        with open(RAIZ / f"results/bracos_{c}_30_particoes.csv", encoding="utf-8") as fh:
            gravado = {l["braco"]: l for l in csv.DictReader(fh) if l["seed_split"] == "0"}
        print(f"\n{c}: treino {len(ytr)}, 4 folds {len(folds[0][0])}", flush=True)
        # scale=False e o desempate antigo no iPLS: a medida de 26/11 (antes de 30/11)
        for arm in (PLSArm(), IPLSArm(scale=False, tie_break="smallest_int_num"), VIPArm(), GAPLSArm(), CARSArm(), CARSArm(mode="fiel")):
            l = {"conjunto": c, **medir(arm, Xtr, ytr, Xte, yte, folds)}
            g = gravado.get(CSV_NOME.get(arm.name, ""))
            l["r2_100_csv"] = g["r2"] if g else ""
            for k in ("r2_100", "r2_a", "r2_b"):
                l[k] = f"{l[k]:.6f}"
            linhas.append(l)
            print(" ", l, flush=True)
    with open(SAIDA, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)
    print("gravado em", SAIDA)


if __name__ == "__main__":
    main()
