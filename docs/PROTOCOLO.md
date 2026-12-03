# Protocolo de avaliação

## Status

**Provisório, enviado para congelamento em 02/12/2026.** A orientação pediu,
em 25/11, que o protocolo fosse para congelamento quando a receita (passo
4) fechasse, sem esperar o `c_TOST`, a varredura e a grade. Fecharam: a
banda 663 fora, o reajuste fora com os clássicos nas mesmas linhas das
redes, o iPLS novo, o piloto clássico refeito com o `k` de três conjuntos
(o do bioprocess vai pendente, pela mesma regra), a receita escolhida por
conjunto e o valor do δ (o próprio piso, decidido em 02/12). O congelamento
espera só a resposta da orientação ao pedido de 02/12: congelar, confirmar
o δ (pergunta 19) e aprovar de vez o ADR 007. As perguntas 16, 21 e 22 são
do TCC 2 e ficam em aberto sem bloquear, pelo escopo abaixo; a 11, do
portão do Estágio 2, foi decidida em 02/12. *(Até 03/12 este parágrafo
dizia que 16, 21 e 22 bloqueavam o congelamento, o que contradizia o
escopo abaixo; corrigido.)* *(Até 02/12 este
parágrafo dizia que o congelamento esperava a pergunta 14, respondida em
12/11.)*

**O escopo do congelamento (decisão do Rodrigo, 02/12/2026).** Congela o
que é do TCC 1 pelo pipeline (Estágios 0 a 4, o δ e o piloto), quando
estiver correto. O que é do TCC 2 e ainda estiver em aberto não impede o
congelamento: fica declarado como em aberto, e o protocolo é reaberto para
esses itens depois, com declaração explícita de cada mudança, sempre antes
de rodar a grade final (`seed_split` 100–129), que é o que o pré-registro
protege. Até o congelamento, qualquer item marcado como
"decidido" reflete o que já está implementado e pode ainda mudar; qualquer item marcado como "em aberto" ou "provisório" é pendência
declarada, não descuido.

Depois de congelado, qualquer mudança exige declaração explícita e
justificativa. Motivo padrão de pré-registro: ajustar o protocolo depois
de ver resultados invalida os testes de equivalência (TOST) e as
hipóteses pré-registradas H1–H7 da proposta, e a H8 proposta depois do
parecer de 01/10 (seção "Hipóteses e braços").

**12/11/2026:** a orientação respondeu à maior parte da pergunta 14 e listou
o que falta antes do congelamento: o rótulo de piloto nos braços, a frase
do poder discriminante na seção do δ, os ajustes nos ADRs 009 e 013, a
grade de `c` declarada com o valor do TOST por conjunto e a varredura de
`c` refeita sob este protocolo. A grade e a regra do `c` do TOST foram
declaradas em 12/11; falta medir o `c` do TOST de cada conjunto. "Faça a lista acima e mande o protocolo
para congelamento." *(Em 25/11 a orientação mudou a ordem: o `c_TOST` dos
quatro conjuntos e a varredura vêm depois da receita e do congelamento;
ver o parágrafo de 02/12, acima.)*

---

## Eixos de semente (decidido, [ADR 001](ADR/001-folds-da-cv-interna-derivam-de-seed-split.md))

- `seed_split` controla a partição treino/teste e as folds da CV interna.
- `seed_algo` controla apenas a aleatoriedade interna do braço.
- Os dois derivam de fontes independentes (`SeedSequence(seed_split).spawn(2)`
  para partição e folds; `seed_algo` alimenta um gerador à parte). O braço
  nunca recebe `seed_split`.

**Justificativa.** Variar `seed_algo` com `seed_split` fixo mede
instabilidade algorítmica pura, sem contaminação por mudança de folds.

---

## Partição (decidido; "provisório" até 02/12/2026)

- `test_size = 0.25`, sem estratificação.

**Decidido: `test_size = 0.25` uniforme nos quatro conjuntos** (confirmado
pela orientação em 14/09/2026). Não se adotam os 20% do artigo de
referência. Justificativa: a uniformidade entre conjuntos vale mais que o
alinhamento com o split do artigo, porque a decomposição soma termos entre
conjuntos e um `n_test` diferente introduziria variação que não é do
método. No Gasoline (n=60) isso dá 45 treino / 15 teste — apertado, mas
nem por isso pior que as 12 amostras de teste do artigo. A comparação com
o valor publicado acontece à parte, no modo "protocolo da literatura"
([ADR 005](ADR/005-dois-modos-de-protocolo.md)), que reproduz ali o split
80/20 daquele artigo; o protocolo principal não se dobra a ele. (Esse modo
hoje só tem divisão definida para o Tecator, 172/43; a do Gasoline entra
quando aquele braço for ao portão de validação, no Estágio 2.)

**Aceito em 12/11/2026 ([ADR 009](ADR/009-particao-agrupada-por-amostra-fisica.md)),
implementado** *(até 02/12 dizia "proposto, pendente de aprovação")*:
partição e folds agrupadas por
amostra física. Tecator, Mango e bioprocess têm réplicas (várias medições
da mesma amostra), que nunca ficam em lados diferentes do treino/teste nem
das folds; o Gasoline não tem evidência de réplicas. O piso de ruído dos 4
conjuntos e a comparação de pré-processamento foram refeitos com a
partição agrupada em 21/09/2026 (seções "Piso de ruído de partição" e
"Pré-processamento"). A tabela original do pré-processamento, calculada
com a partição anterior, fica registrada porque foi com ela que a decisão
foi tomada.

**Regra de réplicas do Tecator corrigida (09/11/2026), por decisão da
orientação.** A regra original só juntava linhas vizinhas; a corrigida
junta, sempre com alvos idênticos, vizinhas, espectros idênticos ou
espectros próximos (max |dx| < 0,30), em componentes conexas. Os grupos do
Tecator vão de 208 a 180, e o piso de ruído, a comparação de
pré-processamento e a sonda de y permutado do Tecator foram regenerados em
10/11/2026. Detalhes no adendo do ADR 009, que continua proposto: a
orientação decidiu a correção, não o ADR.

**Estratificação por quantil de `y`: não (decidido pelo Rodrigo em
02/12/2026).** *(Até 02/12 este item estava "em aberto", com a ressalva de
que, sem ela, uma partição azarada pode deixar o teste com faixa estreita
do alvo.)* O motivo é medido: o piso de ruído das 100 partições do
`MeanArm`, e com ele o δ declarado (o próprio piso), foram calculados com a
partição sem estratificação. Estratificar agora mudaria as partições e
obrigaria a medir de novo o piso e o δ. A ressalva fica como limitação: a
variação da faixa do alvo entre partições entra no piso, porque o piso
mede justamente a dispersão entre partições.

---

## Validação cruzada interna (decidido)

- 5 folds, geradas por `evaluate` a partir de `seed_split` e injetadas no
  braço via `cv_folds`.
- Nenhum braço constrói as próprias folds.
- Número de componentes latentes do PLS escolhido pela **regra de um
  erro-padrão**, não pelo argmin puro do erro de CV (Hastie, Tibshirani &
  Friedman, *The Elements of Statistical Learning*, 2ª ed., §7.10; mesma
  família do `selectNcomp(method="onesigma")` do pacote R `pls`, usado no
  artigo de referência). Por candidato, calculam-se o RMSE de cada fold, a
  média e o erro-padrão; escolhe-se o **menor** candidato cujo RMSE médio
  fica dentro de um erro-padrão do mínimo — o modelo mais simples ainda
  estatisticamente indistinguível do melhor. Implementada em
  `PLSArm._search`, com teste e verificação por mutação em
  `tests/test_pls.py`; adotada depois de a orientação apontar, em
  14/09/2026, que o seletor usava argmin puro. Foi essa correção que
  reverteu a escolha de pré-processamento (ver "Pré-processamento").
- **Adendo (28/10/2026) — o teto da busca. Decisão minha, ainda não vista
  pela orientação.** Os candidatos vão de 1 a `MAX_COMPONENTS`, recortado
  pelo posto do bloco de treino. O teto era 20 e não estava declarado em
  lugar nenhum além do código. No Mango ele limitava a escolha: com teto 20
  a regra escolhia exatamente 20 (RMSECV 1,034); com teto 40 escolhe 32
  (RMSECV 0,919). Passou a **40**, acima do maior H\* medido. O `PLSArm`
  agora avisa (`RuntimeWarning`) quando a escolha cai no teto, para o
  mesmo problema não passar calado em outro conjunto; o aviso tem teste,
  conferido por mutação. Consequência: o `n_fits` do PLS completo muda (no
  Tecator, 101 → 201), e as razões de custo medidas com o teto antigo
  precisam ser refeitas.

**As réplicas do Tecator na CV interna (medido em 10/11; leitura da
orientação em 12/11).** Com a partição fixa em cada `seed_split` 0–29 e as
réplicas espalhadas por folds diferentes, o RMSECV ficou mais otimista em
27 de 30 (mediana −0,066, cerca de 3%; p < 0,001), o H\* do PLS mudou em 15
de 30 (no pior caso, de 3 para 14) e o R² de teste não se moveu (p = 0,73;
ADR 009, adendo de 10/11). Duas declarações:
- **Achado:** no Tecator, a superfície de desempenho do PLS é plana em H em
  volta do ótimo, e por isso escolher outro H não custa R² de teste. Um
  seletor que vai de 3 para 14 componentes escolheu outro modelo; não
  sofreu só uma perturbação. Nada garante a mesma planura em outro
  conjunto.
- **Não medido:** o efeito desse mesmo erro interno nos braços que o usam
  para escolher bandas, onde o erro de seleção muda o que entra no modelo
  em vez de se diluir num hiperparâmetro.

O defeito corrompia a escolha do modelo e deixava o desempenho no teste
intacto, o modo de falha invisível a quem olha só R². Por isso a medida do
lado do teste (+0,001 no PLS, 05/11) não podia decidir a correção de 09/11.

**Parcialmente resolvido em código, com o ADR ainda `proposto`
([ADR 011](ADR/011-selecao-por-fold-observavel.md), 28/09/2026).**
`FittedArm` passou a expor `cv_selections` — as bandas escolhidas dentro
de cada fold —, e com isso a armadilha central do Estágio 2 virou
verificável: `assert_selection_is_fold_local`, em
`tests/test_selection_leakage.py`, falha se a seleção de um fold mudar
quando as linhas de validação daquele fold são perturbadas. O campo não
entra no `Result`: auditoria de fold é contrato, não métrica.

Ressalva de status, para esta subseção não ser lida como decidida: o
ADR 011 **não foi aprovado pela orientação** — o código está implementado
e testado, e a aprovação é pendente, como nos ADRs 008, 009, 010 e 012.
O cabeçalho "(decidido)" desta seção vale para as folds derivarem de
`seed_split`, que é o ADR 001, aceito.

**Em aberto**
- O caso grosseiro do achado do ADR 001 é detectado (um braço cujo
  `cv_selections` não tem o mesmo comprimento das folds injetadas), mas
  um braço que reconstrua folds equivalentes por conta própria continua
  indetectável, e `cv_selections` é autodeclarado como `n_fits` e
  `rmse_cv`.
- Braços sem seleção de variáveis (`pls_full`, `mlp_full`) devolvem
  `None` e ficam fora dessa auditoria, por não terem o que auditar.

---

## Pré-processamento (decidido com evidência, em vigor desde 28/09/2026)

- **SNV puro** é o pré-processamento do protocolo, e desde 28/09/2026 é o
  default de `evaluate()` — a troca prevista para o início do Estágio 2,
  aprovada pela orientação em 17/09/2026 ("Use SNV puro").
- Decidido: único para todos os braços — comparar braços sob
  pré-processamentos diferentes invalida o benchmark.
- Ajustado apenas em `X_train`, aplicado ao teste.
- `IdentityPreprocessor` continua no código como o nível "sem
  pré-processamento", inclusive para reproduzir números dos Estágios 0 e
  1; não é mais o comportamento padrão.

**Decisão da reunião de 01/09/2026.** Comparar SNV, derivada e a
combinação SNV→derivada empiricamente, e escolher com evidência — a
orientação observou que SNV costuma dar resultados melhores, mas a escolha
não é a priori. Isso mudou o Estágio 1 de "escolher um e registrar" para
"comparar e decidir com evidência".

**Primeira rodada (14/09/2026, seletor de componentes com argmin puro):
SNV→derivada vencia por margem pequena.** A comparação nessa configuração
dava SNV→derivada à frente por pouco, mas com significância no teste
pareado (R² 0,9699 vs. 0,9658, p≈0,01). Essa conclusão **se revelou
artefato** e foi revertida — ver abaixo.

**Causa raiz identificada (17/09/2026).** A vantagem do SNV→derivada não
era um efeito real do pré-processamento: era a instabilidade do argmin
puro na seleção do número de componentes do PLS. O teste pareado estava
aritmeticamente correto, mas comparava dois pré-processamentos **com o
número de componentes escolhido de forma ruidosa por cima** — não dois
pré-processamentos isolados. A derivada provavelmente estabilizava a
curva de RMSECV e, por tabela, a seleção de componentes; corrigido o
seletor (regra de um erro-padrão, ver "Validação cruzada interna"), o
efeito desaparece.

**Escolha final: SNV puro, com evidência empírica no Tecator, seletor de
componentes já com a regra de um erro-padrão** (PLSArm, `seed_split`
0–29, `seed_algo=0`; tabela completa em
`results/preprocessing_comparison_tecator.md`):

| pré-processador | R² média | R² dp | RMSEP média | RMSEP dp |
|---|---|---|---|---|
| **snv** | **0,9689** | **0,0068** | **2,1285** | **0,2782** |
| derivative | 0,9445 | 0,0139 | 2,8361 | 0,3874 |
| snv_derivative | 0,9680 | 0,0068 | 2,1629 | 0,3156 |

Com o seletor corrigido, SNV puro empata ou vence a combinação (ΔR² =
−0,0009, p=0,27 bicaudal no teste pareado; ΔRMSEP p=0,26) — não há
diferença a defender. A derivada sozinha fica nitidamente pior (0,9445),
sugerindo que não agrega informação neste conjunto. Repare também no
desvio-padrão do R² do SNV: caiu de 0,0125 (rodada com argmin puro) para
0,0068 — a regra de um erro-padrão cortou pela metade a variabilidade
entre partições. E, neste conjunto, sem custo: com o SNV, o RMSEP médio
também melhorou (2,2159 → 2,1285) e o R² médio subiu (0,9658 → 0,9689).
A regra troca, em princípio, um pouco de viés por menos variância; aqui
nem houve troca, sinal de que os componentes extras que o argmin escolhia
eram sobreajuste à curva de CV, não informação.

**Refeita com a partição agrupada do ADR 009 (21/09/2026).** A tabela
acima foi calculada com a partição anterior, que deixava réplicas da mesma
amostra caírem em treino e teste. Com a partição agrupada, mesmas
`seed_split` 0–29 (tabela completa em
`results/preprocessing_comparison_tecator.md`):

| pré-processador | R² média | R² dp | RMSEP média | RMSEP dp |
|---|---|---|---|---|
| snv | 0,9686 | 0,0071 | 2,1267 | 0,2861 |
| derivative | 0,9463 | 0,0145 | 2,7676 | 0,3844 |
| snv_derivative | 0,9688 | 0,0076 | 2,1208 | 0,3166 |

O empate continua, agora com a combinação ligeiramente à frente (ΔR² =
+0,0003, p=0,76; ΔRMSEP p=0,83), e a derivada sozinha continua nitidamente
pior. A decisão não muda: sem diferença a defender, a parcimônia decide
por SNV puro.

**Refeita com a regra de réplicas de 09/11/2026 (ADR 009).** A partição
agrupada deixava 20 dos 22 pares de espectros idênticos do Tecator em
grupos diferentes. Com a regra corrigida (180 grupos em vez de 208), as
mesmas `seed_split` 0–29 dão (`results/preprocessing_comparison_tecator.md`):

| pré-processador | R² média | R² dp | RMSEP média | RMSEP dp |
|---|---|---|---|---|
| snv | 0,9664 | 0,0083 | 2,1918 | 0,3053 |
| derivative | 0,9393 | 0,0173 | 2,9339 | 0,4159 |
| snv_derivative | 0,9660 | 0,0058 | 2,2147 | 0,2517 |

O empate continua, agora com o SNV ligeiramente à frente: ΔR²
(SNV→derivada − SNV) = −0,0004, p=0,64 no teste t pareado; ΔRMSEP
+0,023, p=0,46. A derivada sozinha continua nitidamente pior, e a
decisão pelo SNV puro não muda.

**O sinal do efeito (frase da orientação, 12/11).** O sinal do ΔR² entre SNV
e SNV→derivada já inverteu três vezes entre configurações de partição: a
combinação à frente com o argmin, a combinação à frente com o ADR 009, e
o SNV à frente com a regra de réplicas de 09/11. Um efeito cujo sinal
depende da partição é a melhor evidência possível de que não existe. É
isso, mais que qualquer p, que sustenta a escolha do SNV.
- **O teste:** o p da tabela anterior não saía de nenhum script; o teste
  t pareado reproduz os dois valores (0,76 e 0,83) com o arquivo antigo,
  e foi o usado aqui.
- **O teto de componentes:** esta rodada já usa o teto de 40 do PLS
  (adendo de 28/10). Com teto 20 e a regra nova, o SNV dá o mesmo 0,9664
  e o SNV→derivada, 0,9661. A mudança em relação à tabela anterior vem
  da regra de réplicas, e não do teto.

**Decisão pré-registrada, não descoberta a partir dos resultados.** A
escolha original, SNV→derivada, foi aprovada pela orientação em
14/09/2026; em 17/09/2026 ela foi **revertida** para SNV puro, depois da
correção do seletor de componentes (motivo acima). Tanto a escolha
original quanto a reversão foram registradas **antes** de a grade final
do Estágio 5 rodar, e a evidência de ambas vem exclusivamente das
`seed_split` 0–29 — a faixa exploratória reservada a decisões
metodológicas (ver "Faixas de seed_split"), disjunta das `seed_split` ≥
100 da grade final. Ou seja: o pré-processamento não é conclusão extraída
dos resultados da grade, e nenhuma partição usada nesta decisão reaparece
na avaliação final.

**Não é escolha livre — é parcimônia.** Com ΔR² = −0,0009 e p=0,27 não há
diferença a defender, e nesse caso a parcimônia decide: um passo a menos
no pré-processamento é um fator a menos que um revisor pode questionar.

**Escopo da evidência: decisão de protocolo para os 4 conjuntos, não
resultado por conjunto.** A comparação acima é SÓ do Tecator (NIR). Fixar
SNV a priori para os quatro conjuntos é a opção defensável — mas é
**decisão de protocolo**, não resultado medido nos outros três. Ressalva
registrada pela orientação: o Raman do bioprocess tem características
diferentes do NIR, onde SNV pode não ser a escolha óbvia — a validade da
escolha nesse conjunto segue não medida. A troca de `IdentityPreprocessor`
por `SNVPreprocessor()` como default de `evaluate()` foi feita em
28/09/2026, no início do Estágio 2, como estava previsto.

**O que mudou de número com a troca.** Nada nos resultados versionados. O
piso de ruído e a sonda de vazamento versionada usam o `MeanArm`, que
ignora X por completo, então SNV não altera métrica nenhuma neles
(conferido: `results/permuted_y_tecator.csv` fica idêntico fora do
`wall_time`). A comparação de pré-processamento injeta o candidato
explicitamente e também não depende do default. A sonda com PLS, que usa
X de verdade, muda: R² médio de −0,0474 para −0,0265 nas `seed_split`
0–29, com dp de 0,0849 para 0,1254. O invariante do teste (R² médio ≤ 0)
continua valendo, com margem menor — registrado no docstring de
`test_permuted_y_wrapping_pls_has_no_skill_on_average`.

**Pendência aberta pela troca.** O modo "protocolo da literatura"
(`validation.py`) NÃO aplica SNV: ele reproduz o desenho do artigo, que
usa só Z-score. Isso é deliberado — o portão compara contra os números
publicados, não contra o protocolo deste trabalho —, mas significa que os
dois modos passaram a diferir também no pré-processamento, e não só na
partição. A consequência para o portão do Estágio 2 é que uma diferença
de RMSEP contra a literatura não pode ser atribuída ao pré-processamento
sem essa ressalva.

**Restrição a registrar.** Com o ajuste na posição atual (antes das folds
da CV interna), só pré-processadores por amostra são seguros. SNV é linha
a linha e não vaza; centragem e autoscaling são entre-amostras e
vazariam para a CV interna se aplicados nessa posição.

**Limitação declarada (plausibilidade química no Tecator).** Gordura e
água são espectralmente quase indistinguíveis no Tecator (correlação
−0,988, ver [ADR 004](ADR/004-proveniencia-do-tecator.md)), então
qualquer "verdade química" para avaliar bandas selecionadas é ambígua
nesse conjunto. Não afeta o Jaccard entre partições (comparação interna),
mas enfraquece a leitura química das bandas — declarado como limitação
desde já.

---

## Métricas (decidido, [ADR 003](ADR/003-result-sem-campo-rmse.md))

- `rmsep` — erro no teste externo, unidades originais.
- `rmse_cv` — erro da CV interna, propriedade do braço
  ([ADR 002](ADR/002-rmse-cv-e-propriedade-de-fittedarm.md)).
- `r2` — no teste externo.
- O campo `rmse` do contrato do pipeline foi omitido por redundância com
  `rmsep`.

---

## Cardinalidade pareada `k` (fixada pelo piloto em 01/12/2026, [ADR 018](ADR/018-camada-de-selecao.md))

O Jaccard compara a seleção de bandas de dois braços com o mesmo tamanho:
os braços que dão um escore por banda (VIP e redes com porta) entram com as
`k` bandas de maior escore. A regra foi decidida antes do valor (ADR 018,
resposta da orientação de 25/11):

- **Regra (`paired_k`):** a média, arredondada com 0,5 para cima, do
  número de bandas retidas pelo iPLS, pelo VIP, pelo GA-PLS e pelo CARS
  `protocolo`, juntando todas as execuções das `seed_split` 0–29 do
  conjunto. O CARS `fiel` fica de fora.
- **Por que do piloto:** o tamanho da seleção é parâmetro de método, não
  resultado. A faixa 0–29 existe para fixar parâmetros assim, e tirar o `k`
  da grade faria a métrica depender dos dados que ela mede.
- **Fonte:** o piloto refeito com o código final dos clássicos (banda 663
  fora, iPLS com `scale = TRUE` e desempate por menos bandas, grade nova do
  VIP): `results/bracos_tecator_30_particoes_01_12.csv`,
  `results/bracos_gasoline_30_particoes_01_12.csv` e
  `results/bracos_mango_30_particoes_30_11.csv`, coluna `n_bandas`
  (120 execuções em cada: 4 braços × 30 partições).
- **Faixa de sensibilidade (`k_grid`):** fatores 0,5, 0,75, 1, 1,25 e 1,5
  de `k`, arredondados e recortados a [1, p]. O critério do pipeline é
  reportado de todo modo: as conclusões se mantêm na faixa, ou a falha é
  resultado.

| Conjunto | Média de bandas | `k` | p | Faixa de `k` |
|---|---|---|---|---|
| Tecator | 13,59 | **14** | 100 | 7, 11, 14, 18, 21 |
| Gasoline | 60,92 | **61** | 401 | 31, 46, 61, 76, 92 |
| Mango | 137,42 | **137** | 281 | 69, 103, 137, 171, 206 |
| Bioprocess | — | **pendente** | 1.869 | — |

- **Bioprocess:** o `k` sai quando o piloto refeito estiver completo
  (os braços baratos completaram as 30 partições em 02/12; falta o iPLS
  nas 30, cerca de 22 h), e é
  escrito aqui antes da grade. O protocolo vai para congelamento com ele
  pendente (decisão de 02/12/2026): o que se congela é a regra, e o valor
  sai dela pela mesma função (`paired_k`), sem escolha. Não dá para
  adiantar um número: o iPLS, que no piloto antigo retinha cerca de 800
  das 1.870 bandas (mais que os outros três somados), mudou de regra em
  30/11 e ainda não rodou no piloto novo.
- **Ressalva, decisão em aberto 16:** os tamanhos são os do modelo de
  100% das linhas (o que o CSV grava). Se a orientação decidir que a
  seleção do Jaccard sai do modelo das 4 folds, o `k` é recalculado com
  esses tamanhos, pela mesma regra.
- **Os tamanhos explícitos não são `k`:** o iPLS, o GA-PLS e o CARS entram
  no Jaccard com o tamanho que escolheram, sempre ao lado do Jaccard do
  acaso casado em tamanho (`expected_jaccard`, ADR 019).

---

## Orçamento (decidido, com limitação)

- `n_fits` contado por `Budget`, incrementado pelo próprio braço.
- `wall_time` medido em `evaluate`, cobrindo `fit` + `predict`.

**Limitação conhecida.** `n_fits` é autodeclarado, não verificável de
fora — um braço que reporte errado não é detectável pelo protocolo.

**O custo é resultado (orientação, 30/10/2026).** O `n_fits` e o
`wall_time` de cada braço entram no trabalho como resultado, na figura de
custo computacional por braço do pipeline (escala log), e não só como
obstáculo. Nenhuma redução de sementes ou partições é feita em silêncio.
Qualquer corte, por custo ou por outro motivo, entra declarado, com o
motivo, antes de rodar.

**Escolha na borda da grade é reportada (orientação, 16/11/2026;
implementado em 17/11).** Todo hiperparâmetro escolhido de uma grade
declarada registra em `hyperparams` se a escolha caiu num extremo da grade
(`*_edge`: "inferior", "superior" ou nada) e avisa (`GridEdgeWarning`): o
limiar do VIP, o `int_num` do iPLS, a (população, gerações) do GA-PLS, o
número de componentes do PLS (só a borda de cima: abaixo de 1 não há
modelo) e a receita das redes (orçamento de épocas e taxa). O resumo por
conjunto e braço é `tcc.metrics.edge_summary`, e entra no relatório da
grade. O CARS não escolhe nada de grade declarada.

---

## Piso de ruído de partição (medido nos 4 conjuntos)

Baseline da média (`MeanArm`), 100 `seed_split` por conjunto, com a
partição agrupada do ADR 009 (Mango e bioprocess regenerados em
21/09/2026; Tecator de novo em 10/11/2026, com a regra de réplicas de
09/11; Gasoline em 14/09/2026, que não tem réplicas e por isso não muda;
tabelas completas em `results/mean_baseline_<dataset>.md`):

| conjunto | RMSEP média ± dp | dispersão relativa | R² dp | n_test |
|---|---|---|---|---|
| gasoline | 1,4772 ± 0,1750 | ~11,8% | 0,1466 | 15 |
| tecator | 12,6753 ± 1,1288 | ~8,9% | 0,0517 | 54–57 |
| mango | 2,4585 ± 0,0393 | ~1,60% | 0,0023 | 2.923–2.928 |
| bioprocess | 6,2422 ± 0,0782 | ~1,25% | 0,0030 | 1.618–1.620 |

- Nenhum efeito da decomposição menor que o piso do respectivo conjunto é
  interpretável.
- **O Tecator antes de 09/11:** com a regra antiga (208 grupos), o piso
  era 12,6382 ± 0,9755 (~7,7%, R² dp 0,0409, n_test 54–55). Com grupos
  de até 4 amostras, o tamanho do teste passa a variar de 54 a 57 (81 das
  100 partições com 54), e o piso sobe para ~8,9%.
- Propriedade verificada por teste automatizado
  (`test_mean_arm_r2_offset_matches_theory`): a média do R² do MeanArm é
  ≈ −1/n_ef em cada conjunto, com n_ef o tamanho efetivo de Kish do teste
  (ADR 009) — nunca 0,000, que indicaria vazamento na métrica (diagnóstico
  da orientação de 27/08).

---

## Margem de equivalência δ (regras fixadas antes do Estágio 7)

- **δ é declarado por conjunto, não como valor único global.** A dispersão
  relativa do piso de ruído varia cerca de 9,5× entre conjuntos
  (bioprocess ~1,25% e mango ~1,60% contra gasoline ~11,8%); um δ global seria
  frouxo demais nos conjuntos grandes e apertado demais nos pequenos.
- **O piso de ruído medido é um LIMITE INFERIOR empírico para δ.** δ abaixo
  do desvio-padrão do RMSEP do MeanArm entre partições seria
  indistinguível de ruído. *(Até 02/12/2026 esta linha dizia também "não o
  próprio δ" e que o δ final consideraria o custo/benefício prático, "que
  diferença importaria a um analista?". A decisão abaixo substitui isso.)*
- **O valor do δ (decidido em 02/12/2026, antes da grade final): δ = o
  próprio piso de cada conjunto.**

  | conjunto | δ principal (RMSEP relativo ao `MeanArm`) | δ secundário (R²) |
  |---|---|---|
  | gasoline | 0,1185 (~11,8%) | 0,1466 |
  | tecator | 0,0891 (~8,9%) | 0,0517 |
  | mango | 0,0160 (~1,60%) | 0,0023 |
  | bioprocess | 0,0125 (~1,25%) | 0,0030 |

  *(δ principal = desvio-padrão ÷ média do RMSEP do `MeanArm` nas 100
  partições, da tabela "Piso de ruído de partição"; δ secundário = o
  desvio-padrão do R² do `MeanArm` na mesma tabela.)*

  Por que o piso, e não um valor acima dele:
  1. É o menor δ que a regra acima permite.
  2. É o lado conservador contra a tese deste trabalho. A tese é
     deflacionária: equivalência entre braços é o que ela espera achar, e
     quanto maior o δ, mais fácil declarar equivalência. O menor δ possível
     é o que não pode ser lido como escolhido a favor da conclusão.
  3. Não acrescenta número livre. Um δ acima do piso (um múltiplo dele, ou
     uma porcentagem de relevância prática) precisaria de uma justificativa
     de relevância para o analista, e não há medida nem fonte lida para
     isso neste trabalho.
  4. Os valores já estavam medidos (100 partições do `MeanArm`) e não
     dependem de nenhum resultado de braço, do piloto ou da grade.

  O custo está declarado na nota de poder discriminante, abaixo: no Tecator
  e no Gasoline o piso é largo, e a equivalência ali diz pouco. A decisão é
  do Rodrigo e vai à orientação para confirmação, com o protocolo para
  congelamento (pergunta 19).
- **Limitação declarada desde já (Estágio 7).** Gasoline tem n=60
  (n_test=15 com o `test_size` atual) — amostra pequena demais para
  sustentar um teste de equivalência (TOST) com poder estatístico útil.
  Registrado como limitação conhecida agora, para não ser descoberto só
  no Estágio 7.
- **O limite inferior do Tecator foi redeclarado em 12/11/2026,** antes da
  grade: com a regra de réplicas de 09/11, o piso passou de ~7,7% para
  ~8,9% do RMSEP, cerca de 15% acima.
- **Poder discriminante, como propriedade do desenho (declarado em
  12/11/2026, antes da grade).** No Tecator, o piso de partição de ~8,9% do
  RMSEP fica acima das diferenças entre braços: no piloto, convertidas em
  RMSEP, elas foram de cerca de −1,6% (iPLS) a +3,0% (CARS `fiel`), na
  conta da orientação. Qualquer δ honesto nesse conjunto
  tende a declarar os braços equivalentes, não porque sejam iguais, mas
  porque o conjunto não tem resolução para separá-los. Somado à limitação
  do Gasoline (n = 60, piso ~11,8%), **o poder de distinguir os braços
  deste trabalho está no Mango e no bioprocess** (pisos de ~1,60% e
  ~1,25%). Equivalência declarada no Tecator e no Gasoline deve ser lida
  com essa ressalva.
- **A métrica do δ (orientação, 25/11/2026; ADR 020).**
  - **Principal: RMSEP relativo.** O RMSEP de cada braço dividido pelo RMSEP
    médio do `MeanArm` daquele conjunto, na rodada de 100 partições (tabela
    "Piso de ruído de partição": Gasoline 1,4772, Tecator 12,6753, Mango
    2,4585, bioprocess 6,2422). É uma constante por conjunto, então os termos
    da decomposição continuam exatamente aditivos. O δ é declarado nessas
    unidades, que são as mesmas do piso de ruído (~11,8%, ~8,9%, ~1,60% e
    ~1,25%), sem conversão. O piso continua sendo o limite inferior do δ.
  - **Secundário, pré-declarado: o mesmo TOST em R²,** com o δ tirado do
    desvio-padrão do R² do `MeanArm` na mesma tabela (Gasoline 0,1466, Tecator
    0,0517, Mango 0,0023, bioprocess 0,0030). Os dois são reportados, dizendo
    se concordam. Dois δ declarados tiram o peso da escolha de métrica.
  - O piso do bioprocess foi medido com a banda 663 presente; não muda com a
    retirada dela (adendo de 25/11 ao ADR 007), porque o `MeanArm` ignora X.
- **O teste (orientação, 25/11/2026; ADR 020).** TOST por teste t sobre as
  diferenças pareadas, como principal; bootstrap percentil ao lado; as células
  de cauda pesada sinalizadas (dois colapsos em 30 partições dominam uma
  média: ADR 016). α = 0,05.

---

## Faixas de seed_split (regra do protocolo, fixada a priori)

Vazamento em nível de protocolo: reutilizar na grade final as mesmas
partições de teste que decidiram uma escolha metodológica contamina a
avaliação — não é vazamento de dados, é reuso de partição entre decisão e
avaliação. Fixação a priori, por ser mais simples e defensível:

- `seed_split` **0–29**: reservadas exclusivamente para decisões
  exploratórias/metodológicas (a comparação SNV vs. SNV→derivada no
  Tecator já usou essa faixa).
- Grade final do Estágio 5: `seed_split` **≥ 100** (faixa disjunta).
  Nenhuma semente usada numa decisão de pré-processamento, seleção de
  features etc. pode reaparecer na avaliação final.
- **Os braços clássicos rodados em 0–29 são piloto** (Tecator, Gasoline e
  Mango, 10 a 12/11/2026; ADRs 012 a 016): nenhum desses números entra no
  texto como resultado, e nada deste protocolo muda com base neles. Os
  cinco Wilcoxon contra o PLS completo são piloto e por isso não levam
  correção de multiplicidade; "não se distingue do PLS" no Wilcoxon não é
  equivalência, que é o TOST com δ, na grade.
- Regra documental por ora: nenhum default de semente muda em
  `protocol.py`; o executor da grade (Estágio 5) a implementa quando
  existir.

---

## Protocolo da literatura (decidido, [ADR 005](ADR/005-dois-modos-de-protocolo.md), implementado)

- Segundo modo de avaliação, exclusivo do portão de validação contra
  valores publicados (Estágio 2) — nunca entra na grade nem na
  decomposição.
- Divisão fixa 172/43 no Tecator, uniforme para todos os braços validados
  contra a literatura, independente do split de cada artigo original.
- Arquitetura aprovada em 01/09: função separada em `src/tcc/validation.py`
  (`evaluate_against_literature`), tipo de retorno distinto do `Result`
  (`LiteratureResult`), núcleo compartilhado com `evaluate()` via
  `protocol._fit_and_score`. Implementada; `scripts/validate_against_paper.py`
  segue em uso como script de checagem pontual, não mais como substituto.

---

## Hipóteses e braços: ajustes depois do parecer de 01/10/2026 (respondido em 12/11/2026)

**Status: proposto em 01–04/11, respondido pela orientação em 12/11/2026
(pergunta 14).** Nas palavras dela: a porta isenta no B3 e no B5, "aceita";
sobre o B2' e a extensão da reinterpretação à H6, "eu confirmo também".
*(Até 02/12 esta linha dizia "Nada aqui foi aprovado pela orientação",
que deixou de valer em 12/11.)* É a
transcrição, para o protocolo, das três consequências de desenho do parecer
de 01/10, com as escolhas que o parecer deixa em aberto declaradas como
proposta. Precisa estar fixado antes da grade, como o próprio parecer exige.

**Por quê.** As verificações de 29–30/09 mostraram que a porta do PGSG fica
imóvel no topo por construção: a cadeia min-max → `clip` → logit põe a
banda campeã 11,5 logits à frente da segunda, e o treino declarado move um
logit no máximo de 1,45 a 1,92 (Tecator, 10 sementes,
`results/verificacao_3b_secao_5_2.md`). **Correção (04/11):** esse
deslocamento é, na maior parte, encolhimento dos logits pelo decaimento de
peso do `train_light.py`, que incide também sobre a porta. Com a porta
isenta de L2, o maior deslocamento cai para cerca de 0,3 (medido pela
orientação em 30/10 e repetido aqui; mesmo relatório, seção "O mecanismo").
O topo é ainda mais imóvel do que o número anterior sugeria. No Gasoline
(medido em 05/11), o encolhimento é só cerca de metade: o maior
deslocamento cai de 1,34 para 0,66 com a porta isenta, e o topo continua
imóvel (distância de 12,2). O parecer conclui que o termo
"aprendizado da porta" pode ser nulo por construção, e que a tarefa do
trabalho passa a ser medir isso com rigor.

**Terminologia (04/11, a pedido da orientação em 30/10).** Neste protocolo,
"saturação" quer dizer só o efeito do `clip` sobre o prior: o máximo do
prior, que vale 1 pela normalização min-max, vira logit 16,12. Isso põe a
banda campeã 11,5 logits à frente da segunda e concentra a porta inicial
numa banda só. **Não quer dizer gradiente atenuado.** No softmax com
temperatura, a derivada no topo, `g(1 − g)/τ`, vale cerca de 0,034 (g =
0,215, τ = 5), mais que numa banda típica. Gradiente atenuado por
`s(1 − s)` é a história da porta sigmoide, de outro modelo. O que trava o
topo é a distância de 11,5 logits contra o passo do Adam. "Saturação
removida", abaixo, quer dizer essa distância desfeita.

**As hipóteses pré-registradas H1–H7 da proposta** (`docs/fontes/tcc_rodrigo.pdf`,
Seção 5) ficam como estão. O ajuste é este:

- **H8 (nova; ajustada em 04/11, a pedido da orientação em 30/10).**
  Δ_aprendizado = R²(B4-limpo) − R²(B2) é estatisticamente equivalente a
  zero pela margem δ declarada, por TOST, como H2–H4. Mesma direção
  deflacionária de H1–H4. A proposta não tinha hipótese para esse termo: o
  H4 é outro, a porta contra a melhor seleção clássica.

  **O Δ não identifica o mecanismo.** Há três caminhos para Δ ≈ 0
  ([ADR 013](ADR/013-ancora-do-portao-do-estagio-2.md), seção "O que o Δ
  mede"):
  - **(a)** a porta não anda o bastante: o topo está a 11,5 logits da
    segunda banda, contra o passo do Adam;
  - **(b)** a porta anda e o MLP absorve, porque a porta é uma reescala das
    colunas da primeira camada;
  - **(c)** o que se move é encolhimento L2 dos logits em direção ao
    uniforme, que não é aprendizado nem trava.

  A H8 é reportada sempre com as medidas que separam os três, todas no
  B4-limpo:
  - o deslocamento θ_final − θ_inicial por banda (maior e mediana do valor
    absoluto), e a correlação desse vetor entre sementes;
  - a fração de bandas cujo |θ| diminuiu;
  - a correlação entre o deslocamento e −θ_inicial.
- **H5 e H6, reinterpretadas, não retiradas.** Com o topo imóvel, Jaccard
  alto da porta é, nas palavras do parecer, "o esperado de modelos que
  partem da mesma inicialização", e **não é, sozinho, evidência de seleção
  robusta** ("a métrica continua válida; o que muda é o que ela permite
  concluir"). Uma ressalva de medida: entre folds a inicialização é de fato
  a mesma (o prior é calculado uma vez sobre o treino); entre partições o
  prior é recalculado em cada treino, e o quanto ele varia de uma partição
  para outra ainda não foi medido — é a primeira coisa a medir no piloto.
  **Adendo de 16/11/2026: medido, e fechado pela orientação.** Jaccard do
  top-10 do prior entre pares de partições com mediana de 0,67 a 1,00,
  de 12 a mais de 300 vezes o acaso, e correlação acima de 0,95 (DIARIO de
  12/11, "Quanto o prior muda entre partições"). **Por isso a H5 é lida
  contra três referências** (orientação, 16/11): o Jaccard do prior, que é
  a linha de base pré-declarada; o da porta; e o do B3, o piso sem prior.
  Não contra o acaso: comparar a porta contra o acaso é o erro que esta
  reinterpretação corrige.
  O mesmo raciocínio vale para a H6: a vantagem do B4 sobre o B3 em
  reprodutibilidade pode vir da saturação do prior, e não de aprendizado. A
  leitura de H5 e H6 passa a exigir a comparação com o B5, abaixo: só a
  reprodutibilidade que sobrevive com a saturação removida conta a favor da
  porta. O parecer cita só a H5; a extensão à H6 é inferência deste
  trabalho, a confirmar com a orientação.

**Os braços neurais, com o desdobramento do B4** ([ADR 013](ADR/013-ancora-do-portao-do-estagio-2.md),
seções "O braço B4" e "O que o Δ mede", aceito em 04/11):

| braço | ponderação | porta treinável | inicialização da porta |
|---|:---:|:---:|---|
| B1 | não | — | — |
| B2 | sim | não | **a porta inicial do PGSG**, `softmax(logit(clip(s))/τ)` — não o prior bruto |
| B3 | sim | sim | uniforme |
| B4-fiel | sim | sim | a porta inicial do PGSG, treino com o protocolo declarado, **com** decaimento de peso na porta, como no `train_light.py` |
| B4-limpo | sim | sim | a porta inicial do PGSG, treino com o protocolo declarado, porta **isenta** de decaimento |
| **B5 (novo)** | sim | sim | **porta inicial corrigida**, sem a saturação |
| **B2' (novo, proposta deste trabalho)** | sim | não | a mesma porta corrigida do B5, congelada |

O B2 é a "porta na inicialização" do parecer, e o B4 é o "PGSG treinado".
"Protocolo declarado" quer dizer os hiperparâmetros do artigo (lr 0,01,
200 épocas, paciência 30, KL 0,001), com a parada antecipada observando uma
fold de validação interna — nunca o teste, como o `train_light.py` do
artigo faz. Vale para B2, B3, B4, B5 e B2', com o mesmo orçamento.
"Mesmo orçamento" quer dizer a mesma regra de parada, e não o mesmo número
de épocas: com menos parâmetros no otimizador, os braços congelados podem
parar em outra época (ADR 013).

**Os modelos entregues: todos nas mesmas linhas (orientação, 25/11/2026;
implementado em 26 e 27/11; ADR 017).** Cada braço de rede treina **uma
vez**: ajusta nas linhas das 4 folds internas que não são a de parada, para
pela fold de parada e fica com a melhor época. É o modelo entregue: as
predições, a porta, o `d` e o `rmse_cv` saem dele; `n_fits` = 1 por treino.
Cada braço clássico entrega **dois** modelos: o ajustado nas mesmas 4 folds
que as redes usam, com a seleção que a busca fez nessas linhas para o
hiperparâmetro escolhido (a da fold 0), e o de 100% do treino, reportado ao
lado. A decomposição e os Δ usam o modelo das 4 folds de todos os braços:
todo modelo comparado viu as mesmas linhas, e todo Δ é exato. A diferença
entre os dois modelos clássicos mede o que os 20% retidos custam.

*Histórico:* entre 16/11 e 25/11 o desenho era o contrário, um **reajuste**
da rede em todas as linhas do treino com o número de épocas da parada
(implementado em 17/11). Medido, ele piorava a rede em todos os conjuntos e
receitas, porque o orçamento de épocas transfere entre 80% e 100% das
linhas, mas o estado de convergência não; a orientação o retirou em 25/11,
em definitivo, e a opção da época de menor erro de treino também.

*Qual seleção vai no modelo das 4 folds:* a das próprias 4 folds (opção
(b)), e não as bandas do modelo de 100% com o PLS reajustado (opção (a)).
Medido em 26/11, as duas custam o mesmo e dão R² a até 0,007 uma da outra,
sem direção (ADR 017); fica a (b), em que nenhuma banda viu a fold de
parada, como nas redes. Decisão de 27/11, **a confirmar com a orientação**,
junto com de qual dos dois modelos sai a seleção do Jaccard e do `k` (por
ora, do de 100%).

**Decaimento de peso e os dois B4 (proposta de 04/11, a partir da mensagem
da orientação de 30/10).** O `train_light.py` aplica `weight_decay=1e-4` a
todos os parâmetros, inclusive aos logits da porta. Na porta, isso puxa os
logits para zero, isto é, a porta para o uniforme. Medido no Tecator, isso
é a maior parte do movimento da porta no treino do artigo
(`results/verificacao_3b_secao_5_2.md`, seção "O mecanismo"). Isentar a
porta não custou desempenho: R² de teste 0,913 e 0,941, contra 0,922 e
0,922 com o decaimento em tudo, mediana de 10 sementes, água e gordura.

Como o B2 congelado não sofre esse encolhimento, um B4 com decaimento na
porta mistura o encolhimento no Δ. São duas perguntas, e o protocolo tem os
dois braços, como a orientação sugeriu:

- **B4-fiel**: decaimento 1e-4 em todos os parâmetros, como no artigo. Serve
  para comparar contra o artigo (o critério "B4 reproduz o braço de
  referência" e a âncora do ADR 013). O Δ calculado com ele inclui o
  encolhimento, e isso é declarado sempre que ele aparece.
- **B4-limpo**: decaimento 1e-4 só no MLP, com a porta isenta. É o braço da
  H8, e o Δ calculado com ele mede o gradiente na porta sem o encolhimento.

Onde este protocolo diz só "B4" (H6, `R²(B5) − R²(B4)`), vale o
B4-limpo, salvo na comparação contra o artigo, que usa o B4-fiel.

**"Fiel" não quer dizer "fiel ao artigo em tudo"** (orientação, 16/11/2026).
Dentro deste protocolo, o B4-fiel difere do B4-limpo **só** pelo L2 na
porta, e é só para isso que ele existe: usa a mesma fold de parada interna
e a mesma melhor época dos outros braços. A reprodução fiel do artigo vive
no modo da literatura (paciência no teste, última época), que é onde está a
do critério 2 do Estágio 3.

O MLP tem decaimento 1e-4 em todos os braços. **Em aberto:** a mesma
questão vale para os outros braços de porta treinável. No B5 e no B3, o
decaimento na porta também puxa para o uniforme, e no B3 isso é puxar de
volta para a própria inicialização. A proposta é que eles usem a porta
isenta, como o B4-limpo, porque é o B4-limpo que eles acompanham nas
comparações. Fica a confirmar com a orientação, perguntada em 29/10 para o
B5 e o B2', sem resposta ainda.

**Respondido em 12/11/2026: B3 e B5 com a porta isenta.** A orientação
concorda, com um motivo de desenho, mais forte que "acompanham o B4-limpo":
- **O L2 na porta é um regularizador duplicado e não declarado.** O
  regularizador declarado da porta é o termo KL, com λ, que a ancora no
  prior. O `weight_decay` nos logits é um segundo regularizador, que puxa
  para o uniforme, na direção contrária. Isentar a porta não retira
  regularização: retira a duplicada e fica com a declarada.
- **O L2 nem é a mesma coisa entre braços:** no B4 ele briga com o KL; no
  B3, cuja porta começa uniforme, vira penalidade sobre afastar-se do
  uniforme, exatamente o que o B3 existe para medir.

Duas explicitações, que não são mudança:
- **No B3 o KL não é inerte** (ao contrário do B2) e ancora no uniforme,
  onde a porta começa: o B3 é "porta ancorada no uniforme", com o λ do
  protocolo, e não "porta livre". Porta livre exigiria λ = 0, outro braço,
  que não entra agora.
- **Em cada braço de porta treinável, reportar se isentar a porta custou
  desempenho.**
O B5 é o braço que o parecer pede para "medir se a porta aprende alguma
coisa quando o mecanismo de saturação é removido".

O **B2'** não está no parecer: é acréscimo deste trabalho, pela regra do
Estágio 3 de que dois braços comparados diferem numa característica só.
Sem ele, B5 − B2 mistura duas mudanças, a correção da porta e o gradiente.
Com ele, `Δ_aprendizado,corrigido = R²(B5) − R²(B2')` isola o gradiente com
a saturação removida, e `R²(B5) − R²(B4)` mede o efeito da correção em si.
Fica proposto, a confirmar com a orientação (pergunta 14).

**A correção do B5 (proposta).** O parecer oferece três: escalar os logits,
não recortar no extremo, ou usar a temperatura. Proposta deste trabalho:
**escalar os logits iniciais** por um fator `c < 1`, porque ataca a causa
direta — a distância entre o 1º e o 2º logit, 11,5, contra os ~2 que o
treino alcança. Critério proposto para `c`: a distância inicial entre os dois
primeiros logits fica na ordem do deslocamento medido do treino declarado.
O valor de `c` é fixado antes da grade, no conjunto de exploração
(`seed_split` 0–29), nunca olhando o desempenho no teste. Escolha e valor
vão à orientação (pergunta 14).

**Atenção (04/11): esse critério foi escrito sobre o deslocamento com
decaimento na porta.** Os "~2 que o treino alcança" são, na maior parte,
encolhimento L2. Com a porta isenta, o maior deslocamento é de cerca de
0,3. Com o critério como está escrito, `c` sai de um número que muda cerca de
seis vezes conforme o decaimento na porta (Tecator; no Gasoline, cerca de
duas vezes, de 1,34 para 0,66, medido em 05/11). O critério precisa dizer em qual
dos dois deslocamentos se baseia, de forma coerente com a escolha do
decaimento para o B5 (em aberto, acima). Fica para a pergunta 14.

**Resposta da orientação sobre o `c` (12/11/2026).** O critério se baseia no
deslocamento **com a porta isenta**, por conjunto. A orientação rodou uma
varredura de `c` (`verify_b5_logit_scale.py`; Tecator e Gasoline, 10
sementes, receita do artigo, porta isenta) e mediu duas coisas:
- **O critério não é circular:** o maior deslocamento quase não depende de
  `c` (0,25 a 0,36 no Tecator, 0,46 a 0,59 no Gasoline), porque o passo do
  Adam é normalizado. Dá para fixar `c` pela medida em `c` = 1: cerca de
  0,026 no Tecator e 0,04 a 0,05 no Gasoline.
- **O critério é necessário, não suficiente:** com o topo alcançável, a
  banda do topo não trocou em nenhuma semente, em nenhum `c` > 0, e o Δ
  continuou nulo. E no `c` que torna o topo alcançável, a massa da porta
  no topo fica quase uniforme: ou a porta carrega o prior como
  distribuição, ou o topo é móvel, não as duas.

**Decisão da orientação: `c` vira um eixo varrido, com grade declarada.**
O B5 vira uma família B5(c), com `c` = 1 recuperando o B4-limpo e `c` → 0
tendendo ao B3. Restrições de pré-registro:
- a grade de `c` é declarada antes de rodar (declarada abaixo, em 12/11);
- **um** valor por conjunto é o do TOST: o do critério com a porta isenta;
  o resto da curva é contexto, não escolha a posteriori.

**Comparar no mesmo `c` é limpo; entre valores de `c`, com ressalva**
(orientação, 16/11/2026, com o motivo medido por ela). O B5(c) e o B2'(c)
partem da mesma porta inicial e enfrentam o mesmo começo de treino, então
todo Δ e o TOST, que comparam braços no mesmo `c`, estão a salvo. O nível
da curva entre valores de `c`, e o B4 contra o B3, não estão, por dois
motivos:
- **a parada pode interagir com a concentração da porta, mas a interação não
  é geral.** No Tecator e no Gasoline (`scripts/orientacao/verify_plateau_vs_gate.py`,
  10 sementes, uma partição, com o desenho deste protocolo), o platô das
  épocas 1 a 20 aparece em todo `c`, inclusive em `c` = 0: é propriedade da
  receita, não da porta. Ali, a melhor época cai dentro da janela da
  paciência em 0 de 10 sementes com `c` = 1 e em 10 a 50% delas com
  `c` < 1, e no Tecator o ajuste de treino piora quando a porta achata (R² de
  treino 0,918 em `c` = 1, de 0,41 a 0,85 abaixo), sem mecanismo isolado.
  **Corrigido em 25/11/2026, a pedido da orientação:** no Mango, sob este
  protocolo e com a receita do artigo, com 30 partições × 9 valores de `c`
  (`results/varredura_c.csv`; DIARIO de 16/11), as paradas dentro da
  paciência não dependem de `c` (qui-quadrado entre os nove `c`, p = 0,87) e
  se concentram por partição (5 das 30 somam 84 das 127). A dependência de
  `c` foi medida no Tecator e no Gasoline e está ausente no Mango com mais
  partições: a interação não é geral, e é pequena perto da variação entre
  partições. A redação anterior ("a parada interage com a concentração da
  porta") afirmava mais do que as medidas sustentam;
- **o `c` move duas coisas ao mesmo tempo.** O softmax soma 1 sobre as
  bandas, então a porta achatada divide toda entrada por `p` (a massa no
  topo em `c` = 0 é 0,0100 no Tecator e 0,0025 no Gasoline): o `c` muda a
  concentração e a amplitude por banda juntas, e sob a normalização softmax
  as duas não se separam.

Declarado, e sem braço novo por isso. A segunda razão é estrutural (o
softmax soma 1) e não depende de medida; ela fica intacta com a correção de
25/11 à primeira.

**As partições ruins do Mango ficam (orientação, 25/11/2026).** Com a receita
do artigo, cinco partições do Mango (as `seed_split` 1, 3, 11, 19 e 23)
somam 84 das 127 paradas precoces, e nelas todos os braços de rede treinam
mal. As diferenças entre braços nessas partições ficam ruidosas em volta de
zero, o que **alarga** o intervalo do TOST e torna a equivalência mais difícil
de declarar: a direção é conservadora contra a tese deflacionária deste
trabalho. Declaradas e **não retiradas**. A contagem é da receita do artigo e é
reconferida com a receita escolhida.

**Limitação declarada: a fold de parada única (orientação, 25/11/2026).** Uma
só fold interna decide a melhor época e o `rmse_cv` de cada braço de rede. É a
causa comum de dois problemas medidos: o reajuste no treino inteiro, que piorou
a rede e foi retirado pela orientação em 25/11 (ver "Os modelos entregues",
acima), e a concentração das paradas precoces por
partição no Mango. Rodar a fold de parada entre as folds internas seria
mudança grande demais para quem está perto de congelar o protocolo, e não
entra. Fica escrito como a junta mais fraca do desenho.

**A grade de `c` (declarada em 12/11/2026, antes de qualquer execução do
B5 sob este protocolo).**
- **Grade fixa, a mesma em todo conjunto em que o B5 roda:** a da
  orientação, `c` ∈ {1; 0,5; 0,3; 0,17; 0,10; 0,054; 0,026; 0}. Cada valor
  é cerca de metade do anterior, de modo que a curva cobre do saturado
  (`c` = 1, o B4-limpo) ao uniforme (`c` = 0).
- **Mais um valor por conjunto, o `c` do TOST,** calculado pelo critério
  com a porta isenta: `c_TOST` = mediana, nas `seed_split` 0–29 com
  `seed_algo` 0, de `d_s / g_s`, calculada partição a partição, onde
  - `d_s` é o maior deslocamento |θ_final − θ_inicial| dos logits da porta
    no treino com `c` = 1 e porta isenta (o B4-limpo), sob este protocolo
    (partição agrupada, folds internas, parada pela fold interna), na
    partição `s`. O `d` é o do modelo entregue, cuja porta é a que a tese
    discute: o treino de parada (entre 17/11 e 26/11 foi o do reajuste no
    treino inteiro, retirado em 25/11). Os `c_TOST` da tabela abaixo foram
    medidos no treino de parada, e são medidos de novo depois da receita;
  - `g_s` é a distância inicial entre o 1º e o 2º logit da porta em `c` = 1
    na mesma partição, que muda com ela porque o prior é recalculado em
    cada treino.

  *(Forma fixada em 12/11, antes de medir: a primeira redação falava em
  "mediana" de `d` sem dizer como `g`, que varia com a partição, entrava.)*
- **O `c_TOST` só usa o deslocamento da porta, nunca o desempenho no
  teste.** Ele é calculado e escrito neste protocolo antes de rodar a
  varredura; se coincidir com um valor da grade até a terceira casa, não
  se acrescenta nada.
- **O `c` = 0 deste protocolo não é o B3.** Em B5(0) a porta começa
  uniforme, mas o KL continua ancorado no prior; no B3 o KL ancora no
  uniforme. B5(0) é reportado como ponto da curva, e o B3 continua um
  braço próprio.
- **Referência da orientação, piloto:** pela conta dela, `c_TOST` ≈ 0,026
  no Tecator (já na grade) e ≈ 0,04 a 0,05 no Gasoline (fora da grade).
  Esses valores não entram aqui: o protocolo usa os medidos sob ele.

**Os `c_TOST` medidos (12/11/2026, antes da varredura)** com
`scripts/medir_c_tost.py` (`results/c_tost.csv`; B4-limpo, `seed_split`
0–29, `seed_algo` 0, sem olhar o teste):

| conjunto | `d` mediano | `g` mediano | **`c_TOST`** = mediana de `d_s / g_s` | faixa de `d_s / g_s` | o topo trocou |
|---|---|---|---|---|---|
| Tecator | 0,351 | 11,67 | **0,0306** | 0,0178 a 0,0453 | 0 de 30 |
| Gasoline | 0,462 | 16,01 | **0,0289** | 0,0172 a 0,0590 | 0 de 30 |
| Mango | 0,486 | 11,50 | **0,0417** | 0,0008 a 0,0559 | 0 de 30 |
| bioprocess | 1,603 | 14,15 | **0,1140** | 0,0859 a 0,1326 | 0 de 30 |

Nenhum coincide com um valor da grade até a terceira casa, então **cada
conjunto roda a grade fixa mais o seu `c_TOST`**, e é esse o valor do TOST
daquele conjunto.

**Ressalva do Mango:** em 7 das 30 partições, a melhor época no conjunto
de parada foi cedo (1, 1, 2, 10, 14, 16 e 18); nas duas primeiras, a rede
piorou logo depois do primeiro passo e não voltou dentro da paciência.
Nelas a porta quase não treinou, e o `d_s / g_s` fica perto de zero. A
mediana já absorve isso, e a regra não muda depois de medir. Mas a receita
do artigo (lr 0,01, lote único, paciência 30) foi feita para 172 amostras,
e no Mango a parada às vezes corta o treino na primeira época. É questão de
desenho, observada só no treino, e vai à orientação.

**Dois pontos para depois da receita (orientação, 16/11/2026):**
- o `c_TOST` do bioprocess é cerca de 4 vezes o dos outros conjuntos,
  porque o `d` dele é 1,603 contra 0,35 a 0,49. Não é problema, mas está
  sem explicação, e vale um olhar quando a receita estiver fechada, porque
  o `d` e a época de parada estão ligados;
- o Δ do Gasoline na varredura (+0,0014 em R², 24 de 30, p = 0,003)
  sobrevive a Bonferroni, mas está abaixo do piso de ruído do Gasoline e é
  piloto: nada muda. Fica como linha a reconferir na grade final, no
  conjunto de menor poder, onde isso não se decide.

**Atualização de 12/11, depois da varredura (piloto):** no Mango, a receita
falha também no teste (R² de rede em torno de 0,5, contra 0,86 do PLS
completo; ADR 017, item 7). **O `c_TOST` do Mango fica suspenso** até a
orientação decidir sobre a receita de treino nesse conjunto.

Os números da orientação são piloto (parada olhando o teste, partição
172/43 fixa, e o `c` = 0 dela não é o B3 deste protocolo). **A varredura
precisa ser refeita sob este protocolo** antes de qualquer coisa ir para o
texto.

### A receita de treino das redes (declarada em 17/11/2026, antes de rodar)

**O enquadramento** (orientação, 16/11/2026). A receita de treino é, para a
rede, o que o H\* é para o PLS: um parâmetro escolhido **por conjunto**,
por um procedimento declarado, na validação interna, sem olhar o teste. No
mesmo conjunto, os sete braços de rede usam a mesma receita.

**Os candidatos**, todos em **lote único**, Adam, KL 0,001, L2 1e-4 no MLP
(`src/tcc/recipe_selection.py`):

| taxa | orçamento de épocas | paciência |
|---|---|---|
| 0,01 (a do artigo) e 0,003 | 200 | 30 |
| | 500 | 50 |
| | 1.000 | 100 |
| | 2.000 | 200 |
| | 4.000 | 400 |

Dez candidatos; o primeiro (0,01, 200, 30) é a receita do artigo. O 4.000
entrou em 25/11/2026, a pedido da orientação, antes de rodar: no Mango a
rede só chega ao nível do PLS perto de 2.000, então com a grade parando
ali o 2.000 seria escolhido na borda, com a grade restringindo (a lição do
VIP). A
paciência é 10% do orçamento, no mínimo 30. Em lote único uma época é um
passo do otimizador: o orçamento de passos é o objeto da tese (o mecanismo
(a) do ADR 013 é a distância de 11,5 logits contra o que o Adam anda em 200
passos), então só o valor muda entre conjuntos, nunca a forma do
otimizador. Os orçamentos vêm do diagnóstico do Mango (DIARIO de 12/11): em
200 passos a rede não ajusta nem o treino, e com até 2.000 chega ao nível do
PLS. A taxa 0,003 entra porque, em treino longo, a de 0,01 ficou instável
no Mango. **Mini-lote só se nenhum candidato passar no filtro 1 de
admissibilidade, nem pelo plano B** (abaixo), e então nos
quatro conjuntos, com o orçamento de passos recalculado e os `c_TOST`
medidos de novo, como mudança declarada no objeto da tese.

**Admissibilidade**, num conjunto, sobre as `seed_split` 0–29:
1. a faixa de `d_s / g_s` do B4-limpo (maior sobre menor, entre partições)
   não passa de **5 vezes**. Com a receita do artigo, ela foi de 1,5 a 3,4
   vezes nos três conjuntos em que o treino funciona, e de 67 vezes no
   Mango (66,6; a orientação citou 70, pela tabela arredondada), a
   assinatura do treino quebrado (tabela do `c_TOST`, acima);
2. **nenhum** treino tem a melhor época dentro da janela da paciência
   (melhor época ≤ paciência). Com a receita do artigo, sob este protocolo,
   isso não aconteceu em nenhum dos 570 treinos de rede do Tecator, do
   Gasoline e do bioprocess, e aconteceu em 127 dos 570 do Mango.

O valor de 5 vezes é escolha minha, acima da maior faixa dos conjuntos que
funcionam, a confirmar com a orientação.

**A escolha:** em cada conjunto e cada candidato, rodam os braços da
decomposição de rede (B1, B2, B3 e B4-limpo) nas `seed_split` 0–29. Por
partição, o critério é o RMSE na fold de parada, na melhor época, médio
entre os quatro braços. Entre os candidatos admissíveis, o de menor média
define o limite de um erro-padrão (erro-padrão entre as 30 partições), e
fica o **mais barato** dentro do limite: o menor orçamento de épocas; no
empate, a menor paciência; no empate, a taxa do artigo. É a regra de um
erro-padrão do H\* do PLS, com o custo no lugar do número de componentes.

**Plano B** (orientação, 25/11/2026, declarado antes de rodar). Exigir
**zero** treinos com a melhor época dentro da paciência, em 570 treinos por
candidato, pode reprovar todos. Regra: se nenhum candidato for admissível,
fica o de **menor número desses treinos**, e a contagem é declarada junto
com a receita. Leitura implementada em `choose()`, **a confirmar com a
orientação**: o plano B afrouxa só o filtro 2; o filtro 1 (faixa de
`d_s / g_s` até 5 vezes) continua valendo, porque ele é a assinatura do
treino quebrado. No empate da contagem, a regra de um erro-padrão acima
escolhe entre os empatados. Se nenhum candidato passar nem no filtro 1, não
há escolha, e vale o mini-lote, como declarado acima.

**A ordem:** receita, depois o `c_TOST` dos quatro conjuntos (não só do
Mango: se a receita mudar num conjunto, o `d` dele muda), depois a
varredura de `c`, o congelamento e a grade final. A escolha roda com o
treino de uma vez só, sem o reajuste no treino inteiro, que a orientação
retirou em 25/11 (ADR 017).

#### A receita escolhida (rodada em 01–02/12/2026)

Rodada com `scripts/escolher_receita.py` (`results/escolha_receita.csv`):
os dez candidatos × B1, B2, B3 e B4-limpo × `seed_split` 0–29, `seed_algo`
0, nos quatro conjuntos, pela regra acima, sem métrica de teste. A escolha
foi conferida à mão a partir da tabela do resumo, e o B4-limpo com a receita
do artigo repete o `results/c_tost.csv` em 30 de 30 partições no Tecator,
no Gasoline e no Mango (no bioprocess, o `c_tost.csv` é anterior à
retirada da banda 663; ver abaixo).

| conjunto | receita (taxa, orçamento, paciência) | como | admissíveis | RMSE na parada, média (EP) | limite de 1 EP | paradas cedo | faixa de `d_s / g_s` |
|---|---|---|---|---|---|---|---|
| Tecator | 0,01, 1.000, 100 | regra normal | 3 de 10 | 1,5340 (0,0475) | 1,5816 | 0 de 120 | 3,5 vezes |
| Gasoline | 0,01, 200, 30 (a do artigo) | **plano B** | 0 de 10 | 0,2826 (0,0141) | 0,2967 | **14 de 120** | 3,4 vezes |
| Mango | 0,003, 4.000, 400 | regra normal, **na borda** | 5 de 10 | 0,9677 (0,0064) | 0,9741 | 0 de 120 | 2,9 vezes |
| bioprocess | 0,003, 500, 50 | regra normal | 6 de 10 | 1,8455 (0,0276) | 1,8515 | 0 de 120 | 1,8 vezes |

*(RMSE em unidades de y, médio entre os quatro braços e as 30 partições;
"paradas cedo" são os treinos com a melhor época ≤ paciência, 4 braços × 30
partições. No bioprocess, o menor RMSE admissível é o do candidato 0,003,
1.000, 100, 1,8234; o de 500 épocas fica dentro de um erro-padrão e é o mais
barato.)*

**Gasoline, plano B.** Os dez candidatos têm treinos com a melhor época
dentro da paciência (14 a 94). Pela leitura implementada, sai do plano B só
o candidato 0,003, 4.000, 400 (faixa de `d_s / g_s` de 10 vezes); entre os
outros, o de menos paradas cedo é a receita do artigo, com 14, todas do B1
(`mlp_full`); o seguinte tem 16. Sem empate, a regra de um erro-padrão não
entra. Pela regra literal da orientação (sem o filtro 1 no plano B), a
escolha seria a mesma. **Contagem declarada: 14 de 120 treinos.**

**Mango, na borda.** O escolhido tem o maior orçamento da grade e a menor
taxa: `choose()` emitiu o aviso de borda nos dois eixos. O RMSE na fold de
parada ainda caía do 2.000 para o 4.000 (1,10 para 0,97). A grade foi
declarada antes de rodar, e não muda depois de ver o resultado: a borda vai
à orientação (pergunta 22). Com essa receita, nenhum dos 120 treinos do
Mango tem a melhor época dentro da paciência; as 127 de 570 da receita do artigo (as
partições ruins, acima) eram da receita antiga.

**Consequências:** a receita do artigo continua só no Gasoline e na
comparação do modo da literatura; nos outros três, os sete braços de rede
passam à receita da tabela. Os `c_TOST` da tabela de 12/11 são da receita
do artigo (e, no bioprocess, do eixo com a banda 663: com o eixo inteiro, o
B4-limpo repete o `c_tost.csv` exatamente; sem a banda, não) e são medidos
de novo, com a receita escolhida, no passo seguinte.

---

## Decisões em aberto

Referência às perguntas pendentes em `docs/estudo_rodrigo/PERGUNTAS.md`:

| # | Pergunta | Bloqueia |
|---|---|---|
| 1 | Eixo de semente e a H5 — Jaccard deve ser medido no eixo `seed_split`, não `seed_algo`. **Respondida em 16/11/2026** (o ponto de fundo já em 27/08): a H5 sai do eixo `seed_split` e é lida contra três referências (prior, porta e B3); ver "Hipóteses e braços" | Congelamento do protocolo |
| 2 | Formato do resumo da revisão dirigida | Não bloqueia o protocolo |
| 3 | Repositório do modelo de referência (B4). **Adendo de 27/10/2026:** respondida na prática — a orientação cedeu o código-fonte do artigo em 29/09 (`docs/fontes/prior-guided-spectral-gating-main/`, fora do versionamento); falta a vendorização com SHA-256 que o pipeline pede. **Respondida em 16/11/2026:** não vendorizar; ficar com a reimplementação, com o teste de equivalência contra a cópia local (ADR 017) | Estágio 3 |
| 4 | ~~Origem de Mango DMC v3 e do conjunto de bioprocesso~~ **Respondida em 17/09/2026.** Mango aceito ([ADR 006](ADR/006-curadoria-do-mango-safras-1-4.md)); bioprocess aprovado com pendência: a aprovação definitiva depende da confirmação da distribuição dos 488 espectros sem glicose ([ADR 007](ADR/007-alvo-do-bioprocess-glicose.md)) | Fechamento do Estágio 1 (ADR 007) |
| 5 | ~~Proveniência do Tecator — faixa do alvo divergente do paper~~ **Resolvida em 03/09** ([ADR 004](ADR/004-proveniencia-do-tecator.md)): fonte confirmada equivalente (OpenML 505 = fda.usc); "7–76%" era erro de prosa. **Adendo de 30/09/2026:** a conclusão sobre o paper caiu — os resultados publicados do Tecator foram calculados sobre a água (achado aceito pela orientação em 29/09; ver o adendo de 30/09 no ADR 004). A decisão para este trabalho não muda | — |
| 6 | Linguagem dos braços clássicos (Python vs. R/`rpy2`). **Adendo de 30/11/2026:** sem resposta escrita; na prática a orientação trabalha com os braços em R (custo do iPLS no `mdatools`, BLAS do R). O CARS saiu do libPLS e foi implementado a partir do artigo (ADR 016). Falta o aceite escrito do ADR 008. **Decidido pelo Rodrigo (registrado em 02/12/2026), por delegação da orientação em conversa presencial:** a escolha era dele, por qual implementação desse valores melhores e corretos; ficam os pacotes R pelo `rpy2` (iPLS e GA-PLS), o VIP em Python e o CARS a partir do `libPLS` (ADR 008) | Estágio 2 |
| 7 | Cálculo do prior dentro da CV interna, como os selecionadores clássicos. **Adendo de 30/11/2026:** sem resposta escrita; a proposta (prior só nas linhas que ajustam a rede) foi enviada em 12/11, está implementada com teste (ADR 017) e não foi contestada em 16/11 | Estágio 3 |
| 8 | Semente algorítmica na grade principal — diagonal vs. média sobre réplicas. **Respondida em 25/11/2026:** diagonal, igual para todos os braços na partição; o eixo `seed_algo` à parte, na partição 100 (ADRs 020 e 021) | Estágio 5 |
| 9 | Divisão 48/12 do Gasoline no protocolo da literatura — `train_test_split(test_size=0.2, random_state=42)`, inferida pela reprodução dos números publicados ([ADR 010](ADR/010-divisao-de-literatura-do-gasoline.md), proposto). **Respondida em 29/09/2026 pelo código-fonte cedido:** `random_state=42` nos dois conjuntos; o ADR 010 segue proposto, sem aceite escrito | Portão de validação do Estágio 2 (ADR 010) |
| 10 | Critério de componentes DENTRO da busca de intervalos do iPLS — o `mdatools` decide por intervalo pelo `ncomp.selcrit`, e trocá-lo muda a seleção; o `glob.ncomp` da nossa regra é só teto ([ADR 012](ADR/012-ipls-via-mdatools.md), proposto). **Respondida em 25/11/2026:** ficar com o `"min"` e declarar a inconsistência ("alinhe o que é barato, declare o que não é"; ADR 012) | Portão de validação do Estágio 2 (ADR 012) |
| 11 | O portão do Estágio 2 é executável como está escrito? Busca preliminar não achou RMSEP publicado de iPLS nem de CARS no Tecator ou no Gasoline — os artigos originais usam cerveja e milho. **Adendo de 30/11/2026: em parte.** Em 29/09, os valores publicados do Tecator ficaram suspensos como âncora (usar a reexecução do protocolo do artigo com o alvo correto); o caso do iPLS, do VIP e do GA-PLS sem valor publicado continua aberto. **Decidido pelo Rodrigo em 02/12/2026: o portão fecha com o artigo como evidência.** PLS e CARS reproduzem valores publicados (ADR 013; ADR 016, Zhong et al. 2023). O VIP, contra Zhong et al. (2023) no Gasoline: o critério declarado antes de rodar não passou (0,187 contra 0,184), e com os 6 componentes do artigo a mesma seleção reproduz RMSECV 0,260, RMSEP 0,184 e 82 variáveis, exatos (ADR 014). iPLS e GA-PLS ficam validados pela implementação de referência (`mdatools`, `plsVarSel`), sem valor publicado achado na busca de 02/12 (DIARIO) | Critério de aceitação do Estágio 2 |
| 12 | Critério de escolha do número de intervalos do iPLS — a regra em vigor fica com o menor `int.num`, que retém MAIS bandas: a parcimônia está invertida ([ADR 012](ADR/012-ipls-via-mdatools.md), proposto). **Respondida em 25/11/2026:** desempate pelo menor número de bandas retidas; não alargar a grade; aviso de borda duplo (ADR 012) | Estágio 2 (ADR 012) |
| 13 | Escalonamento na seleção de intervalos — o mdatools pontua sem autoescalonamento e o PLS final autoescala; Jaccard médio de 0,63 entre as duas configurações, o que atinge a H5 ([ADR 012](ADR/012-ipls-via-mdatools.md), proposto). **Respondida em 25/11/2026:** `scale = TRUE` (ADR 012) | Estágio 2 e leitura da H5 |
| 14 | Os ajustes do parecer de 01/10 (seção "Hipóteses e braços", acima): a H8 nova; a correção do B5 — escalar os logits, com o critério para `c`, que precisa dizer em qual deslocamento se baseia (com ou sem decaimento na porta); a porta isenta de decaimento no B3 e no B5, como no B4-limpo; o braço B2', acréscimo deste trabalho; e a extensão da reinterpretação à H6. **Respondida em 12/11/2026:** porta isenta no B3 e no B5, aceita; critério do `c` pela porta isenta, por conjunto, com `c` como eixo varrido. Sobre o resto, nas palavras dela: "ela fica reduzida ao B2' e à extensão da reinterpretação à H6, que eu confirmo também: a extensão à H6 é sua inferência e está correta". Grade de `c` declarada em 12/11 (a da orientação, mais o `c_TOST` de cada conjunto pela regra da seção "A grade de `c`"). **Falta:** medir o `c_TOST` de cada conjunto sob este protocolo, escrevê-lo aqui antes da varredura, e refazer a varredura | Congelamento do protocolo e Estágio 3 |
| 15 | Prazo do congelamento do protocolo. **Respondida em 25/11/2026:** mandar o PROTOCOLO para congelamento quando a receita (passo 4) fechar, sem esperar `c_TOST`, varredura e grade | Congelamento do protocolo |
| 16 | Os clássicos nas linhas das redes: opção (a) ou (b), e de qual modelo sai a seleção do Jaccard e do `k` (ADR 017; implementada a (b), a confirmar) | Confirmação do passo 2 e a H5 |
| 17 | A banda 1.869 do bioprocess: pico fixo como a 663, mas acompanha a glicose (−0,25); ficou no eixo (ADR 007, adendo de 25/11) | Eixo do bioprocess |
| 18 | As bandas `outras` da glicose: entram na métrica principal das janelas? (`docs/janelas_quimicas.md`) | Métrica de plausibilidade |
| 19 | O valor do δ principal: o próprio piso ou acima dele? (seção do δ). **Decidido pelo Rodrigo em 02/12/2026:** δ = o próprio piso de cada conjunto (principal: 11,8%, 8,9%, 1,60%, 1,25% do RMSEP do `MeanArm`; secundário: o dp do R² do `MeanArm`), o menor que a regra permite e o conservador contra a tese; vai à orientação para confirmação | Congelamento do protocolo |
| 20 | A sensibilidade de dois pontos do GA-PLS: só o nome muda, ou rodar e reportar os dois? (ADR 015) | Braço GA-PLS |
| 21 | O plano B da receita afrouxa só o filtro 2 (o filtro 1, faixa de `d_s / g_s`, continua), e o empate na contagem vai à regra de um erro-padrão? (seção da receita; implementado assim em 01/12). **Adendo de 02/12/2026:** o plano B foi usado no Gasoline, e a regra literal daria a mesma receita | Escolha da receita (4.4) |
| 22 | No Mango, a receita escolhida (0,003, 4.000, 400) ficou na borda superior dos dois eixos da grade declarada, com o RMSE ainda caindo do 2.000 para o 4.000. Fica assim, ou a grade se estende (com o risco de mudar a grade depois de ver o resultado)? (seção "A receita escolhida") | A grade final (TCC 2); não bloqueia o congelamento, pelo escopo de 02/12 *(até 03/12: "Congelamento do protocolo")* |

Situação em 30/11/2026: respondidas as nº 1, 3, 4, 5, 8, 9 (pelo código), 10, 12, 13,
14 e 15; sem resposta escrita, mas resolvidas na prática, as nº 6 e 7; em
aberto as nº 2, 11 (em parte) e 16 a 20. Detalhe em `docs/estudo_rodrigo/PERGUNTAS.md`. Fora
dessa fila numerada, a Tarefa D — dois modos de protocolo — também já foi
decidida, em reunião de orientação e não por pergunta escrita
([ADR 005](ADR/005-dois-modos-de-protocolo.md)). Onde este documento cita
um item de partição, pré-processamento ou orçamento como "em aberto" sem
apontar para uma pergunta específica, é pendência interna ainda não
formalizada como pergunta à orientação.
