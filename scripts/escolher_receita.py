"""Escolha da receita de treino das redes, por conjunto (PROTOCOLO; item 4.3).

Roda os braços da decomposição de rede (B1 `mlp_full`, B2 `mlp_weighted`,
B3 `gate_uniform` e B4-limpo `gate_prior`) com cada um dos dez candidatos de
`tcc.recipe_selection.CANDIDATES`, nas `seed_split` 0–29 (piloto), com
`seed_algo` 0, pelo `evaluate()` do protocolo. Depois aplica a regra
declarada antes de rodar (`choose()`: os dois filtros, a regra de um
erro-padrão, o mais barato e o plano B).

**O teste não entra.** O `evaluate()` calcula o R² de teste, porque é o
caminho do protocolo, mas este script não grava nem imprime nenhuma métrica
de teste. Grava só o que a escolha usa e o que a explica:
- `rmse_parada`: o RMSE na fold de parada, na melhor época, em unidades de
  y (`Result.rmse_cv`); por partição, a escolha usa a média dos 4 braços;
- `melhor_epoca` e `epocas`: para o filtro 2 (melhor época ≤ paciência);
- `d`, `g` e `d_sobre_g`, só no B4-limpo: para o filtro 1 (faixa de
  `d_s / g_s` até 5 vezes).

Uma thread por processo e paralelismo só entre tarefas, como em
`rodar_bracos_30_particoes.py`. Uma tarefa é (conjunto, receita, partição),
com os 4 braços; as de orçamento maior vão primeiro, para a fila não
terminar com um treino de 4.000 épocas sozinho. Cada processo atende uma
tarefa só e é trocado, para não acumular memória (o OOM do bioprocess em
01/12/2026); mais de uma trava o pool no Python 3.12.3 (ver
`TAREFAS_POR_PROCESSO`). Nenhum número depende disso:
cada tarefa carrega os dados e fixa as sementes sozinha.

Grava linha a linha e retoma de onde parou: tarefas com os 4 braços no CSV
são puladas.

Uso:
  python -B escolher_receita.py rodar [processos] [conjuntos...] [opções]
      padrão: 4 processos, os 4 conjuntos, sementes 0 a 29, os 10 candidatos.
      --sementes A B     só as `seed_split` de A a B (para o ensaio)
      --receitas N,N     só esses candidatos, pelo nome (ex.: artigo,lr0.003_e4000_p400)
      --saida NOME       grava em results/NOME.csv (padrão: escolha_receita)
  python -B escolher_receita.py resumo [conjuntos...] [--saida NOME] [--sementes A B]
      aplica `choose()` a cada conjunto, com os candidatos completos nas
      partições, e imprime a tabela e a receita escolhida. Com menos de dez
      candidatos ou de 30 partições, avisa que é ensaio.
"""

import os

THREADS = "1"
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = THREADS

import csv
import multiprocessing as mp
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np

CONJUNTOS = ["tecator", "gasoline", "mango", "bioprocess"]
SEMENTES = range(30)
BRACOS = ["mlp_full", "mlp_weighted", "gate_uniform", "gate_prior"]  # B1, B2, B3, B4-limpo
CAMPOS = ["conjunto", "receita", "seed_split", "braco", "rmse_parada", "melhor_epoca",
          "epocas", "paciencia", "max_epocas", "lr", "d", "g", "d_sobre_g", "tempo_s"]
# 1, e não mais: no Python 3.12.3 do WSL, `max_tasks_per_child` maior que 1
# trava o pool quando os processos chegam ao limite e precisam ser trocados
# (01/12/2026: a rodada parou em 32 = 4 × 8 tarefas e ficou 3,5 h parada;
# reproduzido com uma função de sleep, 4 processos, 60 tarefas: 2, 4 e 8
# travam, 1 termina). Com 1 é o que `rodar_bracos_30_particoes.py` já usa.
TAREFAS_POR_PROCESSO = 1


def saida(nome):
    return RAIZ / "results" / f"{nome}.csv"


def receitas():
    from tcc.recipe_selection import CANDIDATES
    return {c.name: c for c in CANDIDATES}


def uma_tarefa(conjunto, nome_receita, s, pular):
    """Roda, num processo, os braços que faltam de (conjunto, receita, partição)."""
    sys.path.insert(0, str(RAIZ / "src"))
    from tcc.arms import gate
    from tcc.data import load
    from tcc.protocol import evaluate

    rec = receitas()[nome_receita]
    ds = load(conjunto)
    linhas = []
    for braco in BRACOS:
        if braco in pular:
            continue
        r = evaluate(getattr(gate, braco)(recipe=rec), ds, seed_split=s, seed_algo=0)
        h = r.hyperparams
        assert h["recipe"] == rec.name and h["max_epochs"] == rec.max_epochs
        d = g = dg = ""
        if braco == "gate_prior":
            d, g = h["gate_max_disp"], h["gate_gap"]
            dg = f"{d / g:.6f}"
            d, g = f"{d:.6f}", f"{g:.6f}"
        linhas.append({
            "conjunto": conjunto, "receita": rec.name, "seed_split": s, "braco": braco,
            "rmse_parada": f"{r.rmse_cv:.6f}", "melhor_epoca": h["best_epoch"],
            "epocas": h["epochs_run"], "paciencia": rec.patience,
            "max_epocas": rec.max_epochs, "lr": f"{rec.lr:g}",
            "d": d, "g": g, "d_sobre_g": dg, "tempo_s": f"{r.wall_time:.2f}",
        })
    return conjunto, nome_receita, s, linhas


def ler(nome):
    p = saida(nome)
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rodar(processos, conjuntos, sementes, nomes, nome_saida):
    todas = receitas()
    desconhecidas = set(nomes) - set(todas)
    if desconhecidas:
        raise SystemExit(f"receita desconhecida: {sorted(desconhecidas)}; "
                         f"as declaradas são {sorted(todas)}")
    feitos = {}
    for r in ler(nome_saida):
        feitos.setdefault((r["conjunto"], r["receita"], int(r["seed_split"])), set()).add(r["braco"])
    tarefas = [(c, n, s) for c in conjuntos for n in nomes for s in sementes
               if not set(BRACOS) <= feitos.get((c, n, s), set())]
    # Os orçamentos maiores primeiro (e, no empate, os conjuntos maiores).
    peso = {"mango": 3, "bioprocess": 2, "gasoline": 1, "tecator": 0}
    tarefas.sort(key=lambda t: (-todas[t[1]].max_epochs, -peso.get(t[0], 0), t[2]))
    p = saida(nome_saida)
    novo = not p.exists()
    if not novo:
        with open(p, newline="", encoding="utf-8") as f:
            cabecalho = next(csv.reader(f), [])
        if cabecalho != CAMPOS:
            raise SystemExit(f"{p.name} tem as colunas {cabecalho}, e o script grava "
                             f"{CAMPOS}: use outra --saida")
    print(f"{len(tarefas)} tarefas (conjunto × receita × partição, 4 braços cada), "
          f"{processos} processo(s), {THREADS} thread(s) por processo -> {p.name}", flush=True)
    t0 = time.time()
    with open(p, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS, lineterminator="\n")
        if novo:
            w.writeheader()
            f.flush()
        with ProcessPoolExecutor(max_workers=processos, mp_context=mp.get_context("spawn"),
                                 max_tasks_per_child=TAREFAS_POR_PROCESSO) as ex:
            futuros = [ex.submit(uma_tarefa, c, n, s, feitos.get((c, n, s), set()))
                       for c, n, s in tarefas]
            for i, fut in enumerate(as_completed(futuros), 1):
                c, n, s, linhas = fut.result()
                for linha in sorted(linhas, key=lambda x: BRACOS.index(x["braco"])):
                    w.writerow(linha)
                f.flush()
                cedo = sum(int(x["melhor_epoca"]) <= int(x["paciencia"]) for x in linhas)
                print(f"[{(time.time() - t0) / 60:6.1f} min] {i:>4}/{len(tarefas)} "
                      f"{c:<10} {n:<20} seed {s:>2}: "
                      f"{sum(float(x['tempo_s']) for x in linhas):7.1f}s"
                      + (f", {cedo} parada(s) cedo" if cedo else ""), flush=True)


def resultados(linhas, conjunto, sementes=SEMENTES):
    """`CandidateResult` de cada receita completa no conjunto; e as incompletas."""
    from tcc.recipe_selection import CandidateResult

    todas = receitas()
    tab = {}
    for r in linhas:
        if r["conjunto"] == conjunto:
            tab.setdefault(r["receita"], {})[(int(r["seed_split"]), r["braco"])] = r
    out, incompletas = {}, {}
    for nome, rs in tab.items():
        faltam = [(s, b) for s in sementes for b in BRACOS if (s, b) not in rs]
        if faltam:
            incompletas[nome] = len(faltam)
            continue
        out[todas[nome]] = CandidateResult(
            stop_rmse=[float(np.mean([float(rs[(s, b)]["rmse_parada"]) for b in BRACOS]))
                       for s in sementes],
            dsg=[float(rs[(s, "gate_prior")]["d_sobre_g"]) for s in sementes],
            best_epochs=[int(rs[(s, b)]["melhor_epoca"]) for s in sementes for b in BRACOS],
        )
    return out, incompletas


def resumo(conjuntos, nome_saida, sementes=SEMENTES):
    import warnings

    from tcc.recipe_selection import choose, cost_key

    linhas = ler(nome_saida)
    for c in conjuntos:
        res, incompletas = resultados(linhas, c, sementes)
        print(f"\n== {c}: {len(res)} candidato(s) completo(s) nas {len(sementes)} partições"
              + (f"; incompletos: {incompletas}" if incompletas else ""))
        if len(res) < len(receitas()) or list(sementes) != list(SEMENTES):
            print("   (ENSAIO: a escolha só vale com os dez candidatos nas 30 partições)")
        if not res:
            continue
        with warnings.catch_warnings(record=True) as avisos:
            warnings.simplefilter("always")
            out = choose(res)
        print(f"   {'receita':<20}{'admis.':>7}{'RMSE med':>10}{'EP':>9}{'cedo':>6}"
              f"{'faixa d/g':>11}  motivos")
        for rc in sorted(res, key=cost_key):
            t = out["table"][rc]
            dg = np.asarray(res[rc].dsg)
            faixa = f"{dg.max() / dg.min():.1f}×" if np.all(dg > 0) else "—"
            print(f"   {rc.name:<20}{'sim' if t['admissible'] else 'não':>7}{t['mean']:>10.4f}"
                  f"{t['se']:>9.4f}{t['early_stops']:>6}{faixa:>11}  {'; '.join(t['reasons'])}")
        if out["chosen"] is None:
            print("   ESCOLHA: nenhuma (nenhum candidato passa no filtro de d_s / g_s; "
                  "vale o mini-lote declarado no PROTOCOLO)")
        else:
            print(f"   ESCOLHA: {out['chosen'].name}"
                  + (f"  [PLANO B: {out['early_stops']} treino(s) com a melhor época "
                     f"dentro da paciência]" if out["plan_b"] else "")
                  + f"; limite de 1 EP {out['limit']:.4f}; borda {out['edge']}")
        for a in avisos:
            print(f"   aviso: {a.message}")


if __name__ == "__main__":
    argv = list(sys.argv)

    def opcao(nome, n=1):
        if nome not in argv:
            return None
        i = argv.index(nome)
        valor = argv[i + 1:i + 1 + n]
        del argv[i:i + 1 + n]
        return valor

    nome_saida = (opcao("--saida") or ["escolha_receita"])[0]
    faixa = opcao("--sementes", 2)
    sementes = range(int(faixa[0]), int(faixa[1]) + 1) if faixa else SEMENTES
    so = opcao("--receitas")
    if len(argv) >= 2 and argv[1] == "rodar":
        a = argv[2:]
        proc = int(a[0]) if a and a[0].isdigit() else 4
        conj = [x for x in a if not x.isdigit()] or CONJUNTOS
        nomes = so[0].split(",") if so else list(receitas())
        rodar(proc, conj, sementes, nomes, nome_saida)
    elif len(argv) >= 2 and argv[1] == "resumo":
        resumo(argv[2:] or CONJUNTOS, nome_saida, sementes)
    else:
        sys.exit(__doc__)
