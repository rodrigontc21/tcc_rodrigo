# Perguntas para a orientação

Fila de dúvidas. Enviar em lote, não pingando.
Marcar com [x] quando respondida e anotar a resposta.

---

## Pendentes

### 2. Formato do resumo da revisão dirigida
Aberta em: 2026-08-20

Na conversa do dia 19 perguntei se o resumo deveria comparar os métodos entre
si ou tratar cada um separadamente, e a resposta ("isso") ficou ambígua para
uma pergunta de duas alternativas.

Proposta: uma ficha individual por método (iPLS, CARS, GA-PLS, VIP) e uma
tabela comparativa ao final. Serve?

**Resposta:**

**Adendo (30/11/2026).** Sem resposta além do "isso" de 19/08. A revisão
dirigida começou em 23/11 no formato proposto (`docs/revisao_dirigida.md`).

---

### 6. Linguagem dos braços clássicos
Aberta em: 2026-08-20
Enviada em: 2026-09-21 (sem resposta)
Reescrita em: 2026-09-28 — a versão anterior dizia que o `plsVarSel` tinha
CARS, o que não é verdade

O pipeline recomenda preferir implementações estabelecidas a reescrever, e
não indica linguagem — todos os blocos de código dele são Python. Fui
atrás de onde estão as implementações estabelecidas, método a método:

- **iPLS**: `mdatools`, em R;
- **GA-PLS**: `plsVarSel`, em R;
- **VIP**: é fórmula fechada sobre pesos e loadings do PLS, faço direto em
  Python, sem atravessar a ponte;
- **CARS**: nenhum dos dois tem. Conferi no ambiente — o `plsVarSel`
  exporta 31 funções e nenhuma é CARS. Eu tinha escrito o contrário no
  ADR 008, sem verificar.

Segui pelo R para o iPLS e o GA-PLS, com o `rpy2` isolado atrás da
interface `Arm`, e por isso migrei o ambiente para o Linux (o `rpy2` não
funciona bem no Windows, e exigiu atualizar o R de 4.3.3 para 4.6.1). O
iPLS já está implementado e passando nos testes.

**Para o CARS, decidi e registrei no ADR 008**, em vez de trazer a escolha
solta: vou usar o `libPLS`, a biblioteca do grupo do Hongdong Li, primeiro
autor do artigo que define o CARS, com artigo próprio publicado no
*Chemometrics and Intelligent Laboratory Systems*. A alternativa seria o
`carsAlgo`, do CRAN, que se descreve como "inspired from the work of Li et
al. (2009)" — reimplementação de terceiros, que é justamente o que não
serve para o portão. O libPLS não é pacote, são arquivos soltos, então a
proveniência fica por commit fixo e `sha256`, como fiz com o tarball do
`pls` e o CSV do Mango.

**O senhor aprova o caminho em R para o iPLS e o GA-PLS?** E vê problema
em usar o libPLS para o CARS?

**Resposta:**

**Adendo (30/11/2026).** Sem resposta escrita a esta pergunta. Na prática,
a orientação trabalha com os braços em R desde então: perfilou o custo do
iPLS no `mdatools` (30/10), condicionou o OpenBLAS no R (12/11) e aprovou a
volta ao BLAS de referência (25/11). A parte do libPLS perdeu o objeto:
nenhuma versão do código dos autores serviu como está, e o CARS foi
implementado a partir do artigo (ADR 016). Falta só a confirmação escrita
do ADR 008 (proposto).

---

### 7. Cálculo do prior dentro da validação cruzada interna — [trava o Estágio 3]
Aberta em: 2026-08-25

O pipeline é categórico ao exigir que a seleção de variáveis clássica
aconteça dentro da validação cruzada interna, nunca antes dela, sob pena de
vazamento. O prior que inicializa a porta (B4) usa os rótulos de treino para
estimar relevância de banda — conceitualmente a mesma operação.

Se o CARS seleciona dentro da CV enquanto o prior da porta é calculado sobre
o treino inteiro, a comparação fica enviesada a favor da porta. O prior deve
ser recalculado dentro de cada fold, como os selecionadores clássicos?

**Resposta:**

**Adendo (30/11/2026).** Sem resposta escrita. A proposta (o prior
calculado só nas linhas que ajustam a rede, nunca na fold de parada nem no
teste, com teste anti-vazamento) foi enviada em 12/11 ("É a minha proposta
para a pergunta 7") e está implementada (ADR 017). A resposta de 16/11
tratou os itens do ADR 017 sem contestá-la, mas não a confirmou.

---

### 11. O portão do Estágio 2 é executável como está escrito? — [trava o critério de aceitação do Estágio 2]
Aberta em: 2026-09-28

O pipeline põe como critério não negociável do Estágio 2: "antes de
qualquer comparação com braços neurais, reproduzir valores publicados de
RMSEP para Tecator e Gasoline com iPLS e CARS, dentro da faixa reportada
na literatura".

Fazendo a revisão dirigida, uma busca preliminar (só resumos, sem acesso
aos textos completos) sugere que esses valores talvez não existam:

- **iPLS**, Nørgaard et al. (2000): o artigo original usa um conjunto NIR
  de 60 amostras de **cerveja**, prevendo extrato original, com RMSEP de
  0,17% plato. Não usa Tecator nem Gasoline.
- **CARS**, Li et al. (2009): aplica o método a NIR de produtos
  agrícolas, **milho** entre eles. Não vi menção a Tecator nem Gasoline.
- Procurei também trabalhos de terceiros que aplicassem iPLS ou CARS a
  esses dois conjuntos e não encontrei — há RMSEP publicado para o
  Tecator por outros métodos, mas não por esses dois.

A ressalva é grande: foi busca superficial, em resumos, e ausência aí não
é prova de ausência.

Se os valores realmente não existirem, vejo três saídas e não sei qual o
senhor prefere:

1. validar a implementação nos conjuntos dos artigos originais (cerveja
   para o iPLS, milho para o CARS) — o de cerveja parece estar disponível
   em pacote R. Valida a implementação, que me parece ser o que o portão
   quer, ainda que não nos conjuntos deste trabalho;
2. continuar procurando trabalho de terceiros nesses conjuntos;
3. redefinir o portão.

Pergunto agora porque o pipeline dá quatro semanas aos braços clássicos,
e descobrir isso com os três braços prontos seria exatamente o
"descobrir em outubro e refatorar" que o senhor me alertou em 27/08.

**Resposta:**

**Adendo (30/11/2026): respondida em parte.** Em 29/09, com a coluna
trocada no artigo, a orientação suspendeu os valores publicados do Tecator
como âncora: usar a reexecução do protocolo do artigo com o alvo correto, e
registrar em ADR. Continua aberto o caso do iPLS, do VIP e do GA-PLS, sem
valor publicado nesses conjuntos (o CARS reproduz o artigo no milho e o
RMSEP de Zhong et al. no Gasoline, ADR 016).

---

### 16. Os clássicos nas linhas das redes: opção (a) ou (b)? — [trava a confirmação do passo 2]
Aberta em: 2026-11-26

O senhor mandou entregar o modelo clássico ajustado nas mesmas linhas que as
redes usam, com o de 100% ao lado, e escreveu que o custo é "um ajuste, não
uma busca". Isso admite duas leituras: (a) as bandas do modelo de 100%, só com
o PLS reajustado nas 4 folds; ou (b) a seleção também feita nas 4 folds.

Medi as duas na `seed_split` 0 do Tecator, do Gasoline e do Mango, nos seis
braços clássicos (`results/medida_classicos_80_100.csv`):
- a seleção da (b) é a que a busca já faz na fold 0 para o hiperparâmetro
  escolhido, nos 15 casos (cinco braços com seleção × três conjuntos): as
  duas custam o mesmo, um PLS a mais;
- o R² difere no máximo 0,007 entre (a) e (b), sem direção;
- no iPLS e no VIP as bandas são praticamente as mesmas (Jaccard 0,98 a 1,00),
  exceto o iPLS no Gasoline (0,67); no GA-PLS e no CARS, a diferença está na
  faixa de duas sementes nas mesmas linhas.

Implementei a (b), em que nenhuma banda do modelo das 4 folds vê a fold de
parada, como nas redes (ADR 017). **O senhor confirma a (b)?** E, ligado a
isso: **o Jaccard e o `k` saem das bandas de qual modelo**, o de 100% ou o das
4 folds? Por ora, saem do de 100%.

**Resposta:**

---

### 17. A banda 1.869 do bioprocess — [afeta o eixo do bioprocess]
Aberta em: 2026-11-25

O senhor mandou aplicar às bandas da ponta a mesma regra da 663, "se se
comportarem igual". Medi antes de mexer (adendo de 25/11 do ADR 007): só a
última banda, a 1.869 (3.384,7 cm⁻¹), tem pico fixo como a 663 (96% dos
espectros, réplicas a 0,057). Mas ela não se comporta igual: a altura do pico
acompanha a glicose (−0,25, contra −0,07 na 663). Pela regra, deixei a banda
no eixo. **O senhor concorda?** Não medi o que essa correlação reflete
(intensidade do sinal, saturação na borda do detector ou outra coisa).

**Resposta:**

---

### 18. As bandas `outras` da glicose nas janelas químicas — [afeta a métrica de plausibilidade]
Aberta em: 2026-11-25

O senhor decidiu que só as bandas do alvo contam na métrica principal. No
bioprocess, além das cinco bandas da glicose na região de impressão digital,
a tabela tem cinco bandas da própria glicose fora dela (1.462, 1.367, 1.336,
1.264 e 846 cm⁻¹), marcadas como `outras`. Elas também são do analito. **Entram
na métrica principal, como alvo, ou ficam em coluna separada, como os
interferentes?**

**Resposta:**

---

### 19. O valor do δ principal — [trava o congelamento]
Aberta em: 2026-11-25

O senhor decidiu o δ principal em RMSEP relativo ao `MeanArm`, nas unidades
em que o piso de ruído já vive (8,9% no Tecator, 11,8% no Gasoline, 1,60% no
Mango, 1,25% no bioprocess), "sem conversão". **O δ principal de cada conjunto
é o próprio piso, ou o piso é só o limite inferior e o δ é declarado acima
dele?**

**Resposta:**

---

### 20. A sensibilidade de dois pontos do GA-PLS — [afeta o braço GA-PLS]
Aberta em: 2026-11-25

O senhor escreveu que (população, gerações) é uma checagem de sensibilidade
de dois pontos, e não um hiperparâmetro ajustado. Vejo duas leituras: (a) o
braço continua escolhendo entre os dois pontos pela regra de um erro-padrão e
muda só o nome do que se reporta (foi o que registrei no ADR 015); ou (b) o
braço roda os dois pontos sempre e reporta os dois. **Qual o senhor quis
dizer?**

**Resposta:**

---

## Respondidas

### [x] 1. Eixo de semente e a H5 — [prioridade alta, trava o protocolo]
Aberta em: 2026-08-20
Enviada em: 2026-08-28 (sem resposta direta até o momento)
Respondida em: 2026-11-16 (o ponto de fundo já em 27/08; o envio de 28/08
não aparece no export, ver DIARIO de 28/09)

O Estágio 0 do pipeline observa que PLS, iPLS e limiarização de VIP são
determinísticos dado o conjunto de treino: com `seed_split` fixo, o Jaccard
deles é trivialmente 1, e comparar a porta contra eles no eixo `seed_algo`
seria comparação sem significado. O documento indica que a afirmação de
reprodutibilidade deve sair do eixo `seed_split`.

Isso altera o enunciado da H5 da proposta, que fala em "Jaccard entre
sementes". O senhor quer que eu reescreva a H5 nesses termos antes de
congelar o protocolo?

**Resposta (27/08 e 16/11):** em 27/08, na lista do que conferir no
código, a orientação escreveu que os dois eixos de semente precisam ficar
separados "já que H5 depende disso para não comparar métodos determinísticos
trivialmente": a reprodutibilidade da H5 sai do eixo `seed_split`. O parecer
de 01/10 mandou reinterpretar a H5, e em 16/11 ela aprovou a leitura da H5
contra três referências: o Jaccard do prior (linha de base pré-declarada), o
da porta e o do B3. A H5 está no PROTOCOLO nesses termos (seção "Hipóteses e
braços").

---

### [x] 3. Repositório do modelo de referência
Aberta em: 2026-08-20
Respondida em: 2026-09-29 e 2026-11-16

O Estágio 3 do pipeline pede que o braço `gate_prior` (B4) reproduza o modelo
publicado do grupo, vendorizado com SHA-256. Existe repositório disponível do
código do Guilherme Coelho?

**Resposta (29/09 e 16/11):** o código-fonte do artigo foi cedido em
29/09 (`docs/fontes/prior-guided-spectral-gating-main/`, fora do git). Sobre
vendorizar, em 16/11: não, "fique com a reimplementação", mantendo o teste
de equivalência contra a cópia local (pulado quando ela não existe). A falta
de licença no repositório do artigo fica com a orientação (ADR 017).

**Adendo (27/10/2026).** Respondida na prática, sem resposta escrita à
pergunta: a orientação cedeu o código-fonte do artigo em 29/09, guardado em
`docs/fontes/prior-guided-spectral-gating-main/`, fora do versionamento. O
repositório público declarado no artigo
(`github.com/clarimar/prior-guided-spectral-gating`) também está acessível.
Falta a vendorização com SHA-256 que o pipeline pede para o Estágio 3.

---

### [x] 4. Conjuntos de dados 3 e 4
Aberta em: 2026-08-20
Respondida em: 2026-09-17

Tecator e Gasoline consigo por fontes públicas. Mango DMC v3 e o conjunto
Raman de bioprocesso o grupo já possui, ou preciso localizar?

**Resposta:** os dois conjuntos vêm de fontes públicas. Mango: Mendeley
Data 46htwnp833, cortado para as safras 1–4 (11.691 amostras), com a
coluna `Set` preservada; curadoria aprovada pela orientação em 17/09/2026
([ADR 006](../ADR/006-curadoria-do-mango-safras-1-4.md)). Bioprocess:
`bioprocess_substrates` via `raman-data`, alvo glicose, definido pela
orientação em 14/09/2026 e já implementado; aprovado com pendência em
17/09/2026: a aprovação definitiva depende da confirmação da distribuição
dos 488 espectros sem glicose, enviada em 21/09/2026
([ADR 007](../ADR/007-alvo-do-bioprocess-glicose.md)).

---

### [x] 5. Proveniência do Tecator — faixa do alvo divergente
Aberta em: 2026-08-20
Respondida em: 2026-09-03

Carreguei o Tecator via `scikit-fda` (que o obtém do pacote R `fda.usc`) e
obtive teor de gordura variando de 0.9% a 49.1%, com 215 amostras e 100
bandas. O paper descreve a faixa como 7% a 76%.

Como o Tecator circula em variantes distintas (215 e 240 amostras, com e sem
pré-processamento), quero confirmar qual fonte exata foi usada no artigo antes
de fixar a camada de dados.

**Resposta:** as fontes são equivalentes. O orientador verificou o código
de ingestão do grupo (pgsg_1): os dados do paper vieram do OpenML (base
505), e o `y` bruto de lá (min 0,9, max 49,1, média 18,14) bate exatamente
com o que o `fda.usc` entrega. A faixa "7–76%" do paper é erro de prosa —
no `summary()` do R, 7,30 é o 1º quartil da gordura e 76,60 é o máximo da
água. Nenhum resultado do paper está comprometido. Decisão registrada no
[ADR 004](../ADR/004-proveniencia-do-tecator.md): Tecator canônico via
`skfda`/`fda.usc`, alvo fat selecionado por nome, com hash do arquivo
carregado — e a ressalva de que o loader inspecionado é o da rodada de
revisão (`revision_pgsg_0_r1`); a submissão original permanece não
verificada.

**Adendo (30/09/2026).** A ressalva se confirmou. Com o código-fonte do
paper, cedido em 29/09, ficou estabelecido que os resultados publicados do
Tecator foram calculados sobre a **água**: a coluna 0 do `targets.csv`,
rotulada `Fat`, contém a água. A orientação aceitou o achado em 29/09. Com
isso, "erro de prosa" e "nenhum resultado do paper está comprometido" deixam
de valer; a resposta acima fica como registro do que se sabia em 03/09. A
decisão do ADR 004 para este trabalho não muda. Ver o adendo de 30/09 no
[ADR 004](../ADR/004-proveniencia-do-tecator.md).

---

### [x] 8. Semente algorítmica na grade principal — [trava o Estágio 5]
Aberta em: 2026-08-25
Respondida em: 2026-11-25

Os termos Δ são pareados por (conjunto, `seed_split`), mas os braços B1–B4
são estocásticos, então cada célula da grade tem também um `seed_algo`. Duas
opções: uma semente por célula (diagonal), mais barata; ou média sobre 3 a 10
sementes, que estreita o intervalo de confiança ao custo de 3× a 10× no tempo
de execução dos braços neurais.

Os testes de equivalência de H2–H4 só concluem com intervalo estreito dentro
da margem. Qual das duas o senhor prefere para a grade principal?

**Resposta (25/11):** diagonal. Um `seed_algo` por (conjunto, `seed_split`),
variando com a partição e igual para todos os braços dentro dela, senão o
pareamento quebra. O eixo `seed_algo` fica separado, na partição fixa (10
sementes na partição 100). A média dentro da grade principal misturaria duas
fontes de variação num número e encolheria a variância que o TOST tem de
representar. Registrado nos ADRs 020 e 021; falta o `final_grid.py` (item 5.3
do checklist de 25/11).

---

### [x] 9. Divisão 48/12 do Gasoline no protocolo da literatura — [trava o portão do Estágio 2]
Aberta em: 2026-09-21
Respondida em: 2026-09-29, pelo código

O paper (Seção 4.1) só diz "48/12 train-test split", sem dizer quais
linhas vão para cada lado. A documentação do pacote R `pls` não define
divisão para o gasoline; a vinheta usa 50/10 sequencial, não 48/12. Testei
as candidatas com o PLS H = 5 do paper: a divisão sequencial 48/12 dá R²
0,923, e `train_test_split(test_size=0.2, random_state=42)` do scikit-learn
dá R² 0,9752 e RMSE 0,1453, batendo com os 0,975 e 0,145 publicados. Isso
também bate com o "seed 42" citado na Seção 4.2. Propus essa divisão no
[ADR 010](../ADR/010-divisao-de-literatura-do-gasoline.md), mas é
inferência pelos números, não fonte escrita.

O código do pgsg_1 confirma essa divisão para o Gasoline? E, se a semente
42 for de uma divisão aleatória, a do Tecator no paper também era
aleatória, e não os 172 primeiros sequenciais que aprovamos em 01/09? Com
a mesma semente, o Tecator dá R² 0,9489, também diferente dos 0,919
publicados.

**Resposta (29/09, pelo código cedido, não por mensagem):** o código-fonte
do artigo, cedido em 29/09, divide com `train_test_split(test_size=0.2,
random_state=42)` **nos dois conjuntos**. Isso confirma o ADR 010 para o
Gasoline, agora com fonte no código, e responde a segunda parte: no Tecator
o artigo também usou a divisão aleatória com semente 42, e não a sequencial
172/43 (DIARIO de 29/09). Em 01/10 a orientação reproduziu o Gasoline com
H\* = 5 em 0,9752 / 0,1453. O ADR 010 segue "proposto": não houve aceite
escrito.

---

### [x] 10. Critério de número de componentes dentro da busca de intervalos do iPLS — [trava o portão do Estágio 2]
Aberta em: 2026-09-28 (reescrita no mesmo dia — a primeira versão descrevia
o mecanismo errado)
Respondida em: 2026-11-25

O `PLSArm` escolhe componentes pela regra de um erro-padrão, como o senhor
apontou em 14/09 e como o artigo de referência faz (`selectNcomp` do
pacote `pls`, método `onesigma`). O `mdatools` não oferece essa regra: o
`ncomp.selcrit` dele aceita só `"min"` (o default) e `"wold"`.

O ponto é onde esse critério age. Dentro do `ipls.forward`, **cada
intervalo candidato é ajustado e pontuado com o `ncomp.selcrit`**, e o
vencedor de cada passada sai do RMSE calculado com o número de componentes
que aquele critério escolheu para aquele intervalo. Medido no Tecator
(`seed_split` 0, teto 8, 20 intervalos):

| `ncomp.selcrit` | componentes por intervalo | bandas selecionadas |
|---|---|---|
| `"min"` | 5, 5, 4, 6, 4 | 20 |
| `"wold"` | 4, 2, 3, 5, 4, 3, 3 | 30 |

Ou seja: o número de componentes varia de intervalo para intervalo, e
trocar o critério **muda quais bandas são selecionadas**.

Consequência: mesmo fixando `glob.ncomp` no valor da nossa regra de um
erro-padrão — que é o que implementei —, ele funciona só como **teto**. A
complexidade que de fato decide a seleção continua vindo do critério do
mdatools. Alinhar de verdade exigiria aplicar a regra de um erro-padrão
dentro de cada candidato de intervalo, o que significa reimplementar por
fora a busca do pacote, e aí o argumento de "usar implementação
estabelecida" se perde.

Três saídas, e não sei qual o senhor prefere:

1. aceitar o `"min"` do mdatools dentro da seleção e declarar a divergência
   como limitação, mantendo o `glob.ncomp` como teto pela nossa regra;
2. usar `"wold"`, que é menos agressivo que o mínimo puro, se o senhor o
   considerar mais próximo da regra de um erro-padrão;
3. reimplementar a busca de intervalos por fora, para que a regra seja a
   mesma em todos os braços, abrindo mão da implementação de referência.

**Resposta (25/11):** opção 1. Ficar com o `"min"` do mdatools e declarar a
inconsistência. O mesmo princípio da pergunta 13, com viabilidade diferente:
alinhar o `ncomp.selcrit` exigiria reimplementar a busca do pacote, o que
destrói a razão de usar o pacote. "Alinhe o que é barato, declare o que não
é", e escrever essa frase, para não parecer arbitrário. A fazer no ADR 012
(item 3.5 do checklist de 25/11).

---

### [x] 12. Que critério deve escolher o número de intervalos do iPLS? — [trava o Estágio 2]
Aberta em: 2026-09-28
Respondida em: 2026-11-25

Implementei a escolha de `int.num` com a mesma regra de um erro-padrão do
PLS: entre os candidatos dentro de um erro-padrão do mínimo, fica o menor.
No PLS isso é parcimônia — menos componentes, modelo mais simples. No iPLS
**o sinal se inverte**, e eu não tinha percebido: menos intervalos
significa intervalos mais largos, logo mais bandas retidas. Medido no
Tecator, `seed_split` 0:

| `int.num` | largura | bandas selecionadas |
|---|---|---|
| 10 | 10 | 30 |
| 20 | 5 | 10 |
| 30 | 3 | 6 |

O menor `int.num` é o **menos** parcimonioso na grandeza que importa num
método de seleção, que é o número de variáveis. Nesse mesmo `seed_split` o
menor erro de CV estava em 25, a regra escolheu 10, e o R² no teste externo
caiu de 0,9710 (com 20) para 0,9415.

Não mudei nada, de propósito: trocar o critério depois de ver esses números
seria escolher regra olhando resultado. Deixei a regra atual declarada no
[ADR 012](../ADR/012-ipls-via-mdatools.md) com o defeito exposto, para o
senhor decidir entre:

1. manter como está (menor `int.num` dentro de um erro-padrão), aceitando a
   inversão como consequência declarada;
2. inverter o desempate — entre os candidatos dentro de um erro-padrão,
   ficar com o **maior** `int.num`, ou seja, o de menos bandas;
3. desempatar diretamente pelo número de bandas retidas, e não pelo número
   de intervalos;
4. argmin puro do erro de CV, sem regra de um erro-padrão neste
   hiperparâmetro.

Se a regra mudar, os números do iPLS no Tecator que registrei precisam ser
refeitos.

**Resposta (25/11):** opção 3. O desempate passa a ser pelo número de bandas
retidas: entre os candidatos dentro de um erro-padrão do mínimo, fica o que
retém menos bandas. A relação entre `int_num` e bandas não é monótona (15
intervalos retêm 35 bandas, mais que os 30 de 10), então as opções definidas
sobre `int_num` estavam no eixo errado. Assim os três braços de seleção ficam
na mesma regra e na mesma unidade. Não alargar a grade de `int_num`. O aviso
de borda passa a ser duplo: extremo da grade **e** menor número de bandas
disponível. A fazer (itens 3.1 e 3.3 do checklist de 25/11), e o piloto
clássico refeito depois (3.6).

---

### [x] 13. Escalonamento na seleção de intervalos do iPLS — [afeta a H5]
Aberta em: 2026-09-28
Respondida em: 2026-11-25

O `mdatools` pontua os intervalos com `center = TRUE, scale = FALSE`, que é
o default dele. O `PLSRegression` que ajusta o modelo final autoescala, que
é o default do scikit-learn e o que o nosso PLS (A1) usa. Então os
intervalos são escolhidos sob uma métrica e o modelo é ajustado sob outra.

Medi o tamanho do efeito no Tecator, `int.num = 20`, seis `seed_split` da
faixa exploratória:

| `seed_split` | Jaccard entre as duas seleções | R² (FALSE) | R² (TRUE) |
|---|---|---|---|
| 0 | 0,333 | 0,9710 | 0,9669 |
| 1 | 0,500 | 0,9549 | 0,9526 |
| 2 | 0,750 | 0,9735 | 0,9712 |
| 3 | 1,000 | 0,9722 | 0,9722 |
| 4 | 0,182 | 0,9685 | 0,9651 |
| 5 | 1,000 | 0,9710 | 0,9710 |

Na acurácia não muda nada — terceira casa decimal, sem vencedor
consistente. Mas o Jaccard médio entre as duas configurações é 0,63: mais
de um terço do conjunto de bandas muda só por causa dessa opção.

É isso que me preocupa. A H5 é sobre reprodutibilidade do conjunto de
bandas, medida por Jaccard. Se uma opção de escalonamento não declarada
move o Jaccard nessa magnitude, parte do que eu atribuiria ao método pode
ser efeito de um default de pacote.

Deixei `scale` como parâmetro, com o default `FALSE` do pacote preservado,
sem mudar nada. Eu defenderia alinhar o seletor ao regressor
(`scale = TRUE`), porque o intervalo deveria ser escolhido sob a mesma
geometria em que o modelo será julgado. O argumento contrário é que
`FALSE` é o default da implementação de referência, e o pipeline manda
preferir implementação estabelecida. O senhor prefere qual?

(Descartei desligar o autoescalonamento do nosso PLS no A3: aí o A3
deixaria de usar o mesmo regressor do A1, e a decomposição perderia a
propriedade de os braços diferirem por exatamente uma característica.)

**Resposta (25/11):** alinhar o seletor ao regressor, `scale = TRUE`. A H5 é
sobre reprodutibilidade de seleção, e um default de pacote que move o Jaccard
em 0,63 não pode ficar dentro da métrica principal sem declaração. "Preferir
implementação estabelecida" quer dizer o algoritmo dela, não o default de
pré-processamento quando o protocolo em volta já fixou o pré-processamento. A
fazer (item 3.2 do checklist de 25/11).

---

### [x] 14. Os ajustes do parecer de 01/10 no protocolo — [trava o congelamento e o Estágio 3]
Aberta em: 2026-10-27
Respondida em: 2026-11-12

O parecer de 01/10 pediu três mudanças de desenho. Elas estão no
`PROTOCOLO.md`, seção "Hipóteses e braços", como proposta. Cinco pontos
precisam do aval da orientação (o quinto acrescentado em 05/11):

1. **H8, nova:** Δ_aprendizado = R²(B4) − R²(B2) equivalente a zero por
   TOST. A proposta não tinha hipótese para esse termo.
2. **A correção do B5:** das três que o parecer oferece, a proposta é
   escalar os logits iniciais por um fator `c < 1`, de modo que a distância
   entre os dois primeiros logits fique na ordem do que o treino consegue
   mover (~2, contra 11,5 hoje), com `c` fixado nas sementes de exploração.
   **Acréscimo (05/11):** os ~2 são, na maior parte, encolhimento pelo
   decaimento na porta. Com a porta isenta, o deslocamento é de ~0,3 no
   Tecator e ~0,7 no Gasoline. O critério precisa dizer em qual dos dois
   se baseia.
3. **O braço B2':** a porta corrigida congelada, acréscimo deste trabalho,
   para que B5 e o braço com que é comparado difiram só pelo gradiente.
4. **A H6:** o parecer pede para reinterpretar a H5; a mesma leitura parece
   valer para a H6 (B4 contra B3 em reprodutibilidade), porque a vantagem
   pode vir da saturação do prior.
5. **Acréscimo (05/11): a porta isenta de decaimento no B3 e no B5.** O
   PROTOCOLO separou o B4 em B4-fiel (porta com decaimento, como no artigo)
   e B4-limpo (porta isenta). A proposta é que o B3 e o B5 usem a porta
   isenta, porque nas comparações eles acompanham o B4-limpo.

**Resposta (30/10 e 12/11):** em 30/10, sobre a H8: "Sim, ajuste", com
três mecanismos candidatos para Δ_aprendizado ≈ 0 e as medidas que os
distinguem; e os dois B4, o fiel e o limpo, escolhidos no protocolo antes
de rodar. Em 12/11: a porta isenta no B3 e no B5, aceita (o L2 na porta é
um regularizador duplicado e não declarado); o critério do `c` pela porta
isenta, por conjunto, com `c` como eixo varrido e grade declarada; e, sobre
o resto, "ela fica reduzida ao B2' e à extensão da reinterpretação à H6,
que eu confirmo também: a extensão à H6 é sua inferência e está correta"
(registro no PROTOCOLO, "Decisões em aberto").

---

### [x] 15. Prazo do congelamento do protocolo — [trava o congelamento]
Aberta em: 2026-10-27
Respondida em: 2026-11-25

O protocolo estava marcado para congelar na semana 11 (~27/10). O Estágio 2
está incompleto (só o iPLS implementado), o Estágio 3 não começou, e a
mudança de desenho do parecer ainda não foi aprovada. O prazo se mantém?

**Resposta (25/11):** a semana 11 passou; o congelamento vem depois da
receita. Nas palavras da orientação: "me manda o PROTOCOLO para congelamento
quando o 4 fechar — não espere o 5 para isso" (o passo 4 é a receita, com o
4.000 e o plano B; o 5 é `c_TOST`, varredura e grade).
