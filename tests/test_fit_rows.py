"""O modelo dos clássicos nas linhas das redes (orientação, 25/11/2026).

Cada braço clássico entrega, ao lado do modelo de 100% do treino, o modelo
ajustado nas 4 folds sem a de parada (`cv_folds[0][0]`), as mesmas linhas
que ajustam as redes. Opção (b), medida em 26/11: a seleção também sai
dessas linhas, e é a que a busca já fez na fold 0.

Os testes conferem, com hiperparâmetros fixos (como o verificador
anti-vazamento do ADR 011):
1. o modelo é o PLS de cada braço ajustado só nas linhas da fold 0, sobre as
   bandas que a busca escolheu na fold 0, refeito aqui por fora;
2. a fold de parada nunca chega a ele: arruinar X e y dessas linhas não
   muda nada no modelo, e muda o de 100% (a perturbação tem dentes).
"""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.cross_decomposition import PLSRegression

from tcc.arms.base import Budget
from tcc.arms.cars import CARSArm
from tcc.arms.gapls import GAPLSArm
from tcc.arms.ipls import IPLSArm
from tcc.arms.pls import PLSArm
from tcc.arms.vip import VIPArm
from tests.test_gapls import needs_ga
from tests.test_selection_leakage import selection_problem  # noqa: F401 (fixture)

ARMS = {
    "pls": lambda: PLSArm(n_components=3),
    "ipls": lambda: IPLSArm(int_num=5, glob_ncomp=3),
    "vip": lambda: VIPArm(threshold=1.0, n_components=3),
    "ga_pls": pytest.param(lambda: GAPLSArm(ga_config=(20, 10), n_components=3), marks=needs_ga),
    "cars": lambda: CARSArm(cars_config=(20, 0.8, 1), n_components=4),
    "cars_fiel": lambda: CARSArm(mode="fiel", n_components=4),
}
PARAMS = [v if hasattr(v, "marks") else pytest.param(v, id=k) for k, v in ARMS.items()]
IDS = list(ARMS)


def _fit(make_arm, X, y, folds):
    return make_arm().fit(X, y, folds, np.random.default_rng(0), Budget())


@pytest.mark.parametrize("make_arm", PARAMS, ids=IDS)
def test_fit_rows_model_is_the_fold0_model(selection_problem, make_arm):  # noqa: F811
    X, y, folds = selection_problem
    fit_idx = folds[0][0]
    f = _fit(make_arm, X, y, folds)
    rows = f.fit_rows_model

    if f.cv_selections is None:  # PLS completo: o espectro inteiro
        assert rows.selection is None
        cols = np.arange(X.shape[1])
    else:
        assert rows.selection == f.cv_selections[0]
        cols = np.sort(np.fromiter(f.cv_selections[0], dtype=int))
    # O PLS de cada braço: autoescalado no protocolo, só centrado no CARS fiel.
    scale = f.hyperparams.get("mode") != "fiel"
    expected = PLSRegression(n_components=rows.n_components, scale=scale).fit(
        X[np.ix_(fit_idx, cols)], y[fit_idx])
    np.testing.assert_allclose(rows.predict(X), np.ravel(expected.predict(X[:, cols])),
                               rtol=1e-10, atol=1e-10)


@pytest.mark.parametrize("make_arm", PARAMS, ids=IDS)
def test_fit_rows_model_never_sees_the_stopping_fold(selection_problem, make_arm):  # noqa: F811
    X, y, folds = selection_problem
    stop_idx = folds[0][1]
    rng = np.random.default_rng(1)
    Xp, yp = X.copy(), y.copy()
    Xp[stop_idx] = 50.0 * rng.normal(size=(len(stop_idx), X.shape[1]))
    yp[stop_idx] = 50.0 * rng.normal(size=len(stop_idx))

    a, b = _fit(make_arm, X, y, folds), _fit(make_arm, Xp, yp, folds)
    assert a.fit_rows_model.selection == b.fit_rows_model.selection
    np.testing.assert_array_equal(a.fit_rows_model.predict(X), b.fit_rows_model.predict(X))
    # O de 100% vê a fold de parada: a mesma perturbação o muda.
    assert not np.array_equal(a.predict(X), b.predict(X))


# --- de ponta a ponta, com dados reais ---------------------------------------------

class _Spy:
    """Embrulha um braço e guarda as linhas que o `evaluate` lhe deu."""

    def __init__(self, arm):
        self.arm, self.name = arm, arm.name

    def fit(self, X_train, y_train, cv_folds, rng_algo, budget):
        self.fit_rows = cv_folds[0][0].copy()
        self.n_train = len(y_train)
        return self.arm.fit(X_train, y_train, cv_folds, rng_algo, budget)


def test_classics_and_nets_fit_on_the_same_rows():
    # "Todo modelo entregue vê as mesmas linhas" (orientação, 25/11/2026):
    # o clássico e a rede recebem do evaluate a mesma fold 0, e o modelo de
    # 80% do clássico é o PLS ajustado exatamente nela.
    from tcc.arms.gate import gate_prior
    from tcc.data import load
    from tcc.protocol import evaluate

    ds = load("tecator")
    pls, rede = _Spy(PLSArm()), _Spy(gate_prior())
    evaluate(pls, ds, seed_split=3, seed_algo=0)
    evaluate(rede, ds, seed_split=3, seed_algo=0)
    np.testing.assert_array_equal(pls.fit_rows, rede.fit_rows)
    assert 0 < len(pls.fit_rows) < pls.n_train  # 4 folds de 5: nem vazio, nem tudo


@pytest.fixture(scope="module")
def decomposition_results():
    from tcc.arms.gate import gate_prior, gate_uniform, mlp_full, mlp_weighted
    from tcc.data import load
    from tcc.protocol import evaluate

    ds = load("tecator")
    arms = (PLSArm(), mlp_full(), mlp_weighted(), gate_uniform(), gate_prior())
    return [evaluate(a, ds, seed_split=s, seed_algo=0) for s in (0, 1) for a in arms]


def test_decomposition_terms_are_exact_differences_of_fit_rows_models(decomposition_results):
    # Δ exatos: cada termo é a diferença pareada dos R² dos modelos nas
    # linhas das redes, e os três aditivos somam B4 − A1 em cada partição.
    from tcc.decomposition import ARMS, TERMS, additive_identity_gap, decompose

    rs = decomposition_results
    by = {(r.seed_split, r.arm_name): r for r in rs}
    dec = decompose(rs)
    assert sorted(dec["total"]) == [("tecator", 0), ("tecator", 1)]
    for (_, s) in dec["total"]:
        m = {role: by[(s, name)].r2_fit_rows for role, name in ARMS.items()}
        for term, (a, b) in TERMS.items():
            assert dec[term][("tecator", s)] == m[a] - m[b]
        assert dec["total"][("tecator", s)] == m["B4"] - m["A1"]
    assert additive_identity_gap(dec) < 1e-12

    # As redes têm um modelo só; o A1 tem dois, e a decomposição usa o de 80%.
    for r in rs:
        if r.arm_name != ARMS["A1"]:
            assert r.r2_fit_rows == r.r2
    full = decompose(rs, model="full")
    for s in (0, 1):
        a1 = by[(s, ARMS["A1"])]
        assert a1.r2_fit_rows != a1.r2
        assert dec["nao_lin"][("tecator", s)] - full["nao_lin"][("tecator", s)] == \
            pytest.approx(a1.r2 - a1.r2_fit_rows, abs=1e-15)
