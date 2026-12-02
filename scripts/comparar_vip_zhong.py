"""O nosso VIP no protocolo de Zhong et al. (2023), no Gasoline (portão do
Estágio 2, pergunta 11 do PROTOCOLO; 02/12/2026).

Zhong et al. (2023), *Molecules* 28(15):5672, Tabela 3, Gasoline (lida no
texto do PDF em 02/12): VIP-PLSR com RMSEP 0,184, 82 variáveis e 6
componentes; PLS completo com RMSEP 0,180 e 6 componentes. O protocolo
deles: 45 de calibração e 15 de validação pelo Kennard-Stone (Seção 4.3);
componentes por leave-one-out, no menor RMSECV (Seção 2.1). A regra do VIP
está só na introdução, citando a ref. [32]: "The variable is considered
significant when the mean VIP value and one standard deviation of its
bootstrap are greater than 1.0". O número de reamostragens não é dito.

O que se testa é a fórmula do VIP do projeto (`tcc.arms.vip.vip_scores`),
no protocolo deles. A divisão é a mesma do `comparar_cars_zhong.py`, que
reproduz os três números do PLS completo da Tabela 3; o script imprime o
controle de novo, e sem ele a comparação não vale.

Leituras da regra, declaradas antes de rodar (a frase admite mais de uma):
  A. VIP do PLS completo de 6 componentes na calibração, VIP > 1 (a
     convenção simples, sem bootstrap);
  B1. bootstrap (200 reamostragens da calibração, 6 componentes): fica a
      variável com média − 1 desvio-padrão > 1 (a leitura estrita);
  B2. o mesmo bootstrap, fica a variável com média > 1.
Em cada leitura, o modelo final é um PLS só centrado (como o artigo e o
`comparar_cars_zhong.py`) nas variáveis escolhidas, com os componentes
pelo menor RMSECV de leave-one-out (1 a 15). O bootstrap roda com 20
sementes; vale a mediana.

Critério, declarado antes de rodar, o mesmo do CARS (ADR 016): o portão
passa se o RMSEP da nossa implementação não ficar acima do publicado
(0,184) em pelo menos uma das leituras declaradas, e o número de variáveis
é reportado ao lado (82 publicado), sem entrar no critério.

Uso: python -B comparar_vip_zhong.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
from sklearn.cross_decomposition import PLSRegression

from tcc.arms.vip import vip_scores
from tcc.data import load

PUBLICADO_VIP, PUBLICADO_VARS, PUBLICADO_PLS = 0.184, 82, 0.180
REAMOSTRAGENS = 200
SEMENTES = range(20)
MAX_COMP = 15


def kennard_stone(X):
    """O mesmo de `comparar_cars_zhong.py`: começa pela amostra mais perto da
    média; depois, a cada passo, a mais distante das já escolhidas."""
    sq = (X**2).sum(axis=1)
    D = np.maximum(sq[:, None] + sq[None, :] - 2 * X @ X.T, 0)
    rank = [int(np.argmin(((X - X.mean(axis=0)) ** 2).sum(axis=1)))]
    out = [k for k in range(len(X)) if k not in rank]
    while out:
        min_d = D[np.ix_(rank, out)].min(axis=0)
        rank.append(out.pop(int(np.argmax(min_d))))
    return np.array(rank)


def pls(Xa, ya, a):
    return PLSRegression(n_components=a, scale=False).fit(Xa, ya)


def rmse(y, yhat):
    return float(np.sqrt(np.mean((y - np.ravel(yhat)) ** 2)))


def loo_rmsecv(Xa, ya, a):
    press = 0.0
    for i in range(len(ya)):
        tr = np.arange(len(ya)) != i
        press += float((ya[i] - np.ravel(pls(Xa[tr], ya[tr], a).predict(Xa[[i]])))[0] ** 2)
    return float(np.sqrt(press / len(ya)))


def modelo_final(cols):
    """PLS só centrado nas colunas, componentes pelo menor RMSECV (LOO)."""
    teto = min(MAX_COMP, len(cols), len(yc) - 2)
    cv = [loo_rmsecv(Xc[:, cols], yc, a) for a in range(1, teto + 1)]
    a = int(np.argmin(cv)) + 1
    m = pls(Xc[:, cols], yc, a)
    return rmse(yv, m.predict(Xv[:, cols])), len(cols), a


ds = load("gasoline")
X, y = ds.X, ds.y
rank = kennard_stone(X)
cal, val = np.sort(rank[:45]), np.sort(rank[45:])
Xc, yc, Xv, yv = X[cal], y[cal], X[val], y[val]
print(f"gasoline {X.shape}: calibração {len(cal)}, validação {len(val)}")

# Controle: os três números do PLS completo com 6 componentes (Tabela 3)
full6 = pls(Xc, yc, 6)
print(f"controle, PLS completo com 6 componentes: RMSEC {rmse(yc, full6.predict(Xc)):.3f}, "
      f"RMSECV {loo_rmsecv(Xc, yc, 6):.3f}, RMSEP {rmse(yv, full6.predict(Xv)):.3f}; "
      f"publicado 0,150 / 0,252 / {PUBLICADO_PLS:.3f}")

# A: VIP do PLS completo de 6 componentes, VIP > 1
cols_a = np.flatnonzero(vip_scores(full6) > 1.0)
e, n, a = modelo_final(cols_a)
print(f"\nA  (VIP > 1, sem bootstrap): RMSEP {e:.3f}, {n} variáveis, {a} componentes")
resumo = {"A": e}

# B1 e B2: bootstrap
por_leitura = {"B1": [], "B2": []}
for s in SEMENTES:
    rng = np.random.default_rng(s)
    vips = np.array([vip_scores(pls(Xc[idx], yc[idx], 6))
                     for idx in (rng.integers(0, len(yc), len(yc)) for _ in range(REAMOSTRAGENS))])
    media, dp = vips.mean(axis=0), vips.std(axis=0, ddof=1)
    por_leitura["B1"].append(modelo_final(np.flatnonzero(media - dp > 1.0)))
    por_leitura["B2"].append(modelo_final(np.flatnonzero(media > 1.0)))
for nome, regra in (("B1", "média − dp > 1"), ("B2", "média > 1")):
    r = por_leitura[nome]
    e = np.array([x[0] for x in r])
    resumo[nome] = float(np.median(e))
    print(f"{nome} ({regra}, {REAMOSTRAGENS} reamostragens, {len(r)} sementes): RMSEP mediano "
          f"{np.median(e):.3f}, faixa [{e.min():.3f}; {e.max():.3f}], <= {PUBLICADO_VIP} em "
          f"{int((e <= PUBLICADO_VIP).sum())}; variáveis medianas {np.median([x[1] for x in r]):.0f}, "
          f"componentes medianos {np.median([x[2] for x in r]):.0f}")

print(f"\npublicado: VIP-PLSR RMSEP {PUBLICADO_VIP:.3f}, {PUBLICADO_VARS} variáveis, 6 componentes")
passa = [k for k, v in resumo.items() if v <= PUBLICADO_VIP]
print("critério declarado (RMSEP não acima do publicado em ao menos uma leitura): "
      + (f"PASSA ({', '.join(passa)})" if passa else "NÃO PASSA"))
