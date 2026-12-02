from __future__ import annotations

import warnings
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

import numpy as np


class GridEdgeWarning(RuntimeWarning):
    """Hiperparâmetro escolhido num extremo da grade declarada."""


def grid_edge(chosen, candidates: Sequence) -> str | None:
    """"inferior" ou "superior" se `chosen` é o primeiro ou o último de
    `candidates` (na ordem declarada), None se fica no meio.

    Escolha na borda quer dizer que a grade pode estar restringindo e o
    ótimo pode estar fora dela (orientação, 16/11/2026: o teto de 20
    componentes do PLS e o limiar 0,8 do VIP no Mango). Com um candidato só
    não há busca, e não há borda.
    """
    cands = list(candidates)
    if len(cands) < 2:
        return None
    if chosen == cands[0]:
        return "inferior"
    if chosen == cands[-1]:
        return "superior"
    return None


def fewest_bands_within_one_se(mean_rmse, se_rmse, mean_bands) -> int:
    """Entre os candidatos com RMSE médio dentro de um erro-padrão do
    mínimo, o de menos bandas em média; em empate, o primeiro.

    A regra de desempate dos braços de seleção (GA-PLS e CARS desde
    outubro; iPLS desde 30/11/2026, orientação de 25/11): a parcimônia
    medida em bandas retidas, a grandeza de que um método de seleção trata,
    e não no hiperparâmetro de cada método.
    """
    mean_rmse, se_rmse, mean_bands = (np.asarray(a, dtype=float)
                                      for a in (mean_rmse, se_rmse, mean_bands))
    i_min = int(np.argmin(mean_rmse))
    within = np.flatnonzero(mean_rmse <= mean_rmse[i_min] + se_rmse[i_min])
    return int(within[np.argmin(mean_bands[within])])


def warn_edge(arm: str, param: str, chosen, edge: str | None) -> None:
    """Avisa, sem interromper, quando `edge` não é None."""
    if edge is not None:
        warnings.warn(f"{arm}: {param} = {chosen}, na borda {edge} da grade declarada",
                      GridEdgeWarning, stacklevel=3)

# Índices (relativos a X_train/y_train) de cada fold da CV interna. Gerados
# por evaluate() a partir de seed_split e injetados em fit() — o braço nunca
# constrói suas próprias folds, senão dois braços poderiam ver partições de
# CV diferentes sob a mesma seed_split.
CVFolds = list[tuple[np.ndarray, np.ndarray]]


@dataclass
class Budget:
    """Contador de ajustes de modelo, incrementado pelo próprio braço.

    Existe para que "orçamento equivalente de ajuste" entre braços seja
    verificável (ver PROTOCOLO.md) e não uma alegação. Cada chamada a
    `.increment()` corresponde a um ajuste de modelo consumido (uma
    combinação de hiperparâmetros testada na CV interna, por exemplo).
    """

    n_fits: int = field(default=0)

    def increment(self, k: int = 1) -> None:
        self.n_fits += k


@dataclass(frozen=True)
class FitRowsModel:
    """O modelo de um braço clássico nas linhas de ajuste das redes.

    Orientação, 25/11/2026: os clássicos entregam também o modelo ajustado
    nas mesmas linhas que as redes usam, as 4 folds sem a de parada
    (`cv_folds[0][0]`), e o de 100% do treino fica ao lado. Assim todo
    modelo entregue vê as mesmas linhas, e a diferença entre os dois
    modelos clássicos mede o que os 20% retidos custam.

    Opção (b), medida em 26/11 (`scripts/medir_classicos_80_100.py`): a
    seleção também sai dessas linhas. É a que a busca já fez na fold 0 para
    o hiperparâmetro escolhido, então custa só o ajuste do PLS. Sem seleção
    (PLS completo), `columns` é None.

    Nas redes, o modelo entregue já é ajustado nessas linhas: o
    `fit_rows_model` delas é o próprio modelo, com `n_components` None.
    """

    model: object
    columns: np.ndarray | None
    n_components: int | None

    def predict(self, X: np.ndarray) -> np.ndarray:
        Xc = X if self.columns is None else X[:, self.columns]
        return np.asarray(self.model.predict(Xc)).ravel()

    @property
    def selection(self) -> set[int] | None:
        return None if self.columns is None else {int(j) for j in self.columns}


@runtime_checkable
class FittedArm(Protocol):
    """O que sai de `Arm.fit`. Carrega tudo que `evaluate` precisa para
    montar um `Result` sem ter que conhecer detalhes internos do braço."""

    def predict(self, X: np.ndarray) -> np.ndarray: ...

    @property
    def band_scores(self) -> np.ndarray | None:
        """Escore por banda (para seleção, Estágio 4). `None` se o braço não
        produz um ranking de bandas (ex.: PLS completo, MLP completo)."""
        ...

    @property
    def hyperparams(self) -> dict:
        """Hiperparâmetros efetivamente escolhidos na CV interna."""
        ...

    @property
    def rmse_cv(self) -> float:
        """Erro da CV interna para os hiperparâmetros escolhidos. `nan` para
        braços sem busca de hiperparâmetro (nada foi validado internamente)."""
        ...

    @property
    def cv_selections(self) -> list[set[int]] | None:
        """Bandas escolhidas DENTRO de cada fold da CV interna, na ordem de
        `cv_folds`. `None` para braços sem seleção de variáveis (ADR 011).

        Existe para que a armadilha central do Estágio 2 seja verificável:
        a seleção do fold i tem que depender só de `fold_train[i]`. Sem
        este campo, um braço que selecione bandas vendo a partição de
        validação é indistinguível de um honesto pelo lado de fora — as
        duas coisas produzem o mesmo `Result`.

        Não entra no `Result` e `evaluate` não o lê: auditoria de fold é
        verificação de contrato, não métrica, e o Estágio 6 exige que as
        métricas sejam funções puras sobre `results/`. O campo `selection`
        do `Result` continua sendo o do ajuste final (Estágio 4).

        Autodeclarado, como `n_fits` e `rmse_cv`: prova-se a localidade do
        que foi reportado, não que o reportado seja o executado.
        """
        ...


@runtime_checkable
class Arm(Protocol):
    """Contrato único que todo braço experimental implementa.

    `fit` nunca recebe X_test/y_test — estruturalmente, um braço não tem
    como enxergar o teste externo. `fit` também nunca recebe seed_split:
    só `evaluate` sabe dessa semente, e é ela quem gera `cv_folds` a partir
    dela e os injeta aqui. O braço recebe apenas `rng_algo`, derivado de
    seed_algo, para sua própria aleatoriedade interna (inicialização,
    subamostragem, etc.). Essa separação é o que torna os dois eixos de
    semente (partição vs. instabilidade algorítmica) não confundíveis.
    """

    name: str

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        cv_folds: CVFolds,
        rng_algo: np.random.Generator,
        budget: Budget,
    ) -> FittedArm: ...
