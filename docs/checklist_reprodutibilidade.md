# Checklist de reprodutibilidade

Os dez itens do checklist do pipeline (`docs/fontes/pipeline_tcc_rodrigo.md`,
"Checklist de reprodutibilidade"), um por um, com onde está a prova.
Situação em 02/12/2026, com os passos 1 a 4 da orientação de 25/11 feitos
(a anterior era de 30/11).

| # | item do pipeline | situação | onde está a prova |
|---|---|---|---|
| 1 | ADR para cada decisão deixada em aberto pelos artigos originais | ✅ feito | `docs/ADR/`, 22 ADRs (001 a 022); os dos braços registram o que cada artigo deixa em aberto (012 iPLS, 014 VIP, 015 GA-PLS, 016 CARS, 017 rede) |
| 2 | Protocolo pré-registrado congelado, **com a margem δ declarada** | ❌ falta | `docs/PROTOCOLO.md` está **provisório**. A métrica do δ está decidida (25/11: principal em RMSEP relativo ao `MeanArm`, secundária em R²), e o valor também (02/12: δ = o próprio piso de cada conjunto, a confirmar com a orientação). iPLS (passo 3), `k` do piloto refeito (três conjuntos; o do bioprocess vai pendente) e receita (passo 4) feitos; falta só a orientação congelar |
| 3 | Braços clássicos validados contra valores publicados | ⚠️ em parte | **CARS:** reproduz o achado do artigo nos dados de milho e o RMSEP de Zhong et al. (2023) no Gasoline (ADR 016). **VIP (02/12):** contra Zhong et al. (2023) no Gasoline, o critério declarado não passa (0,187 contra 0,184), mas com os 6 componentes do artigo a leitura B2 reproduz RMSECV 0,260, RMSEP 0,184 e 82 variáveis, exatos (ADR 014). **iPLS e GA-PLS:** sem valor publicado no Tecator ou no Gasoline (busca de 02/12; o BIPLS do Zhong é iPLS para trás, sem o número de intervalos). Pergunta 11 decidida pelo Rodrigo em 02/12: o portão fecha com o artigo como evidência. **B4 (rede):** reproduz o artigo semente a semente (ADR 017) |
| 4 | Seleção de variáveis dentro da CV, com teste anti-vazamento | ✅ feito | `tests/test_selection_leakage.py` (ADR 011), aplicado ao iPLS, VIP, GA-PLS e CARS, cada um com uma versão vazada que o teste reprova; na rede, o prior que não vê a fold de parada (`tests/test_gate.py`); desde 27/11, o modelo dos clássicos nas linhas das redes também nunca vê a fold de parada (`tests/test_fit_rows.py`) |
| 5 | Dois eixos de semente separados e documentados | ✅ feito | ADR 001; `evaluate()` deriva partição e folds só de `seed_split`; o executor grava as duas sementes e roda o eixo `seed_algo` só nos braços estocásticos (ADR 021). A grade final terá `seed_algo` diagonal (25/11), ainda não implementada (`final_grid.py`) |
| 6 | Teste que rejeita réplicas idênticas (com exceções declaradas) | ✅ feito | `tests/test_protocol.py` (réplicas entre `seed_split`, e entre `seed_algo` com a exceção dos determinísticos); `identical_replicas` do executor, com teste (ADR 021) |
| 7 | Identidade aditiva da decomposição verificada por teste | ✅ feito | `tests/test_decomposition.py::test_additive_identity_holds_in_every_partition`; em dados reais, com o modelo de cada braço nas mesmas linhas (orientação, 25/11): `tests/test_fit_rows.py`, no Tecator, cada termo igual à diferença exata e a soma fechada; e no ensaio de 27/11, nos três conjuntos (ADR 017) |
| 8 | `n_fits` e `wall_time` gravados por execução | ✅ feito | cada arquivo do executor (ADR 021); com uma thread por processo, para o tempo ser comparável entre braços. Falta o executor gravar qual BLAS o R carregou (ADR 021, 25/11) |
| 9 | Cardinalidade `k` pareada, com análise de sensibilidade | ⚠️ em parte | o código existe (`paired_k`, `k_grid`; ADR 018, com testes). De onde sai o `k` está decidido (25/11: do piloto, declarado antes da grade); o valor sai do piloto clássico refeito: Tecator 14, Gasoline 61, Mango 137 no PROTOCOLO (01/12); o do bioprocess vai pendente até o iPLS dele rodar. A análise de sensibilidade é da grade final |
| 10 | Toda métrica com teste de entrada sintética | ✅ feito | `tests/test_metrics.py` (18 testes; ADR 019), também conferidas contra o scikit-learn e o scipy; o TOST e o Holm, contra o statsmodels e o R base (ADR 020). As janelas químicas em `src/tcc/windows.py` (17 testes), com a meia largura decidida em 25/11 (±25 nm no NIR, ±10 cm⁻¹ no Raman) |

## O que falta, em ordem (atualizado em 02/12/2026)

Feitos desde 30/11: o iPLS (passo 3), o piloto clássico refeito com o `k`
de três conjuntos (o do bioprocess vai pendente, pela mesma regra), a
receita escolhida por conjunto (passo 4) e o valor do δ (o próprio piso).

1. **O PROTOCOLO para congelamento** (item 2), enviado em 02/12: espera
   só a resposta da orientação (congelar, confirmar o δ da pergunta 19 e
   aprovar o ADR 007). As perguntas 16 (de qual modelo sai a seleção do
   Jaccard e do `k`), 21 (a leitura do plano B) e 22 (a borda do Mango) são
   do TCC 2 e não bloqueiam.
2. ~~**O portão do Estágio 2**~~ decidido em 02/12 (pergunta 11): fecha com
   o artigo como evidência (VIP contra Zhong et al. 2023, ADR 014).
3. **Uma pergunta de 21/09 sem resposta:** a aprovação definitiva do ADR
   007 (os 488 espectros sem glicose como limitação). A outra, a linguagem
   dos braços clássicos (ADR 008), a orientação delegou ao Rodrigo em
   conversa presencial; registrado em 02/12.
4. **Depois do congelamento (TCC 2):** o `c_TOST` dos quatro conjuntos, a
   varredura de `c`, o iPLS do bioprocess no piloto (o `k` dele) e a
   **grade final** (`seed_split` 100–129), que fecha o item 9.
