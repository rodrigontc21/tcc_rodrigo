# ADR 017 — Os braços neurais no protocolo

**Data:** 2026-11-12
**Status:** proposto

## Contexto

O Estágio 3 do pipeline pede os braços neurais: `mlp_full` (B1),
`mlp_weighted` (B2), `gate_uniform` (B3) e `gate_prior` (B4), com três
critérios de aceitação:
1. o B2 com a porta congelada em 1,0 reproduz o B1;
2. o B4 reproduz o modelo de referência;
3. um teste compara os hiperparâmetros efetivos dos braços e falha se
   divergirem além do permitido.

E uma regra: o regressor é "byte a byte o mesmo" em todos os braços (mesma
arquitetura, inicialização dada a semente, otimizador e orçamento). Entre
B1 e B2 só muda a ponderação; entre B2 e B4, o gradiente na porta; entre B3
e B4, a inicialização da porta.

Depois do parecer de 01/10, do ADR 013 e da resposta de 12/11, o PROTOCOLO
tem sete braços de rede: B1, B2, B2'(c), B3, B4-fiel, B4-limpo e B5(c).
Nenhum existe no código. **Eles são o que falta para congelar o protocolo:**
o `c` do TOST de cada conjunto sai do deslocamento da porta no B4-limpo
medido sob este protocolo (PROTOCOLO, "A grade de `c`").

Este ADR propõe o desenho antes de qualquer código. Duas perguntas abertas
desde agosto entram aqui: a 3 (vendorizar o modelo de referência) e a 7 (o
prior dentro da validação cruzada).

**O que foi lido** no código do artigo (`docs/fontes/prior-guided-spectral-gating-main/`,
fora do git, sem alteração):
- `src/models/band_select_net_light.py`: a porta `SpectralGatingLayer` e o
  `BandSelectNetLight` (porta → `fc1` 16 → BatchNorm → ReLU → dropout 0,5 →
  `fc2`), cerca de 2 mil parâmetros;
- `scripts/train_light.py`: Adam, lr 0,01, `weight_decay` 1e-4 em todos os
  parâmetros, KL 0,001, até 200 épocas em lote único, paciência 30
  **olhando o teste**;
- `src/data/compute_priors.py`: o prior ANOVA (`f_regression`, normalizado
  por mínimo e máximo);
- `src/data/preprocessing_fixed.py`: Z-score de X e de y ajustado no treino.

**Três detalhes do código que pesam no desenho:**
- **O modelo final é o da última época, não o da melhor.** O
  `train_light.py` para quando a paciência acaba e avalia os pesos daquele
  momento, 30 épocas depois do melhor ponto.
- **Sem prior, a porta começa em `randn(p) × 0,01`**, sorteada antes da
  `fc1` ser criada. Um B3 assim gasta números aleatórios que o B4 não gasta,
  e a `fc1` dos dois sai diferente com a mesma semente.
- **A referência do KL é o prior com `clip`, sem normalizar para somar 1.**
  Com prior, `prior_probs` é `clip(s)`; sem prior, é o uniforme `1/p`.

## Decisão proposta

### O modelo

**Usar o `BandSelectNetLight` do artigo sem editar**, só o arquivo
`band_select_net_light.py`, vendorizado em `src/tcc/vendor/pgsg/` com o
SHA-256 registrado e um teste que falha se o hash mudar. Os braços
envolvem o modelo e ajustam a porta **depois** de construí-lo, sem tocar
no arquivo. **Depende de autorização** (Em aberto, item 1).

**Construção igual em todo braço.** O modelo é sempre construído do mesmo
jeito (`prior_scores=None`, com a mesma semente), para que a sequência de
números aleatórios até a `fc1` seja idêntica. Depois a porta de cada braço
é escrita por cima. Assim a `fc1`, o BatchNorm e a `fc2` saem byte a byte
iguais entre os braços, e um teste confere isso.

### Os braços

Todos usam o mesmo regressor, otimizador, regra de parada e orçamento. Só
mudam as quatro colunas:

| braço | porta | porta inicial | gradiente na porta | L2 na porta | referência do KL |
|---|---|---|---|---|---|
| B1 | não há (multiplicador 1) | — | — | — | sem KL |
| B2 | sim | `logit(clip(s))` | não | — | inerte |
| B2'(c) | sim | `c · logit(clip(s))` | não | — | inerte |
| B3 | sim | 0 (uniforme exato) | sim | não | uniforme `1/p` |
| B4-fiel | sim | `logit(clip(s))` | sim | **sim** | `clip(s)` |
| B4-limpo | sim | `logit(clip(s))` | sim | não | `clip(s)` |
| B5(c) | sim | `c · logit(clip(s))` | sim | não | `clip(s)` |

- **B3 começa no uniforme exato** (logits zero), e não em `randn × 0,01`,
  pelo motivo do Contexto. Com logits zero, a porta inicial é `1/p`, que é
  também a referência do KL do B3: "porta ancorada no uniforme", como a
  orientação descreveu em 12/11.
- **B2 e B2' com a porta congelada** não recebem gradiente nem L2, e o KL
  é constante. O teste de sanidade do pipeline (B2 com a porta em 1,0
  igual ao B1) entra como teste.
- **O B4-fiel** só difere do B4-limpo pelo L2 na porta. A parada continua
  na fold interna, nunca no teste. **"Fiel" não quer dizer "fiel ao artigo
  em tudo"** (orientação, 16/11): dentro do protocolo o B4-fiel existe só
  para isolar o L2 na porta. A reprodução fiel do artigo (paciência no
  teste, última época) vive no modo da literatura, onde está a do critério 2.
- **B5(1) é o B4-limpo e B2'(1) é o B2**, por construção; um teste confere.

### O treino e a parada

- **Dados:** depois do SNV do `evaluate()`, Z-score de X e de y ajustado no
  subconjunto de ajuste, como no artigo. A previsão volta à escala de y.
- **Parada antecipada numa fold interna:** a validação da primeira fold de
  `cv_folds` é o conjunto de parada; as outras linhas do treino ajustam a
  rede. Lote único, Adam, lr 0,01, até 200 épocas, paciência 30, L2 1e-4 no
  MLP, KL 0,001.
- **Modelo final: os pesos da melhor época** no conjunto de parada, e não os
  da última como no artigo. Escolha minha em 12/11, a confirmar com a
  orientação (Em aberto, item 2).
- **Sem reajuste no treino inteiro:** as linhas da fold de parada não
  ajustam a rede. Reajustar com o número de épocas encontrado é a
  alternativa, registrada e não adotada, porque o número de épocas depende
  do tamanho do conjunto. **Mudou em 16/11, por decisão da orientação, e
  foi implementado em 17/11:** ver "O reajuste no treino inteiro", no fim.
  **Voltou em 25/11** (orientação; implementado em 26/11): sem reajuste, de
  novo. Ver "Resposta da orientação de 25/11/2026", no fim.
- **`rmse_cv`:** o RMSE no conjunto de parada, na melhor época. É otimista,
  porque o mesmo conjunto escolheu a época, e isso é declarado.

### O prior (pergunta 7)

**O prior é calculado só nas linhas que ajustam a rede**, nunca na fold de
parada nem no teste. É a mesma regra dos seletores clássicos: nada que
decide o modelo vê a validação que o julga. O teste anti-vazamento
equivalente ao do ADR 011: perturbar o `y` da fold de parada não pode
mudar o prior nem a porta inicial.

### Sementes e threads

- `rng_algo` gera a semente do torch; com `seed_algo` igual, o treino é
  idêntico (conferido por teste).
- Uma thread no torch (`torch.set_num_threads(1)`), pelo mesmo motivo do
  script de rodar: o `wall_time` é resultado.

### O que cada braço de porta registra

Em `hyperparams`, para as medidas da H8 (PROTOCOLO) e o `c` do TOST: a
época de parada; o deslocamento θ_final − θ_inicial por banda (maior e
mediana do valor absoluto); a fração de bandas com |θ| menor; a correlação
entre o deslocamento e −θ_inicial; e `g`, a distância inicial entre o 1º e
o 2º logit. `band_scores` é a porta final.

### Orçamento

`n_fits` = 1 por treino (2 entre 17/11 e 26/11, com o reajuste; 1 de novo desde 26/11); as épocas vão em `hyperparams`. Como no GA-PLS,
`n_fits` de rede não é comparável em custo com o dos braços clássicos, e
isso é declarado.

## Em aberto, a confirmar com a orientação

1. **Vendorizar o arquivo do artigo num repositório público.** A cópia
   cedida não tem arquivo de licença. O repositório declarado no artigo é
   público, mas código público sem licença não autoriza cópia. A
   alternativa é reimplementar o modelo, de poucas dezenas de linhas, e testar a
   equivalência numérica contra a cópia local, sem versioná-la.
2. **Melhor época ou última época.** O artigo fica com a última. Escolhi
   a melhor em 12/11, que é o padrão de parada antecipada, em todos os
   braços. O B4-fiel poderia ficar com a última, para estar mais perto do
   artigo; não adotado, a confirmar.
3. **Uma fold de parada, sem reajuste.** A rede deixa de usar cerca de 20%
   do treino.
4. **A definição exata do `c` do TOST.** `g` muda de partição para
   partição, porque o prior muda. Fixado em 12/11, antes de medir:
   `c_TOST` = mediana, nas `seed_split` 0–29, de `d_s / g_s`, calculada
   partição a partição; o PROTOCOLO foi atualizado. A confirmar com a
   orientação junto com a grade.
5. **`n_fits` = 1 por treino.**

## Consequências

- A implementação (F2) só começa depois de decidido o item 1; os itens 2
  e 4 foram escolhidos em 12/11.
- Com os braços prontos, mede-se `c_TOST` nos quatro conjuntos e ele vai
  para o PROTOCOLO antes da varredura (F3), e depois a varredura de `c`
  sob o protocolo (F4).
- A reprodução do B4 contra o artigo (critério 2 do pipeline) usa o modo
  da literatura, com a parada no teste como no original. Fica para depois
  da F2.

## Implementação (12/11/2026)

**Item 1 resolvido pela alternativa, por decisão minha:** o modelo foi
**reimplementado** em `src/tcc/arms/gate.py` (`GateNet`), sem copiar o
arquivo do artigo. A cópia local continua fora do git e serve só de
referência num teste. Se a orientação autorizar a vendorização, dá para
trocar depois.

- **Equivalência com o original** (`tests/test_gate.py`, pulado se a cópia
  local não existir): com a mesma semente, os parâmetros nascem iguais
  (1.765 no Tecator, o número do artigo); com a mesma porta, o KL, a saída
  e dez passos de treino com o Adam do artigo dão resultado idêntico, bit a
  bit. O teste carrega o original sem gravar `__pycache__` na pasta dele.
- **Os braços** são fábricas: `mlp_full` (B1), `mlp_weighted` (B2),
  `mlp_weighted_scaled(c=…)` (B2'), `gate_uniform` (B3),
  `gate_prior_faithful` (B4-fiel), `gate_prior` (B4-limpo) e
  `gate_prior_scaled(c=…)` (B5).
- **18 testes:** a equivalência com o original; o regressor byte a byte
  igual nos sete braços; os hiperparâmetros que podem diferir; B2 com a
  porta em 1,0 igual ao B1; B5(1) igual ao B4-limpo e B2'(1) igual ao B2;
  porta congelada que não anda e treinável que anda; porta inicial e
  referência do KL de cada braço; L2 na porta só no B4-fiel; o prior que
  ignora a fold de parada, com o controle de que ele vê as linhas de
  ajuste; melhor época; semente; orçamento e thread restaurada.
- **Oito mutações, todas pegas:** prior com a fold de parada, B3 com
  `randn`, L2 na porta em todo braço, última época, KL do B3 no prior,
  porta congelada com gradiente, regressor diferente no B3 e `c` ignorado.
  A de vazamento é pega também pelo teste específico, sozinho. Arquivo
  restaurado com o hash conferido.
- **`requirements.txt`:** o torch (2.14.1+cpu) estava instalado desde 01/10,
  mas não listado. Entrou, com o índice do PyTorch.
- **Ponta a ponta pelo `evaluate()`,** Tecator, `seed_split` 0, só para
  conferir o encanamento: os sete braços rodam, cada um em menos de 1 s.
  No B4-limpo, `g` = 11,96 e `d` = 0,344; no B4-fiel, `d` = 0,981; a
  banda do topo não troca no B4 nem no B5(0,026). São números de uma
  partição, piloto.
- Suíte inteira: 192 passaram, 1 pulado.

## O `c` do TOST medido (F3, 12/11/2026)

`scripts/medir_c_tost.py`, B4-limpo, `seed_split` 0–29, `seed_algo` 0,
quatro processos com uma thread; o script não grava nem imprime o
desempenho no teste. `c_TOST`: Tecator 0,0306, Gasoline 0,0289, Mango
0,0417 e bioprocess 0,1140. Tabela e ressalva no PROTOCOLO ("Os `c_TOST`
medidos"). A banda do topo não trocou em nenhuma das 120 partições. Tempo
mediano de um treino: 0,2 s no Gasoline, 0,4 s no Tecator, 2,3 s no Mango
e 11,5 s no bioprocess.

**Em aberto, novo (6):** no Mango, em 7 de 30 partições, a parada
antecipada escolheu uma época de 1 a 18, duas delas a primeira. A receita
do artigo pode não servir a conjuntos grandes em lote único. Não mudei
nada.

## A varredura de `c` (F4, 12/11/2026, piloto)

`scripts/varrer_c.py`, resultados e leitura no DIARIO de 12/11. O
deslocamento não depende de `c`; no `c_TOST` o topo quase não troca; um
pouco abaixo dele, troca. O Δ fica perto de zero no Tecator, no Gasoline e
no bioprocess.

**Em aberto, novo (7), o mais urgente:** no Mango, a receita de treino do
artigo falha sob este protocolo. Os 570 treinos deram R² de teste abaixo
de 0,7 (mediana ~0,5, contra 0,86 do PLS completo), e 114 pararam até a
época 20, com R² mediano de 0,002. O `c_TOST` do Mango foi medido nesse
treino e fica suspenso até a orientação decidir. Agrava o item 6.

**Diagnóstico do item 7 (12/11, só no treino;
`scripts/diagnosticar_rede_mango.py`, DIARIO de 12/11):** no Mango a rede
não ajusta nem o treino em 200 épocas de lote único; com a porta, o começo
é um platô em que a paciência de 30 se esgota; o dropout não é a causa; com
até 2.000 épocas a rede chega ao nível do PLS na fold de parada, mas com
saltos de instabilidade da taxa 0,01. Nenhuma receita foi adotada.

## O B4 contra o artigo (critério 2 do pipeline, 12/11/2026)

`scripts/reproduzir_b4_artigo.py`, no protocolo do próprio artigo (parada
no teste, última época), 10 sementes: a reimplementação dá R² idêntico ao
`BandSelectNetLight` original em 10 de 10 sementes, na água e na gordura, e
o 0,941 publicado (água) cai na faixa entre sementes. Com 8 threads
reproduz exatamente o relatório 3 (0,922 nas duas colunas); com uma thread
a mediana muda (0,916 e 0,932): o resultado do treino depende do número de
threads, o que reforça fixar uma no protocolo. Tabela no DIARIO de 12/11.


## A receita de treino configurável (13/11/2026)

Para o item 7 (a receita do artigo falha no Mango), o braço passou a
receber uma receita de treino (`TrainRecipe`: nome, taxa, máximo de épocas,
paciência e tamanho do lote, com `None` para lote único). **Nenhuma receita
foi escolhida:** o padrão (`ARTICLE`) é a do artigo, e o caminho de lote
único é o de antes, linha por linha.
- **A mesma receita vale para os sete braços** de uma comparação; as
  fábricas a recebem por nome.
- **Outra receita entra no nome do braço** (`gate_prior[nome]`), para os
  resultados das duas nunca se confundirem na grade; e vai para os
  hiperparâmetros (receita, taxa, épocas, paciência, lote e o número de
  passos do otimizador).
- **Mini-lotes:** embaralhados a cada época pelo gerador do torch já
  semeado; um último lote de uma linha só vai junto com o anterior, porque o
  BatchNorm não aceita uma linha.
- **Testes (7 novos; 29 no arquivo):** a receita padrão reproduz os números
  gravados em `results/varredura_c.csv` (R², deslocamento e melhor época no
  Tecator, `seed_split` 0, B5(1), B3 e B2'(0,3)); a receita explícita do
  artigo é igual à padrão; outra receita muda o nome e é seguida (épocas,
  paciência e taxa); mini-lotes são determinísticos, dão 4 passos por época
  com 64 linhas em lotes de 16, e diferem do lote único; o lote de uma linha
  é juntado; receitas inválidas são recusadas. Oito mutações, todas pegas;
  uma (mini-lote ignorado) só depois de o braço passar a registrar os passos
  do otimizador. Suíte inteira: 267 passaram, 1 pulado.

Quando a orientação decidir, os candidatos de receita entram declarados no
PROTOCOLO antes de rodar, a escolha sai da fold de parada nas `seed_split`
0–29, e o `c_TOST` do Mango é medido de novo com a receita escolhida.

**Conferência da receita** (`scripts/conferir_receita.py`, 13/11):
- **receita padrão em escala:** as 660 execuções de rede do Tecator
  (`seed_split` 0–29, 22 braços), rodadas pelo executor com o código novo,
  deram predições idênticas, pelo hash, às da grade gravada antes de a
  receita existir; os hiperparâmetros antigos ficaram iguais nas 660, e
  só entraram os seis campos novos;
- **outra receita contra um laço independente:** o B4-limpo com "até 2.000
  épocas, paciência 2.000", no Mango, `seed_split` 0 a 2, semente 0 do
  torch, deu a mesma melhor época (1459, 1813 e 1708) e o mesmo RMSE na
  fold de parada (0,3771497905; 0,3523367941; 0,3545934260) que o laço
  escrito à mão do diagnóstico, com diferença zero.

## Resposta da orientação aos itens em aberto (16/11/2026)

Nas palavras e na ordem da mensagem de 16/11 (DIARIO de 16/11). O status
deste ADR não muda: a orientação respondeu item a item, sem dizer "aceito".

1. **Vendorizar:** não. "Fique com a reimplementação", mantendo o teste de
   equivalência contra a cópia local, pulado quando ela não existir, como
   está. A falta de licença no repositório do artigo fica com a orientação
   (lista do corrigendum).
2. **Melhor época:** "sim", em todos os braços do protocolo, inclusive o
   B4-fiel; mais a frase sobre o que "fiel" quer dizer, já acrescentada
   acima e no PROTOCOLO.
3. **Uma fold de parada, sem reajuste: muda.** Certa entre os braços de
   rede, mas não entre a rede e os clássicos, que entregam modelo ajustado
   em 100% do treino; o viés apontaria a favor da conclusão deste trabalho.
   **Reajuste no treino inteiro, no número de passos escolhido na fold de
   parada**, como segundo treino; o `d` sai do modelo entregue, isto é, do
   reajuste. Ainda não implementado.
4. **`c_TOST`:** "confirmado", inclusive a razão partição a partição.
5. **`n_fits`:** passa a 2 por treino, com o reajuste do item 3.

**A receita de treino** (item 7 de "O treino e a parada"): é um parâmetro
escolhido **por conjunto**, como o H\* do PLS, por procedimento declarado
sobre a fold de parada. Só candidatos de lote único (mini-lote muda o
orçamento de passos, que é o objeto da tese); escolha pela regra de um
erro-padrão, ficando com o candidato mais barato; e um filtro de
admissibilidade declarado antes de rodar (a faixa de `d_s / g_s` na ordem
da dos conjuntos em que o treino funciona, e nenhum treino com a melhor
época dentro da janela da paciência). A grade de candidatos ainda vai ser
declarada no PROTOCOLO. Depois: `c_TOST` dos quatro conjuntos, varredura,
congelamento.

## A receita declarada (17/11/2026, antes de rodar)

O procedimento está no PROTOCOLO ("A receita de treino das redes") e em
`src/tcc/recipe_selection.py`:
- **oito candidatos em lote único:** taxa 0,01 (a do artigo) ou 0,003;
  orçamento de 200, 500, 1.000 ou 2.000 épocas, com paciência de 10% do
  orçamento e no mínimo 30. O primeiro é a receita do artigo, e um braço
  que fica com ela mantém o nome sem sufixo;
- **admissível** se a faixa de `d_s / g_s` do B4-limpo nas partições não
  passa de 5 vezes e nenhum treino tem a melhor época dentro da paciência;
- **escolha:** o mais barato (orçamento, depois paciência, depois a taxa do
  artigo) dentro de um erro-padrão do melhor, no RMSE da fold de parada
  médio entre B1, B2, B3 e B4-limpo, nas `seed_split` 0–29.

A regra tem 13 testes com entrada sintética e 11 mutações, todas pegas.
Ainda não rodou: espera a orientação ver a declaração e o reajuste no
treino inteiro (item 3 da resposta de 16/11), que muda o treino.

## O reajuste no treino inteiro (17/11/2026)

Item 3 da resposta de 16/11, implementado em `GateArm.fit`:
- **treino de parada:** como antes, nas linhas de ajuste, parando pela fold
  de parada e ficando com a melhor época. Dele saem `best_epoch` e o
  `rmse_cv` (otimista, porque a mesma fold escolheu a época, e declarado);
- **reajuste:** nas linhas todas do treino, com o prior e a padronização
  recalculados nelas, a mesma semente do torch e exatamente `best_epoch`
  épocas, sem parada. É o modelo entregue: predições, porta (`band_scores`)
  e as medidas da porta (`gate_max_disp`, o `d`, e as outras) saem dele. As
  do treino de parada ficam em `hyperparams` com o prefixo `stop_`;
- `n_fits` = 2; `refit_epochs` e `refit_steps` registram o reajuste.

**Conferência:**
- o treino de parada não mudou: com a receita do artigo, a melhor época e o
  deslocamento da porta na parada são, no Tecator `seed_split` 0, os
  mesmos gravados na varredura de 12/11 (teste de regressão);
- o `rmse_cv` é o do treino de parada, e o modelo entregue é um reajuste
  refeito por fora (mesma semente, todas as linhas, `best_epoch` épocas):
  predições iguais a menos do arredondamento de float32, e o mesmo `d`;
- dez mutações no reajuste, todas pegas (sem reajuste, orçamento inteiro,
  uma época a mais, outra semente, só as linhas de ajuste, prior das
  linhas de ajuste, escala de y errada, um ajuste só, `d` da parada,
  `rmse_cv` do reajuste).

**Consequência:** todos os números de rede medidos antes (`c_TOST`,
varredura de `c`, grade de conferência) são do desenho sem reajuste. Os
`c_TOST` e a varredura são medidos de novo depois da receita, como a
orientação já tinha mandado.

**O reajuste piora a rede (17/11, piloto; para a orientação decidir).** Com
a receita do artigo, o erro de treino oscila de época para época, e o
reajuste fica com a última época, num ponto qualquer da oscilação. Nas 30
partições (`scripts/conferir_reajuste.py`; DIARIO de 17/11), o R² de teste
do reajuste ficou abaixo do da parada nos quatro braços da decomposição e
nos três conjuntos (mediana de −0,005 a −0,010 no Tecator e no Gasoline,
até −0,52 no Mango): um viés contra a rede. Ficar com a época de menor erro
de treino, dentro do mesmo reajuste, desfaz quase todo o estrago, mas não
ganha da parada. Opções: (b) manter como está; (c) reajuste com a época de
menor erro de treino; (a) voltar a não reajustar, declarando o handicap de
80% contra 100% com a direção dele. Não mudei nada.

## Resposta da orientação de 25/11/2026: o reajuste sai

**A decisão, nas palavras da mensagem:** "opção (a): sem reajuste, e a
decisão é definitiva, não condicionada à receita. A (c) também sai". A
orientação mediu antes de responder (`verify_refit_viability.py`, em
`docs/orientacao/`): o ponto final do reajuste está bem determinado, e o
déficit dele sobrevive a todas as receitas (Tecator −0,032 com a receita do
artigo, −0,018 com 2.000 épocas, −0,055 com taxa 0,003; Gasoline entre
−0,009 e +0,002). A causa não é a oscilação que eu tinha proposto em 17/11:
o **orçamento** de épocas transfere entre 80% e 100% das linhas, o **estado
de convergência** não. Era a objeção de 12/11 ("o número de épocas depende
do tamanho do conjunto"). O `d` volta a sair do treino de parada.

**A assimetria se conserta do lado dos clássicos.** Cada braço clássico
entrega também o modelo ajustado nas mesmas linhas que as redes usam (as 4
folds sem a de parada), e o de 100% do treino é reportado ao lado. Todo
modelo comparado na decomposição vê as mesmas linhas, e a diferença entre
as duas variantes clássicas mede o que os 20% retidos custam.

### Implementação (26 e 27/11/2026)

- **Reajuste fora (26/11):** `GateArm.fit` volta a um treino só, o de
  parada; `n_fits` = 1; os campos `refit_*` e `stop_*` saem de
  `hyperparams`; a receita configurável fica. `tests/test_gate.py` voltou
  byte a byte ao de `cd68ddb` (o último antes do reajuste).
- **Os clássicos nas linhas das redes (27/11):** `FitRowsModel`
  (`src/tcc/arms/base.py`) e a propriedade `fit_rows_model` nos seis braços
  clássicos; nas redes, o `fit_rows_model` é o próprio modelo entregue.
  `Result` com `r2_fit_rows`, `rmsep_fit_rows`, `y_pred_fit_rows` e
  `selection_fit_rows`, gravados e lidos pelo executor. A decomposição usa
  esse modelo por padrão (`model="fit_rows"`); o de 100% fica em
  `model="full"`.

**Qual seleção vai no modelo das 4 folds: opção (b), a confirmar com a
orientação.** A mensagem deixa duas leituras: (a) as bandas do modelo de
100% com o PLS reajustado nas 4 folds, ou (b) a seleção também feita nas 4
folds. Medido em 26/11 (`scripts/medir_classicos_80_100.py`,
`results/medida_classicos_80_100.csv`; `seed_split` 0 do Tecator, do
Gasoline e do Mango, seis braços):
- a seleção da (b) é a que a busca já faz na fold 0 para o hiperparâmetro
  escolhido (15 de 15 casos: os cinco braços que selecionam, nos três
  conjuntos), então (a) e (b) custam o mesmo, um PLS a mais;
- |ΔR²| entre (a) e (b) ≤ 0,007, sem direção;
- iPLS e VIP dão as mesmas bandas nos dois (Jaccard 0,98–1,00), exceto o
  iPLS no Gasoline (0,67, de 80 para 120 bandas); no GA-PLS e no CARS o
  Jaccard entre 100% e (b) (0,12–0,42) fica na faixa de duas sementes do
  mesmo algoritmo nas mesmas linhas (0,07–0,50, ensaio de 17/11).

Sem diferença de custo nem de desempenho, fica a (b), a leitura estrita de
"todo modelo entregue vê as mesmas linhas": nenhuma banda do modelo das 4
folds viu a fold de parada, como nas redes. Decisão do Rodrigo em 27/11,
para confirmar com a orientação. **Em aberto:** de qual dos dois modelos sai
a seleção do Jaccard e do `k`; por ora, do de 100% (`selection`).

### Conferência

- **Sem o reajuste, as redes voltam aos números de antes dele:** as 76 redes
  da `seed_split` 0 da varredura de 12/11 (B3, B2' e B5, nos quatro
  conjuntos; o bioprocess com o eixo completo, como na varredura) dão R²,
  `d` e melhor época iguais aos gravados, até a 6ª casa, com `n_fits` = 1.
- **O modelo de 100% dos clássicos não mudou:** R² igual aos CSVs das 30
  partições; `n_fits` com um ajuste a mais; o de 80% igual ao R² da (b)
  medido em 26/11, nos 12 casos do Tecator e do Gasoline.
- **Testes** (`tests/test_fit_rows.py` e outros): o modelo das 4 folds
  refeito por fora; arruinar X e y da fold de parada não muda nada nele e
  muda o de 100%; clássico e rede recebem a mesma fold 0; cada termo da
  decomposição de ponta a ponta, no Tecator, é a diferença exata dos
  `r2_fit_rows`, e a soma fecha. Mutações: 3 no reajuste, 5 no modelo das 4
  folds, 6 no `Result`, no executor e na decomposição, 3 de ponta a ponta,
  todas pegas. Suíte: 377 passaram, 1 pulado.
- **Ensaio da grade refeito** (`results/grade_ensaio_27_11`; 243 de 243, 0
  erro, 18,5 min, conferência sem problema): os 36 clássicos com predições
  idênticas às do ensaio de 17/11; as 207 redes mudaram, sem o reajuste. B4
  − A1 na partição 0 (piloto, só leitura): Tecator −0,0035 → −0,0039;
  Gasoline −0,0223 → −0,0101; Mango −1,3424 → −0,2554. No Mango, quase tudo
  vem de tirar o reajuste.

**Status:** segue **proposto**. A orientação decidiu o item, e não escreveu
"aceito".

