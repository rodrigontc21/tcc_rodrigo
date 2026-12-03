# Diário de bordo

## 2026-08-20

**Feito**
- Estrutura do repositório criada (docs/src/tests/notebooks/results)
- Ambiente virtual configurado + bibliotecas básicas instaladas
- Git local + repositório remoto no GitHub conectados, primeiro commit e push
- Notebook exploratório: primeiro contato com o Tecator

**Problema resolvido**
Python 3.14 quebrava o scikit-fda: o módulo `distutils` foi removido a partir
do 3.12 e a dependência `skdatasets` ainda o utiliza. Migrado o venv para
Python 3.12.10. As duas versões convivem no sistema.

**Observações do dado (Tecator via scikit-fda)**
- X: (215, 100) — 215 amostras, 100 bandas
- Eixo espectral: 850 a 1050 nm
- Alvos disponíveis: fat, water, protein
- fat: 0.9 a 49.1% | water: 39.3 a 76.6% | protein: 11.0 a 21.8%
- Espectros têm formato muito parecido entre si, com pico dominante em ~975 nm
  (O–H, água) e um ombro discreto em ~930 nm (C–H, gordura — a região que o
  modelo do grupo prioriza)
- Distribuição do alvo é irregular, concentrada em 5–15% com cauda até 50%.
  Reforça a necessidade de múltiplas partições (10 seed_split do protocolo)

**Pendência aberta**
O paper (pgsg_0) descreve a gordura variando de 7% a 76%, mas a fonte que
carreguei dá 0.9% a 49.1%. Provável variante diferente do dataset (o Tecator
circula em versões com 215 e 240 amostras). Investigar no Estágio 1 —
candidato a ADR sobre proveniência dos dados.

**Próximo**
Estágio 0 — protocolo de avaliação único, interface `Arm`, contrato `Result`,
dois eixos de semente.

## 2026-08-24

**Feito**
- pytest 9.1.1 instalado, `requirements.txt` regravado
- Estágio 0 implementado: `src/tcc/data.py`, `src/tcc/protocol.py`,
  `src/tcc/arms/base.py`, `src/tcc/arms/mean.py`, `tests/test_protocol.py`,
  `pytest.ini`
- Os dois critérios de aceitação do pipeline passando (braço trivial
  atravessa `evaluate` e produz `Result` válido; dois braços com a mesma
  `seed_split` recebem a mesma partição), mais um terceiro teste

**Decisões de projeto**
- As folds da CV interna derivam de `seed_split`, não de `seed_algo`. Assim
  variar `seed_algo` mede instabilidade algorítmica pura, sem misturar com
  mudança de folds — e todos os braços ensaiam sobre exatamente as mesmas
  folds, que é o que torna a comparação entre eles legítima.
- `Arm.fit()` não recebe `X_test` nem `seed_split`. Vazamento do teste
  externo deixa de ser questão de disciplina do programador e vira
  impossibilidade de tipo: o braço não tem como enxergar o que não lhe é
  passado. Mesma lógica para `seed_split` — só `evaluate` conhece essa
  semente, e é ela quem deriva as folds e as injeta.
- Nenhum RNG global. `SeedSequence(seed_split).spawn(2)` gera dois streams
  independentes, um para a partição e outro para as folds, sem que o avanço
  de um mexa no outro. `seed_algo` alimenta um terceiro gerador, separado.
- `rmse_cv` virou propriedade de `FittedArm`, não cálculo de `evaluate`. Só
  o braço sabe o erro da própria CV interna — o protocolo não tem como
  recalculá-lo sem replicar a busca de hiperparâmetro de cada método.
- `IdentityPreprocessor` como placeholder, mas já com `fit`/`transform`
  separados e ajustado só no treino. O ponto de encaixe fica no lugar certo
  desde agora, para que trocar pela transformação real no Estágio 1 não
  exija mexer em `evaluate`.

**Próximo**
Auditoria do que foi escrito, antes de seguir para o Estágio 1.

## 2026-08-25

**Feito**
- Auditoria do Estágio 0 contra os documentos de `docs/`
- Achado crítico corrigido e verificado

**O achado crítico**
`test_deterministic_arm_is_invariant_to_seed_algo` usava o `MeanArm`, que
ignora `rng_algo` por completo. O teste passava por construção: não havia
aleatoriedade nenhuma para o `seed_algo` perturbar, então a invariância era
trivial e o invariante que o nome promete proteger ficava desprotegido. Na
prática, se `evaluate` passasse `cv_rng` no lugar de `algo_rng` para
`arm.fit`, a suíte inteira continuaria verde e os dois eixos de semente
ficariam entrelaçados sem nenhuma detecção.

Correção: braço-sonda estocástico (`RandomArm`) em `tests/`, cobrindo três
invariantes — reprodutibilidade com as mesmas sementes; `seed_algo`
diferente muda `y_pred` mantendo `test_idx`; `seed_split` diferente muda a
partição.

Verificação por mutação: com `algo_rng` trocado por `cv_rng`, o resultado
foi `1 failed, 5 passed` — falhou exatamente o teste novo, e os dois
`y_pred` saíram idênticos apesar de `seed_algo` diferente. Desfeita a
mutação, `6 passed`. Confirmação empírica de que a suíte anterior era cega
ao bug.

**Pendências abertas** (para o protocolo congelado, semana 11)
- `test_size` está em 25%; o paper de referência usou 20%. Com o Gasoline
  (n=60), 25% deixa só 15 amostras de teste e o R² fica instável.
- A partição não é estratificada por quantil de `y`. Sem isso, uma partição
  azarada pode deixar o teste com faixa estreita do alvo.

**Achados não-críticos da auditoria**

| Achado | Volta em |
|---|---|
| Pré-processador ajustado fora das folds internas — vaza se for entre-amostras | Estágio 1 |
| Folds injetadas mas não auditáveis; braço pode usar CV própria sem detecção | Estágio 2 |
| `n_fits` autodeclarado pelo braço — orçamento é sistema de honra | Estágio 2 |
| `predict` vê `X_test`; `load()` pública permite reconstruir `y_test` | limitação conhecida |
| `PROTOCOLO.md` vazio porém citado como norma no código | semana 11 |
| Variante do Tecator congelada sobre pendência aberta | pergunta nº 5 |

**Próximo**
Estágio 1 — camada de dados e pré-processamento real. Começa em 01/09.

## 2026-08-27

**Feito**
- Vistoria completa do repositório em sessão nova, sem o histórico de quem
  escreveu o código
- Verificação por mutação do achado crítico refeita de forma independente,
  com o mesmo resultado registrado em 25/08
- Quatro achados novos, nenhum crítico:
  - `docs/ADR/` não existia, embora o README o listasse — resolvido
  - `requirements.txt` gravado em UTF-16 pelo `pip freeze >` do PowerShell;
    o GitHub tratava como binário e não mostrava diff — regravado em UTF-8
  - `assert abs(r2) < 0.2` com limiar arbitrário; funciona hoje por a
    `seed_split=0` ser benigna, mas quebraria sob mudança de `test_size` —
    anotado
  - O histórico git não sustenta a narrativa da auditoria: o commit de
    código já contém o `RandomArm`, então o estado pré-correção nunca
    existiu no repositório e a mutação não é reconstruível a partir do
    histórico
- Três ADRs escritos: 001 folds derivando de `seed_split`, 002 `rmse_cv`
  como propriedade de `FittedArm`, 003 omissão do campo `rmse`
- `docs/` reorganizado: material de estudo movido para `docs/estudo_rodrigo/`
- `CONCEITOS.md` escrito — treino/teste, semente, validação cruzada, como
  material de consulta
- A pedido da orientação, `scripts/run_mean_baseline.py` criado e o
  `MeanArm` rodado no Tecator em 10 `seed_split`

**Resposta da orientação (27/08)** — quatro critérios de avaliação, com
quatro pedidos derivados:

1. Aderência ao protocolo único — verificar se o pré-processamento é
   ajustado só no treino e se `evaluate` não fixa hiperparâmetros que o
   braço deveria escolher. Ambos confirmados no código.
2. Justiça dos braços clássicos — Estágio 2. Mas surge uma decisão de
   arquitetura antecipada: validar CARS e GA-PLS contra valores publicados
   exige reproduzir o protocolo daqueles artigos, que no Tecator costuma
   ser a divisão padrão do conjunto, não partição aleatória repetida.
   Serão necessários dois modos na `evaluate()`: o protocolo único, para a
   decomposição, e um modo "protocolo da literatura", usado exclusivamente
   no portão de validação e nunca na grade.
3. Separação dos eixos — correto, mas falta o teste anti-réplica do
   checklist.
4. Resultados brutos — diagnóstico específico: o R² tem que ser
   ligeiramente negativo, nunca 0,000. Se der zero exato, a média está
   sendo calculada no teste, e isso é vazamento na métrica. O RMSE deve
   ficar próximo do desvio-padrão de `y`.

**Correção conceitual recebida**
A H5 é sobre reprodutibilidade da seleção de bandas, medida por Jaccard,
não sobre variabilidade do erro entre partições. São grandezas diferentes,
e a confusão apareceria no manuscrito.

## 2026-08-28

**Feito** — três das quatro tarefas da orientação:

**Piso de ruído de partição.** Baseline da média rodado no Tecator com 100
`seed_split` (com 10, a estimativa da própria dispersão é instável).
Resultados: RMSEP com média 12,6858 e desvio-padrão 0,9761; R² com média
-0,0291 e desvio-padrão 0,0382; R² negativo em todas as 100 partições,
máximo -0,0000 — o diagnóstico de vazamento na métrica passa. A média do
RMSEP bate com o desvio-padrão da gordura no Tecator (~12,7), como
esperado de um preditor de média. O desvio-padrão do R² (0,0382) é a
âncora empírica da margem δ do TOST, que até aqui não tinha critério
objetivo: nenhum efeito da decomposição menor que esse piso é
interpretável. Pendência: repetir nos outros três conjuntos quando
entrarem — Gasoline é do Estágio 1, e Mango e bioprocesso dependem da
pergunta nº 4.

**Sonda de vazamento com y permutado.** `PermutedYArm` implementado como
decorador de qualquer braço: embaralha `y_train` com `rng_algo`, deixa
`X_train` intacto, delega o resto ao braço interno. Com o alvo permutado
não existe relação X→y, então R² apreciavelmente acima de zero denunciaria
vazamento no caminho de X — o que o baseline da média não detecta, por
nunca tocar em X.

Os resultados saíram idênticos aos do `MeanArm`, o que levantou a suspeita
de a permutação não estar acontecendo. Verificado: era a matemática, não
bug. A média é invariante a permutação, então o `MeanArm` é
estruturalmente cego ao decorador. A prova veio em três partes — um
`SpyArm` capturando o `y_train` entregue (mesma multiset, ordem
diferente); um `FirstYArm` sensível à ordem, cuja saída muda sob
permutação; e verificação por mutação (permutação desativada → os dois
testes novos falham, `2 failed, 7 passed`; revertida → `9 passed`). O
teste antigo continuou verde sob a mutação, corretamente: pela mesma
invariância, ele é cego a esse ponto — os dois novos cobrem o ponto cego.

**Teste anti-réplica.** Item do checklist do pipeline. `_result_key`
deriva um SHA-256 de `test_idx` + `y_pred`. Três testes: chaves distintas
entre 10 `seed_split` para qualquer braço; chaves idênticas ao variar
`seed_algo` em braço determinístico, com o motivo no docstring — exceção
declarada em código, não conhecimento tácito; e chaves distintas ao variar
`seed_algo` no `RandomArm`, para que a exceção não mascare propagação
quebrada em braços estocásticos.

Verificação por mutação: com `evaluate` ignorando `seed_split`,
`2 failed, 10 passed` — o teste novo e o
`test_seed_split_varies_partition_with_fixed_seed_algo`, dupla detecção do
mesmo defeito por mecanismos diferentes. Revertido, `12 passed`.

**Padrão que se repete**: um invariante testado apenas com braço
insensível ao mecanismo é proteção ilusória. Ocorreu no achado crítico de
25/08 e de novo na sonda de permutação.

**Pendente**: a quarta tarefa — dois modos de protocolo na `evaluate()`. É
decisão de arquitetura que muda a assinatura da função e precisa ser
desenhada antes do Estágio 2.

**Próximo**
Estágio 1 em 01/09 — escolher o pré-processamento. A escolha determina se
o contrato muda: SNV é por espectro e não vaza; métodos entre-amostras
vazam para a CV interna com o ajuste na posição atual.

## 2026-09-01

**Reunião de orientação — respostas obtidas**
- Pré-processamento: SNV costuma dar resultados melhores, mas testar os
  dois (SNV e derivada) e escolher empiricamente. Se a combinação SNV
  seguido de derivada for melhor, pode usar. Isso muda o Estágio 1 de
  "escolher um e registrar" para "comparar e decidir com evidência".
- Tarefa D (dois modos de protocolo): desenho aprovado — segunda função em
  arquivo separado, com tipo de retorno distinto, núcleo compartilhado.
- Divisão fixa: usar a mesma divisão do paper (172/43) para todos os
  braços validados contra a literatura.
- Faixa de gordura: sem confirmação, mas suspeita de que o pacote R seja a
  causa. Orientação para investigar.

**Pendente**
A pergunta sobre o pré-processamento do B4 (Z-score do paper versus o
escolhido para os demais braços) não foi feita. Fica para o Estágio 3.

## 2026-09-03

**Investigação da proveniência do Tecator**

`PLSArm` implementado (`src/tcc/arms/pls.py`), cumprindo o contrato `Arm`,
com busca de componentes por CV interna ou `n_components` fixo.

**Tentativa de reproduzir o resultado publicado.** Script
`scripts/validate_against_paper.py` com o protocolo do paper (172/43
sequencial, H=10, Z-score no treino): obtido R² = 0,9604 contra 0,919
publicado, RMSE normalizado 0,2041 contra 0,296. Sensibilidade em 200
partições aleatórias: R² = 0,9491 ± 0,0144, com o valor do paper caindo
no percentil 5. O resultado publicado é alcançável nesta fonte apenas
numa partição atipicamente desfavorável.

**Verificação da coluna de alvo** (`scripts/check_targets.py`): as três
colunas somam 99,03% em média; gordura × água têm correlação -0,9881;
`as_frame=True` nomeia as colunas explicitamente como
`['fat', 'water', 'protein']`. A coluna 0 é gordura de fato.

**Verificação independente no R.** R instalado no WSL (exigiu
`libcurl4-openssl-dev`, `libssl-dev`, `libxml2-dev` para o `RCurl`
compilar). `fda.usc` carregado direto, sem passar pelo Python: Fat
0,90–49,10, Water 39,30–76,60, Protein 11,00–21,80 — idêntico ao que o
`scikit-fda` entrega. A ponte Python→R é fiel.

**Achado sobre a fonte citada no paper.** O manual oficial do pacote R
`pls` lista quatro datasets embutidos — yarn, oliveoil, gasoline e
mayonnaise. Tecator não está entre eles, embora o Data Availability do
paper o cite como fonte.

**Conclusão da investigação.** A divergência não vem de coluna trocada,
nem de transformação na ponte Python→R. O máximo que o paper reporta para
gordura (76) coincide quase exatamente com o máximo da água nesta fonte
(76,6), o que sugere imprecisão na descrição do dataset no paper. Enviado
à orientação com as evidências.

**Próximo**
Estágio 1 — comparar SNV, derivada e a combinação dos dois, usando o
`PLSArm` como avaliador.

## 2026-09-15

**Nota de abertura**
~11 dias sem registrar desde a última entrada (03/09), por causa de um
hiato de commits. O que segue é um resumo consolidado desse período, sem
granularidade diária.

**Feito**

**Camada de dados.** Os 4 loaders implementados em `src/tcc/data.py`
(tecator, gasoline, mango, bioprocess), com o alvo selecionado por nome e
hash de proveniência.

**Piso de ruído.** Rodada do `MeanArm` nos 3 conjuntos novos (gasoline,
mango, bioprocess) — o Tecator já havia rodado em 28/08, registrado na
entrada daquele dia. Resultados dos 4 conjuntos em
`results/mean_baseline_*`.

**Teste permanente do diagnóstico de R².**
`test_mean_arm_r2_offset_matches_theory` passa a verificar R² ≈ −1/n_test
para o `MeanArm`, com verificação por mutação.

**Dois modos de protocolo.** Módulo `src/tcc/validation.py` e ADR 005:
separação formal entre `evaluate()`, que serve à grade principal, e
`evaluate_against_literature()`/`scripts/validate_against_paper.py` (split
fixo 172/43 do Tecator, `n_components=10` fixo, sem passar pela busca de
hiperparâmetros). Testes em `tests/test_validation.py`.

**Troca com o orientador via WhatsApp (14/09).** Respondeu aos 6 pontos
sobre o piso de ruído, confirmou `test_size = 0.25` uniforme, apontou que a
seleção de componentes do PLS usava argmin puro em vez da regra de um
erro-padrão, e definiu Glicose como alvo do bioprocess.

**PROTOCOLO.md.** Seção Partição atualizada, registrando a confirmação do
orientador sobre `test_size = 0.25` uniforme.

**Regra de um erro-padrão no PLS.** Implementada em `PLSArm._search`, com
testes e verificação por mutação em `tests/test_pls.py`.

**Pré-processamento revisitado.** Nova rodada de
`scripts/compare_preprocessing_tecator.py` com a regra corrigida: a
conclusão anterior (SNV→derivada vence) se reverteu — agora SNV sozinho
empata ou vence (Δ R² = −0,0009, p = 0,27). Ainda não comunicado ao
orientador; a seção Pré-processamento do `PROTOCOLO.md` segue pendente de
atualização, de propósito, aguardando a resposta dele.

**ADRs de curadoria.** ADR 006 (curadoria do Mango, corte da safra 5) e
ADR 007 (alvo do bioprocess = Glicose), ambos com status proposto. Nenhum
implementado em código, aguardando aprovação do orientador.

**Commit consolidado.** Hoje (15/09), descoberto o hiato de ~2 semanas sem
commit; feito commit consolidado de todo o trabalho acima e push para o
GitHub.

## 2026-09-16

**Verificação independente do ADR 007.** Os números do bioprocess foram
reconferidos direto do cache Arrow do HuggingFace, sem passar pelo loader
do projeto: 6.960 espectros no conjunto bruto (train 4.849 + validation
1.409 + test 702), 488 sem rótulo de glicose, 6.472 restantes, 1.870
canais espectrais e exatamente 8 alvos com os nomes esperados; glicose de
0,0 a 19,99. Todos batem com o ADR e com o pino de `tests/test_data.py`.

**ADRs 006 e 007 enviados à orientação** (15/09, WhatsApp), com o
documento em anexo e não só o resumo, como o orientador havia exigido.
Resposta dele: daria uma olhada no dia seguinte. Continuam com status
proposto.

**Pergunta 6 identificada como o bloqueio real do Estágio 2.** A tabela de
decisões em aberto do `PROTOCOLO.md` aponta a pergunta 6 (linguagem dos
braços clássicos) como bloqueio do Estágio 2, e a `PERGUNTAS.md` não tem
registro de envio dela — está aberta desde 20/08 sem nunca ter sido
perguntada.

**Migração do ambiente para o WSL.** O projeto passou a rodar em Ubuntu
24.04 sob WSL, com venv em `~/venv-tcc`, fora do repositório. Os arquivos
do projeto continuam no sistema de arquivos do Windows, alcançados por um
link simbólico (`~/tcc`), decisão deliberada para não quebrar o acesso
externo aos arquivos. Critério de aceite cumprido: os 56 testes passam no
ambiente novo. Efeitos colaterais resolvidos no caminho: identidade e
credenciais do git reconfiguradas do lado Linux, e o BOM que vinha do
PowerShell deixou de aparecer.

**Ponte com o R validada (spike da pergunta 6).** R atualizado de 4.3.3
para 4.6.1 pelo repositório do CRAN — o do Ubuntu está parado no 4.3.3 e o
`rpy2` 3.6 exige R ≥ 4.5, o que causava erro de símbolo ausente ao
carregar a biblioteca. Instalados `rpy2` 3.6.7 em modo API, `mdatools`
0.16.0 (iPLS) e `plsVarSel` 0.10.0 (CARS, GA-PLS, VIP), com `pls` 2.9-0
como dependência.

**Achado a registrar sobre os pacotes R.** Carregar `mdatools` e
`plsVarSel` juntos causa mascaramento de nomes: `pls::crossval` mascara
`mdatools::crossval` e o `plsVarSel` sobrescreve um método S3 do `pls`.
As chamadas precisam usar namespace explícito, sob pena de a função
executada depender da ordem dos `library()`.

**requirements.txt regenerado** no ambiente Linux: entram `rpy2`,
`rpy2-rinterface` e `rpy2-robjects`; saem `pywinpty` e `win32_setctime`,
que só existem no Windows.

**ADR 008 escrito** propondo os braços clássicos via pacotes R, com VIP em
Python, o `rpy2` isolado atrás da interface `Arm` e as versões registradas
como proveniência. Status proposto, nenhum braço implementado.

**Próximo**
Aguardar a orientação sobre dois pontos já enviados: a reversão do
pré-processamento (SNV vs. SNV→derivada) e a aprovação dos ADRs 006 e
007. Enviar o ADR 008 e, depois, aguardar a aprovação dele. Pendência
interna detectada hoje: a seção "Protocolo da literatura" do
`PROTOCOLO.md` ainda diz "implementação pendente", mas
`src/tcc/validation.py` já implementa `evaluate_against_literature()` —
corrigir quando o protocolo for atualizado.

## 2026-09-17

**ADRs 006 e 007 aceitos pela orientação**, cada um com uma exigência
cumprida antes da aceitação.

**ADR 006 — Mango, safras 1–4.** Exigência: a coluna `Set`
(Cal/Tuning/Val Ext) não pode ser descartada junto com o filtro. Os papers
originais não usam partição aleatória, usam essa divisão, e ela é
necessária no modo "protocolo da literatura" do Estágio 2 (ADR 005).
Resolvido com um campo novo em `Dataset`, `metadata: dict | None` (`None`
nos outros três conjuntos), que `_load_mango()` popula com
`{"Set": ...}`. Implementado: filtro `Season != 5` em `_load_mango()` e
pino `EXPECTED["mango"]` de 12.011 para 11.691 amostras em
`tests/test_data.py`. Novo `sha256` do `Dataset` (cobre X, eixo e DM; a
coluna `Set` não entra no hash), conferido como determinístico em duas
cargas:
`5b829645f407864de6b2a2c90ca2eee7ac0a963baef4aa76d8fca0bbaf8dbb36`.

**ADR 007 — glicose no bioprocess.** Exigência: a distribuição dos 488
espectros sem rótulo de glicose contra qualquer metadado disponível, para
distinguir ausência aleatória de ausência estruturada — esta introduziria
viés de seleção, ao contrário do corte por safra do Mango. O schema do
`bioprocess_substrates` não expõe corrida nem condição experimental, só
as colunas espectrais, os 8 alvos e a partição treino/validação/teste do
cache. A ausência foi cruzada com essa partição (qui-quadrado), com a
ordem das linhas (sequências de ausência, teste de permutação) e com os
outros 7 alvos (Mann-Whitney, correção de Bonferroni).

Conclusão: a ausência não é aleatória pura — EnPump e fosfato total são
significativamente mais altos onde falta a glicose —, mas também não é
um bloco, uma corrida ou um split inteiro. Fica como limitação declarada,
não correção no loader: a faixa de EnPump e fosfato altos fica
sub-representada no conjunto avaliado, e as conclusões para glicose valem
para essa distribuição de condições. Em `_load_bioprocess()`, o
comentário "PROVISÓRIO" deu lugar a um comentário definitivo, citando o
ADR 007 e registrando a limitação.

**Pergunta 4 respondida.** Mango e bioprocess vêm de fontes públicas, com
a curadoria aprovada (ADRs 006 e 007). Sai da fila da `PERGUNTAS.md`.

**Causa raiz da reversão do pré-processamento.** A vantagem do
SNV→derivada na primeira rodada (R² 0,9699 contra 0,9658, p≈0,01) não era
efeito do pré-processamento: era a instabilidade do argmin puro na
seleção do número de componentes do PLS. O teste pareado estava
aritmeticamente correto, mas comparava dois pré-processamentos com o
número de componentes escolhido de forma ruidosa por cima. Corrigido o
seletor (regra de um erro-padrão), o efeito desaparece.

Registrado no `PROTOCOLO.md`: escolha revertida para SNV puro. Com o
seletor corrigido, SNV 0,9689 contra 0,9680 do SNV→derivada (ΔR² =
−0,0009, p=0,27; ΔRMSEP p=0,26) — sem diferença a defender, e a
parcimônia decide: um passo a menos no pré-processamento. A derivada
sozinha fica nitidamente pior (0,9445). O desvio-padrão do R² do SNV
entre partições caiu de 0,0125 para 0,0068 com a regra nova, e o RMSEP
médio também melhorou (2,2159 → 2,1285). A evidência vem só das
`seed_split` 0–29, disjuntas da grade final. A troca do default de
`evaluate()` continua adiada para o início do Estágio 2.

## 2026-09-18

**Eixo do Tecator (adendo ao ADR 004).** A orientação apontou que o
loader do pgsg_1 reconstrói o eixo com `np.linspace(850, 1050, 100)`
(passo de 2,0202 nm), quando o instrumento tem passo de 2 nm exatos de
850 a 1048 nm. Verificação local: o nosso loader não usa `linspace`, mas
herda o mesmo eixo — o `skfda` repassa o `argvals` do `fda.usc`, que já
vem assim. Nem a fonte primária (StatLib) nem o paper definem a posição
dos canais; a faixa 850–1048 nm é indicação da orientação, sem fonte
escrita localizada.

Decisão: o eixo passa a 850–1048 nm em passo de 2 nm. O `sha256`
continua calculado sobre o eixo da fonte, e o loader confere que a fonte
ainda entrega o `linspace` antes de substituí-lo — falha se ela mudar.
Nenhuma métrica muda, porque nenhum braço usa o eixo; muda o comprimento
de onda atribuído a cada canal, em até 2 nm no fim da faixa. A "banda de
931 nm" do paper é o canal 40 (930,81 nm no eixo `linspace`, 930 nm no
novo), então comparações com bandas publicadas se ancoram no índice do
canal, não no valor em nm. Teste:
`test_tecator_axis_is_850_to_1048_in_2nm_steps`.

**Achado: réplicas vazando entre treino e teste (ADR 009).** Revisando a
análise dos 488 espectros sem glicose do ADR 007, apareceu uma estrutura
que o protocolo não tratava: no bioprocess, linhas vizinhas com os 8
alvos idênticos ocorrem muito acima do acaso — várias medições da mesma
amostra física. `evaluate()` sorteava treino, teste e folds espectro a
espectro, então uma réplica podia cair no treino e outra da mesma amostra
no teste: o R² de qualquer braço ficava inflado e o piso de ruído,
subestimado.

Diagnóstico estendido aos 4 conjuntos, comparando alvos idênticos em
linhas vizinhas com pares de linhas sorteados:
- Tecator: 7 pares vizinhos com (fat, water, protein) idênticos, 3,3%
  dos vizinhos contra 0,17% ao acaso; 2 deles com espectro também
  idêntico. Repetições distantes são compatíveis com coincidência (alvos
  com uma casa decimal).
- Gasoline: 1,7% contra 1,2% — sem evidência de réplicas.
- Mango: 48% dos vizinhos repetem o DM, contra 0,02%; repetições
  distantes trazem os mesmos metadados em 738 de 749 casos. Em geral 2
  leituras por fruto, até 6.
- Bioprocess: 5.089 blocos de linhas vizinhas idênticas, mas só 3.433
  composições distintas — a mesma composição reaparece em linhas
  distantes.

**Decisão proposta.** Réplicas da mesma amostra física nunca ficam em
lados diferentes, nem entre treino e teste, nem entre folds da CV
interna. `Dataset` ganha o campo `groups`, preenchido por conjunto na
camada de dados: Tecator por linhas vizinhas com os três alvos idênticos;
Gasoline sem grupos; Mango por DM idêntico com os mesmos metadados;
bioprocess pela composição dos 8 alvos. Algoritmo: cada grupo é
representado por uma linha fixa, a ordem dos grupos vem da posição desse
representante na permutação de `seed_split`, e teste e folds são
preenchidos com grupos inteiros até o tamanho-alvo. Com grupos unitários,
a partição é idêntica à anterior.

**Implementado** em `src/tcc/protocol.py` (partição e folds),
`src/tcc/data.py` (`groups` em cada loader) e `src/tcc/validation.py`
(folds internas do modo literatura; a divisão 172/43 continua fixa, e
nenhum par de réplicas do Tecator atravessa essa fronteira). Testes:
nenhum grupo atravessa treino/teste nos três conjuntos com réplicas,
nenhum grupo atravessa folds, grupos unitários reproduzem a partição
antiga, e ausência de viés por tamanho de grupo. O teste pode passar do
alvo em até o tamanho de um grupo menos um: Tecator 54 a 55, Mango 2.923
a 2.928, bioprocess exato em 1.618.

**Viés de tamanho de grupo, detectado e corrigido.** A primeira versão
ordenava os grupos pela primeira aparição de qualquer membro, o que
favorecia grupos grandes: no Mango, frutos com 6 leituras ocupavam 54% do
teste, contra 32% do conjunto. O teste de teoria do R² detectou o desvio;
a versão final ordena pelo representante fixo.

**Diagnóstico de R² muda de forma.** Para o `MeanArm`, a média do R²
passa a ser ≈ −1/n_ef, com n_ef o tamanho efetivo de Kish do teste, e não
−1/n_test. Com o split antigo, a teoria "por linhas" parecia bater porque
o vazamento correlacionava as médias de treino e teste.

**ADR 007 passa a contar amostras, não espectros.** Como as réplicas não
são independentes, a análise dos 488 foi refeita por amostra: agrupando
réplicas vizinhas, os 6.960 espectros correspondem a 5.089 amostras (um
teto, já que a identificação é aproximada), e os 488 sem glicose, a 355.
Por split: 6,88% (treino), 7,64% (validação), 6,17% (teste), χ²=1,59,
p=0,45. A sequência mais longa sem glicose tem 3 amostras. EnPump quase
dobra nas amostras sem glicose (1,39 contra 0,76) e o fosfato total sobe
de 3,91 para 4,60. Contando espectros, o extrato de levedura aparecia
como significativo (p=0,0017); contando amostras, deixa de ser (p=0,13).

**Números desatualizados.** Os valores do `PROTOCOLO.md` foram calculados
com a partição anterior. Recalculados com a agrupada:
- Piso de ruído (dispersão relativa do RMSEP do `MeanArm`, 100
  `seed_split`): Mango de 0,95% para 1,60%, bioprocess de 0,96% para
  1,25%; Tecator praticamente igual (7,7%); Gasoline não muda. A
  diferença entre conjuntos na seção da margem δ cai de "mais de 10×"
  para cerca de 7×.
- Pré-processamento no Tecator (`seed_split` 0–29): SNV 0,9686,
  SNV→derivada 0,9688, ΔR² = +0,0003, p = 0,76. O empate continua, e o
  SNV puro por parcimônia se mantém.

**Limitação.** A identificação das amostras é aproximada, porque Mango e
bioprocess não expõem identificador. Réplicas não detectadas continuariam
vazando; coincidências agrupadas por engano só tornam a partição mais
conservadora.

**Pendente**
- ADR 009 com status proposto, aguardando aprovação da orientação. O
  código já está implementado.
- Atualizar os números do `PROTOCOLO.md` e regenerar
  `results/mean_baseline_{tecator,mango,bioprocess}.*`,
  `results/permuted_y_tecator.*` e
  `results/preprocessing_comparison_tecator.*`.

## 2026-09-21

**Documentação em dia.** ADR 005 passou de "implementação pendente" para
"implementado (2026-09-14)", com a frase sobre `validate_against_paper.py`
corrigida (segue como checagem pontual, não como implementação temporária).
README com o Estágio 1 marcado. Entradas de 17 e 18/09 deste diário
reconstituídas a partir dos ADRs.

**Sonda de vazamento com um braço que usa X.** `PermutedYArm(PLSArm())` no
Tecator, `seed_split` 0–29, `seed_algo=0`: R² médio −0,0474, dp 0,0849,
máximo +0,1005 (`scripts/run_permuted_y.py --inner pls`). Teste novo,
`test_permuted_y_wrapping_pls_has_no_skill_on_average`, com limiar R² médio
≤ 0, cerca de 3 erros-padrão acima do observado; sem limiar por partição,
porque R² isolados chegam a +0,10 sem vazamento.

Verificação por mutação: um pré-processador ajustado em treino+teste NÃO
fez o teste falhar, nem o antigo com MeanArm. Autoscaling vazado deu
resultado idêntico (o `PLSRegression` já autoescala) e PCA vazada deu R²
médio −0,074. Com y permutado, vazamento só de X não dá habilidade ao
modelo; a sonda só pega y verdadeiro chegando ao braço sem passar pela
permutação. Isso ela pega: com a permutação quebrada, R² médio +0,954 com
PLS (falha) e −0,035 com MeanArm (cego). Limitação registrada no docstring
do teste. Detectar vazamento só de X exige outra sonda, a pensar junto do
teste anti-vazamento da seleção de variáveis no Estágio 2.

**Divisão de literatura do Gasoline (ADR 010, proposto).** O paper só diz
"48/12 train-test split". Investigação: `man/gasoline.Rd` do pacote `pls`
não define divisão; a vinheta usa 50/10 sequencial (`gasoline[1:50,]`); a
Seção 4.2 do paper cita "same data partition (seed 42)". Com o PLS H=5 do
paper e Z-score no treino: sequencial 48/12 dá R² 0,9231; 50/10 dá 0,9139;
`train_test_split(test_size=0.2, random_state=42)` dá R² 0,9752 e RMSE
0,1453, batendo com os 0,975 e 0,145 publicados. Implementado em
`validation.py` (`_literature_split`), com teste de reprodução contra o
valor publicado. Achado lateral: a mesma semente não reproduz o Tecator
(0,9489 contra 0,919), e a sequencial em uso também não (0,9604). Pergunta
9 aberta à orientação.

**Auditoria da semente 42.** `scripts/audit_gasoline_split.py`, com o
próprio portão de `validation.py`. Sementes que reproduzem os dois valores
publicados:

| sementes | em 1e-3 | em 5e-4 (3 casas) |
|---|---|---|
| 200 | 1 (a 42) | 1 (a 42) |
| 2.000 | 6 | 1 (a 42) |
| 20.000 | 34 | 9 |

A unicidade aparente era efeito de amostra pequena. A 42 é típica
(percentis 37 no R² e 60 no RMSE). Taxa de acerto por acaso em 5e-4:
0,045% (Wilson 95%: 0,024%–0,086%). R² e RMSE são parcialmente redundantes
(Pearson −0,50; observado/esperado sob independência ≈ 1,3×). Leitura
registrada no adendo do ADR 010: a 42 não é identificada por unicidade, mas
o paper a nomeia antes de qualquer busca, e a chance de coincidência fica
em torno de 0,045%. A âncora cronológica é o texto do paper
(`docs/fontes/pgsg_0_paper.pdf`, no repositório desde `ff78fe5`, 20/08); a
ordem entre a leitura do "seed 42" e as varreduras, dentro do dia, não tem
registro por commit.

Tolerância do teste de reprodução do Gasoline apertada de 1e-3 para 5e-4,
com verificação por mutação: semente 239 com 1e-3 passa (falso positivo);
com 5e-4 falha no RMSE (0,14443 contra 0,145); restaurada a 42, a suíte
passa.

**Auditoria de fechamento dos Estágios 0 e 1**, rodando a suíte e
verificações pontuais (partição e folds idênticas entre braços,
pré-processador ajustado só em `X_train`, coluna `Set`, alvo `fat` por
nome, sha256). Os critérios do pipeline passam; as lacunas eram de
aprovação e registro: nada commitado, ADR 009 proposto e nunca enviado,
resultados da partição antiga, análise dos 488 sem script, H5 sem resposta,
δ sem valor numérico. O relatório escrito foi descartado depois de usado.

**Piso de ruído com a partição agrupada.** Mango e bioprocess regenerados:
dispersão relativa do RMSEP de 1,60% e 1,25%, batendo com o ADR 009.
`PROTOCOLO.md` atualizado (tabela do piso de ruído, razão entre conjuntos
de cerca de 9,5×).

**Correção de dois números da entrada de 18/09.** A entrada de 18/09,
copiada do ADR 009, registrou dois valores imprecisos. Ela fica como
estava, como registro do que se sabia naquele dia; a correção vai aqui.

- **n_test do bioprocess.** Registrado como "exato em 1.618". Nas 100
  `seed_split` de `results/mean_baseline_bioprocess.csv`, regenerado hoje
  com a partição agrupada, o n_test é 1.618 em 98 partições e 1.620 em 2:
  faixa de 1.618 a 1.620, com alvo 1.618.
- **Razão entre os pisos de ruído.** Registrado que a diferença entre
  conjuntos "cai de 'mais de 10×' para cerca de 7×". A razão real entre o
  maior e o menor piso (dispersão relativa do RMSEP do `MeanArm`) é
  gasoline 11,84% ÷ bioprocess 1,25% = 9,45×. Antes do ADR 009 era cerca
  de 12,5× (11,8% contra 0,95%), então o "mais de 10×" estava certo. O
  "cerca de 7×" corresponde só a gasoline ÷ mango (7,4×). O erro já
  estava nos números do próprio ADR 009 em 18/09, não surgiu com a
  regeneração.

A correção já foi replicada no ADR 009 (faixa 1.618 a 1.620; razão de
cerca de 12,5× para cerca de 9,5×) e no `PROTOCOLO.md`, cuja seção da
margem δ já dizia "cerca de 9,5×" e cuja tabela do piso de ruído já traz
n_test 1.618–1.620 para o bioprocess. No mesmo passe, o `PROTOCOLO.md`
passou a descrever o teste do R² do MeanArm como ≈ −1/n_ef (tamanho
efetivo de Kish), não −1/n_test.

**Correção da entrada de 17/09: o ADR 007 não foi aceito.** A entrada de
17/09 registra "ADRs 006 e 007 aceitos pela orientação". Para o ADR 007
isso está errado: em 17/09 a orientação condicionou a aprovação definitiva
a ver a distribuição dos 488 espectros sem glicose contra qualquer
metadado disponível, e essa resposta nunca foi enviada. A análise existe no
ADR 007, mas foi feita depois, sem que a orientação a tenha visto. A
entrada de 17/09 fica como estava. Pelo mesmo motivo, a frase dela sobre a
pergunta 4 ("curadoria aprovada (ADRs 006 e 007)") vale só para o ADR 006.

Corrigido hoje: o status do ADR 007 passou de "aceito (17/09/2026)" para
"proposto", com o código implementado e a aprovação final pendente. A
análise dos 488 ganhou um script reprodutível,
`scripts/audit_bioprocess_missing_glucose.py`, que reproduz os números do
ADR 007 contando por amostra física (linhas vizinhas com os 8 alvos
idênticos, 5.089 amostras): χ² = 1,59, p = 0,45 por split; sequência mais
longa de 3 amostras sem glicose (permutação, p = 0,80); EnPump e fosfato
total significativos após Bonferroni; extrato de levedura não significativo
por amostra (p = 0,126), significativo por espectro (p = 0,0017). Com os
grupos por composição do ADR 009, a conclusão do Mann-Whitney se mantém,
mas o qui-quadrado por split não se aplica: 1.599 das 3.433 composições
aparecem em mais de um split da fonte. As linhas do `raman_data` vêm na
ordem treino, teste, validação.

**Status do ADR 007 ajustado às palavras da orientação.** Relendo a
mensagem de 17/09, a orientação escreveu "ADR 007 — aprovado, com uma
pendência". O status passou de "proposto" para "aprovado com pendência
(17/09/2026)", com a pendência sendo a confirmação da distribuição dos
488, enviada hoje. A mesma redação foi aplicada ao comentário do
`_load_bioprocess()`, à pergunta 4 e à tabela de decisões do
`PROTOCOLO.md`, que também ganhou a pergunta 9 (Gasoline).

**Resultados do Tecator regenerados com a partição agrupada.**
`results/mean_baseline_tecator.*` (dispersão relativa do RMSEP 7,72%,
n_test 54–55), `results/permuted_y_tecator.*` e
`results/preprocessing_comparison_tecator.*` (SNV 0,9686, SNV→derivada
0,9688, derivada 0,9463; ΔR² = +0,0003, p = 0,76). O empate continua e a
escolha de SNV puro se mantém. O `PROTOCOLO.md` guarda a tabela original
do pré-processamento, que foi a base da decisão, e acrescenta a refeita.
Com isso, todos os arquivos que o ADR 009 listava como desatualizados
estão regenerados.

**Versionamento.** `.gitignore` com exceção para
`results/bioprocess_missing_glucose_audit.*` e `results/testes_estagio1.txt`.
Um `.git/index.lock` órfão de 18/09 travava o `git add` e foi removido.
Commit `2121687` com todo o trabalho desde 17/09, enviado ao GitHub. Suíte:
75 passed, 1 skipped.

**Resposta à orientação (WhatsApp, 21/09).** Enviada a mensagem pendente
desde 17/09: SNV puro como decisão de protocolo (padrão do `evaluate()` a
partir do Estágio 2), ADR 006 aplicado, eixo do Tecator, distribuição dos
488, ADR 009, estudo paralelo, ADR 008 e ADR 010. Anexos: ADRs 006 a 010 e
`PROTOCOLO.md`; resultados por links fixados no commit `2121687`.
Perguntas em aberto:
1. ADR 007: enquadramento dos 488 como limitação e aprovação definitiva.
2. ADR 009: aprovação da partição agrupada.
3. Estudo paralelo de parametrizações: o código existe, e os loaders devem
   se alinhar a ele?
4. Braços clássicos: pacotes R via `rpy2` ou Python.
5. Gasoline: o pgsg_1 confirma `random_state=42`? E a divisão do Tecator
   no paper também era aleatória?

**Limpeza.** Para a Lixeira: a `venv/` antiga do Windows (sem uso desde a
migração para o WSL), os caches (`__pycache__`, `.pytest_cache`,
`.ipynb_checkpoints`), `results/gasoline_split_audit.*`,
`results/permuted_y_pls_tecator.*` e `scripts/check_targets.py`
(diagnóstico temporário da pergunta 5). Cache do pip do Windows apagado
(559 MB). Suíte depois da limpeza: 75 passed, 1 skipped.

**Pendente**
- Commit da remoção do `check_targets.py`.
- Resposta da orientação às 5 perguntas.

**Próximo**
Com a resposta, atualizar os status dos ADRs 007, 009 e 010. O Estágio 1
fecha quando os ADRs 007 e 009 forem aprovados. Depois, Estágio 2: SNV como
padrão do `evaluate()` e braços clássicos, conforme a decisão sobre o ADR
008.

## 2026-09-28

**Registro bruto das conversas com a orientação.** Export do WhatsApp em
`docs/orientacao/` (122 mensagens, 28/07 a 28/09, com os anexos em
`files/` e as imagens em `images/`). Não versionado: entrou no
`.gitignore` no commit `c00dc6e`, porque o repositório é público e a pasta
tem mensagens privadas e anexos de terceiros — entre eles o TCC de outro
aluno, que a orientação enviou em 18/08.

**Lembrete enviado** (WhatsApp, 13:59), sobre a mensagem de 21/09. Sem
resposta até o fim do dia; a última mensagem da orientação continua sendo
a de 17/09, com os pareceres dos ADRs 006 e 007.

**Dois achados que a leitura do export trouxe, e que não estavam
registrados em lugar nenhum do projeto.**

1. *Corrigendum ao paper de referência (mensagem de 03/09).* A razão
   amostras-por-parâmetro da Seção 3.5 do pgsg_0 está errada por um fator
   de mil, de forma consistente: 172/1765 = 0,098, não 97; 48/6882 =
   0,007, não 7; 172/109221 = 0,0016, não 2. A orientação registrou que o
   argumento empírico continua de pé — o CNN pesado falha e a arquitetura
   leve funciona —, mas a justificativa numérica não, e que avalia um
   corrigendum cobrindo isso, a faixa da gordura e a proveniência.
   Orientação explícita para este trabalho: se discutir capacidade do
   modelo, usar parâmetros por amostra, com a conta explícita. Como o B4 é
   o braço do paper, isso é material do manuscrito. Na mesma mensagem, o
   eixo: "vou corrigir no pgsg_1 — não herde".
2. *A pergunta 1 provavelmente nunca foi enviada.* A `PERGUNTAS.md`
   registra "Enviada em: 2026-08-28 (sem resposta direta até o momento)",
   mas o export não tem nenhuma mensagem em 28/08 — a conversa vai de
   27/08 17:50 direto para 03/09 15:45. O que houve em 27/08 foi o tema
   ser levantado e a orientação responder com a correção conceitual da H5
   (Jaccard, não variabilidade do erro); a pergunta específica — reescrever
   a H5 em termos de `seed_split` antes de congelar o protocolo — não
   aparece. Mesma situação para as perguntas 3, 7 e 8, que também não
   estão no export. A 1 é a que trava o congelamento, marcado para a
   semana 11 (~27/10); a 3 trava o Estágio 3 e pode ter tempo de espera
   longo, por depender de terceiros. Se tiverem ido por outro canal, não
   há registro. A `PERGUNTAS.md` não foi alterada: a data de envio fica
   como está até haver confirmação de qual foi o canal.

**Início do Estágio 2 — SNV como padrão do `evaluate()`.** Trocado o
default de `IdentityPreprocessor` para `SNVPreprocessor()` em
`src/tcc/protocol.py`. É a única peça do Estágio 2 já aprovada por escrito
pela orientação (17/09: "Use SNV puro"), e o `PROTOCOLO.md` previa a troca
para o início deste estágio. O `IdentityPreprocessor` fica no código como
o nível "sem pré-processamento".

Efeito medido, e não presumido: **nenhum resultado versionado muda**. O
piso de ruído e a sonda de vazamento versionada rodam com o `MeanArm`, que
ignora X, então SNV não altera métrica alguma neles — `permuted_y_tecator`
foi regenerado e conferido coluna a coluna contra o `HEAD`: idêntico fora
do `wall_time`, e por isso a regeneração foi revertida em vez de
commitada. A comparação de pré-processamento injeta o candidato
explicitamente e também não depende do default.

A sonda com PLS, que usa X, muda: R² médio de −0,0474 para −0,0265 nas
`seed_split` 0–29, dp de 0,0849 para 0,1254, máximo de +0,1005 para
+0,2467. O invariante do teste (R² médio ≤ 0) continua valendo, mas a
margem caiu de ~3 erros-padrão para ~1,2. O teste não fica instável,
porque as sementes são fixas, e sim mais sensível; o docstring de
`test_permuted_y_wrapping_pls_has_no_skill_on_average` passou a registrar
os dois conjuntos de números e a instrução de investigar vazamento antes
de mexer no limiar, que é teórico e não calibrado nos dados.

Suíte depois da troca: 75 passed, 1 skipped.

**Consequência registrada no `PROTOCOLO.md`.** O modo "protocolo da
literatura" não aplica SNV — reproduz o desenho do artigo, que usa só
Z-score. Os dois modos passaram a diferir também no pré-processamento, e
não só na partição; no portão do Estágio 2, uma diferença de RMSEP contra
a literatura não pode ser atribuída ao pré-processamento sem essa
ressalva.

**Braços clássicos: implementação começa sob proposta, não sob
aprovação.** O ADR 008 (iPLS, CARS e GA-PLS via `rpy2`) continua com
status **proposto** — a orientação não se manifestou, e a regra que ela
mesma fixou em 14/09 é "eu aprovo o ADR, não a escolha solta numa
mensagem". A decisão de começar a implementar assim mesmo é minha, e fica
registrada aqui como tal para não virar um "aceito" que ninguém disse. Se
a resposta for Python, os braços em R não se perdem: viram o oráculo
contra o qual a reimplementação é conferida, o que é mais forte do que
validar só contra valor publicado.

**Teste anti-vazamento da seleção — e o contrato que faltava (ADR 011).**
O pipeline manda escrever um teste que falhe se a seleção enxergar a
partição de validação. Com o contrato atual isso era impossível: o braço
honesto e o trapaceiro produzem `Result` idênticos, porque os dois
recebem `X_train` inteiro (o que é correto — as folds servem à CV interna
deles, e o modelo final é legitimamente ajustado em todo o treino) e a
diferença mora em quais linhas cada um usa para escolher bandas *dentro
de cada fold*, que não aparecia em lugar nenhum. Qualquer perturbação
aplicada de fora atinge os dois igualmente, porque as linhas de validação
de um fold são linhas de treino dos outros.

É o mesmo buraco que o ADR 001 registrou e adiou explicitamente para o
Estágio 2. `FittedArm` ganhou `cv_selections` — as bandas escolhidas
dentro de cada fold, na ordem de `cv_folds`, `None` para braços sem
seleção. Mesma convenção do `rmse_cv` (ADR 002) e do `band_scores`: é
propriedade do braço, porque só ele sabe o que fez internamente. Não
entra no `Result` e `evaluate` não o lê — o Estágio 6 exige métricas como
funções puras sobre `results/`, e auditoria de fold é verificação de
contrato, que vive nos testes.

Motivação independente, que apareceu relendo o paper: a Seção 5.2 do
pgsg_0 reporta que "8 das 10 bandas do top-10 apareceram consistentemente
no top-10 das seleções das 5 folds". O B4 tem que reproduzir o modelo
publicado no Estágio 3, e essa afirmação só é reproduzível com a seleção
por fold observável. Ou seja, o campo seria necessário de qualquer forma;
o teste anti-vazamento apenas antecipou.

`tests/test_selection_leakage.py`: o verificador
`assert_selection_is_fold_local` perturba as linhas de validação de cada
fold, injetando correlação espúria numa banda de ruído, e exige que a
seleção daquele fold saia idêntica. As seleções dos outros folds mudam, e
devem mudar. O hiperparâmetro fica fixo durante a verificação — com busca
ativa o candidato escolhido depende de todas as folds, e a perturbação
poderia trocá-lo, mudando a seleção por agregação da CV e não por
vazamento.

Duas sondas provam que o verificador tem dentes: `_HonestSelectorArm`,
que seleciona só com `fold_train`, e `_LeakySelectorArm`, idêntica exceto
por olhar o treino inteiro — o erro que o pipeline chama de mais comum da
literatura. Um teste afirma que o verificador aprova a primeira, outro
que reprova a segunda. Sem o segundo seria mais um invariante testado com
braço insensível ao mecanismo, o padrão de falha de 25/08 e 28/08.

Verificação por mutação: fazendo a sonda honesta selecionar sobre o
treino inteiro, `test_honest_selector_passes_the_check` falha
(`1 failed, 3 passed`); restaurado o arquivo, com hash conferido contra a
cópia anterior, `4 passed`.

**Duas voltas até o teste ficar honesto, e as duas valem registro.** A
primeira versão do fixture usava 2 bandas informativas com k=3: a
terceira vaga era ruído e variava de fold para fold, então o controle
falhava por instabilidade da seleção, não por vazamento. A segunda versão
acrescentou uma terceira banda informativa, e ela saiu com |r| = 0,03
apesar do coeficiente 1,2 — colinearidade amostral entre colunas
"independentes" com n=100, que empurrou uma banda de ruído para o top-3.
As duas falhas eram do desenho do teste, não do verificador, mas as duas
teriam produzido um teste que passa por motivo errado. A versão final
ortogonaliza as colunas por QR, o que torna |r_j| = |coef_j|/||y||
previsível e independente da sorte da semente (~0,80, ~0,52 e ~0,31,
contra ~0,45 que a perturbação alcança e ~0,03 do ruído), e o fixture
agora afirma a própria premissa: se o top-k sobre dados limpos deixar de
ser o conjunto das bandas informativas, ele falha alto, e não de forma
obscura dentro de um teste.

Suíte: 79 passed, 1 skipped.

**Spike da API do mdatools, antes do ADR do iPLS.** Escrever o ADR sem
saber o que o pacote expõe seria adivinhação, então a ordem foi spike
primeiro — mesmo padrão de 16/09, em que a ponte foi validada antes do
ADR 008. Trava declarada antes de rodar: o spike serve para aprender a
API, nunca para escolher configuração olhando desempenho; o número de
intervalos vai à CV interna e a faixa de candidatos é declarada a priori.

Ponte conferida hoje: rpy2 3.6.7, R 4.6.1, mdatools 0.16.0, plsVarSel
0.10.0, pls 2.9.0, biblioteca de usuário em
`~/R/x86_64-pc-linux-gnu-library/4.6`.

Três achados, e o terceiro é o que justifica a ordem:

1. **As folds do protocolo podem ser injetadas.** `mdatools::crossval`
   começa com `if (is.numeric(cv) && length(cv) == nobj) return(...)` —
   um vetor de rótulos de segmento é aceito como está. Como as `cv_folds`
   de `evaluate` formam partição, a conversão é bem definida, e o braço
   usa as folds do protocolo em vez das próprias. Fecha, para o iPLS, o
   risco do ADR 001.
2. **A centragem interna não vaza**: `cv.scope = "local"` é o default,
   com centragem calculada dentro de cada segmento.
3. **O critério de componentes conflita com o protocolo.** O corpo de
   `selectCompNum.pls` tem exatamente dois ramos —
   `switch(selcrit, wold = ..., min = ..., ncomp)`. A regra de um
   erro-padrão não existe no mdatools; ela está no pacote `pls`, em
   `selectNcomp(method = c("randomization", "onesigma"))`. Sem
   tratamento, o A1 escolheria complexidade por um-erro-padrão e o A3 por
   argmin — critério desigual entre braços, e exatamente o que a
   orientação mandou remover em 14/09 ("seu PLS não é o mesmo objeto que
   o PLS do artigo").

**ADR 012 escrito** com esses achados. Decisões: `method = "forward"`;
`int.num ∈ {10, 15, 20, 25, 30}` à CV interna, mesma faixa nos quatro
conjuntos (a largura do intervalo varia com `p`, e isso é deliberado);
folds injetadas; e `glob.ncomp` fixado no valor que a regra de um
erro-padrão do `PLSArm` escolhe sobre o mesmo treino, em vez de usar o
`ncomp.selcrit`. O critério é parâmetro do braço, então o código não fica
bloqueado.

Duas lacunas registradas no próprio ADR, para não passarem por decisão
fundamentada: a faixa de `int.num` **não** foi conferida contra Nørgaard
et al. (2000) — o artigo ainda não foi lido, é parte da revisão dirigida
pendente —, e a ressalva de que fixar `glob.ncomp` pelo ajuste de espectro
completo pode ser generoso demais para um subconjunto pequeno de
intervalos.

**Pergunta 10 aberta à orientação**, em `PERGUNTAS.md` e na tabela de
decisões do `PROTOCOLO.md`: qual critério de componentes o iPLS deve usar.
É metodológica, não de implementação, e cai na classe que a orientação
pediu para levar em ADR.

**Achado que pode atingir o critério de aceitação do Estágio 2.** O
pipeline exige, como item não negociável, "reproduzir valores publicados
de RMSEP para Tecator e Gasoline com iPLS e CARS, dentro da faixa
reportada na literatura". Começando a revisão dirigida pela pergunta que
decide se isso é executável, uma busca preliminar sugere que esses valores
podem não existir:

- **iPLS** (Nørgaard et al., 2000) usa um conjunto NIR de 60 amostras de
  **cerveja**, alvo extrato original, RMSEP 0,17% plato. Não usa Tecator
  nem Gasoline.
- **CARS** (Li et al., 2009) aplica o método a NIR de produtos agrícolas,
  **milho** entre eles. Sem menção a Tecator nem Gasoline.
- Busca por trabalhos de terceiros que apliquem os dois métodos a esses
  conjuntos não retornou nada. Há RMSEP publicado para o Tecator por
  outros métodos, não por esses.

**Natureza da evidência, para não valer mais do que vale:** três buscas na
web, só em resumos, sem acesso aos textos completos. Ausência aí não é
prova de ausência, e a revisão dirigida de verdade — com os artigos em
mãos — pode desmentir. Registrado como suspeita a confirmar, não como
conclusão.

Se confirmado, três saídas: validar a implementação nos conjuntos dos
artigos originais (o de cerveja parece disponível em pacote R, objeto
`beer.ob` do `OHPL`); procurar trabalho de terceiros nesses conjuntos; ou
redefinir o portão. A escolha é da orientação, e virou **pergunta 11** em
`PERGUNTAS.md` e na tabela do `PROTOCOLO.md`.

O motivo de perguntar agora, e não depois: o pipeline dá quatro semanas
aos braços clássicos, e descobrir isso com os três prontos seria o
"descobrir em outubro e refatorar" que a orientação alertou em 27/08.

**`IPLSArm` implementado** (`src/tcc/arms/ipls.py`). O `rpy2` fica inteiro
dentro do módulo, importado sob demanda — quem não usa o braço não precisa
de R. Folds injetadas convertidas em vetor de segmentos, com conferência
de que particionam as linhas em vez de assumir. Seleção **aninhada**: o
`ipls` roda uma vez por fold, só sobre `fold_train`, mais uma vez sobre o
treino inteiro para o ajuste final.

Decisão de desenho que não estava no ADR e passou a estar: o `ipls` é
usado só para **selecionar**; o modelo final é o mesmo `PLSRegression` do
`PLSArm`. Assim A1 e A3 diferem por exatamente uma característica — o
subconjunto de variáveis. Se o mdatools ajustasse o modelo, diferença de
implementação do PLS entraria no termo da decomposição junto com o efeito
da seleção.

Detalhe de `rpy2` que custou uma volta: chamar o `ipls` **dentro** do
contexto do conversor `numpy2ri` faz o retorno vir como `NamedList`, sem
`rx2` nem acesso por nome — o objeto do R chega desmontado. Convertendo só
os argumentos e chamando fora do contexto, volta um `ListVector` e os
campos saem por nome. Está comentado no código para não ser redescoberto.

**O verificador anti-vazamento reprovou o braço na primeira execução — e
estava certo.** Com só o `int_num` fixo, perturbar as linhas de validação
de um fold mudava a seleção daquele fold. A causa não era vazamento: o
`glob_ncomp` era buscado pela regra de um erro-padrão sobre todo o
`X_train`, agregando as folds, e entrava em todas as execuções do iPLS,
inclusive nas de cada fold. É exatamente o falso positivo que o ADR 011
antecipou ao exigir hiperparâmetro fixo. Corrigido tornando `glob_ncomp`
parâmetro do braço; com os dois fixos, passa.

Vale o registro de que o ponto fraco exposto era do **verificador**, não
do braço — e que ele só apareceu no primeiro contato com um braço real,
que era justamente a limitação que eu havia declarado ao escrever o ADR
011.

**Um erro meu no teste, corrigido.** Escrevi primeiro um teste afirmando
que fixar só o `int_num` faz o verificador reprovar. Ele falhou: num
problema sintético pequeno a perturbação não chega a mudar a escolha do
`glob_ncomp`, e o verificador passa. Ou seja, eu tinha transformado um
comportamento dependente dos dados em afirmação universal. O teste passou
a verificar o **mecanismo** — que o valor fixo corta a busca, conferido
pelo orçamento — e não o sintoma.

**Custo medido no Tecator** (`seed_split=0`), que era a dúvida aberta
sobre a seleção aninhada. Tabela **remedida ao fim do dia**, depois das
correções do `n_fits` e do `int.num` executado — os valores da primeira
versão desta entrada estavam com a contagem antiga, e três números
inconsistentes dela foram apontados por vistoria independente:

| braço | R² | RMSEP | n_fits | tempo | × fits | × tempo |
|---|---|---|---|---|---|---|
| A1 `pls_full` | 0,9660 | 2,2605 | 101 | 0,2 s | 1,0 | 1,0 |
| A3 `ipls(int_num=20, glob_ncomp=3)` | 0,9710 | 2,0893 | 2.189 | 4,0 s | 21,7 | 22,3 |
| A3 `ipls(int_num=20)` | 0,9710 | 2,0893 | 2.289 | 3,3 s | 22,7 | 18,1 |
| A3 `ipls` (busca) | 0,9415 | 2,9656 | 9.056 | 14,3 s | 89,7 | 79,1 |

As razões em ajustes e em tempo ficam da mesma ordem em cada linha, que é
o que o `n_fits` existe para permitir aferir. A busca custa cerca de 90×
o PLS de espectro completo — é o preço da seleção aninhada, e é
exatamente o tipo de número que o pipeline quer na tabela de custo.

**Correção das inconsistências apontadas.** A versão anterior desta
entrada dizia "1.757 contra 101" e "6 contra 101" para o mesmo braço,
misturando execuções com `glob_ncomp` fixo e buscado, e citava a razão de
tempo como 25×, 24,6× e 30× em lugares diferentes. Os números acima
substituem todos eles, medidos numa única execução com o código atual.

**Não** extrapolar daqui: o bioprocess tem n=6.472 e p=1.870, e o custo
precisa ser medido lá antes de qualquer promessa sobre a grade. E os R²
são de **uma** partição — não são resultado, são prova de que o
encanamento funciona.

Suíte: 84 passed, 1 skipped (5 testes novos, pulados onde não há R).

**Auditoria adversarial do `IPLSArm`, feita logo depois de ele passar.**
A suíte verde não é evidência de correção — foi o padrão de falha
registrado em 25/08 e 28/08. Procurando erro em vez de confirmação, dois
bugs reais:

**Bug 1 — as folds internas do braço violavam o ADR 009.** O iPLS roda uma
CV própria para pontuar intervalos, e eu a construía fatiando `arange(n)`
em pedaços contíguos, ignorando os grupos de réplica. No Tecator não
apareceu: há só 7 pares de réplicas e nenhum caía na fronteira de fatia.
Num teste com réplicas densas — o padrão do Mango (em geral 2 leituras por
fruto) e do bioprocess (toda amostra com 2+ espectros) — **664 grupos
ficavam partidos**, com a mesma amostra física dos dois lados da CV
interna. Vazamento invisível de fora do braço, e que só não explodiu
porque o primeiro conjunto testado foi o de réplicas mais escassas.

A raiz é do contrato: `Arm.fit` não recebe `dataset.groups`, então o braço
não tem como respeitar a regra por conta própria. A correção evita mexer
no contrato — as folds internas passam a ser os **outros blocos de
validação das folds externas**, reindexados. A garantia é herdada de
`_make_cv_folds`, sem o braço precisar conhecer os grupos. Confirmado: 664
→ 0.

**Bug 2 — o `n_fits` do iPLS era incomparável com o do PLS.** Cada chamada
do `ipls` contava 1 ajuste, quando ela ajusta centenas de modelos por
dentro: 6 ajustes contados para o A3 contra 101 do A1, com o A3 gastando
mais de 20× o tempo. A tabela de custo do manuscrito diria o oposto da
verdade, e o pipeline é explícito quanto ao propósito do campo ("se o
GA-PLS consumir 40× mais ajustes que o MLP, isso precisa aparecer na
tabela"). Passou a ser estimado a partir do que o mdatools reporta —
passadas da busca forward em `int.stat`, intervalos restantes por passada,
segmentos de CV. Declarado como **estimativa**, não contagem exata: o
interior do pacote não é instrumentado.

(A estimativa foi refinada mais tarde no mesmo dia, depois de uma vistoria
independente medir que ela ainda subestimava; os números finais estão na
tabela de custo remedida, adiante nesta entrada.)

Nenhum dos dois mudou o resultado no Tecator (R² 0,9710, RMSEP 2,0893
antes e depois), o que era esperado — o bug 1 não se manifesta nesse
conjunto e o bug 2 só afeta contabilidade.

Dois achados menores, um corrigido e um registrado: o `test_ipls.py`
pulava com `importorskip("rpy2.robjects")`, que não cobre "rpy2 instalado,
`mdatools` ausente" — agora confere o pacote R também. E o braço expõe
`selection` do ajuste final, mas `evaluate()` ainda grava `None` no
`Result`, porque a camada de seleção é o Estágio 4; fica como lacuna
conhecida, não bug.

Os dois bugs ganharam teste de regressão
(`test_inner_folds_never_split_a_replicate_group` e
`test_budget_reflects_the_real_cost_of_the_search`). Suíte: 86 passed,
1 skipped.

**Segunda vistoria do dia, por mutação sistemática.** Seis mutações no
código novo, cada uma devendo fazer algum teste falhar. Três falharam como
esperado (folds internas contíguas, `n_fits` voltando a contar 1, remoção
da checagem de partição). **Três passaram verdes**, e a primeira é grave.

**Achado grave — o teste anti-vazamento do iPLS passava por construção.**
Com o `IPLSArm` selecionando deliberadamente sobre todo o `X_train` — o
vazamento que o Estágio 2 proíbe —, a suíte inteira continuava verde.
Mecanismo: o verificador injetava correlação espúria numa **única banda**,
e o iPLS seleciona **intervalos inteiros**. No fixture (p=40, `int_num=5`,
largura 8) a seleção era sempre o intervalo 1, que contém as bandas
informativas; a banda perturbada caía no intervalo 2 e nunca vencia. A
seleção era invariante à perturbação, vazando ou não. É o mesmo padrão de
25/08 e 28/08 — invariante testado com um braço insensível ao mecanismo —
agora ocorrido no próprio teste escrito para evitá-lo.

Alargar a perturbação para um intervalo inteiro **não** resolveu: uma
perturbação que alcança um terço das linhas não faz um intervalo ruim
superar um bom. A correção mudou a natureza da perturbação — em vez de
promover um perdedor, **destruir o vencedor**. O verificador já calcula a
seleção-base, então agora arruína, só nas linhas de validação daquele
fold, exatamente as bandas que ele havia escolhido. Quem enxerga aquelas
linhas vê como ruidosas as bandas de que mais gostava e troca; quem não as
enxerga não nota. Funciona em qualquer granularidade, e dispensa afinar a
largura por método. Confirmado: a mutação do vazamento agora **falha**.

Acrescentado `_LeakyIPLSArm` e `test_check_catches_ipls_that_sees_the_validation_fold`,
para que o teste do braço real tenha a mesma prova de dentes que as sondas
sintéticas já tinham.

**Achado médio — a decisão de pré-processamento não tinha teste.** Reverter
o default do `evaluate()` de SNV para `Identity` não quebrava nada. Uma
decisão de protocolo aprovada pela orientação podia ser desfeita em
silêncio. Corrigido com `test_evaluate_applies_snv_by_default`, que confere
a assinatura do SNV no que chega ao braço (cada espectro com média 0 e
desvio 1).

**Achado baixo — o contrato do ADR 011 não estava testado.** `cv_selections`
devolvendo `[]` em vez de `None` nos braços sem seleção não quebrava nada,
e a distinção importa para o Estágio 4: `None` é "não se aplica", lista
vazia seria "selecionou nada". Corrigido com
`test_arms_without_selection_report_none`.

**Duas imprecisões de documentação, também corrigidas.**

1. O ADR 012 afirmava que `glob.ncomp` **e** `int.ncomp` eram fixados no
   valor da regra de um erro-padrão. O código nunca fez isso com o
   `int.ncomp`: ele recorta pela largura do intervalo, porque um PLS com
   mais componentes que variáveis é degenerado. A consequência estava sem
   declaração e enfraquece a uniformidade prometida — nos candidatos
   maiores da faixa `int.num`, a complexidade dentro do intervalo fica
   abaixo do valor da regra, enquanto o A1 usa o valor cheio. Agora está
   escrito.
2. O comentário do `n_fits` dizia que cada iteração da busca forward
   ocupa uma linha de `int.stat`. Conferido: a primeira linha é o modelo
   global de espectro completo (`n = 0`, `selected = FALSE`), e
   `nrow = 1 + intervalos selecionados`. A aritmética sobrevive por
   coincidência — a busca que aceita `s` intervalos faz `s + 1` passadas,
   e `nrow` também vale `s + 1` —, mas a justificativa estava errada.
   Registrada a coincidência, porque uma mudança no formato da tabela
   quebraria a estimativa em silêncio.

As três correções de teste foram reconfirmadas por mutação: as três
mutações que passavam verdes agora falham, e os arquivos foram restaurados
com hash conferido. Suíte: 89 passed, 1 skipped.

**Limitação desta vistoria.** Foi feita por quem escreveu o código, no
mesmo dia. O achado grave era o tipo de coisa que um revisor independente
encontraria mais rápido, e não há como saber o que continua invisível pelo
mesmo motivo. Uma vistoria em sessão nova, como a de 27/08, continua
valendo.

**Vistoria independente, em sessão nova sem o histórico de quem escreveu o
código** — o mesmo procedimento de 27/08. Ela achou dez itens, e os dois
mais graves eu reproduzi antes de aceitar. Os dois são erros meus que a
auto-vistoria da tarde não pegou, o que é o argumento a favor de repetir
esse procedimento.

**Erro 1 — o ADR 012 descrevia errado como o mdatools escolhe
complexidade.** Eu havia escrito que o `ncomp.selcrit` "não é usado para
decidir complexidade" e que fixar `glob.ncomp` deixava a regra igual em
todos os braços. Falso. Dentro do `ipls.forward`, cada intervalo candidato
é pontuado com o `ncomp.selcrit`, e o vencedor sai do RMSE calculado com o
número de componentes que aquele critério escolheu **para aquele
intervalo**. O `glob.ncomp` é só teto. Reproduzido no Tecator
(`seed_split` 0, teto 8, 20 intervalos): com `"min"`, componentes 5, 5, 4,
6, 4 e 20 bandas; com `"wold"`, 4, 2, 3, 5, 4, 3, 3 e 30 bandas. O número
varia entre intervalos, e trocar o critério muda a seleção.

A evidência estava à vista desde o spike — a coluna `nComp` do `int.stat`
já mostrava valores diferentes por linha — e eu não li. Com o teto 3 que a
regra de um erro-padrão devolve na `seed_split` 0, o efeito não aparece, o
que explica por que passou.

Consequência séria: a **pergunta 10**, escrita para ir à orientação, estava
sobre premissa falsa. Reescrita.

**Erro 2 — a regra que escolhe `int_num` inverte a parcimônia, e nem estava
declarada.** O código aplica a regra de um erro-padrão e fica com o menor
`int_num`, chamando isso de mais parcimonioso. No PLS a analogia vale —
menos componentes, modelo mais simples. No iPLS não: menos intervalos são
intervalos mais largos, logo **mais** bandas. Medido no Tecator,
`seed_split` 0: `int.num` 10 → 30 bandas, 20 → 10 bandas, 30 → 6 bandas.
No mesmo split o menor erro de CV estava em 25, a regra escolheu 10, e o R²
no teste externo caiu de 0,9710 para 0,9415 — é o "A3 (busca)" da tabela
acima.

**Nada foi alterado no código.** Trocar o critério depois de ver esses
números seria escolher regra olhando resultado, que é o que o pré-registro
proíbe. A regra em vigor ficou declarada no ADR 012 com o defeito exposto,
e a escolha virou **pergunta 12**. Se ela mudar, os números do iPLS no
Tecator registrados acima precisam ser refeitos.

Corrigidos hoje: a seção "Número de componentes" do ADR 012, a regra de
desempate de `int_num` (que passou a estar declarada), as perguntas 10 e
12, e a tabela de decisões do `PROTOCOLO.md`, que estava fora de ordem e
ainda dizia "das nove".

**Os outros oito achados da vistoria, ainda abertos:** a faixa de `int.num`
declarada não é a executada (o mdatools arredonda a largura e recalcula o
número de intervalos); sete mutações passam verdes, entre elas remover a
injeção de `cv` — que reabre o risco do ADR 001 que este ADR diz ter
fechado — e o teste de regressão das folds internas, que chama o helper em
vez do braço; seleção e regressão usam escalonamentos diferentes
(`center=TRUE, scale=FALSE` no mdatools contra o autoescalonamento do
`PLSRegression`); o `n_fits` subestima o custo real em 20 a 26%; números
inconsistentes entre o DIARIO e o ADR (17,4× contra 18,4×, "6 contra 101"
onde a tabela mostra 106, razão de tempo citada como 25×, 24,6× e 30×);
docstrings do verificador que ficaram obsoletos quando a perturbação passou
a ser dirigida; e o fato de o Estágio 2 ter começado sem o critério que o
próprio DIARIO de 21/09 fixou (aprovação dos ADRs 007 e 009).

**As sete lacunas de teste, fechadas.** Cada mutação que a vistoria
reportou como sobrevivente agora faz a suíte falhar, conferido reaplicando
as sete e restaurando com hash. Suíte: 96 passed, 1 skipped;
`tests/test_ipls.py` foi de 8 para 15 testes.

O mecanismo que fecha três delas de uma vez é uma sonda, `_IplsSpy`, que
registra o que de fato atravessa a ponte para o R. A lição: aqueles
invariantes não são observáveis na saída do braço — as bandas selecionadas
continuam plausíveis mesmo com o mdatools usando as próprias folds —, então
testá-los exigia olhar a chamada, não o resultado.

| Mutação que sobrevivia | Teste que a pega agora |
|---|---|
| Remover a injeção de `cv` (reabre o risco do ADR 001) | `test_folds_of_the_protocol_are_injected_into_mdatools` |
| Folds internas contíguas escritas dentro do braço | `test_inner_folds_reaching_r_never_split_a_group` |
| `int.ncomp` sem o recorte pela largura | `test_int_ncomp_is_capped_by_the_interval_width` |
| `n_fits` sem o fator `n_segments` | `test_budget_counts_the_cv_segments` |
| argmin no lugar da regra de um erro-padrão | `test_int_num_uses_the_one_standard_error_rule_not_argmin` |
| Modelo final com a seleção do fold 0 | `test_final_model_uses_the_selection_of_the_whole_training_set` |
| Resultado da busca do `glob_ncomp` ignorado | `test_searched_glob_ncomp_is_the_one_se_value` |

**Duas passaram na primeira tentativa, por defeito do meu teste.** Vale
registrar porque é o mesmo padrão de sempre:

- o teste do orçamento comparava 3 contra 5 folds externas, mas aí muda
  também o **número de chamadas** ao iPLS, e a contagem cresce mesmo sem o
  fator `n_segments`. Refeito direto em `_select_intervals`, com os mesmos
  dados e o mesmo `int_num`, variando só os segmentos;
- o teste do modelo final rodava num fixture em que a seleção do fold 0 era
  **idêntica** à do treino inteiro, então trocar uma pela outra não mudava
  nada. Refeito com um cenário de dois blocos informativos de força
  parecida (coeficientes 1,00 e 0,95), em que as duas divergem, e o teste
  afirma explicitamente que o cenário discrimina antes de verificar o
  invariante.

Os dois testes novos que dependem de cenário discriminante — este e o da
regra de `int_num` — seguem o padrão do `tests/test_pls.py`: afirmam
primeiro que o cenário de fato distingue as alternativas, e só então qual
delas o código aplica. Sem essa primeira asserção, um fixture que deriva
para o caso degenerado transforma o teste em decoração sem ninguém notar.

O teste da regra de `int_num` verifica **qual regra está implementada**,
não que ela seja a certa: a parcimônia invertida continua sendo a
pergunta 12, e se a orientação mudar a regra o teste muda junto.

**Achado 3 — a faixa de `int.num` declarada não é a executada.** O
mdatools converte o número de intervalos em largura, arredonda, e
recalcula quantos cabem em `p`. Medido: Tecator (p=100) 15 → 14 e
30 → 33; Mango (p=306) 25 → 26 e 30 → 31; Gasoline (p=401) 30 → 31. O
`hyperparams` registrava o pedido, descrevendo um experimento que não
aconteceu. Passou a registrar os dois, com `int_num_executed` vindo do
objeto que o pacote devolve. Nada é corrigido à força: fixar o número
exato exigiria passar `int.limits` à mão e substituir a divisão do pacote
pela nossa, o que sai do "usar implementação estabelecida".

Efeito colateral: a estimativa de `n_fits` passou a usar o número
executado — antes contava intervalos que não existiam. E o ADR ganhou uma
correção de passagem: eu afirmava que `int.num = 30` no Tecator dá
intervalos de 3 canais; o pacote reporta 33 intervalos, e os 3 canais são
a conta do braço (`p // int.num`), que é a que alimenta o recorte do
`int.ncomp`. As duas contas agora estão distinguidas.

**Achado 6 — o `n_fits` subestimava o custo real.** A vistoria mediu os
ajustes de verdade com um trace no R e achou 20 a 26% a menos do que a
estimativa. Faltavam o ajuste de calibração de cada avaliação de intervalo
e o modelo global; o ajuste do modelo final também não era contado.
Corrigidos os três. Remedido com trace sobre `mdatools:::pls.cal`:

| cenário | ajustes reais | estimados | razão |
|---|---|---|---|
| p=30, `int_num`=5, 3 segmentos | 56 | 49 | 0,88 |
| p=48, `int_num`=8, 3 segmentos | 92 | 85 | 0,92 |
| p=60, `int_num`=10, 4 segmentos | 145 | 136 | 0,94 |

Continua subestimando de 6 a 12%, e a diferença que sobra não foi
localizada — fechá-la exigiria instrumentar o interior do pacote. O valor
segue declarado como estimativa, e para o uso a que se destina, comparar
ordens de grandeza de orçamento entre braços, 6 a 12% não muda conclusão
nenhuma. Está escrito no código, com os números.

**Achado 5 — seletor e regressor otimizam geometrias diferentes.** O
mdatools pontua os intervalos com `center = TRUE, scale = FALSE`, default
do pacote; o `PLSRegression` do modelo final autoescala, default do
scikit-learn e o que o A1 usa. A vistoria apontou lendo o código e não
mediu o efeito. Medido agora, no Tecator, `int.num = 20`, seis
`seed_split` da faixa exploratória:

| `seed_split` | Jaccard entre as duas seleções | R² (FALSE) | R² (TRUE) |
|---|---|---|---|
| 0 | 0,333 | 0,9710 | 0,9669 |
| 1 | 0,500 | 0,9549 | 0,9526 |
| 2 | 0,750 | 0,9735 | 0,9712 |
| 3 | 1,000 | 0,9722 | 0,9722 |
| 4 | 0,182 | 0,9685 | 0,9651 |
| 5 | 1,000 | 0,9710 | 0,9710 |

**O efeito é desprezível na acurácia e grande na seleção.** As diferenças
de R² ficam na terceira casa, sem vencedor consistente. O Jaccard médio
entre as duas configurações é 0,63 — mais de um terço do conjunto de
bandas muda por causa de uma opção de escalonamento que ninguém declarou.

Isso pesa muito mais aqui do que pesaria em outro trabalho: a **H5 é sobre
reprodutibilidade do conjunto de bandas, medida por Jaccard**. Se um
default de pacote move o Jaccard nessa magnitude, parte do que seria
atribuído ao método é efeito de implementação. Se eu tivesse fechado o
achado como "documentação imprecisa", como ele estava classificado, isso
teria passado.

`scale` virou parâmetro, com o default `FALSE` do pacote preservado, e
nada foi alterado no comportamento. A escolha virou **pergunta 13**.
Descartada de saída a terceira via — desligar o autoescalonamento do PLS
no A3 —, porque aí o A3 deixaria de usar o mesmo regressor do A1 e a
decomposição perderia a propriedade de os braços diferirem por exatamente
uma característica.

**Achados 7, 8 e 9 — o passe de documentação, e os dez estão fechados.**

- **7, números inconsistentes**: a tabela de custo do Tecator foi remedida
  numa única execução com o código atual, e substitui os valores soltos
  que apareciam em pontos diferentes desta entrada ("1.757 contra 101",
  "6 contra 101", razão de tempo como 25×, 24,6× e 30×). Eles vinham de
  execuções distintas — uma com `glob_ncomp` fixo, outra com busca —
  apresentadas como se fossem a mesma medição.
- **8, docstrings obsoletos**: quando a perturbação do verificador passou
  a ser dirigida, os textos que mandavam dimensionar `n_spurious_bands`
  conforme a granularidade do método ficaram falsos — a largura deixou de
  importar. Reescritos, com o histórico das três tentativas preservado,
  porque a sequência (uma banda → intervalo inteiro → destruir o vencedor)
  é o que explica por que o desenho atual é o que é.
- **9, processo**: o `PROTOCOLO.md` tratava o ADR 011 como resolvido
  dentro de uma seção marcada "(decidido)", quando o ADR está `proposto` e
  sem aprovação da orientação. A ressalva de status entrou no lugar.

**Sobre o critério de fechamento do Estágio 1.** A vistoria observou, com
razão, que o DIARIO de 21/09 fixou "o Estágio 1 fecha quando os ADRs 007 e
009 forem aprovados; depois, Estágio 2", e que o trabalho de hoje começou
o Estágio 2 sem isso. Fica registrado como está: os dois ADRs continuam
sem aprovação, a orientação não respondeu desde 17/09, e a decisão de
seguir assim mesmo foi minha. O mesmo vale para o ADR 008, já anotado
acima. Nenhum status de ADR foi alterado por causa disso.

**Erro no ADR 008: o `plsVarSel` não tem CARS.** Preparando a reunião de
amanhã, fui conferir os pacotes no próprio ambiente. O `plsVarSel` 0.10.0
exporta 31 funções e **nenhuma é CARS** — tem `ga_pls`, `VIP`,
`mcuve_pls`, `spa_pls`, `bve_pls`, entre outras. O `mdatools` 0.16.0
também não tem; tem `ipls` e `vipscores`. O ADR 008 afirmava, desde
16/09, que o `plsVarSel` implementava CARS, GA-PLS e VIP. Escrevi sem
verificar, e a pergunta 4 enviada à orientação em 21/09 foi construída
sobre essa premissa.

**Onde o CARS existe de verdade.** Três candidatos: o `carsAlgo`, pacote
no CRAN que se descreve como *"inspired from the work of Li et al.
(2009)"*; o `auswahl`, em Python; e o **`libPLS`**, a biblioteca do grupo
de **Hongdong Li**, primeiro autor do artigo que define o CARS. O libPLS
tem artigo próprio publicado no *Chemometrics and Intelligent Laboratory
Systems*, site oficial em `libpls.net`, e a pasta `R/` do repositório traz
`carspls.r` e `carsplsorigin.r`.

**Decisão tomada, não perguntada: libPLS.** Como "implementação
estabelecida", no sentido em que o pipeline usa a expressão, não há
candidata mais forte que a dos próprios autores do método, publicada e
revisada. As outras duas são reimplementações de terceiros — e o portão
existe justamente para validar a implementação, então referência de
terceiros é o que menos serve ali. A escolha vai ao ADR 008 com a
justificativa escrita, que é como a orientação pediu em 14/09 ("eu aprovo
o ADR, não a escolha solta numa mensagem"), e não como pergunta de
reunião.

**Duas ressalvas registradas no ADR.** O libPLS não é pacote R: são 17
arquivos `.r` soltos, sem `DESCRIPTION` nem `NAMESPACE`, então não há
versão a fixar por gerenciador — a proveniência fica por **commit fixo com
`sha256`**, a mesma disciplina do tarball do `pls` e do CSV do Mango. E a
biblioteca é primariamente MATLAB: o porte em R é secundário, e **não foi
verificado se roda**. Se não rodar, a escolha volta à orientação.

**Correção conceitual de passagem.** O pipeline **nunca menciona R** — nem
`rpy2`, nem pacote nenhum. Ele diz apenas "prefira implementações
estabelecidas a reescrever", e todos os blocos de código dele são Python.
A escolha de linguagem sempre foi inferência do ADR 008, não exigência do
pipeline, e isso não estava escrito. Passou a estar, junto com a
consequência: o critério é **por método**, e nada obriga a uma linguagem
única — o VIP já era Python por esse mesmo raciocínio.

A pergunta 4 (nº 6 da `PERGUNTAS.md`) foi reescrita sobre o mecanismo
correto, e o que ela pergunta encolheu: só o aval para o caminho em R no
iPLS e no GA-PLS, mais a chance de ele objetar ao libPLS.

**Próximo**
Medir o custo do `IPLSArm` nos outros três conjuntos, sobretudo no
bioprocess (n=6.472, p=1.870), antes de seguir para o CARS. Se a seleção
aninhada não couber lá, isso é resultado e vira decisão de protocolo.

## 2026-09-29

**A orientação cedeu o código do paper.** O repositório
`prior-guided-spectral-gating-main` foi disponibilizado em 29/09, e está em
`docs/fontes/prior-guided-spectral-gating-main/` — **fora do
versionamento**, no `.gitignore`, porque é material de terceiros e traz
manuscritos de revisão ainda não publicados (`revision_r2`,
`revision_talanta`), além dos CSVs de espectros. O repositório deste
trabalho é público.

### A divisão treino/teste, respondida na fonte

`src/data/preprocessing.py`, `preprocessing_fixed.py` e
`preprocessing_multi.py` — os três fazem:

```python
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)
```

Aleatória com semente 42, **nos dois conjuntos**. Isso:

- **confirma o ADR 010**, cuja divisão do Gasoline era inferência pelos
  números e agora tem fonte no código;
- **derruba a divisão do Tecator em uso**. O modo "protocolo da
  literatura" usa 172/43 sequencial, aprovado em 01/09 (ADR 005). O paper
  não usou sequencial.

Protocolo completo reproduzido, com os dados e o código deles — Z-score de
X e y ajustado no treino, `PLSRegression` do sklearn, H = 10 e H = 5:

| conjunto | obtido | publicado |
|---|---|---|
| Tecator | R² 0,9191 / RMSE 0,2957 | 0,919 / 0,296 |
| Gasoline | R² 0,9752 / RMSE 0,1453 | 0,975 / 0,145 |

Quatro métricas, terceira casa decimal.

### Achado grave: o alvo do Tecator no paper é água, não gordura

Em `data/raw/tecator/targets.csv` daquele repositório, o cabeçalho não
corresponde ao conteúdo:

| coluna rotulada | faixa real | o que é de fato |
|---|---|---|
| **Fat** | 39,30 – 76,60 | **água** |
| **Water** | 0,90 – 49,10, média 18,14 | **gordura** |
| Protein | 11,00 – 21,80 | proteína |

As faixas canônicas estão fixadas no ADR 004, conferidas em Python e em R,
e confirmadas pela orientação em 03/09. A coluna "Water" daquele arquivo é
idêntica, linha a linha, ao `y` que o nosso loader carrega do `skfda` — e
o `X` dos dois é idêntico também.

Todos os scripts do repositório selecionam `y_train[:, 0]`, a coluna
rotulada "Fat" — `baseline_pls.py` (com o comentário `# Fat normalizado`),
os de treino do modelo, e o `one_se_analysis.py` da rodada de revisão.

Rodando o protocolo deles nas três colunas:

| coluna | conteúdo real | R² | RMSE |
|---|---|---|---|
| 0 "Fat" | água | **0,9191** | **0,2957** |
| 1 "Water" | gordura | 0,9489 | 0,2365 |
| 2 "Protein" | proteína | 0,9182 | 0,3088 |

Só a coluna 0 bate nas duas métricas. (A proteína bate no R² por
coincidência; o RMSE separa.) E o 0,9489 da gordura é exatamente o número
que já tínhamos medido em 21/09 ao testar a semente 42 no Tecator —
achávamos que era desacordo com o paper, e era o valor correto da gordura.

**O que fecha a identificação:** `revision_r1/one_se_output.txt`, saída da
rodada de revisão (manuscrito CHEMOLAB-D-26-00658R1, Revisor #2), registra
`H_min = 14`, `RMSECV = 0,2093`, `SE = 0,0269`, `H* = 10` e
`H = 10 (paper): R2 = 0.9191  RMSE = 0.2957`. A Seção 4.2 do artigo
publicado traz exatamente esses números. O script que gerou esse arquivo
declara na linha 9: *"baseline_pls.py-compatível (y_train[:, 0],
PLSRegression default)"*.

Três evidências independentes, portanto: a aritmética das faixas, o código
que seleciona a coluna, e o arquivo de saída da revisão que reproduz o
texto publicado.

**O que permanece sem explicação.** Em 03/09 a orientação inspecionou o
loader em `revision_pgsg_0_r1` e reportou que o CSV do OpenML nomeia as
colunas moisture, fat, protein, e que o `y` bruto tinha min 0,9, max 49,1,
média 18,14 — a faixa da gordura. Isso é verdade sobre o arquivo que ela
olhou. Em algum ponto entre aquele download e este `targets.csv`, as
colunas foram gravadas numa ordem e o cabeçalho escrito noutra. Quem
resolve essa parte é a orientação; o achado não depende dela.

**Por que passou despercebido.** Gordura e água têm correlação −0,988 no
Tecator, então prever uma ou outra dá desempenho parecido. Nada quebra,
nada dá erro, e o resultado parece bom. É exatamente o mecanismo que a
orientação descreveu em 03/09 ao levantar a hipótese de coluna trocada —
hipótese que ela descartou conferindo o cabeçalho de um CSV diferente. Neste
arquivo, conferir o cabeçalho era justamente a checagem que não funcionava.

**Relação com o corrigendum.** Em 03/09 a orientação disse avaliar um
corrigendum cobrindo a razão amostras-por-parâmetro, **a faixa da gordura**
e a proveniência, com a conclusão de que "nenhum resultado do artigo está
comprometido". Se o achado se confirmar, a premissa se inverte: a faixa
"7% a 76%" não é erro de prosa — 76,6 é o máximo da coluna que foi de fato
usada. Corrigir apenas a prosa tornaria o texto internamente consistente e
apagaria a única pista visível da troca.

**Verificação reproduzível:** `scripts/verificar_alvo.py` imprime as quatro
checagens. Escrito em 29/09 para levar à orientação. Depende do repositório
da orientação em `docs/fontes/`, que não é versionado.

### Consequências para este trabalho, a decidir com a orientação

- **ADR 005 e 010**: a divisão de literatura do Tecator deixa de ser
  172/43 sequencial e passa a ser a aleatória com semente 42. O ADR 010
  ganha fonte no código para o Gasoline.
- **ADR 004**: a conclusão "nenhum resultado do paper está comprometido"
  precisa ser revisitada.
- **Portão do Estágio 2**: reproduzir o número publicado do Tecator passa a
  significar prever água.
- **Estágio 3**: o braço B4 deve reproduzir o modelo publicado — que foi
  treinado em água.

Nada foi alterado no código ou nos ADRs por causa disso. O achado vai à
orientação primeiro.

### A orientação aceitou o achado, no mesmo dia

Achado levado por mensagem em 29/09, com a saída da verificação. Resposta
no mesmo dia, ainda em 29/09. O registro bruto está em `docs/orientacao/`,
fora do versionamento.

**Ela conferiu outro artefato em 03/09.** Nas palavras dela: abriu o loader
do `pgsg_1`, que lê o CSV do OpenML com cabeçalho `moisture, fat, protein`
e seleção em `-2`; ali o alvo é gordura de fato, e o 0,9 / 49,1 / 18,14 que
reportou estava correto **para aquele arquivo**. Mas aquele não é o código
que gerou o artigo — o `targets.csv` do `prior-guided-spectral-gating-main`
é o código-fonte declarado na publicação. São artefatos diferentes, e ela
conferiu o errado. Isso fecha o que a entrada acima deixou como "permanece
sem explicação".

**O mecanismo, identificado por ela.** O `targets.csv` tem conteúdo na ordem
do StatLib/OpenML (umidade, gordura, proteína) com cabeçalho escrito na
ordem do `skfda` (Fat, Water, Protein). A troca aconteceu **na exportação
do CSV, não no carregamento** — por isso nenhum teste de carregamento
pegaria.

**Ela aceita a conclusão.** Quatro números na precisão reportada não
coincidem por acaso; a leitura mais direta é que os resultados do Tecator
no artigo publicado foram calculados sobre umidade, não gordura.

**O escopo mudou, na avaliação dela.** Deixa de ser corrigendum de prosa:
Tabela 1, Seção 4.2, Fig. 2 e Fig. 3 na parte do Tecator passam a reportar
um alvo diferente do declarado. E atinge a Seção 5.2, o argumento central
de interpretabilidade — a banda de 931 nm é atribuída ao estiramento C–H da
gordura, mas com ρ = −0,988 ela apareceria de qualquer forma. O argumento
que ela usou em setembro a favor ("o resultado não distingue os alvos")
corta ao contrário: a banda não valida a escolha do alvo, e a frase que
atribui a seleção à gordura foi escrita sobre um modelo que previa água.
Palavra dela: precisa ser **reformulado**, não corrigido. O Gasoline não é
afetado; o método também não, e o PLS com gordura real dá 0,9489, o que
alarga a distância para o PGSG.

**Três verificações pedidas**, nessa ordem e com prioridade sobre o resto:

1. Confirmar que o `targets.csv` é mesmo o insumo das rodadas publicadas —
   data de modificação, histórico do git daquele repositório, e qual script
   o gerou a partir de qual fonte. Se houver script de exportação, ele
   mostra a troca literalmente.
2. Conferir a identidade da coluna 0 contra a água do `fda.usc` elemento a
   elemento, não só por mínimo e máximo, e confirmar o alinhamento das 215
   linhas entre `targets.csv` e a matriz X.
3. Rodar o pipeline completo com a coluna correta — PGSG inclusive, não só
   o PLS — para medir a extensão do que muda.

### Decisão da orientação: o portão do Estágio 2 muda de âncora

Palavra dela: o portão de validação do Estágio 2 previa comparação contra
os valores publicados do Tecator, e **esses valores estão suspensos até a
verificação fechar**. A âncora passa a ser a própria reexecução do protocolo
do artigo com o alvo correto, e isso deve ser registrado em ADR.

E a ordem de prioridade: **os ADRs 006 e 007 podem esperar; as verificações
vêm primeiro.**

Nada foi alterado ainda. O ADR da nova âncora sai depois das verificações,
que é quando se sabe o que ele deve fixar.

### Verificação 1, fechada: o `targets.csv` é o insumo das rodadas publicadas

Rodada em 29/09. O script é `scripts/verificar_origem_targets.py`.

**O zip não respondia.** Todos os arquivos com data 29/09 09:44, que é a
extração; a pasta enviada não tem `.git`. Os dois primeiros itens do pedido
eram impossíveis com aquele material.

**O repositório público resolveu.** O manuscrito declara o código em
`github.com/clarimar/prior-guided-spectral-gating`, e o link está acessível.
Clonado em `~/pgsg-github`, fora deste repositório, com
`--filter=blob:none --no-checkout`. São 18 commits, de 23/05/2026 a
09/09/2026.

- `data/raw/tecator/targets.csv` e `spectra.csv` entraram no **commit
  inicial** (`42c0b30`, 23/05/2026 10:01) e **nunca foram alterados**.
  Atravessaram intactos as três rodadas de revisão — R1 em julho, R2 em
  agosto, Talanta em setembro.
- Os dois arquivos do GitHub são **byte a byte idênticos** aos do zip,
  conferido por `sha256` do blob contra o arquivo
  (`targets.csv`: `3115d049…`, `spectra.csv`: `cc8b2b09…`).
- **Nenhum script de exportação foi apagado** em toda a história do
  repositório; as únicas exclusões são intermediários de LaTeX, em agosto.

Com a reprodução dos quatro números, isso fecha a pergunta: o arquivo é o
insumo das rodadas publicadas, e não um artefato gerado depois.

**A fonte declarada não existe.** Os dois scripts de download
(`src/data/download.py`, `src/data/download_old.py`) e o
`scripts/download_tecator.R` chamam `data(meatspec, package="pls")`. O
pacote `pls` não tem esse conjunto — só `gasoline`, `mayonnaise`,
`oliveoil` e `yarn`, conferido no R desta máquina —, e nenhum pacote
instalado aqui o tem. Esses scripts caem no `except` e não poderiam ter
gerado os arquivos. O `spectra.csv` confirma por outro lado: tem cabeçalho
`850nm, 852nm, ...`, enquanto aquele código grava `pd.DataFrame(X)`, que
daria `0, 1, 2, ...`.

**A fonte de fato é o `skfda` ou o `fda.usc`, indistinguíveis pelos dados.**
O `spectra.csv` é idêntico linha a linha ao X de `fetch_tecator()` — e
também ao `tecator$absorp` do `fda.usc`, porque **o X das duas bibliotecas é
idêntico entre si** (conferido em 29/09). Logo o X bater com o skfda não
identifica qual das duas foi usada; identifica apenas que não foi o
`meatspec`. O `targets.csv` é o mesmo `y`, com as colunas 0 e 1 **trocadas**
em relação à ordem das duas bibliotecas:

| no `targets.csv` | conteúdo | posição na biblioteca |
|---|---|---|
| 0, rotulada `Fat` | água | 1, `water` |
| 1, rotulada `Water` | gordura | 0, `fat` |
| 2, rotulada `Protein` | proteína | 2, `protein` |

**O que identifica o modo de geração:** o cabeçalho do `spectra.csv` é
`850nm, 852nm, ..., 1047nm, 1050nm`. Os `argvals` das duas bibliotecas são
`850,0 / 852,0202 / 854,0404 / ... / 1047,9798 / 1050,0` — o
`linspace(850, 1050, 100)` registrado no adendo do ADR 004. O cabeçalho é
esse eixo **truncado para inteiro**: 1047,9798 virou `1047nm`, não 1048. Um
CSV do StatLib ou do OpenML não traria esses valores quebrados para truncar.
O arquivo foi, portanto, gerado por código a partir de uma dessas duas
bibliotecas.

É o mecanismo que a orientação descreveu. O que muda é a origem: uma das
duas bibliotecas, não o CSV do OpenML.

**O script que fez a troca não está no repositório e nunca esteve.** Não há
menção a `skfda` ou `scikit-fda` em lugar nenhum, nem no `requirements.txt`,
que lista `rpy2` com o comentário "R integration (for Tecator download)".

**Achado lateral:** a declaração de disponibilidade de dados do manuscrito
(`revision_r1/manuscript_R2.tex`, linha 538) afirma que os dois conjuntos
vêm do pacote R `pls`. O Tecator não vem.

### Verificação 2, fechada: a coluna é a água, e as linhas estão alinhadas

Rodada em 29/09. O script é `scripts/verificar_alinhamento_tecator.py`. O
`fda.usc` não estava instalado nesta máquina — o ADR 004 registra o uso dele
em 03/09, mas a instalação não persistiu —, e foi instalado agora.

**Identidade elemento a elemento, nas 215 linhas, contra o `tecator$y` do
`fda.usc`:**

| coluna do `targets.csv` | casa com | linhas iguais | maior diferença |
|---|---|---|---|
| 0, `Fat` | `Water` | 215/215 | 0,00e+00 |
| 1, `Water` | `Fat` | 215/215 | 0,00e+00 |
| 2, `Protein` | `Protein` | 215/215 | 0,00e+00 |

Diferença exatamente zero. Não é semelhança de faixa: são os mesmos valores.

**As linhas não foram embaralhadas.** O `spectra.csv` é idêntico ao
`tecator$absorp` linha a linha, e o `targets.csv` bate com o `tecator$y` sem
reordenar linhas. A linha *i* do espectro corresponde à linha *i* do alvo. O
erro está só na ordem das **colunas** de `y`, o que limita o estrago e torna
a correção mecânica.

**Duas fontes independentes concordam.** O `y` do `fda.usc` (R) e o do
`scikit-fda` (Python) têm o mesmo conteúdo. A identificação das colunas não
depende da biblioteca.

**Sobre qual lado foi alterado.** As colunas do `tecator$y` no `fda.usc` se
chamam `Fat, Water, Protein`, na mesma ordem em que o cabeçalho do
`targets.csv` foi gravado — e é também a ordem do `skfda`. O conteúdo, por
outro lado, está em água, gordura, proteína. Qual dos dois lados foi
mexido não se decide pelos arquivos: sem o script, "cabeçalho correto sobre
conteúdo permutado" e "conteúdo numa ordem de origem com cabeçalho escrito
de outra" explicam igualmente o resultado. A evidência do eixo truncado
(verificação 1) favorece a primeira leitura, já que o gerador leu de uma
biblioteca cuja ordem é gordura, água, proteína — mas isso é inferência, não
prova. O efeito é o mesmo, e é o que a orientação descreveu.

**Em aberto, para olhar depois — réplicas no Tecator.** A checagem de
unicidade feita de passagem mostrou **22 espectros repetidos linha a linha**
no Tecator, e a mesma contagem aparece na fonte (`fda.usc`), então não é
artefato do CSV. Conferido um par: as linhas 185 e 214 têm X idêntico e y
idêntico — são réplicas da mesma amostra física. O ADR 009 deste trabalho é
justamente sobre partição agrupada por amostra física; se essas réplicas
existem e o Tecator é particionado aleatoriamente, há vazamento entre treino
e teste. Nada foi alterado; fica registrado para avaliação.

**Próximo**
Verificação 3: rodar o pipeline completo com a coluna correta, PGSG
inclusive, para medir a extensão do que muda. Depois o ADR da nova âncora do
portão do Estágio 2, e a medição do custo do `IPLSArm` nos outros três
conjuntos.

## 2026-09-30

Dia da verificação 3, de duas auditorias independentes sobre as três
verificações, e das correções que elas produziram. O material para a
orientação ficou em `results/`, e a decisão que ela pediu virou o ADR 013.

### Verificação 3, fechada: a extensão do que muda com o alvo correto

Script: `scripts/verificar_pipeline_tecator.py`. Reimplementa o pipeline do
artigo — não roda os scripts deles — importando os modelos e refazendo o
protocolo de `preprocessing_fixed.py`, `train_light.py`, `train_with_vip.py`,
`train_with_rf.py`, `train_random.py`, `cross_validate.py` e
`train_proper.py`. Conferido linha a linha contra os originais; as contagens
de parâmetros batem com o manuscrito nos três modelos (1.765, 6.882,
109.221), o que fixa o mapeamento. O `torch` foi instalado no `~/venv-tcc`
para isto (2.14.1+cpu).

**Tabela 1 do Tecator**, mediana e faixa entre 10 réplicas — o pipeline
original não fixa semente em lugar nenhum:

| linha | publicado | col 0 = água | col 1 = gordura |
|---|---|---|---|
| PLS | 0,919 | 0,919 | **0,946** |
| PLS, 5-fold | 0,921 | 0,922 | 0,955 |
| Ours (ANOVA), teste único | 0,941 | 0,922 [0,80;0,96] | 0,922 [0,84;0,94] |
| Ours (ANOVA), 5-fold | 0,862 | 0,869 [0,82;0,89] | 0,868 [0,68;0,89] |
| Ours (VIP) | 0,903 | 0,909 | 0,930 |
| Ours (RF) | 0,938 | 0,933 | 0,937 |
| Random init | 0,871 | 0,888 | 0,912 |
| Plain CNN | 0,235 | −0,019 [−2,59;0,21] | 0,005 [−0,53;0,17] |

A coluna 0 reproduz o publicado — PLS 0,919/0,296 no teste único e 0,922 em
5-fold contra os 0,921 do manuscrito. É o protocolo do artigo, não uma
aproximação.

**O H do PLS teve de ser refeito.** `manuscript_R2.tex:386` determina
"Reported PLS results use H* throughout", com H* pela regra de um erro-padrão
sobre LOO. O H=10 é o H* **da água**. Para a gordura a regra dá **H\*=12** e
R² **0,946** — e não 0,9489, que é o valor com H=10 e foi o número citado pela
orientação na mensagem de 29/09. A implementação se valida contra
`revision_r1/one_se_output.txt`: reproduz H_min=14, RMSECV 0,2093, SE 0,0269,
H\*=10 na coluna 0.

**A distância entre PGSG e PLS**, comparando 5-fold com 5-fold, que é o
número justo e está no próprio manuscrito (linha 388):

| | PLS 5-fold | PGSG 5-fold | lacuna |
|---|---|---|---|
| água | 0,922 | 0,869 | 5,7% |
| gordura | 0,955 | 0,868 | 9,1% |

Cresce cerca de 60%, **não dobra**. O mecanismo: o PGSG vai de 0,869 para
0,868 (Wilcoxon pareado p=0,846; Mann-Whitney p=0,910) — trocar o alvo não o
move. Quem muda é o PLS, determinístico, de 0,919 para 0,946. O aumento da
lacuna vem inteiramente do PLS.

**O prior ANOVA contra a inicialização aleatória**, por Mann-Whitney:

| coluna | ANOVA | aleatório | diferença | p |
|---|---|---|---|---|
| 0, água | 0,922 | 0,888 | +0,033 | **0,021** |
| 1, gordura | 0,922 | 0,912 | +0,010 | 0,307 |

Na coluna publicada a vantagem existe; na gordura, some no ruído. Com a
ressalva de que os dois braços usam critérios de parada diferentes.

**Nenhum número desta tabela é medida limpa de desempenho.** Os braços de
teste único param observando o próprio conjunto de teste e ficam com o modelo
da última época; o 5-fold tem o mesmo problema contra a fold de validação, e
além disso usa um prior calculado sobre os 172 do treino, que contêm as folds
de validação. O protocolo foi reproduzido como está, de propósito.

### Entregas em `results/`

Três relatórios em Markdown, gerados por
`scripts/gerar_relatorio_verificacao.py`, cada um com o enunciado do pedido,
a resposta em prosa e a saída bruta como anexo. A orientação lê documento,
não terminal.

- `verificacao_1_procedencia_do_targets.md`
- `verificacao_2_alinhamento_do_tecator.md`
- `verificacao_3_pipeline_com_o_alvo_correto.md`

### ADR 013 — a âncora do portão do Estágio 2

Escrito, status **proposto**. Fixa o protocolo da âncora (partição semente
42, Z-score de X e y, H\* por LOO+1SE refeito por coluna, alvo por nome) e os
valores de referência com a gordura. Mantém a coluna da água como controle.
Registra a ressalva das réplicas.

### Duas auditorias independentes, e o que elas derrubaram

Duas sessões separadas auditaram as três verificações. Tudo que segue foi
**conferido rodando** antes de entrar aqui.

**Erros meus, corrigidos:**

- O H do PLS estava fixo em 10 para as duas colunas (acima).
- A lacuna usava média e desvio entre réplicas. Duas réplicas colapsam na
  gordura — sementes 5 e 7, uma fold cai para ~0 em cada. Passou a mediana e
  faixa, e o script agora lista as réplicas anômalas.
- A lacuna comparava PGSG em 5-fold contra PLS em teste único. O número justo
  está no manuscrito e passou a ser usado.
- O teste ANOVA × aleatório era Wilcoxon pareado por semente. Não vale:
  semente igual não emparelha nada entre os dois braços, porque as camadas
  seguintes partem de pesos diferentes. Passou a Mann-Whitney.
- O script gravava `__pycache__` dentro da árvore da orientação, contra a
  promessa do próprio cabeçalho. Removido, e `sys.dont_write_bytecode = True`
  antes do primeiro import.
- O cabeçalho dizia que só as linhas de teste único eram otimistas; o 5-fold
  também é.

**Afirmações minhas que caíram:**

- "as 20 maiores do Gasoline vão de 150 a 261, não contíguas" — **19 das 20
  são exatamente as bandas 150–168**. O texto publicado erra por uma banda; eu
  exagerei a discrepância.
- "9 das 10 maiores aparecem em todas as folds, não 8" — veio de uma semente.
  Nas dez: 9, 8, 7, 8, 9, 10, 9, 10, 10, 8. O 8 publicado aparece em três.
- "a ablação de bandas não reproduz" — cai pela metade. Com a leitura
  "retreinar sem as bandas" dá 0,28–0,72 e 0,83–0,87, perto dos 0,431 e 0,794
  publicados. Eu havia testado só a leitura "zerar a entrada no teste".
  Os números definitivos são os do relatório da Seção 5.2, medidos no
  script em dez sementes e nas duas variantes do retreino (ver "Revisão do
  relatório da Seção 5.2", adiante).

### Correções à entrada de 29/09

Não reescrevo a entrada anterior; as correções ficam aqui.

- **"Duas fontes independentes concordam" está errado.** O
  `skfda.datasets.fetch_tecator` chama `_fetch_fda_usc("tecator")`: lê do
  próprio `fda.usc`. Conferir os dois mostra que o resultado não depende do
  caminho de leitura, e nada além. Fonte de fato independente seria o OpenML
  505. O resultado da verificação 2 não muda.
- **"A fonte declarada não existe" é forte demais.** O `meatspec` existe no
  pacote R `faraway`, onde traz só a gordura e não as três colunas. O certo é
  "não existe no pacote declarado".
- **A data original existe.** O `overleaf_submission.zip` preserva a data de
  cada entrada: as figuras da submissão são de **21/05/2026 17:45**, dois dias
  antes do commit inicial do GitHub (23/05). Logo o git **não cobre** o
  período em que os resultados foram gerados. "É o insumo das rodadas
  publicadas" continua valendo, mas pela reprodução numérica exata, não pelo
  histórico.
- **Onde o script de exportação pode estar:** `src/data/download.py:73`,
  `README_1.md` e `setup_project.py` apontam para
  `~/Dropbox/chemometric-band-selection/`, o projeto anterior. "Nunca esteve"
  vale só para o repositório do GitHub.

### A Seção 5.2 reporta a inicialização

**Correção de escopo, feita ainda em 30/09.** Eu havia classificado isto como
"achado não pedido" e deixado fora dos relatórios. Errado: a mensagem da
orientação enumera o que o achado atinge — "a Tabela 1, a Seção 4.2, a Fig. 2
e a Fig. 3... **E atinge a Seção 5.2**, que é o argumento central de
interpretabilidade... precisa ser reformulado, não só corrigido" — e em
seguida pede o pipeline completo "para saber a extensão do que muda". A
Seção 5.2 está dentro do pedido, e é a parte que ela mais destacou.

Medido em `scripts/verificar_secao52_pgsg.py`.

As gates de um modelo **sem um único passo de treino** reproduzem os valores
publicados, nos dois conjuntos:

| | sem treinar | treinado | publicado |
|---|---|---|---|
| Tecator, banda topo | 931 nm | 931 nm | 931 nm |
| Tecator, peso | 0,215 | 0,219 | 0,215 |
| Tecator, corr. com o prior | **0,348** | 0,335 | **0,348** |
| Tecator, região C–H | 7,389% | 7,213% | 7,4% |
| Tecator, região O–H | 3,536% | 3,535% | 3,5% |
| Gasoline, banda topo | 154 | 154 | 154 |
| Gasoline, peso | **0,130** | 0,107 | **0,130** |
| Gasoline, corr. com o prior | **0,507** | 0,495 | **0,507** |

O `analyze_gates.py` cria um modelo novo e lê as gates; não há `torch.load`
ali, e nenhum script do pipeline do Tecator chama `torch.save`. A Fig. 1
publicada, extraída do `overleaf_submission.zip`, coincide com a
inicialização ponto a ponto, inclusive no vale de 862 nm.

Isso falsifica a frase da legenda (linha 473): "The moderate correlation with
the ANOVA prior (r=0.35) **confirms genuine data-driven refinement rather
than mere reproduction of initialization**".

**E há um mecanismo, que explica o pico.** O prior é normalizado min-max,
então o máximo vale **exatamente 1**, e o `clip(1 − 1e-7)` o manda para logit
16,12. A banda vizinha, com prior 0,9905 — 1% menos —, fica em 4,65:

| banda | prior | logit | gate |
|---|---|---|---|
| 40 | 1,000000 | 16,12 | 0,2148 |
| 39 | 0,990542 | 4,65 | 0,0217 |
| 41 | 0,975696 | 3,69 | 0,0179 |

Gate dez vezes maior por 1% de diferença no prior. O "dramatic sharpening of
the peak at 931 nm" (linha 481), apresentado como aprendizado, é consequência
mecânica de `(p−min)/(max−min)` → `clip` → `logit`. O mesmo mecanismo produz
o vale em 862 nm, onde o prior mínimo vira −16,12.

Consequência: a banda campeã começa **11,5 logits** à frente da segunda,
enquanto o deslocamento **medido** de cada logit em 200 épocas fica entre
1,47 e 1,93. (O passo do Adam é da ordem do *learning rate*, o que dá ~2,0
em 200 passos, mas isso é uma referência, não um teto rígido — o que
sustenta a conclusão é a medida.) **O topo não tem como mudar.** As posições
de baixo, onde os logits estão próximos, reordenam — o que explica a
estabilidade entre folds sem que ela seja evidência de aprendizado.

**Duas afirmações do manuscrito que não fecham com o próprio material:**

- linha 388 publica PLS 5-fold `0,921 ± 0,018`; o `one_se_output.txt` do autor
  registra `0,9218 ± 0,0439` nas mesmas folds. A média bate, o desvio não.
- linha 390 afirma semente fixa 42 e variação "<0,02 in R²". Nenhum script do
  pipeline do Tecator chama `torch.manual_seed`, e o ANOVA em teste único
  varia de 0,80 a 0,96 nas dez réplicas.

**Onde mais a afirmação aparece:** `submission_package/highlights.txt`,
`cover_letter.txt`, `paper_complete.txt` e `revision_r2/pgsg_1_R2.tex:358`.

Nada disto foi enviado. Está em `docs/PENDENCIAS.md`, bloco C, para a
orientação decidir quando e como.

### Achado sobre ESTE trabalho: as réplicas do Tecator e o ADR 009

O mais sério do dia, e não é sobre o artigo.

```
pares de espectros IDENTICOS no Tecator : 22
pares que o ADR 009 põe no MESMO grupo  :  2
pares que ele SEPARA                    : 20
```

O ADR 009 agrupa réplicas do Tecator por vizinhança de linha. Vinte dos 22
pares idênticos estão em linhas distantes, caem em grupos diferentes, e podem
cair em lados opostos da partição no `evaluate()`. **Isso atinge todo número
do Tecator deste projeto** — piso de ruído, comparação de pré-processamento,
iPLS.

A premissa escrita no ADR 009, de que repetições distantes "são compatíveis
com coincidência", é falsa: são espectros de 100 canais idênticos bit a bit.

No artigo, 7 desses pares atravessam a partição publicada. O efeito medido
sobre o PLS é pequeno — a gordura vai de 0,946 para 0,943 — e não foi medido
sobre os demais braços.

**Nada foi alterado.** O status do ADR 009 segue a palavra da orientação, e o
achado vai a ela primeiro.

### `docs/PENDENCIAS.md`

Arquivo de trabalho, temporário, separado em: o que é deste trabalho (A),
correções nos scripts (B) e material sobre o artigo (C). No fim do dia, B1 a
B4 estão aplicados, o bloco C entrou no relatório da Seção 5.2, e só o A1
segue aberto. O que for resolvido sai de lá e entra na entrada do DIARIO do
dia.

### Revisão do relatório da Seção 5.2

Uma terceira leitura, depois de o relatório `verificacao_3b_secao_5_2.md`
ficar pronto, achou nele duas afirmações que não se sustentavam, e uma
lacuna no relatório 3:

- **"A mediana entre sementes é 8, o valor publicado é o típico."** Com cinco
  sementes (`9, 8, 7, 8, 9`) a mediana é 8; com dez, da mesma sequência
  (`9, 8, 7, 8, 9, 10, 9, 10, 10, 8`), é 9. O número dependia de quantas se
  rodavam. O script passou a dez sementes, e o relatório agora diz o que a
  medida sustenta: o valor vai de 7 a 10, e o 8 publicado aparece em 3 das
  10 — possível, não típico.
- **O retreino da ablação mantinha o prior sem dizer.** Com o prior mantido,
  a porta continua pondo ~21% do peso na banda 931, zerada, e o treino não
  redistribui. É uma escolha que move o resultado, e ela não estava
  declarada. Agora as duas variantes são medidas, com os mesmos sorteios:
  mesmo prior 0,35 [0,18; 0,53], prior zerado 0,63 [0,28; 0,72], contra
  0,431 publicado. O publicado cai dentro da faixa de ambas.
- **A coluna "depois de treinar" era de uma semente.** Refeita em dez: o
  treinado nunca chega aos valores publicados (Tecator, correlação 0,332 a
  0,340 contra 0,348; Gasoline, peso 0,102 a 0,110 contra 0,130, correlação
  0,487 a 0,500 contra 0,507).
- **O relatório 3 não apontava para o 3b.** Quem lesse só o primeiro
  concluiria que "o PGSG praticamente não muda" sem saber que as portas
  publicadas são a inicialização. Ganhou uma remissão na resposta curta.

Os dois relatórios foram regenerados pelo `gerar_relatorio_verificacao.py`.

### Quarta auditoria, refazendo cada afirmação por outro caminho

Sessão nova, com a instrução de não confiar nos scripts que geraram os
relatórios: cada afirmação refeita por caminho diferente — R puro para a
verificação 2, PLS e portas reimplementados do zero em numpy/sklearn, o
código do artigo lido de novo, e o texto conferido contra o **PDF
publicado**, não só contra o `manuscript_R2.tex`.

**Confirmado:** histórico e `sha256` do repositório público (e ele não
mudou desde o clone); identidade das colunas em R (`identical()`); PLS
inteiro (H\* 10 e 12, 0,9191/0,2957, 0,9462/0,2428, 5-fold 0,922 e 0,955);
as portas da inicialização nos dois conjuntos; a fidelidade da
reimplementação do PGSG, receita por receita; o A1 contra os grupos do
loader. Os quatro scripts rodados de novo deram saída idêntica aos anexos.
Tudo o que os relatórios citam do manuscrito está também no PDF publicado.
Fato novo: os 22 pares de espectros idênticos do Tecator têm também o `y`
idêntico — são réplicas, não coincidência.

**Corrigido nos relatórios:**

- Relatório 3 dizia que a Plain CNN publicada caía "na cauda" da dispersão.
  Está **fora** da faixa das 10 réplicas, em R² (0,235 contra [−2,59; 0,21])
  e em RMSE (0,909 contra [0,93; 1,97]).
- Relatório 3b dizia que a Fig. 1 "coincide com a inicialização ponto a
  ponto". Nunca foi medido; a olho são iguais, mas a curva treinada também
  seria. Deixou de ser usada como evidência.
- Relatório 3b citava o deslocamento dos logits "entre 1,47 e 1,93": eram a
  semente 0 de cada coluna, apresentadas como faixa. Em 10 sementes: 1,45 a
  1,92 no Tecator, 1,22 a 1,79 no Gasoline. A conclusão se mantém.
- Relatório 1 afirmava, sem conferir, que o `meatspec` do `faraway` só tem a
  gordura. Conferido no `faraway` 1.0.9 do CRAN, lendo o arquivo de dados
  sem instalar o pacote (a instalação exige CMake para uma dependência):
  215 × 101, colunas `V1`–`V100` e `fat`.
- Relatório 3 citava só o Wilcoxon pareado. Passou a citar os dois testes,
  com a justificativa do pareamento — que aqui é legítimo, ao contrário do
  que o item B3 do `PENDENCIAS.md` sugeria.

### Varredura de treino: o que reproduz as portas publicadas

A formulação que eu vinha usando dizia que treino muito curto, ou com lr
cem vezes menor, reproduz o publicado. Isso nunca tinha sido medido em
script. Medido agora em `scripts/verificar_varredura_treino.py`, com
desenho e critério fixados no cabeçalho antes de rodar: 10 sementes,
"reproduz" = peso da maior porta **e** correlação com o prior iguais ao
publicado na terceira casa.

- Sem treino: 10 de 10 nos dois conjuntos.
- 1 a 5 épocas: 1 a 3 de 10 no Tecator, 0 a 1 de 10 no Gasoline.
- lr 1e-4 no protocolo do artigo: 4 de 10 no Tecator, **0 de 10** no
  Gasoline (peso 0,129 contra 0,130).
- Protocolo declarado, e qualquer KL de 0 a 10: 0 de 10 nos dois.

**A formulação caiu pela metade.** Treino curto ou com lr baixo deixa as
portas a 0,001–0,002 do publicado — praticamente iguais à inicialização —,
mas não as reproduz de forma consistente; só a inicialização reproduz em
todas as sementes. O KL não aproxima em nenhum valor. O relatório 3b passou
a dizer "correspondem à inicialização", com a tabela da varredura e a
saída dela como segundo anexo.

### Adendos datados, sem reescrever

O achado de 29/09 desmentia três registros que seguiam como estavam: o ADR
004 (aceito) dizia "dados do OpenML" e "nenhum resultado do paper está
comprometido"; a pergunta 5 do `PERGUNTAS.md` e a linha 5 da tabela do
`PROTOCOLO.md` diziam "erro de prosa". Os três ganharam adendo de 30/09. A
decisão do ADR 004 para este trabalho não muda, e o status também não. A
redação pode mudar quando a orientação responder.

O ADR 013 passou a dizer como os 7 pares foram tirados no cálculo do
0,946 → 0,943: dos dois jeitos dá o mesmo (0,9426 tirando do teste, 0,9428
tirando do treino).

### A fonte independente: OpenML 505

A verificação 2 só tinha o `fda.usc` (o skfda lê dele). Refeita contra o
OpenML 505 em `scripts/verificar_openml_tecator.py`, que entrou no
relatório 2 como segundo anexo. O OpenML tem 240 amostras; as 215 do
`spectra.csv` são as 215 primeiras, na mesma ordem, com espectro idêntico. A
coluna rotulada `Fat` é a `moisture` do OpenML, 215/215 com diferença zero;
`Water` é `fat`; `Protein` é `protein`. Duas rotulagens independentes, a
mesma resposta — com a ressalva de que as duas distribuições descendem do
mesmo arquivo do StatLib.

O script errou na primeira execução, e a trava que eu tinha posto o parou:
o teste de ordem buscava, para cada linha, "a linha mais parecida" do
OpenML, e os 22 espectros repetidos fazem essa busca devolver a primeira
ocorrência. Era defeito do teste, não dos dados — a diferença posição a
posição já dava zero. Passou a comparar posição com posição.

### Releitura do pedido: o que faltava no "pipeline completo"

Relendo a mensagem de 29/09 frase por frase, e o artigo inteiro atrás de
todo resultado do Tecator, apareceram dois lugares que os relatórios não
cobriam:

- **O resumo e a conclusão** repetem o argumento da Seção 5.2 ("*the moderate
  correlation ... (0.35–0.51) confirms ... rather than merely reproducing
  initialization*"). O relatório 3b só listava highlights, carta e textos
  de fora do artigo.
- **A Seção 3.4** (`manuscript_R2.tex:267`) afirma uma busca em grade do
  peso do KL no Tecator: λ ≥ 0,01 "colapsa para o prior" (r > 0,85) e
  λ ≤ 1e-4 fica "indistinguível da inicialização aleatória". Não há script
  dela no repositório. Refeita em `scripts/verificar_kl_secao34.py`, com a
  grade e o protocolo do texto, 50 treinos por λ: a correlação fica entre
  0,331 e 0,351 em todos os λ, nenhum treino passa de 0,85, e com λ = 1e-4
  as portas seguem agrupadas em 0,337, enquanto as da inicialização
  aleatória vão de 0,17 a 0,50. Nenhuma das três afirmações se reproduz.

Leitura de código, registrada como tal: o texto trata o prior como
distribuição de probabilidade, mas o `band_select_net_light.py` usa os
escores min-max sem normalizar a soma — o termo minimizado não é a KL da
equação.

Os dois entraram no relatório 3b, com o script como terceiro anexo.

**Decisão minha, hoje:** a mensagem à orientação responde só ao que ela
pediu em 29/09. O A1 — as réplicas do Tecator neste trabalho — fica para
depois, numa mensagem própria.

**Próximo**
Enviar à orientação os quatro relatórios de `results/` e o ADR 013. Levar
junto o item A1 — as réplicas do Tecator —, que é o que trava o Estágio 2
deste trabalho. Depois, medir o custo do `IPLSArm` nos outros três
conjuntos.

## 2026-10-21

Entrada de retomada, depois de 20 dias sem registro. Cobre o que aconteceu
em 30/09 à noite e em 01/10, reconstituído do export do WhatsApp atualizado
hoje (`docs/orientacao/`, agora com a pasta `files/`), e o que ficou parado
desde então.

### O envio de 30/09

Enviados à orientação às 22:26 de 30/09: os quatro relatórios de `results/`
e o ADR 013, com uma mensagem que resumia cada verificação e levava duas
perguntas — se o H\* deve ser refeito por coluna, e se o script que gerou o
`targets.csv` está no Dropbox do projeto anterior. O A1 ficou de fora, como
decidido em 30/09. Conferido por `sha256`: os arquivos que estão no disco são
idênticos aos que foram enviados.

Correção à entrada de 30/09: o "Próximo" de lá dizia para levar o A1 junto.
Isso foi revisto no mesmo dia, na seção "Releitura do pedido", e o A1 não
foi.

### O parecer da orientação (01/10, 10:39)

Documento `.docx`, guardado em `docs/fontes/` e fora do versionamento
(`.gitignore`), porque é avaliação privada do artigo dela. Em resumo, nas
palavras do documento:

- "O conjunto das quatro verificações é melhor do que o que foi pedido."
  Trata os achados como estabelecidos, e não como hipótese.
- O alvo trocado: a Tabela 1, a Seção 4.2 e as Figs. 2 e 3 passam a
  reportar água; a lacuna para o PLS vai de 5,7% para 9,1%, e o H\* da
  gordura é 12.
- A Seção 5.2 "é de outra ordem": os oito valores da Tabela 2 são
  reproduzidos pela inicialização, e a Seção 3.4 também não se reproduz.
- "O mecanismo é o achado científico real": a cadeia min-max → clip →
  logit torna a porta campeã imóvel por construção. Propõe correções:
  escalar os logits, não recortar no extremo, ou usar a temperatura.
- **Nova direção do TCC:** a hipótese passa a ser que o termo
  Δ_aprendizado é nulo por construção. Três mudanças de desenho: desdobrar
  o braço B4 em "inicialização pura, sem nenhum passo de treino" e "PGSG
  treinado com o protocolo declarado"; acrescentar um braço com a
  inicialização corrigida; e reinterpretar a H5 (Jaccard) no protocolo
  pré-registrado antes de rodar a grade.
- **ADR 013:** "A âncora do PLS está correta e aprovada." Falta um
  parágrafo sobre o braço B4, com o desdobramento acima. "Com essa adição,
  o ADR pode passar a aceito." O status segue **proposto** até a adição.

**Não respondido até hoje.** Há uma dúvida a levar junto da resposta: o
pipeline já tem um braço com porta fixa, o B2 (`mlp_weighted`, "ponderação
fixa pelo prior, sem gradiente na porta"). Não está claro se a
"inicialização pura" do parecer é o B2 com a porta congelada no valor
inicial do PGSG, ou um braço novo. A escolha decide o parágrafo do B4.

### A reprodução independente da orientação (01/10, 18:05)

A orientação refez a reprodução no código do repositório dela.

**Bate exatamente nos dois:** coluna 0 = água; PLS 0,9191 / 0,2957;
RMSECV 0,2093 ± 0,0269 com H\* = 10; gordura com H\* = 12, 0,9462 /
0,2428; as portas não treinadas reproduzindo os oito valores; Gasoline com
H\* = 5, 0,9752 / 0,1453. Também a correlação treinada do Tecator e o
deslocamento máximo dos logits.

**Diverge nos braços de rede:**

| braço | este trabalho | orientação |
|---|---|---|
| Plain CNN, gordura | 0,005 [−0,53; 0,17] | 0,410 [−0,02; 0,80] |
| PGSG 5-fold, gordura | 0,868 | 0,859 |
| PGSG ANOVA teste único, água | 0,922 | 0,932 |

**Dois erros meus, apontados por ela e procedentes:**

- O relatório 3b dizia que o protocolo declarado não reproduz "nenhum"
  dos oito valores. Medido valor a valor, em 10 sementes, na precisão
  publicada: a banda do topo (10/10 nos dois conjuntos), o peso do Tecator
  (3/10) e o O–H (5/10) são compatíveis; a correlação do Tecator, o C–H e
  o peso e a correlação do Gasoline são excluídos (0/10). São quatro
  compatíveis e quatro excluídos. O erro veio de generalizar o critério da
  varredura, que olhava só peso e correlação juntos, e de uma tolerância
  frouxa no C–H (7,21% marcado "ok" contra 7,4%).
- O relatório 3 passou a dizer, em 30/09, que o 0,235 da Plain CNN fica
  fora da faixa. Com 50 sementes ele fica dentro, no percentil 96. A
  "correção" de 30/09 foi conclusão de 10 sementes — a armadilha de sempre.

**Três achados dela, a incorporar:** o `compute_priors.py` mapeia `'Fat'`
para a coluna 0, então o próprio prior ANOVA foi calculado sobre a água; o
± 0,018 da Seção 4.2 não corresponde a nenhuma dispersão (ela obtém 0,0439
com ddof=0 e 0,0491 com ddof=1, os mesmos que eu havia medido na auditoria
de 30/09, mais 0,022 de erro-padrão); e as Figs. 2 e 3 usam constantes
consistentes com a Tabela 1 publicada.

Ela pediu dois scripts e quatro conferências: semeadura, forma do `y` na
perda, qual modelo é a Plain CNN, e contra qual conjunto a paciência
observa. As quatro foram conferidas no código e estão iguais às dela:
`torch.manual_seed(s)` antes de instanciar, `y` em 1-D, `BandSelectNet`
com porta e prior (o mesmo do `create_model`), e paciência no teste para o
teste único e na fold para o 5-fold.

### Investigação da divergência, em 01/10

Medido em scripts de rascunho, fora do repositório. **O código desses
rascunhos se perdeu** (pasta temporária da sessão); os números abaixo
ficam como registro e precisam ser refeitos em `scripts/` antes de entrar
em qualquer relatório.

- **Sensibilidade às sementes, 50 sementes, medianas por bloco de 10:**
  ANOVA teste único na água, 0,921 a 0,924; PGSG 5-fold na gordura, em 30
  sementes, 0,868 a 0,876; Plain CNN na gordura, −0,001 a 0,071, com
  máximo de 0,17 em 50 sementes. As duas primeiras diferenças são pequenas,
  mas ficam fora da variação entre blocos; a da Plain CNN é incompatível —
  não é semente.
- **Variações da Plain CNN na gordura, 10 sementes:** 100 épocas, sem
  parada, paciência 30, weight decay 1e-4, receita do modelo leve,
  lr 0,001, prior da água, `y` sem padronizar (o `preprocessing.py`, versão
  sem "fixed", não padroniza o `y`) e guardar a melhor época. Nenhuma
  chegou perto de 0,41; a mais próxima foi guardar a melhor época, com
  mediana 0,161.

Sem o script dela, não dá para saber de que lado está a diferença.

### Os scripts enviados (01/10, 18:52)

Enviados `scripts/verificar_pipeline_tecator.py` e
`scripts/verificar_varredura_treino.py`, com instruções de uso, a
admissão dos dois erros e o pedido do script dela. Antes do envio, os
dois tiveram as docstrings e os comentários encurtados e os marcadores
`# noqa` removidos. Nenhuma linha de cálculo nem de saída mudou: rodados
depois da limpeza, a saída saiu idêntica, linha a linha, aos anexos dos
relatórios.

Resposta dela às 19:03: "Obrigado". **Nada mais até hoje** — nem o script
dela, nem resposta à divergência.

### Estado em 21/10

- Os relatórios **ainda não foram corrigidos** (os dois erros acima e os
  três achados dela). Foram segurados para corrigir tudo de uma vez depois
  da comparação com o script dela.
- O parecer não foi respondido, e o ADR 013 segue proposto.
- Nada commitado desde `895e1f8`; o `main` local está 3 commits à frente do
  `origin`, e nada foi enviado ao GitHub.
- O congelamento do protocolo estava marcado para a semana 11, por volta de
  27/10 (DIARIO de 25/08 e 28/09). O parecer exige que a reinterpretação da
  H5 entre no protocolo antes da grade, e a pergunta 1, que trava o
  congelamento, provavelmente nunca foi enviada.

### Os testes de 01/10, refeitos em script

Os três testes que tinham ficado só em rascunho agora estão em
`scripts/verificar_divergencia_redes.py`, que usa as funções do
`verificar_pipeline_tecator.py` para não haver diferença de protocolo. Os
números saíram **idênticos** aos de 01/10, em todas as linhas: os oito
valores (4 compatíveis, 4 excluídos), as medianas por bloco de sementes e
as dez variações da Plain CNN, com a mais próxima, guardar a melhor época,
ainda em mediana 0,161 contra os 0,410 da orientação. Levou 4,5 minutos.
Suíte: 97 passed, 1 skipped.

### ADR 013: o parágrafo do B4

O parecer não pergunta, determina; por isso o parágrafo foi escrito sem
consulta prévia, com a leitura adotada declarada no próprio ADR, para a
orientação corrigir se discordar. Seção nova, "O braço B4":

- o B4 se desdobra em **porta na inicialização** (porta fixa em
  `softmax(logit(clip(s))/τ)`, sem gradiente, resto da rede treinado) e
  **PGSG treinado** (protocolo declarado);
- "sem nenhum passo de treino" é lido como a **porta** sem treino, porque
  uma rede inteira sem treino não prevê;
- com essa leitura, a porta na inicialização é o **B2** do pipeline, desde
  que a ponderação fixa do B2 seja a porta inicial e não o prior bruto — e
  não são a mesma coisa: no Tecator a porta inicial põe 21,5% do peso na
  maior banda, o prior bruto normalizado põe 2,4% (medido hoje). O ADR fixa
  a primeira, e `Δ_aprendizado = B4 − B2` passa a medir a hipótese do
  parecer;
- "reproduzir o modelo publicado" passa a ser feito por partes: as portas
  publicadas contra a porta na inicialização, os R² publicados contra o PGSG
  treinado, como faixa.

Status: segue **proposto** até a orientação ler a adição.

**Próximo**
Pôr a nova direção do parecer no `PROTOCOLO.md`, antes do congelamento.
Depois, mandar o ADR 013 à orientação, com a pergunta sobre o prazo de
congelamento e um lembrete sobre o script dela.
Depois corrigir os relatórios — os dois erros e os três achados dela —, com
o novo script como anexo, de preferência já com a comparação contra o
script dela.

## 2026-10-27

**A orientação escreveu hoje** ("Rodrigo, tudo bem?", 10:31), a primeira
mensagem desde 01/10. Hoje é também a data em que o `PROTOCOLO.md` marcava
o congelamento (semana 11). As semanas desde 01/10 foram tomadas pelo
período de eleição no trabalho, no TRE.

### Relatórios corrigidos, como prometido à orientação em 01/10

- **Relatório 3b:** "o protocolo declarado não reproduz nenhum dos oito
  valores" passou a "quatro compatíveis, quatro excluídos", com a tabela
  valor a valor em 10 sementes. A causa do erro estava também no script: o
  `verificar_secao52_pgsg.py` comparava com tolerâncias frouxas (0,3 ponto
  no C–H, 0,005 no peso) e marcava "ok" o C–H treinado de 7,21% contra
  7,4%. Passou a comparar na precisão publicada — arredonda o medido para
  as mesmas casas do artigo —, o mesmo critério da orientação.
- **Relatório 3:** a Plain CNN voltou a "na cauda": o 0,235 publicado fica
  no percentil 96 em 50 sementes. A "correção" de 30/09 ("fora da faixa")
  vinha de 10 sementes. Entraram os dois achados da orientação — o prior
  ANOVA, VIP e RF também calculado sobre a água, e o ± 0,018 que não
  corresponde a nenhuma dispersão — e uma seção sobre a divergência com a
  reprodução dela, com o `verificar_divergencia_redes.py` como segundo
  anexo. A divergência segue em aberto, à espera do script dela.

**Correção à entrada de 21/10:** ali está "as dez variações da Plain CNN".
São nove variações mais a receita original, e o peso do KL não foi variado
sozinho — faz parte da "receita do modelo leve".

### A nova direção no protocolo, como proposta

A proposta (`docs/fontes/tcc_rodrigo.pdf`) só pôde ser lida hoje: o
extrator improvisado embaralhava a fonte do arquivo. Instalado o `pypdf`
6.21.3 no `~/venv-tcc`, só como ferramenta de leitura, fora do
`requirements.txt`. Lidas as hipóteses H1–H7, duas coisas que eu supunha
estavam erradas:

- **Não existe hipótese para o Δ_aprendizado.** O H4 é outro termo
  (Δ_vs-clássico: a porta contra a melhor seleção clássica). A hipótese do
  parecer é, portanto, nova — entrou como **H8**.
- **A H5 é "a hipótese positiva do trabalho"**, nas palavras da proposta, e é
  justamente a que o parecer manda reinterpretar. A H6 (B4 contra B3 em
  reprodutibilidade) é atingida pelo mesmo mecanismo, e o parecer não a cita.

Seção nova no `PROTOCOLO.md`, "Hipóteses e braços: ajustes depois do
parecer de 01/10/2026", com status **proposto**: a H8; a reinterpretação da
H5 e, por inferência minha, da H6; o B4 desdobrado como no ADR 013; o B5
com a inicialização corrigida — proposta: escalar os logits por `c < 1`,
com a distância inicial entre os dois primeiros logits na ordem do que o
treino move, e `c` fixado nas sementes de exploração; e um braço B2', a
porta corrigida congelada, acréscimo meu, para o contraste com o B5 isolar
o gradiente. Perguntas 14 (esses ajustes) e 15 (o prazo de congelamento)
abertas no `PERGUNTAS.md` e na tabela do protocolo; a pergunta 3 ganhou
adendo — o código do modelo de referência foi cedido em 29/09.

Revisão final contra as duas mensagens de 01/10: a tabela principal do
relatório 3 ainda trazia VIP, RF e Random init como ponto, sem a faixa entre
sementes, contra o "valores de rede vão como faixa, não como ponto" da
orientação. As faixas já estavam no anexo; passaram à tabela.

Última leitura, como a orientação vai ler — só com os anexos na mão:

- o ADR 013 apontava para o "DIARIO de 21/10", que ela não tem (nada foi ao
  GitHub desde 21/09); passou a apontar para a seção do relatório 3;
- o protocolo dizia que o Jaccard alto **entre partições** é o esperado de
  modelos com "a mesma inicialização". Isso vale para as folds, que dividem
  o mesmo prior; entre partições o prior é recalculado, e o quanto ele muda
  nunca foi medido. A frase passou a ser atribuída ao parecer, com essa
  ressalva, e a medida ficou como primeira tarefa do piloto;
- o ADR 013 passou a dizer que o braço "porta na inicialização" treina o
  resto da rede com o mesmo protocolo e orçamento do PGSG treinado, e que
  os R² comparados à dispersão do PGSG treinado são os das redes;
- o cabeçalho do protocolo deixou de dizer só "congela ~27/10": cita a
  pergunta 15 e a H8 proposta.

### Revisão de ponta a ponta

**Reprodutibilidade:** os oito scripts de verificação, rodados do zero,
deram saída idêntica, linha a linha, aos anexos dos quatro relatórios.
Suíte: 97 passed, 1 skipped. Nenhum `__pycache__` no código do artigo.

**Conferido pela primeira vez:** a afirmação de que nenhum script do
pipeline do Tecator chama `torch.manual_seed` vinha das sessões anteriores
sem conferência. Conferida: a única chamada em toda a árvore está em
`revision_talanta/`, de outro artigo.

**Três afirmações acima da medida, corrigidas nos relatórios:**

- 3b: "o alvo correto não muda nada; a banda de 931 nm tem o mesmo valor" —
  a própria tabela mostra 0,215 contra 0,217 e 0,348 contra 0,353. Passou a
  "praticamente não muda".
- 3b, Seção 3.4: "os logits andam no máximo ~2, qualquer que seja o peso do
  termo" — o deslocamento só foi medido no λ do artigo; para os outros é a
  conta do passo do Adam. Passou a dizer qual é medida e qual é conta.
- 3: a comparação ANOVA × aleatório na gordura (p = 0,307) é de 10
  sementes, e a mediana do ANOVA nessa coluna varia de 0,908 a 0,942 entre
  blocos de 10. Ganhou a ressalva de que é frágil ali.

**Releitura do ADR 013 — uma lacuna de conteúdo.** O "PGSG treinado" era
definido como "o protocolo declarado no artigo", e no artigo a paciência
observa o próprio conjunto de teste — o vazamento que o relatório 3 aponta.
No protocolo deste trabalho o braço não vê o teste (contrato `Arm`). O ADR
e a tabela de braços do protocolo passaram a dizer: hiperparâmetros do
artigo, parada sobre uma fold de validação interna; a parada sobre o teste
fica só na reexecução fiel, para comparação. Também no ADR 013: o item do
ADR 004 dizia que a conclusão dele "precisa ser revisitada", quando o
adendo de 30/09 já a registra como caída; e "os R² das redes caem na
dispersão do PGSG treinado" passou a "de cada braço treinado", porque a
Plain CNN não é o PGSG leve.

### Checagem sistemática: cada número e cada citação contra a fonte

Em vez de reler, cruzei por script todos os números do texto dos quatro
anexos — ADR 013, a seção nova do protocolo, relatórios 3 e 3b — contra as
saídas medidas dos scripts, o artigo e as mensagens da orientação, levando
em conta o arredondamento; e cada citação, palavra por palavra, contra o
parecer, o manuscrito, a carta e os highlights.

**Números que estavam no texto sem nenhum script que os produzisse** — medidos
em rascunhos que se perderam, ou num comando avulso:

- ADR 013: o 0,946 → 0,9426 / 0,9428 das réplicas. Agora em
  `scripts/verificar_replicas_tecator.py`, que reproduz também os 22 pares,
  os 22 com `y` idêntico, os 2 agrupados pelo ADR 009 e os 7 que atravessam
  a partição. Sustenta também o A1.
- Relatório 3b: a tabela do pico (bandas 39–41: prior, logit, porta), o vale
  de 862 nm e o 2,4% do prior bruto citado no ADR 013. Agora impressos pelo
  `verificar_secao52_pgsg.py`, e batem.
- Relatório 3: os erros-padrão 0,0196 e 0,0220 do ± 0,018. Saíram do texto;
  ficaram os desvios 0,0439 e 0,0491, que a orientação obteve também.

**Citações que não eram literais:** "8 of the top-10 bands appeared
consistently in all 5 folds" (o texto real tem "in the top-10 selections
of"); a frase da carta, citada sem "Tecator (…)" e "content"; e, no ADR 013,
uma paráfrase do parecer junto de uma citação dele — agora citado como
está ("o modelo publicado corresponde ao primeiro deles").

Depois das correções, nenhum número dos quatro anexos fica sem fonte.
Suíte: 97 passed, 1 skipped.

**Próximo**
Mandar à orientação o ADR 013 com o parágrafo do B4, os relatórios 3 e 3b
corrigidos, o `PROTOCOLO.md` com a seção nova, a pergunta sobre o prazo e o
pedido do script dela.

### Envio à orientação (16:57–16:58)

Mensagem de resposta ao "tudo bem?", explicando a pausa pelo período de
eleição no TRE, com três anexos, na versão final do dia:

- `docs/ADR/013-ancora-do-portao-do-estagio-2.md` — com a seção "O braço B4";
- `results/verificacao_3_pipeline_com_o_alvo_correto.md` e
  `results/verificacao_3b_secao_5_2.md` — corrigidos com os dois erros e os
  três achados apontados por ela em 01/10.

Dois pedidos: que ela diga se concorda com a leitura do B2 no ADR 013, e o
script dela da reprodução, por causa da Plain CNN. Conferido pelo tamanho
dos arquivos que os três enviados são as versões finais.

**Decisão minha:** o `PROTOCOLO.md` — a seção nova "Hipóteses e braços" e a
pergunta do prazo de congelamento — **não foi enviado** e fica para depois.
A grade só roda no segundo semestre. A seção segue no arquivo, marcada como
proposta, e as perguntas 14 e 15 seguem abertas e não enviadas. O prazo de
~27/10 do protocolo passou sem congelamento.

**Próximo**
Esperar a resposta sobre o ADR 013 e o script dela. Enquanto isso, seguir o
Estágio 2, que não depende dela: o custo do `IPLSArm` nos outros três
conjuntos, e depois o CARS, o GA-PLS e o VIP.

### Custo do iPLS nos quatro conjuntos — interrompido, parcial

`scripts/medir_custo_ipls.py`, novo: `evaluate()` com o PLS completo e o
`IPLSArm` em busca completa, `seed_split` 0, `seed_algo` 0. Os R² são de uma
partição só — conferem o encanamento, não são resultado.

| conjunto | PLS completo | iPLS, busca completa | razão |
|---|---|---|---|
| Tecator | 101 ajustes, 0,2 s | 9.056 ajustes, 16,0 s | 89,7× em ajustes, 71,3× em tempo |
| Gasoline | 101 ajustes, 0,1 s | 15.749 ajustes, 27,4 s | 155,9× em ajustes, 234,1× em tempo |
| Mango | 101 ajustes, 14,9 s, **H = 20** | **quebrou** | — |
| bioprocess | — | **interrompido** aos ~50 min, sem resultado | — |

O Tecator repete a medida de 28/09 (89,7× em ajustes): o braço não mudou.

**Dois achados no Mango, a investigar antes de qualquer correção:**

1. **O iPLS quebra:** o `mdatools::ipls` dá "system is exactly singular"
   (`solve.default(crossprod(xloadings, weights))`) dentro da busca nas
   folds. Hipótese, não conferida: o `glob_ncomp` vem do PLS completo, que
   escolheu 20 componentes, e intervalos de ~30 bandas vizinhas, muito
   colineares depois do SNV, não sustentam tantos componentes. O recorte
   atual do `int.ncomp` é pela largura do intervalo, não pelo posto.
2. **O PLS completo bateu no teto:** `MAX_COMPONENTS = 20` em
   `src/tcc/arms/pls.py`, e no Mango a regra de um erro-padrão escolheu
   exatamente 20. Escolha no limite da grade sugere que o teto pode ser
   baixo demais para n = 11.691. Mexe no A1, a referência de todos os
   braços, e numa regra do protocolo — não alterar sem medir.

**Próximo**
Investigar os dois achados do Mango; rodar o bioprocess sozinho, sem o
filtro que segurava a saída, para acompanhar o progresso; depois, o ADR 014
do VIP, com o desenho proposto em 27/10 (limiar por CV entre 0,8, 1,0, 1,2 e
1,5, parcimônia escolhendo o maior limiar, seleção aninhada por fold).

## 2026-10-28

### Custo do iPLS, refeito um conjunto por vez — e os dois achados do Mango

Tecator e Gasoline refeitos: mesmos ajustes de 27/10 (9.056 e 15.749; 89,7×
e 155,9× o PLS completo). O tempo varia de uma execução para outra.

**O erro do iPLS no Mango tem causa nos dados.** Diagnóstico em rascunho,
sobre o treino da `seed_split` 0:

- o CSV do Mango cobre **285 a 1200 nm** (306 bandas, passo 3 nm), e o
  loader usa todas as colunas numéricas;
- **25 bandas são constantes** — o mesmo valor nas 11.691 amostras, desvio
  exatamente zero: 285–306 nm (8) e 1152–1200 nm (17). O posto numérico do
  espectro é 281 = 306 − 25;
- Tecator, Gasoline e bioprocess não têm nenhuma banda constante;
- o `mdatools::ipls` quebra ("system is exactly singular") sempre nos
  intervalos das pontas, que contêm esses canais: o bloco não sustenta o
  número de componentes pedido. Os intervalos do meio funcionam em todos os
  `int_num` testados.

**O PLS completo do Mango está limitado pelo teto de componentes.** Com
`MAX_COMPONENTS = 20`, a regra de um erro-padrão escolhe 20 (RMSECV 1,034);
com teto 40, escolhe **32** (RMSECV 0,919, cerca de 11% melhor). Tirar as 25
bandas constantes não muda isso (H\* 32 também). São dois problemas
independentes. O segundo atinge o A1, a referência de todos os braços:
com o teto atual ele fica artificialmente pior no Mango. No Tecator e no
Gasoline o teto não pesa (H\* = 3).

**Nada foi alterado.** Correções possíveis, a decidir: tirar do Mango as
bandas de variância zero (curadoria, mexe no ADR 006, aceito — vai como
proposta); subir o `MAX_COMPONENTS` (muda o `n_fits` de referência do PLS e,
provavelmente, testes que fixam 101). Pergunta maior, não verificada: a
literatura do Mango parece usar só 684–990 nm — fica para a revisão
dirigida e para a orientação.

O bioprocess ainda não foi medido.

### As duas correções do Mango, aplicadas

**Canais mortos.** O `_load_mango()` remove as 25 bandas constantes, com
trava que falha se a fonte mudar; Mango passa a 281 bandas (309–1149 nm).
Adendo de 28/10 no ADR 006, com o novo `sha256`
(`6c79f05e…26a3`). Decisão minha, não vista pela orientação; o status do
ADR 006 segue "aceito" para a decisão original.

**Teto de componentes.** `MAX_COMPONENTS` de 20 para 40 em
`src/tcc/arms/pls.py`, e o `PLSArm` passou a avisar quando a escolha cai no
teto. Adendo de 28/10 em "Validação cruzada interna", no `PROTOCOLO.md`.
Decisão minha, não vista pela orientação.

Testes novos: `test_no_constant_band` (quatro conjuntos) e o par
`test_warns_when_choice_hits_the_ceiling` /
`test_no_warning_when_choice_is_below_the_ceiling`. Os dois primeiros
conferidos por mutação — tirar o aviso e deixar de remover as bandas fazem
cada um falhar —, com os arquivos restaurados e o hash conferido. Suíte:
**103 passed, 1 skipped**.

**Efeito colateral do teto, medido.** A comparação de pré-processamento do
Tecator (`compare_preprocessing_tecator.py`, versionada) foi refeita com o
teto 40:

- **SNV — o pré-processamento do protocolo — não muda:** R² médio 0,9686,
  maior H\* 13, igual ao de antes, linha a linha.
- **As variantes com derivada pioram em algumas sementes:** a busca vai a
  21–31 componentes, o RMSECV cai e o R² no teste cai junto (pior caso
  0,964 → 0,841, derivada, semente 4) — sinal de CV otimista com muitos
  componentes. SNV→derivada passa de 0,9688 para 0,9676 de R² médio, abaixo
  do SNV: a escolha de 17/09 se reforça.

Hipótese testada e **não confirmada**: que o otimismo venha dos pares
idênticos em folds diferentes (A1). Agrupando os pares, o H\* cai em quatro
das sete linhas e sobe em três, e o teste é confundido — mudar os grupos
muda também a partição.

O arquivo versionado da comparação foi **restaurado à versão do git**: é a
evidência da decisão de 17/09, citada no protocolo, e não deve ser trocado
calado. Os números acima ficam só aqui. Decisão: manter o teto 40, porque
corrige o Mango e não muda nada no que o protocolo usa.

### Custo do iPLS: a tabela dos quatro conjuntos, com teto 40

`scripts/medir_custo_ipls.py`, `seed_split` 0, `seed_algo` 0. O bioprocess
terminou em 2 h 31 min, dentro do limite de 3 h que eu tinha deixado. Tecator
e Gasoline foram refeitos depois, com o teto 40, para a tabela seguir uma
regra só; no bioprocess, o PLS completo foi refeito sozinho com teto 40 (o
iPLS tinha rodado com o código carregado antes da mudança).

| conjunto | PLS completo | iPLS, busca completa | razão em ajustes |
|---|---|---|---|
| Tecator | H = 3, 201 ajustes, 0,4 s | 9.156 ajustes, 17,4 s | 45,6× |
| Gasoline | H = 3, 176 ajustes, 0,3 s | 15.824 ajustes, 30,2 s | 89,9× |
| Mango | H = 32, 201 ajustes, 116,8 s | 15.282 ajustes, 901,9 s | 76,0× |
| bioprocess | H = 7, 201 ajustes, 274,8 s | 22.239 ajustes, 9.059,1 s (teto 20) | — |

- **O `n_fits` do iPLS inclui a busca do PLS completo:** com o teto 40, o
  iPLS do Tecator ganhou exatamente os 100 ajustes que o PLS ganhou (9.056 →
  9.156), e o do Gasoline, 75 (15.749 → 15.824; o Gasoline para em 35
  candidatos, pelo tamanho da menor fold). Por essa conta, o iPLS do
  bioprocess com teto 40 daria 22.339 ajustes, cerca de 111× — **estimado,
  não medido**. A escolha não muda: H = 7 fica abaixo dos dois tetos.
- **O tempo é só ordem de grandeza.** O Mango e boa parte do bioprocess
  rodaram ao mesmo tempo; a razão em tempo não entra na tabela.
- R² de uma partição só, para conferir o encanamento: o iPLS do Tecator
  repete o 0,9415 de 28/09; Gasoline, PLS 0,9839 e iPLS 0,9610;
  bioprocess, PLS 0,8677 e iPLS 0,8712 (10 intervalos, 1.309 de 1.870
  bandas).

**O que isso pesa na grade:** com dez sementes, só o iPLS no bioprocess
passa de 25 horas. Cabe, rodando por partes; o custo do GA-PLS e do CARS
ainda não foi medido. A decisão (faixa menor de `int_num` no bioprocess,
busca reduzida, ou aceitar o custo) é da orientação, antes de congelar o
protocolo.

### Braço VIP (ADR 014, proposto)

**Fontes.** Tentei ler as referências primárias do VIP: Wold et al. 1993 e
2001, Chong e Jun 2005, Mehmood et al. 2012 e 2020, Farrés et al. 2015.
Nenhuma abriu, por ser paga ou porque o site bloqueou o acesso automático
(Mehmood 2020 é aberta, mas a editora recusou). Não forcei o download. O que
li: a documentação da Eigenvector (VIP "próximo de 1 ou maior" é importante;
eliminar em rodadas é mal sustentado; cita Chong e Jun) e o código e o manual
dos dois pacotes R já instalados. O ADR marca o que vem de fonte lida e o
que não vem; a faixa de limiares {0,8; 1,0; 1,2; 1,5} é escolha minha, a
conferir com Chong e Jun.

**Achado: o `plsVarSel` e o `mdatools` não calculam o mesmo VIP.**
`scripts/verificar_vip.py`, com SNV, autoescala e H = 5: o VIP do projeto
bate com o `plsVarSel::VIP` até 1e-14 nos quatro conjuntos. Com o
`mdatools::vipscores`, a diferença chega a 0,86 (Mango). Diagnóstico em
rascunho, no Tecator: o `mdatools` usa os pesos do SIMPLS, `R = W(P'W)⁻¹`,
e com eles a fórmula do projeto reproduz o pacote até 1,6e-12. A escolha
muda a seleção (Gasoline, VIP ≥ 0,8: 339 bandas com `W`, 200 com `R`). O
braço segue o `plsVarSel` (`W`). Adendo no ADR 008.

**Implementação.** `src/tcc/arms/vip.py`: o VIP sai do mesmo `PLSRegression`
autoescalado do A1, com H pela regra de um erro-padrão, e a seleção é
aninhada por fold. O limiar é escolhido pela regra de um erro-padrão com
desempate para o **maior** limiar (menos bandas), e um limiar que esvazie
algum fold sai da disputa. O PLS final é reajustado nas bandas com o mesmo
H, recortado. `band_scores` é o VIP.

**Testes.** `tests/test_vip.py`, 13 testes, incluindo o verificador
anti-vazamento do ADR 011 no braço e uma versão vazada que ele reprova. Cinco
mutações conferidas, cada uma derrubando pelo menos um teste, com o arquivo
restaurado e o hash conferido. Três delas passavam na primeira rodada:
desempate pelo menor limiar, corte estrito e tirar a normalização de `w_a`.
Os testes foram reforçados até as três caírem. Suíte: **116 passed, 1
skipped**.

**Custo e encanamento** (`scripts/medir_custo_vip.py`, `seed_split` 0):

| conjunto | PLS: R², ajustes | VIP: R², ajustes | limiar | bandas |
|---|---|---|---|---|
| Tecator | 0,9660, 201 | 0,9658, 222 | 1,2 | 16 de 100 |
| Gasoline | 0,9839, 176 | 0,9817, 202 | 1,0 | 108 de 401 |
| Mango | 0,8676, 201 | 0,8570, 227 | 0,8 | 143 de 281 |
| bioprocess | 0,8677, 201 | 0,8753, 227 | 1,2 | 345 de 1870 |

O VIP custa cerca de 1,1 vez o PLS em ajustes; o iPLS, de 46 a 111 vezes. Os
R² são de uma partição só e não são resultado. No Tecator, o limiar 1,5
esvaziou algum fold e saiu da disputa.

Decisão minha, não vista pela orientação.

**Mehmood, Sæbø e Liland (2020), lido.** Consegui o PDF pela CAPES, e ele
ficou fora do repositório. Ele confirma:
- a fórmula do braço, com os *loading weights* `w_a` do NIPALS, e não os
  pesos do SIMPLS;
- a origem: Wold, Johansson e Cocchi (1993), com o nome VIP dado por
  Eriksson et al. (2001);
- o corte "geralmente aceito" em 1;
- a validação cruzada dupla para ajustar o limiar de métodos de filtro, que
  é o desenho aninhado do braço.

No estudo de simulação deles, o limiar ajustado ficou em 0,90. ADR 014
atualizado com seção e tabela de cada afirmação. Continuam sem leitura
direta: Wold 1993 e 2001, Chong e Jun 2005 (de onde viria uma faixa de
limiares) e Farrés 2015. Os valores 0,8, 1,2 e 1,5 seguem como escolha minha.

**Próximo.** GA-PLS (`plsVarSel::ga_pls`) e depois o CARS (libPLS). Pegar
pela CAPES o Wold 2001 e o Chong e Jun 2005, guardar fora do git (o
repositório é público e os artigos são pagos) e conferir o ADR 014 contra
eles.

## 2026-10-29

### Conferência do ADR 014 contra as fontes

Cada afirmação do ADR 014 foi conferida contra o PDF de Mehmood et al.
(2020), lido agora por inteiro, e contra as saídas dos scripts. Batem: a
fórmula, a origem e o nome (referências 13 e 19), o corte em 1 (referências
19 a 21: Eriksson 2001, Chong e Jun 2005, Gosselin 2010), o limiar 0,90 da
Tabela 2, a validação cruzada dupla (Seção 4.3), a licença CC BY e todos os
números da tabela de custo.

**Correções à entrada de 28/10:**
- **Diferença para o `plsVarSel`.** "Até 1e-14" era impreciso: a diferença
  máxima foi 1,3e-14, o que continua sendo erro de arredondamento.
- **Limiar 1,5 no Tecator.** Não esvaziou "algum fold": esvaziou os cinco.
  Medido agora, na `seed_split` 0: o maior VIP por fold fica entre 1,26 e
  1,30, e a conta fecha (200 da busca de H + 5 + 15 + 2 = 222 ajustes). A
  afirmação de 28/10 tinha sido deduzida da contagem, sem medir.
- **Custo do iPLS.** O 111 da faixa "46 a 111 vezes" é a estimativa do
  bioprocess, não uma medida.
- **Leituras pendentes.** A lista de 28/10 omitia Mehmood et al. (2012), que
  também não foi lido.
- **Wold 2001 e Chong e Jun 2005.** Conferi que esses dois só saem pagos. Não vão ser buscados por outra via. Ficam como citação
  secundária, com os valores 0,8, 1,2 e 1,5 declarados como escolha minha.

ADR 014 ajustado nesses pontos, e com mais um apoio: Mehmood et al.
classificam o VIP como método de filtro, de uma passada (Seção 3.1), e
chamam de *wrapper* a versão em rodadas (Seção 3.2). É a escolha do braço.

Para o GA-PLS, o mesmo artigo descreve o algoritmo (Seção 3.2.1, atribuído a
Hasegawa et al.) e traz a taxa de mutação ajustada no estudo deles (R0 =
8,39, Tabela 2). Ainda não conferi o que isso significa na escala da função
`ga_pls`.

### GA-PLS: o `plsVarSel::ga_pls` não serve como está

Antes de desenhar o braço, li o código do `ga_pls` (`plsVarSel` 0.10.0), da
função que avalia cada cromossomo (`plsVarSel:::evaluateX`) e do motor
genético (`genalg::rbga.bin`, 0.2.1). Depois conferi rodando, com
`scripts/verificar_ga_pls_plsvarsel.py` (Tecator, SNV, `set.seed(1)`,
defaults do pacote: `GA.threshold` 10, população 100, 5 gerações).

1. **A seleção devolvida é o cromossomo com mais variáveis, não o de menor
   erro.** A última linha do `ga_pls` faz `which.max(rowSums(population))`
   e ignora as avaliações. Medido: devolveu 14 bandas com PRESS 1018,0, quando
   a população final tinha um cromossomo de 9 bandas com PRESS 880,7. O PRESS
   com as 100 bandas é 1025,1, então a seleção devolvida quase não melhora
   sobre o espectro inteiro.
2. **A avaliação usa folds próprias.** `plsr(validation = "CV")` sorteia
   segmentos aleatórios, sem as folds do protocolo e sem os grupos do ADR 009.
   Réplicas do Mango e do bioprocess cairiam em segmentos diferentes, o que dá
   um PRESS otimista.
3. **O número de componentes é fixo.** Por código, o PRESS é sempre o de 4
   componentes (`ncomp = min(5, k)`, índice `ncomp - 1`), e não o da regra de
   um erro-padrão. A avaliação também não autoescala, ao contrário do A1.
4. **Cromossomo com menos de 2 variáveis recebe PRESS fixo 100.** Esse valor
   não depende da escala de y. No Tecator ele é muito menor que qualquer PRESS
   real (cerca de 880 a 1025), ou seja, um cromossomo de 1 banda "venceria" se
   aparecesse. Na população medida, o menor tinha 4 bandas, então não
   aconteceu.

Com o mesmo `set.seed`, a seleção se repete; com sementes diferentes, muda.
O mapeamento `seed_algo` → `set.seed` do ADR 008 funciona.

O ADR 008 escolheu o `plsVarSel` para o GA-PLS sem ter lido esse código. Usar
o `ga_pls` como está seria o "braço aleijado" que o pipeline proíbe. A saída
muda a decisão do ADR 008 e precisa ser decidida antes de qualquer código.

### GA-PLS: pacote GA com a nossa avaliação (ADR 015, proposto)

**Decisão.** Motor genético do pacote R `GA` (Scrucca 2013, 3.2.5, instalado
hoje), com avaliação e escolha final nossas. Era a opção que eu recomendei
entre quatro: GA mais a nossa avaliação, `genalg` mais a nossa avaliação, o
`ga_pls` como está, ou perguntar ao professor antes.

**O custo, e como ficou viável.** Cada avaliação é uma CV com 4 PLS. Com o
`PLSRegression`, medi 0,77 s no Mango e 3,18 s no bioprocess por avaliação.
Com os padrões do pacote (50 × 100) e a seleção aninhada, isso daria cerca de
5 h e 21 h por partição (estimativa). A saída foi calcular a avaliação por
kernel PLS (Dayal e MacGregor 1997) sobre os produtos cruzados `X'X` e `X'y`
de cada fold, feitos uma vez com todas as bandas. Conferido num rascunho
contra o `_fit_pls` nos quatro conjuntos, com metade das bandas sorteada:

| conjunto | maior dif. relativa no RMSE | avaliação antes | agora | ganho |
|---|---|---|---|---|
| Tecator | 1,2e-14 | 0,022 s | 0,0003 s | 82× |
| Gasoline | 3,3e-14 | 0,005 s | 0,0017 s | 3× |
| Mango | 3,8e-13 | 1,477 s | 0,0097 s | 152× |
| bioprocess | 5,1e-15 | 1,995 s | 0,0641 s | 31× |

Com isso, população e gerações vão à CV entre (30, 50) e (50, 100), como o
pipeline pede, em vez de serem fixadas.

**Primeira medição, com a população inicial padrão do GA** (cada bit com
chance 0,5), `scripts/medir_custo_gapls.py`, `seed_split` 0:

| conjunto | PLS: R² | GA-PLS: R² | bandas | ajustes | tempo |
|---|---|---|---|---|---|
| Tecator | 0,9660 | 0,9652 | 38 de 100 | 125.298 | 9,7 s |
| Gasoline | 0,9839 | 0,9795 | 193 de 401 | 126.415 | 36,8 s |
| Mango | 0,8676 | 0,8746 | 136 de 281 | 126.694 | 110,0 s |
| bioprocess | 0,8677 | 0,8722 | 921 de 1870 | 127.289 | 2.579,8 s |

Os quatro escolheram (50, 100). **O braço ficou perto da metade das bandas**
(38 a 49%): a população começa com metade e a mutação do GA
(`gabin_raMutation`) troca um bit por vez, então não desce. Lido no código
do pacote, não suposto. Decisão: densidade inicial fixa em 0,1. Fica entre o
padrão do `plsVarSel` (1 para 10, cerca de 9%) e o valor ajustado em Mehmood
et al. 2020 (R0 = 8,39, cerca de 11%; que esse R0 seja o mesmo parâmetro é
leitura minha). Testes e mutações refeitos; medição refeita abaixo.

**Testes.** `tests/test_gapls.py`, 13 testes, entre eles:
- o kernel PLS igual ao `_fit_pls`;
- a seleção final sendo o melhor cromossomo;
- a população inicial com cerca de 10%;
- o verificador anti-vazamento, com uma versão vazada que ele reprova.

Nove mutações, todas derrubando pelo menos um teste, com o arquivo
restaurado e o hash conferido. Suíte: **129 passed, 1 skipped**.

**Medição com densidade 0,1:**

| conjunto | PLS: R² | GA-PLS: R² | (pop., ger.) | bandas | ajustes | tempo |
|---|---|---|---|---|---|---|
| Tecator | 0,9660 | 0,9646 | (30, 50) | 16 de 100 | 111.030 | 14,9 s |
| Gasoline | 0,9839 | 0,9755 | (50, 100) | 40 de 401 | 126.415 | 18,4 s |
| Mango | 0,8676 | 0,8794 | (50, 100) | 54 de 281 | 126.694 | 228,6 s |
| bioprocess | 0,8677 | 0,8703 | (30, 50) | 185 de 1870 | 112.899 | 479,7 s |

R² de uma partição, não resultado. O bioprocess rodou em 8 minutos. No
Gasoline e no bioprocess, o número de bandas ficou em cerca de 10%, igual à
densidade inicial: ela funciona como preferência forte pelo tamanho do
subconjunto. Registrado no ADR 015 como fragilidade, a levar à orientação.

ADR 015 escrito (proposto) e adendo no ADR 008: o GA-PLS deixa o `plsVarSel`.
Decisão minha, não vista pela orientação.

**Próximo.** CARS (libPLS), o último braço clássico.

## 2026-11-04

### As duas mensagens da orientação (29/10, 16:48, e 30/10, 13:55)

**29/10**, com o script `verify_plaincnn.py`:
- **A divergência da Plain CNN** (relatório 3, em aberto desde 01/10) foi um
  erro de chamada na reprodução dele. `create_model_light(n_bands,
  n_outputs=1, prior_path=None)` e `create_model(n_bands, n_outputs=1,
  prior_type='anova', prior_path=None)` não têm a mesma assinatura. O
  caminho do prior, passado como terceiro argumento posicional, caiu em
  `prior_type` no modelo pesado, e a Plain CNN dele treinou sem prior. A
  minha implementação (instanciando `BandSelectNet` direto) foi dada como
  a certa.
- **ADR 013:** o confundidor `fc1(x ⊙ g) = (W1·diag(g))·x`. O B2 alcança
  qualquer primeira camada que o B4 alcance, reescalando W1, então
  Δ = B4 − B2 ≈ 0 não distingue porta parada de porta absorvida pelo MLP.
  Pediu também: reportar o Δ com o deslocamento da porta, o que o
  Δ_ponderação passa a medir, o KL inerte no B2, e "mesmo orçamento" como
  a mesma regra de parada. Palavras dele: "Com essas adições, o ADR 013
  passa a aceito."
- Argumento nomeado como regra no código.

Respondi no mesmo dia (19:12–19:13). Disse que rodei o script e que a causa
se confirma, mas que os números não saíram iguais aos dele. Avisei que, no
`train_light`, o decaimento de peso pega os logits da porta. Perguntei se a
H8 devia ser ajustada do mesmo jeito. E adiantei que o iPLS levou cerca de
2,5 h numa partição do bioprocess.

**30/10**, com o script `verify_wd_on_gate.py`:
- **O decaimento na porta.** Ele mediu, e o deslocamento de 1,45 a 1,92 que
  nós dois líamos como "o treino move a porta" é, na maior parte,
  encolhimento L2 rumo ao uniforme. Pediu para corrigir isso no relatório
  3b.
- **H8:** ajustar com três mecanismos para o Δ ≈ 0 (porta que não anda,
  MLP que absorve, encolhimento L2), nomeando as medidas que os separam.
  Fixar o termo: no pgsg_0 o que trava o topo é a distância de 11,5
  logits contra o passo do Adam, não atenuação de gradiente.
- **B4 fiel ao artigo** (porta com decaimento) **e B4 limpo** (porta
  isenta): escolher no protocolo, antes de rodar.
- **Ambiente:** retirou a observação dele sobre a água (o prior "melhora",
  0,100 contra 0,002), que aqui deu a direção oposta. Pediu uma linha no
  relatório 3 dizendo que o mesmo script dá medianas diferentes em máquinas
  diferentes.
- **Custo do iPLS:** perfilar antes de otimizar; nada de reduzir semente
  em silêncio; o custo é resultado; paralelismo, com a pergunta de que
  máquina eu tenho; e, se for preciso cortar, um espectro por mistura no
  bioprocess, que ele também apresenta como correção de vazamento.
- Um teste que falhe se alguma fábrica for chamada com mais de dois
  argumentos posicionais.

### Os dois scripts dele, rodados aqui

Rodei cada script duas vezes, fora do repositório e sem alterar nada. As
duas rodadas deram resultado idêntico, e não ficou `__pycache__` na pasta
do pgsg. Ambiente: torch 2.14.1+cpu, numpy 2.5.2, scikit-learn 1.9.0.

**`verify_plaincnn.py`** (10 sementes por célula, mediana [mín; máx]):
- **A causa se confirma.** Minha célula, porta ANOVA + `train_proper` na
  gordura, dá 0,005 [−0,53; 0,17], o mesmo número que eu tinha. A célula
  que reproduz a dele, sem prior + `train_light`, continua sendo a única da
  gordura claramente acima de zero.
- **Os números não batem com os dele.** Nessa célula da gordura ele mediu
  0,361 [−0,02; 0,82], e aqui dá 0,226 [−0,02; 0,85].
- **Na água, a direção inverte:** ANOVA + `train_proper` dá −0,019, contra
  0,004 sem prior.

Tabela completa no Anexo 3 do relatório 3.

**`verify_wd_on_gate.py`** (modelo leve, 10 sementes):
- **Deslocamento máximo com o decaimento do artigo:** 1,694 na água e
  1,654 na gordura.
- **Com a porta isenta:** 0,278 e 0,301, cerca de seis vezes menor. Ele
  escreveu "sete vezes", com 1,81 e 1,69 no publicado.
- **Estatísticas de direção:** batem com as dele. Fração encolhida 0,765
  e 0,750; correlação com −θ₀ 0,806 e 0,810.
- **O R² não bate:**
  - com decaimento só no MLP, aqui dá 0,913 e 0,941, e ele mediu 0,887 e
    0,920;
  - com o decaimento do artigo, aqui dá 0,922 e 0,922, e ele mediu 0,925
    e 0,924.

  A conclusão dele, de que isentar a porta não custa desempenho, vale nas
  duas máquinas.
- **Sem decaimento nenhum,** o R² cai para 0,644 e 0,244.

Tabela no Anexo 4 do relatório 3b.

### O que mudou nos documentos

- **Relatório 3:**
  - fechei a seção da divergência, com a causa e a tabela das oito
    células, dele e daqui;
  - registrei a linha sobre máquinas diferentes e a observação da água
    que ele retirou;
  - deixei em aberto, sem causa, os PGSG 5-fold 0,868 contra 0,859 e a
    ANOVA na água 0,922 contra 0,932.
- **Relatório 3b:** corrigi a leitura do deslocamento como encolhimento,
  com a tabela dos três decaimentos. O Gasoline (1,22 a 1,79) também tem o
  decaimento na porta e não foi decomposto: só medi o Tecator.
- **ADR 013:**
  - **status "aceito (04/11/2026)"**, pela frase dele de 29/10, e com a
    nota de que ele ainda não viu a parte do decaimento (30/10) nem a nota
    da Plain CNN;
  - nova seção "O que o Δ mede", com os acréscimos que ele pediu e os três
    mecanismos;
  - a frase antiga do "mede diretamente" ficou, com uma nota de correção.
- **PROTOCOLO:**
  - H8 reescrita, com Δ = R²(B4-limpo) − R²(B2), TOST, os três mecanismos e
    as medidas;
  - o termo "saturação" ficou só para o efeito do clip;
  - o B4 foi dividido em B4-fiel e B4-limpo. Sem qualificador, "B4"
    significa B4-limpo, exceto na comparação com o artigo;
  - "mesmo orçamento" passou a significar a mesma regra de parada;
  - a seção continua "proposto".
- **Decisão minha, a confirmar com ele:** o B3 e o B5 com a porta isenta.
  O critério do `c` do B5 foi escrito sobre o deslocamento com decaimento
  (~2); com a porta isenta, ele cai para ~0,3. Vai à pergunta 14.

### Argumento nomeado, com teste

`tests/test_named_arguments.py` varre `src`, `scripts` e `tests` pela
árvore sintática. O teste falha se uma classe de `src/tcc`, ou um
classmethod dela, for chamada com mais de dois argumentos posicionais ou
com `*args`.
- **Na primeira passada,** ele achou as quatro chamadas
  `_CrossProducts.of(...)` do GA-PLS (`src/tcc/arms/gapls.py` e
  `tests/test_gapls.py`). Passaram a ser nomeadas.
- **Mutação conferida:** um arquivo temporário com `VIPArm(1.0, 3, (0.8,
  1.0))` foi pego. Apaguei o arquivo depois.
- **Suíte:** 132 passed, 1 skipped (remedida hoje, depois da última mudança
  num script).

### Bioprocess: os números da mistura

Conferi os 6.472 espectros e as 3.191 misturas da mensagem dele. Batem. Os
3.433 do ADR 009 são das 6.960 linhas de antes do descarte dos sem glicose
(ADR 007). Depois dele ficam 6.472 linhas e 3.191 grupos: 3.168 com 2
espectros, 1 com 4 e 22 com 6.

O agrupamento do ADR 009 já mantém as réplicas de uma mistura no mesmo
fold, inclusive na CV interna. O vazamento que ele descreve não acontece no
nosso código. Cortar para um espectro por mistura continua possível, mas
agora só por custo. O comentário de `_load_bioprocess` cita as 3.433 junto
do agrupamento das 6.472 linhas e merece uma nota.

### Custo do iPLS: onde está

Medi com `scripts/perfilar_custo_ipls.py` (bioprocess, `seed_split` 0, fold
externo 0: 3.882 linhas, 4 segmentos internos, `glob_ncomp` 7).

| int_num | tempo da chamada | ajustes estimados | ms por ajuste |
|---|---|---|---|
| 10 | 135,7 s | 226 | 600,7 |
| 15 | 254,9 s | 496 | 513,8 |
| 20 | 220,9 s | 721 | 306,4 |
| 25 | 513,3 s | 1.296 | 396,1 |
| 30 | 573,8 s | 1.726 | 332,4 |

- **A decomposição bate com a medida de 28/10.** Os 5 candidatos × 5
  folds, supondo os folds iguais ao 0, dão 8.493 s, contra 9.059 s
  medidos. Ficaram de fora a chamada final e a diferença entre folds.
- **O ajuste do mdatools é bem mais caro que o do `PLSRegression`.** Num
  ajuste isolado, nas larguras de 62 a 187 bandas, ele custa de 44 a 168
  ms, e o `PLSRegression` de 5 a 50 ms.
- **Rprof** (int_num 10, num Rscript à parte, porque de dentro do rpy2 ele
  não amostra): 77% do tempo em `crossprod`, que o R entrega ao BLAS.
- **O BLAS e o LAPACK do R são os de referência,** de uma thread só.

Então o custo vem das duas coisas: muitos ajustes, e cada ajuste caro
porque cai num BLAS lento. Ainda não separei quanto do custo por ajuste é
o BLAS e quanto é o que o mdatools calcula a mais em cada ajuste.

**Paralelismo** (K processos, cada um com a chamada int_num 30):

| K | vazão em relação a K=1 |
|---|---|
| 2 | 1,86× |
| 4 | 2,92× |
| 8 | 3,25× |

Cada processo fica mais lento à medida que K sobe: 584 s com K=1, cerca de
1.470 s com K=8.

**Máquina:** Intel Core i5-13450HX, 16 threads, 24 GB de RAM (o WSL
enxerga cerca de 11 GB). Até aqui o iPLS rodou uma partição por vez.

**Em aberto:**
- **OpenBLAS para o R.** Exige `sudo apt`, muda o ambiente e pode mexer nas
  últimas casas dos números. Não testado. Se for feito, entra declarado.
- **Nenhuma semente foi cortada.** Qualquer corte entra declarado antes de
  rodar, como ele pediu.

### Os scripts dele

Não copiei `verify_plaincnn.py` nem `verify_wd_on_gate.py` para `scripts/`.
O repositório é público, e os scripts são dele. Os relatórios citam os dois
como "não versionado". Vou perguntar se posso versionar.

**Próximo.** Responder à orientação: a máquina, o custo do iPLS, o
B3/B5/B2' com a porta isenta e o critério do `c`, o ADR 013 marcado como
aceito, o agrupamento do bioprocess e a permissão para versionar os
scripts. Depois, o CARS.

## 2026-11-05

### Nota no comentário de `_load_bioprocess`

O comentário citava "5.089 blocos vizinhos, 3.433 composições" junto do
agrupamento das 6.472 linhas. Medi os dois números de novo, e os dois são
das 6.960 linhas de antes do descarte dos sem glicose (ADR 007). Nas 6.472
que ficam, são 4.734 blocos vizinhos e 3.191 composições, o número de
grupos que `load("bioprocess")` devolve. Acrescentei uma nota ao comentário
e não mudei código. O ADR 009 cita os mesmos dois números, mas ali o texto
já diz que o descarte vem depois, então deixei como está.

### Gasoline: o deslocamento da porta, decomposto

O relatório 3b dizia que o deslocamento de 1,22 a 1,79 do Gasoline tinha o
mesmo decaimento na porta, sem medir quanto dele era encolhimento. Medi
com `scripts/verificar_decaimento_porta.py`. É um script meu, com a mesma
receita e as mesmas medidas do `verify_wd_on_gate.py` da orientação, que
não copiei. O Tecator entra como controle e reproduziu exatamente os
números de 04/11. Rodei duas vezes, com saída idêntica, em 16 s cada uma, e
não ficou `__pycache__` na pasta do pgsg.

Gasoline, 10 sementes, mediana:

| decaimento | maior deslocamento | fração encolhida | correlação com −θ₀ | R² |
|---|---|---|---|---|
| o do artigo | 1,344 [1,223; 1,789] | 0,995 | 0,724 | 0,945 |
| nenhum | 0,612 | 0,213 | −0,172 | 0,943 |
| só no MLP | 0,660 [0,487; 0,837] | 0,217 | −0,161 | 0,945 |

O Gasoline não repete o Tecator:
- **O encolhimento é cerca de metade do deslocamento,** contra cerca de
  cinco sextos no Tecator.
- **Com a porta isenta, a maioria das bandas se afasta de zero:** só cerca
  de 22% encolhem, e a correlação com −θ₀ fica negativa.
- **O R² não depende do decaimento.**
- **O topo continua imóvel:** 0,66 contra uma distância de 12,2.

Não medi por que os dois conjuntos diferem.

Atualizei:
- o relatório 3b (o parágrafo do Gasoline, com a tabela, e o Anexo 5);
- o parágrafo "Por quê" e a nota do critério do `c` no PROTOCOLO, onde a
  razão de "seis vezes" é a do Tecator;
- o mecanismo (c) do ADR 013, que é aceito, com uma frase datada dizendo
  que o peso do encolhimento muda entre os conjuntos. A orientação não viu
  essa frase.

### PROTOCOLO: a pergunta 15 sai

Decisão minha: tirei do PROTOCOLO a pergunta 15 (prazo do congelamento na
semana 11, ~27/10). A data já passou, e o congelamento depende da pergunta
14. O Status do topo deixou de citar a data e a pergunta 15, e passou a
dizer que o congelamento espera a aprovação da mudança de desenho do
parecer de 01/10 (pergunta 14). A pergunta 15 continua no histórico do git
e no `PERGUNTAS.md`, que não mexi.

### PROTOCOLO: a pergunta 14 completa, e o custo como resultado

- **Pergunta 14.** A linha da tabela e a seção 14 do `PERGUNTAS.md`
  passaram a listar as duas questões que o texto do PROTOCOLO já mandava
  para ela: em qual deslocamento se baseia o critério do `c` (com ou sem
  decaimento na porta) e a porta isenta no B3 e no B5.
- **Orçamento.** Acrescentei um parágrafo com o que a orientação disse em
  30/10: o custo de cada braço é resultado e entra na figura de custo por
  braço do pipeline, e nenhuma redução de sementes ou partições é feita em
  silêncio. Até aqui isso só estava no DIARIO de 04/11.

### Argumento nomeado também nas fábricas do pgsg

Revisando as mensagens de 29 e 30/10, vi que o teste de 04/11 só cobria
as classes do `src/tcc`. As fábricas do código do artigo, que são as do
erro de 29/10, ficavam de fora. Achei seis chamadas posicionais a elas nos
scripts de verificação:
- `verificar_varredura_treino.py:69`
- `verificar_secao52_pgsg.py:88`
- `verificar_kl_secao34.py:74`
- `verificar_pipeline_tecator.py:269`, `:271` e `:273`

Pelas assinaturas, a ordem batia em todas, então nenhum resultado estava
errado. Mesmo assim, as seis passaram a usar argumento nomeado. O teste
ganhou a lista `PGSG_FACTORIES` (`BandSelectNet`, `BandSelectNetLight`,
`SpectralGatingLayer`, `create_model`, `create_model_light`), escrita à
mão porque o código do artigo não está no repositório.

Conferido de três formas:
- **O teste reprova as versões do commit `5cd970f`:** as seis chamadas
  aparecem, e nenhuma nas versões novas.
- **Os modelos são idênticos:** com a mesma semente, cada chamada nomeada
  constrói um modelo com `state_dict` igual ao da posicional, para os três
  formatos.
- **Suíte:** 133 passed, 1 skipped. Não ficou `__pycache__` no pgsg.

### Envio à orientação (05/11)

Respondi às mensagens de 29/10 e 30/10. Os anexos saíram às 14:39 (ADR
013, PROTOCOLO, relatórios 3 e 3b, na versão do commit `83be854`), e
depois cinco mensagens:
- os documentos;
- o decaimento na porta, a H8 e os dois B4;
- o Gasoline e as perguntas do B5;
- o custo do iPLS, com a máquina e o link do DIARIO fixado em `83be854`;
- o bioprocess, os ADRs e os scripts dele.

Ficaram perguntados:
- o B3 e o B5 com a porta isenta;
- a base do critério do `c`;
- se posso versionar os scripts dele.

Para o iPLS, apresentei duas saídas: paralelismo ou OpenBLAS. O
checklist temporário dessas duas mensagens foi fechado e apagado. O
registro de cada item está nas entradas de 04/11 e 05/11.

### O `PENDENCIAS.md` fecha, e o A1 vai para o ADR 009

O `docs/PENDENCIAS.md` era o arquivo de trabalho da auditoria de 30/09,
nunca versionado. Conferi bloco por bloco antes de apagar:
- **B1 a B5:** aplicados ou registrados em 30/09.
- **Bloco C:** entrou nos relatórios 1, 3 e 3b, já enviados. Conferi por
  amostragem, não item por item.
- **A1 (as réplicas do Tecator neste trabalho):** continuava aberto e
  nunca foi levado à orientação.

Medi de novo, no loader deste trabalho:
- **São 22 pares de espectros idênticos,** todos com `y` idêntico. O ADR
  009 agrupa só 2 e separa 20.
- **No `evaluate()`,** de 3 a 11 pares atravessam treino/teste por
  semente (mediana 8), em todas as 30 sementes de exploração.
- **Na divisão 172/43 do modo da literatura,** 7 atravessam. Isso
  contradiz uma frase das Consequências do ADR 009, que eu não tinha
  medido.

O A1 virou um adendo datado no ADR 009, que segue proposto. O código não
mudou: agrupar também por espectro idêntico muda as partições do Tecator,
e a decisão é da orientação. A "Ressalva obrigatória" do ADR 013, que
apontava para o `PENDENCIAS.md` (arquivo que a orientação não tem), agora
aponta para o adendo. O docstring de `verificar_replicas_tecator.py` foi
atualizado. As entradas antigas deste diário que citam o `PENDENCIAS.md`
ficam como estão. O que ele dizia está aqui e no ADR 009.

Falta levar o A1 à orientação. Ainda não decidi se vai junto com os ADRs
dos braços ou antes, numa mensagem curta.

### A1: quanto o vazamento das réplicas pesa no PLS

Antes de levar o A1 à orientação, medi o tamanho do efeito com
`scripts/verificar_vazamento_replicas_tecator.py`. São 30 sementes do
`evaluate()` com o `PLSArm` e a partição atual. Comparei o mesmo modelo e
o mesmo teste, com e sem os espectros cujo gêmeo idêntico ficou no
treino. A referência foi tirar do teste o mesmo número de amostras sem
gêmeo, em 200 sorteios. Rodei duas vezes, com saída idêntica, em 19 s.

- **O efeito é pequeno:** o vazamento infla o R² do teste em +0,0010 na
  mediana (faixa −0,0040 a +0,0056).
- **Não se distingue do acaso:** ficou positivo em 19 das 30 sementes
  (teste do sinal, p = 0,20).
- **É pequeno perto da variação entre partições:** o R² varia de 0,9515 a
  0,9821 entre as sementes.

No PLS, o efeito no teste é pequeno. Ficam sem medida a CV interna, onde
de 4 a 13 pares por semente estão em folds diferentes, e os outros
braços. Registrado no adendo do ADR 009.

### A1: um teste que guarda o defeito

`tests/test_data.py::test_identical_spectra_with_identical_target_share_a_group`
exige que espectro e alvo idênticos fiquem no mesmo grupo, nos quatro
conjuntos. Antes, medi que só o Tecator tem o problema: Gasoline, Mango e
bioprocess não têm nenhum par assim separado.
- **No Tecator,** o teste entra como falha esperada estrita (`xfail`,
  `strict=True`), com o motivo apontando para o adendo do ADR 009. A
  suíte continua verde, e quando a correção entrar o teste passa e obriga
  a tirar a marca.
- **Conferido sem a marca (`--runxfail`):** falha com "20 de 22 réplicas
  em grupos diferentes".
- **Suíte:** 136 passed, 1 skipped, 1 xfailed.

### Correção: os hashes dos commits de hoje mudaram

Reescrevi as mensagens dos quatro commits de hoje
(`git filter-branch --msg-filter`) e enviei com
`git push --force-with-lease`. Antes de enviar, conferi:
- o conteúdo é idêntico ao de antes, contra uma branch de backup;
- sou o único autor, com os mesmos horários.

Os hashes mudaram:

| antes | agora |
|---|---|
| `59c983e` | `2a4dfae` |
| `5cd970f` | `634bc92` |
| `83be854` | `2729c1b` |
| `fd849a9` | `6e94b75` |

As entradas de 04 e 05/11 que citam `5cd970f` e `83be854` valem com os
hashes novos. O link do DIARIO mandado à orientação (fixado em `83be854`)
foi substituído pelo fixado em `2729c1b`.

### CARS: as fontes, o artigo e a proposta (ADR 016)

Antes de implementar o CARS, conferi a fonte que o ADR 008 escolheu.

**O libPLS do GitHub não é a referência.**
- **O repositório é mesmo do autor.** O perfil `lhdcsu` é do Hongdong Li e
  aponta para `libpls.net`.
- **Mas é um rascunho.** Tem só a pasta `R/`, com 3 commits de
  15/11/2015, e o primeiro diz "very initial codes, which are not cleaned
  up yet".
- **O `carspls.r` não roda.** Conferi no R: `ceil` não existe.
- **A distribuição oficial é o MATLAB.** O `libPLS_1.95.zip` (GPL v2) tem
  como padrão `originalVersion = 0`, uma versão sem os dois sorteios.

**O artigo.** Pela editora ele é pago, e pedi uma cópia ao autor por
e-mail (hongdong@csu.edu.cn, com cópia para lhdcsu@gmail.com e
qsxu@csu.edu.cn). Achei também a cópia pessoal que os autores publicaram no
projeto `carspls` do Google Code (arquivado), junto com as versões antigas
do código: `CARS.rar` (2010), `CARS_V1.50.rar` (2011) e o pacote R
`carspls_1.0.0` (2009).
- **O algoritmo descrito:** amostragem Monte Carlo (80–90%), pesos
  |b|/Σ|b|, EDF com r_1 = 1 e r_N = 2/p, ARS com p sorteios com reposição,
  e escolha pelo menor RMSECV.
- **O código que bate com o artigo** é o `carspls.m` 1.50, igual ao
  `originalVersion = 1` do 1.95, exceto que o 1.95 escolhe os componentes
  pela regra de um desvio-padrão e ordena as amostras por `y` na CV.

Os arquivos ficam na minha pasta Downloads, fora do repositório, com os
`sha256` no adendo de 05/11 do ADR 008. Ao escrever esse adendo, um hash
abreviado saiu errado. Troquei todos pelos hashes completos e conferi cada
um contra o arquivo. O PDF é a cópia pessoal dos autores e não entra no
git.

**Proposta (ADR 016, proposto).** O CARS do artigo em Python, como o
GA-PLS: motor do artigo, avaliação nas folds do protocolo, sorteios pelo
`seed_algo`.
- **Pesos** de um PLS só centrado, como no artigo.
- **Modelo final** com o `PLSRegression` autoescalado.
- **RMSECV dos subconjuntos** nas folds internas.
- **Hiperparâmetros na CV interna:** N ∈ {50, 100} e razão ∈ {0,8, 0,9}.

Ficam para a orientação:
- a regra de componentes dentro do CARS;
- a faixa de N e da razão;
- centragem contra autoescala (a mesma da pergunta 13);
- o portão de validação (pergunta 11).

O `corn_m51.mat` do libPLS pode servir para conferir contra a Tabela 2 do
artigo.

Decisão minha: implementar antes da resposta da orientação, como fiz com o
iPLS, o VIP e o GA-PLS.

**Próximo.** Implementar o `CARSArm`, com testes, a conferência linha a
linha contra o `carspls.m` e a medição de custo nos quatro conjuntos.

### CARS implementado (ADR 016, proposto)

Antes de implementar, acrescentei ao ADR 016 os dois modos:
- **`protocolo`:** N e razão de amostragem na CV interna, e o modelo final
  `PLSRegression` autoescalado;
- **`fiel`:** N = 100 e razão 0,9, e o modelo final só centrado, com o
  número de componentes de menor RMSECV, como o `carspls.m`.

Os dois usam as folds do protocolo e a seleção aninhada. O `fiel` serve
para o portão e para medir se as adaptações enfraquecem o método.

**Código:** `src/tcc/arms/cars.py`, escrito a partir do artigo e conferido
contra o `carspls.m` 1.50 e 1.95. Os pesos vêm de um PLS centrado
(`PLSRegression(scale=False)`), e a curva de RMSECV de 1 a h componentes
sai de um único ajuste.

**Testes:** 25, em `tests/test_cars.py`.
- **Dez mutações, todas pegas,** com o arquivo restaurado e o hash
  conferido.
- **Na primeira rodada, duas escaparam.** Uma era uma mutação mal escrita
  por mim (refeita). A outra, tirar o valor absoluto dos pesos, mostrou
  uma lacuna: nenhum teste tinha sinal com coeficiente negativo. Entrou
  esse caso.
- **Suíte:** 161 passed, 1 skipped, 1 xfailed.

**Medição** (`scripts/medir_custo_cars.py`, `seed_split` 0, `seed_algo` 0;
R² de uma partição, não resultado):

| conjunto | PLS: R² | `protocolo`: R² | bandas | `fiel`: R² | bandas | ajustes (prot./fiel) | tempo (prot./fiel) |
|---|---|---|---|---|---|---|---|
| Tecator | 0,9660 | 0,9673 | 3 | 0,9665 | 12 | 20.118 / 8.123 | 4,5 / 1,9 s |
| Gasoline | 0,9839 | 0,9864 | 174 | 0,9713 | 174 | 20.951 / 8.151 | 4,6 / 2,0 s |
| Mango | 0,8676 | 0,8771 | 77 | 0,8759 | 77 | 109.364 / 41.228 | 187,2 / 102,0 s |

No Gasoline e no Mango, a busca do `protocolo` escolheu (100; 0,9), que é a
configuração do `fiel`. Com as mesmas sementes, os dois chegaram à mesma
seleção, e a diferença de R² vem só do modelo final:
- no Gasoline, o autoescalado teve 0,9864 e o centrado, 0,9713;
- no Mango, 0,8771 e 0,8759.

Uma partição não sustenta conclusão. O subconjunto escolhido saiu cedo no
caminho do CARS: na execução 2 de 100 no Gasoline, na 3 no Mango e na 43
de 50 no Tecator.

O teto de componentes vem da regra do A1 (3 no Tecator e no Gasoline, 32
no Mango). Um teto baixo pode estar prendendo o CARS; entrou no ADR 016
como o quinto item em aberto. O bioprocess ainda não foi medido.

### CARS: conferência nos dados do artigo, e o teto à CV interna

Revi o `cars.py` passo a passo contra o `carspls.m` 1.50 e não achei erro
de transcrição. A revisão mostrou que o teto padrão do `carspls.m` é A = 2,
e o artigo não diz qual usou.

**Nos dados do artigo** (`scripts/verificar_cars_milho.py`, com o
`corn_m51.mat` dos autores fora do repositório: milho no m5, umidade,
80 × 700). Os dois `corn_m51.mat` que baixei têm hashes diferentes, mas os
números são idênticos. Receita do artigo: só centrado, 10 segmentos,
N = 100, razão 0,9, 30 repetições.

| teto | 1908 e 2108 nm juntas | RMSECV do CARS | RMSECV do PLS completo |
|---|---|---|---|
| 2 | 0 de 30 | 0,2467 ± 0,0005 | 0,2568 |
| 5 | 27 de 30 | 0,0006 ± 0,0010 | 0,0564 |
| 10 | 30 de 30 | 0,0003 ± 0,0000 | 0,0183 |

- **No artigo,** as duas bandas saíram em 500 de 500 execuções, com
  RMSECV 0,0006 contra 0,0229 do PLS completo.
- **O algoritmo reproduz o artigo, e o teto decide o resultado.** Nos
  conjuntos do projeto, o teto vindo do A1 era 3 no Tecator e no
  Gasoline.

**Mudança (decisão minha, ADR 016 revisto):**
- **O teto passa a ser um fator ∈ {1, 2, 3} vezes o número de componentes
  do A1,** recortado pelo teto da busca do `PLSArm`, e o fator vai à CV
  interna junto com N e a razão: são 12 candidatos. O `fiel` usa o fator
  3.
- **O modelo final usa, nos dois modos, os componentes que o CARS escolheu**
  para o subconjunto vencedor. Antes usava o teto, o que com fator 3 daria
  componentes demais.
- **Testes:** 27 do CARS, com 12 mutações, todas pegas. Uma escapou na
  primeira vez (o modelo final usando o teto) e ganhou teste próprio.
- **Suíte:** 163 passed, 1 skipped, 1 xfailed.

**Medição de novo** (`seed_split` 0; R² de uma partição, não resultado):

| conjunto | PLS | `protocolo`: R² (bandas, fator, comp.) | `fiel`: R² (bandas, comp.) | tempo prot. / fiel |
|---|---|---|---|---|
| Tecator | 0,9660 | 0,9673 (3; 1; 3) | 0,9666 (7; 7) | 14,2 / 2,4 s |
| Gasoline | 0,9839 | 0,9667 (11; 2; 3) | 0,9706 (33; 7) | 15,7 / 2,7 s |
| Mango | 0,8676 | 0,8771 (77; 1; 32) | 0,8788 (80; 39) | 481,9 / 96,4 s |

- **No Gasoline,** nesta partição, os dois modos ficaram abaixo do PLS
  completo. O `protocolo` escolheu 11 bandas: o desempate pelo menor
  número de bandas puxa para poucas. Com o teto fixo em 3, antes da
  mudança, tinha dado 0,9864 com 174 bandas.
- **No Mango,** o teto do `fiel` bateu no limite de 40 (3 × 32 = 96).

Uma partição não decide nada, mas o Gasoline merece olhar em várias
sementes antes de tirar qualquer conclusão sobre o portão.

**Custo:** o `protocolo` custa cerca de 40 vezes o tempo do PLS no Tecator
e no Gasoline, e 482 s no Mango. O bioprocess ainda não foi medido; antes,
preciso estimar o tempo.

### CARS: revisão final do que mudou hoje

Reli o código, os testes, os dois scripts, o ADR 016, o adendo do ADR 008
e estas entradas. Não achei erro de lógica, mas achei textos que
descreviam uma versão anterior do braço.

**Corrigido:**
- **Código:** a docstring do módulo não citava o fator do teto. O
  hiperparâmetro `cars_ncomp` guardava o teto, mas tinha o mesmo nome da
  variável com os componentes escolhidos; passou a se chamar
  `ncomp_ceiling`. Os componentes escolhidos continuam em
  `cars_best_ncomp`. As medições acima foram feitas antes da troca, e a
  saída delas traz `cars_ncomp` com o sentido de teto.
- **ADR 016:**
  - o RMSECV é o PRESS somado nas folds, e não o "RMSECV médio";
  - o custo não usa o kernel PLS do GA-PLS, e sim um ajuste por fold que
    dá a curva inteira (`coef_path`);
  - a auditoria de fold fixa (N, razão, fator) e os componentes do A1;
  - o item 1 em aberto dizia que o modelo final usa a regra do protocolo,
    mas ele usa os componentes que o CARS escolheu;
  - o item 4 ainda tratava o milho como futuro.
- **`medir_custo_cars.py`:** a docstring não citava o fator.
- **ADR 008:** os dois `corn_m51.mat` entraram na tabela de proveniência,
  com os hashes conferidos.

As entradas anteriores de hoje ficam como estão: as mudanças estão
registradas nelas na ordem em que aconteceram.

**Suíte:** 163 passed, 1 skipped, 1 xfailed. Não ficou `__pycache__` no
pgsg.

### CARS: o resto do código dos autores, e duas correções

Li o que faltava do código dos autores:
- **O pacote R `carspls_1.0.0` (2009):** o `carspls.R` e o
  `carsplsorigin.R` são idênticos aos do GitHub.
- **Da versão 1.50, o `pls.m`, o `pls_nipals.m`, o `plscvfold.m` e o
  `pretreat.m`.** Batem com o `cars.py`:
  - coeficientes por W(P'W)⁻¹q, a mesma conta do `coef_path`;
  - `'center'` só subtrai a média;
  - RMSECV como raiz do PRESS somado sobre o total de amostras;
  - componentes pelo menor RMSECV.

**Correção 1, o `ceil`.** Escrevi hoje, no ADR 008, no ADR 016 e numa
entrada acima, que o `carspls.r` "não roda" porque `ceil` não existe no
R. Está incompleto. O pacote de 2009 declara `Depends: Hmisc, pls`, e o
`Hmisc` tem um `ceil` com método padrão, pela documentação do CRAN. Sem o
`Hmisc`, ele para; o GitHub não traz o `DESCRIPTION` que avisaria disso.
Não instalei o `Hmisc` para conferir. A conclusão não muda: o `carspls.r`
é a versão simplificada, sem os sorteios. Corrigi os dois ADRs.

**Correção 2, os segmentos no milho.** O `plscvfold.m`, chamado pelo
`carspls.m`, forma os segmentos com as amostras ordenadas por `y`, em
rodízio. O `verificar_cars_milho.py` usava a ordem original. Corrigi e
rodei de novo:

| teto | 1908 e 2108 nm juntas | RMSECV do CARS | RMSECV do PLS completo |
|---|---|---|---|
| 2 | 0 de 30 | 0,2395 ± 0,0004 | 0,2505 |
| 5 | 27 de 30 | 0,0006 ± 0,0010 | 0,0529 |
| 10 | 30 de 30 | 0,0003 ± 0,0000 | 0,0191 |

As conclusões ficam as mesmas da primeira rodada. Com teto 10, as bandas
são 3,3 ± 2,1 e os componentes, 3,3 ± 2,1. O ADR 016 foi atualizado com
estes números.

**A divisão de segmentos é a única diferença de cálculo entre o `cars.py`
e o `carspls.m`,** e é uma adaptação declarada: o braço usa as folds do
protocolo. No script do milho, ela agora é a dos autores.

### CARS: auditoria final do código novo

Auditei o código novo de hoje: `cars.py`, `test_cars.py`,
`medir_custo_cars.py` e `verificar_cars_milho.py`.
- **Imports:** todos usados nos quatro arquivos. Não há linter instalado
  no ambiente, então chequei pela árvore sintática.
- **Argumento nomeado:** o teste passa.
- **Única fragilidade:** o `run_cars` aceitava N = 1, que dá divisão por
  zero na EDF, e razão de amostragem fora de (0, 1]. Nenhum candidato do
  braço chega perto disso, mas quem chamasse a função direto não teria
  proteção. Entrou a validação, com 3 casos de teste.

**Suíte:** 166 passed, 1 skipped, 1 xfailed.

### Arquivos do TCC organizados

O que era do TCC e estava solto em Downloads foi para dentro da pasta do
projeto:
- **O material do CARS** (as duas versões do `carspls` do Google Code, o
  libPLS 1.95, o libPLS do GitHub, o artigo e o pacote R de 2009) foi
  para `docs/fontes/cars/`.
- **O TCC do Mateus Peris e a nota de retomada de chat** foram para
  `docs/privado/`.
- **As duas pastas estão no `.gitignore`.** O PDF do CARS é a cópia pessoal
  dos autores e não pode ir para o repositório público.
- **Os hashes do ADR 008 continuam valendo** (mover não muda o conteúdo); o
  adendo agora diz onde os arquivos ficam.

Cinco arquivos em Downloads eram cópias idênticas, conferidas por hash, de
arquivos já no projeto e foram para a Lixeira: `pgsg_0_paper.pdf`,
`tcc_rodrigo.pdf`, `pipeline_tcc_rodrigo.md`, `verificar_alvo.py` e
`verify_plaincnn.py`. O que não é do TCC ficou onde estava.

## 2026-11-06

### CARS contra o PLS em 10 partições

Para saber se a queda do CARS no Gasoline em 05/11 (uma partição só) era
real, escrevi `scripts/comparar_cars_particoes.py`.
- **Desenho fixado antes de rodar:** `seed_split` 0 a 9, `seed_algo` 0, o
  PLS e os dois modos do CARS na mesma partição em cada semente.
- **Medida:** ΔR² = R²(CARS) − R²(PLS), pareado por semente.
- **Wilcoxon pareado** só como descrição.

| conjunto | braço | R² mediano | ΔR² mediano (faixa) | não abaixo do PLS | Wilcoxon p | bandas medianas |
|---|---|---|---|---|---|---|
| Gasoline | PLS | 0,9805 | — | — | — | 401 |
| Gasoline | CARS `protocolo` | 0,9745 | −0,0048 (−0,0271 a +0,0077) | 4 de 10 | 0,193 | 17 |
| Gasoline | CARS `fiel` | 0,9677 | −0,0123 (−0,0333 a +0,0036) | 2 de 10 | 0,020 | 22 |
| Tecator | PLS | 0,9684 | — | — | — | 100 |
| Tecator | CARS `protocolo` | 0,9693 | +0,0016 (−0,0105 a +0,0055) | 7 de 10 | 0,492 | 10 |
| Tecator | CARS `fiel` | 0,9683 | +0,0001 (−0,0020 a +0,0051) | 5 de 10 | 0,557 | 12 |

`protocolo` − `fiel`: +0,0078 mediano no Gasoline (−0,0111 a +0,0289) e
+0,0005 no Tecator (−0,0084 a +0,0034).

**O que os números mostram, sem ir além deles:**
- **No Tecator,** os dois modos ficam no nível do PLS completo, com cerca
  de um décimo das bandas.
- **No Gasoline, o `fiel` fica abaixo do PLS** na maioria das partições (2
  de 10 não abaixo, p = 0,020). O `protocolo` também fica abaixo na
  mediana, mas sem diferença distinguível do acaso em 10 partições (p =
  0,193). O teste do Gasoline tem 15 amostras por partição, e o R² varia
  muito de uma para outra.
- **As adaptações do `protocolo` não enfraqueceram o método nesta medida:**
  no Gasoline, ele fica acima do `fiel` na mediana.

A queda do CARS no Gasoline em relação ao PLS completo, então, não foi
acaso de uma partição, ao menos no `fiel`. Isso não diz se o nosso CARS
está abaixo do CARS publicado, porque falta um RMSEP publicado de CARS no
Gasoline (pergunta 11). A implementação foi conferida no milho do artigo
(05/11).

Tempo: cerca de 15 s por partição no `protocolo` e 2,5 s no `fiel`, nos
dois conjuntos.

### Um RMSEP publicado de CARS no Gasoline (pergunta 11)

Procurei na literatura um RMSEP de CARS no Gasoline e no Tecator. No
Tecator não achei. No Gasoline achei **Zhong et al. (2023), *Molecules*
28(15):5672** (doi:10.3390/molecules28155672), de acesso aberto. Eles
comparam seis métodos de seleção no mesmo conjunto (60 amostras, 401
pontos). Pela seção de métodos e pela Tabela 3, o protocolo deles é:
- divisão única 45/15 pelo Kennard-Stone;
- só centragem;
- componentes por leave-one-out;
- uma execução do CARS.

| | R² de teste | RMSEP | variáveis | componentes |
|---|---|---|---|---|
| PLS completo | 0,987 | 0,180 | 401 | 6 |
| CARS-PLS | 0,978 | 0,240 | 7 | 4 |

Também ali o CARS fica abaixo do PLS completo no Gasoline.

Acrescentei o RMSEP ao `comparar_cars_particoes.py` e rodei de novo o
Gasoline. Os R² saíram idênticos aos da primeira rodada.

| | publicado | nosso, 10 partições: mediana (faixa) |
|---|---|---|
| PLS completo | 0,180 | 0,212 (0,167 a 0,261) |
| CARS `protocolo` | 0,240 | 0,236 (0,167 a 0,331) |
| CARS `fiel` | — | 0,268 (0,179 a 0,367) |

**O RMSEP do nosso CARS `protocolo` fica no nível do publicado:** o valor
deles cai dentro da nossa faixa, e as medianas quase coincidem.

**Ressalvas:**
- é uma referência só;
- a divisão é outra (Kennard-Stone, contra as nossas partições
  sorteadas), e a avaliação também;
- o PLS completo deles fica abaixo da nossa faixa (0,180 contra mediana
  0,212). Isso é compatível com uma divisão Kennard-Stone mais fácil, mas
  não medi.

No Tecator, a pergunta 11 continua sem referência para o CARS.

Busquei mais referências de CARS no Gasoline e no Tecator, em quatro
buscas. Procurei pelo nome do conjunto, por "CARS-PLS" com octana e pelos
métodos mais novos do grupo de Changsha (VCPA, IRIV, BOSS), que costumam
comparar com o CARS. Não achei nenhuma outra tabela de RMSEP de CARS no
Gasoline, e nenhuma no Tecator. Achei aplicações do CARS em outros
conjuntos (carne de iaque, vinagre, tomate, Salvia), que não servem para o
portão. Por ora, a referência do Gasoline é só Zhong et al. (2023).

### CARS no protocolo de Zhong et al. (2023)

Para comparar direto com o 0,240, escrevi `scripts/comparar_cars_zhong.py`,
que segue o protocolo deles:
- espectros brutos, só centragem;
- divisão Kennard-Stone 45/15, como o `ks.m` do libPLS;
- componentes por leave-one-out.

O CARS rodou com N = 100 e razão 0,9, que o artigo não informa, e teto 5
e 10, em 20 sementes.

**O controle não fechou.** Nessa divisão, o PLS completo deu 0,198 com 7
componentes. Conferi de 3 a 10 componentes, e nenhum dá o 0,180 deles: o
melhor é 0,198 a 0,199, com 6 ou 7. A nossa divisão Kennard-Stone,
portanto, não é idêntica à deles, e a comparação fica aproximada.

| | publicado | nosso, mesmo protocolo, divisão próxima |
|---|---|---|
| PLS completo | 0,180 (6 componentes) | 0,198 (7 componentes) |
| CARS, teto 5 | 0,240 (7 variáveis, 4 componentes) | mediana 0,229 (0,217 a 0,260); ≤ 0,240 em 17 de 20; 8 variáveis, 3 componentes |
| CARS, teto 10 | — | mediana 0,225 (0,202 a 0,254); ≤ 0,240 em 16 de 20; 18 variáveis, 8 componentes |

**O que os números sustentam:**
- **O nosso CARS não fica pior que o publicado** nessa comparação.
- **O CARS fica acima do PLS completo em erro também aqui:** cerca de 14%
  a mais, contra cerca de 33% no artigo (razões calculadas das medianas e
  dos valores publicados).
- **Com teto 5, a seleção se parece com a deles.**

**O que não sustentam:** uma reprodução exata do artigo, que exigiria a
divisão idêntica.

### A divisão de Zhong et al. encontrada: o controle fecha

O controle da entrada anterior não tinha fechado. Testei variantes do
Kennard-Stone contra os três números do PLS completo com 6 componentes da
Tabela 3 (RMSEC 0,150, RMSECV 0,252, RMSEP 0,180):

| variante (45 primeiras = calibração) | RMSEC | RMSECV | RMSEP |
|---|---|---|---|
| libPLS, começa pelo par mais distante | 0,150 | 0,252 | 0,199 |
| **começa pela amostra mais perto da média** | **0,150** | **0,252** | **0,180** |
| espectros autoescalados | 0,158 | 0,255 | 0,155 |
| espectros em SNV | 0,165 | 0,263 | 0,134 |
| SPXY (X e y) | 0,149 | 0,253 | 0,185 |

Usar as 15 primeiras como validação não reproduz os números em nenhuma
variante.

Só a variante que começa pela amostra mais perto da média reproduz os
três. O `comparar_cars_zhong.py` passou a usá-la e a imprimir o controle.
Rodei de novo:

| na divisão do artigo | RMSEP | variáveis | componentes |
|---|---|---|---|
| CARS publicado | 0,240 | 7 | 4 |
| nosso CARS, teto 5, 20 sementes | mediana 0,226 (0,210 a 0,242); ≤ 0,240 em 18 de 20 | 8 | 3 |
| nosso CARS, teto 10, 20 sementes | mediana 0,210 (0,194 a 0,249); ≤ 0,240 em 19 de 20 | 17 | 8 |

**Na mesma divisão e com o mesmo pré-processamento,** o nosso CARS fica
igual ou abaixo do RMSEP publicado em 18 a 19 de 20 execuções. A
comparação aproximada da entrada anterior fica substituída por esta.

**O que ainda difere do artigo:** N = 100, a razão 0,9 e o teto do CARS.
O artigo não os informa, e o teto 5 dá uma seleção parecida com a deles.

### Custo do CARS no bioprocess, estimado

Para não rodar o braço inteiro, escrevi `scripts/estimar_custo_cars_bioprocess.py`,
como o perfil do iPLS. Ele mede uma execução do `run_cars` no fold externo
0 da partição 0 (3.882 linhas, 1.870 bandas, 4 folds internos, SNV), com
o teto vindo de 7 componentes do A1 (DIARIO de 28/10), e extrapola.

| execução | tempo | ajustes |
|---|---|---|
| N = 50, teto 7 | 11,0 s | 1.330 |
| N = 50, teto 14 | 20,9 s | 2.386 |
| N = 50, teto 21 | 30,7 s | 3.338 |
| N = 100, teto 7 | 25,7 s | 2.668 |

N = 100 custa 2,33 vezes N = 50.

**Estimativa por partição:** cerca de 0,6 h no `protocolo` (12 candidatos
× 5 folds, mais a final) e 0,1 h no `fiel`. Para as 30 partições de
exploração, cerca de 18 h e 4 h. Para comparar, o iPLS mediu 2 h 31 min
numa partição (28/10).

**A estimativa está para baixo:** não conta a busca de componentes do
A1, a avaliação dos candidatos nos folds nem o tamanho maior da execução
final.

**O CARS já usa vários núcleos:** 23,6 min de CPU para 2,6 min de relógio,
ou seja, o numpy já paraleliza. Rodar partições em paralelo deve render
menos que no iPLS, que usa uma thread só.

**Conclusão:** o CARS cabe no orçamento sem corte.

### CARS no bioprocess, de ponta a ponta

Rodei o `medir_custo_cars.py` no bioprocess (`seed_split` 0, `seed_algo`
0), sem erro.

| braço | R² | RMSEP | bandas | componentes | tempo |
|---|---|---|---|---|---|
| PLS completo | 0,8677 | 2,244 | 1.870 | 7 | 195,7 s |
| CARS `protocolo` | 0,8771 | 2,163 | 63 | 7 | 1.605,7 s |
| CARS `fiel` | 0,8361 | 2,498 | 205 | 18 | 435,8 s |

O `protocolo` escolheu (100; 0,8; fator 1). O `fiel` chegou a 18
componentes com teto 21.

**Correção à entrada anterior.** Escrevi que a estimativa de custo estava
"para baixo". No `protocolo`, o tempo real (27 min) ficou abaixo da
estimativa (cerca de 36 min): a conta supunha o pior caso na execução
final, e a busca escolheu uma configuração mais leve. No `fiel`, a
estimativa (cerca de 7 min) bateu.

**Uma partição não é resultado, mas o padrão do `fiel` é o mesmo do
Gasoline:**
- ele teve o menor RMSECV interno dos três (1,834), mas o pior RMSEP;
- com teto alto e escolha pelo menor RMSECV, os componentes sobem (18), e
  o modelo sobreajusta;
- o `protocolo` ficou acima do PLS completo com 63 bandas.

### iPLS: busca de RMSEP publicado para o portão

Procurei um RMSEP publicado de iPLS no Gasoline e no Tecator, como fiz
para o CARS. Não achei.
- **A revisão de Wang, Lin, …, Li e Xu (2018),** *Chemom. Intell. Lab.
  Syst.* 172:229–240, que compara iPLS e variantes: li o PDF (site de um
  dos autores) e ela usa leite, tabaco e solo, não o Gasoline nem o
  Tecator.
- **Zhong et al. (2023)** trazem no Gasoline o BiPLS (backward), com RMSEP
  0,144, 162 variáveis e 3 componentes, mas o nosso braço é o forward
  iPLS (ADR 012), e o número de intervalos deles não é informado. Não
  serve de portão.
- **Ficou para conferir pelo Portal CAPES:** *Interval interaction moving
  window partial least squares…* (*Chemom. Intell. Lab. Syst.*, 2023),
  que compara fiPLS, biPLS, siPLS e MWPLS em conjuntos que não consegui
  ver.

Para o iPLS, o portão "como está escrito" (pergunta 11) continua sem
referência nos dois conjuntos.

### Revisão dos ADRs 014, 015 e 016

Reli os três ADRs dos braços clássicos novos contra o código, os testes e
o DIARIO, antes de levá-los à orientação.
- **ADR 014 (VIP):** bate com o código e com as medições de 28 e 29/10.
  O texto dizia que o PDF de Mehmood et al. (2020) estava "guardado fora
  do repositório", mas ele não está em lugar nenhum do computador:
  procurei em Downloads, Documentos, Área de Trabalho e no Ubuntu. Ficou
  uma nota. O artigo é de acesso aberto e pode ser baixado de novo.
- **ADR 015 (GA-PLS):** bate com o código. A contagem de 13 testes
  confere. O GA 3.2.5 aparecia como "a registrar" no ADR 008, mas já foi
  registrado no adendo de 29/10; corrigido.
- **ADR 016 (CARS):** cinco pontos desatualizados, corrigidos:
  - o item 4 em aberto dizia que não havia RMSEP publicado no Gasoline;
  - a contagem de testes dizia 27, e são 30;
  - o custo não citava a rodada de ponta a ponta no bioprocess;
  - o "uso previsto" da comparação entre os modos ainda estava no
    futuro;
  - os dados de milho apareciam como "fora do repositório", e ficam em
    `docs/fontes/cars/`.

### A1: a correção das réplicas do Tecator, pronta e medida

Deixei a correção do adendo de 05/11 do ADR 009 pronta, mas desligada,
para quando a orientação decidir.
- **Código:** a opção `TECATOR_GROUP_IDENTICAL_SPECTRA = False` em
  `src/tcc/data.py`. Ligada, ela junta, por união de grupos, as linhas com
  espectro e alvos idênticos aos grupos das vizinhas.
- **Testes:** dois novos. Um sintético, da união. Outro com o Tecator
  real e a opção ligada: os 22 pares juntos, nenhum grupo antigo partido,
  nenhum grupo cruzando treino/teste em 10 partições.
- **Suíte:** 168 passed, 1 skipped, 1 xfailed.

**Efeito** (`scripts/medir_correcao_replicas_tecator.py`, 23 s):
- os grupos vão de 208 a 188;
- os pares cruzando a partição vão de 3–11 a 0;
- as 30 partições de exploração mudam o teste;
- o R² mediano do PLS vai de 0,9692 a 0,9657, e o RMSEP mediano, de 2,139
  a 2,205;
- o piso de ruído vai de 7,7% a 7,8%. O "antes" reproduz o PROTOCOLO.

**Conclusão:** o vazamento inflava pouco o PLS, mas aplicar a correção
muda todas as partições do Tecator. Fica para a orientação, agora com o
impacto medido. Registrado no ADR 009.

## 2026-11-10

### A resposta da orientação sobre as réplicas do Tecator (09/11, 11:18)

Ela respondeu à mensagem de 05/11 sobre o A1, com o script
`verify_tecator_replicates.py`. Os outros pontos da mensagem de 05/11 (B3
e B5, o critério do `c`, o custo do iPLS e os scripts dela) continuam sem
resposta.

**Corrija agora, antes de fechar os braços.** Os motivos dela:
- o defeito está no `evaluate()`;
- a minha medida (+0,001 no PLS) cobria o braço menos capaz de aproveitar
  um gêmeo, e não o vazamento da CV interna, que é o que escolhe
  componentes, intervalos e cortes;
- corrigir antes de qualquer resultado de braço protege o pré-registro;
- o Tecator é o conjunto mais barato.

Ela registrou que efeito pequeno é argumento para corrigir já: a
regeneração confirma os números em vez de derrubá-los.

**A correção precisava ser maior.** Além dos espectros idênticos, há 12
pares com alvo idêntico e espectro muito próximo. Regra final: componentes
conexas de três relações, sempre com alvo idêntico (vizinhas, espectro
idêntico, espectro próximo com max |dx| abaixo de um limiar no platô de
0,15 a 0,40). Os grupos vão de 208 a 180.

Ela pediu cinco passos:
1. implementar;
2. tirar a falha esperada e estender o teste;
3. regenerar o piso, o pré-processamento e o Estágio 2;
4. medir o vazamento na CV interna;
5. registrar no ADR 009.

### O que fiz

Organizei os passos num checklist temporário
(`docs/CHECKLIST_REPLICAS_TECATOR_09_11.md`). O trabalho parado desde
06/11 foi commitado antes (`d8696fc`), com a correção A ∪ B ainda
desligada.
- **O script dela, rodado sem alteração sobre os dados do pgsg,**
  reproduziu todos os números da mensagem: 42 pares de alvo idêntico, 12
  na relação C, 180 grupos, o platô, o quarteto e o trio. Conferi antes
  que os espectros do loader e os do pgsg são idênticos linha a linha, e
  que as colunas de alvo do pgsg estão em outra ordem (água e gordura
  trocadas, o problema de cabeçalho já conhecido), o que não afeta a regra.
- **Regra em vigor:** `_tecator_replicate_groups` em `src/tcc/data.py`, com
  `TECATOR_SPECTRAL_THRESHOLD = 0,30`, declarado antes de rodar. A opção
  desligada de 06/11 saiu.
- **Testes:**
  - o de 05/11 saiu da falha esperada e passa;
  - entraram testes das três relações, das componentes conexas, dos 180
    grupos, dos pares de acaso, da limitação 60/68 e do platô;
  - de cinco mutações, uma escapou duas vezes: meus testes de cadeia não
    forçavam a sobrescrita de um vínculo. Corrigi o teste, e as cinco
    foram pegas;
  - **suíte:** 174 passed, 1 skipped.
- **Regenerado:**
  - piso de ruído do Tecator, de ~7,7% a ~8,9% (teste de 54 a 57);
  - comparação de pré-processamento: SNV 0,9664, SNV→derivada 0,9660,
    ΔR² −0,0004, p = 0,64. O SNV continua.
  - sonda de y permutado, com `MeanArm` e PLS;
  - iPLS, VIP, GA-PLS e CARS no Tecator;
  - CARS em 10 partições.
- **O p = 0,76 do PROTOCOLO não saía de nenhum script.** Reconstruí: é o
  teste t pareado, que reproduz 0,76 e 0,83 com o arquivo antigo.
- **O teto de componentes de 40 (28/10) não explica a mudança:** com teto
  20 e a regra nova, o SNV dá o mesmo 0,9664.
- **Uma frase do ADR 016 deixou de valer.** No Tecator, com os grupos
  novos, o CARS `fiel` ficou 0,0016 acima do `protocolo` na mediana. Ficou
  escrito que não há indício de que as adaptações enfraqueçam o método,
  mas também não há vantagem consistente delas.
- **As tabelas de diagnóstico do ADR 012 (iPLS)** foram medidas com a
  partição anterior e não foram refeitas. Mostram fenômenos (perguntas
  10, 12 e 13), não resultados. Ficou uma nota.
- **O vazamento da CV interna, com o desenho dela**
  (`scripts/medir_vazamento_cv_interna_tecator.py`): partição fixa, folds
  do protocolo contra as mesmas folds com as réplicas espalhadas (22 a 29
  linhas movidas).
  - RMSECV mais otimista em 27 de 30, mediana −0,066 (p < 0,001);
  - H\* muda em 15 de 30, sobe em 13 (no pior caso, de 3 para 14);
  - R² de teste sem efeito consistente (p = 0,73).

  O vazamento distorce a escolha do modelo, como ela previu; no PLS quase
  não chega ao teste.
- **A divisão 172/43 do modo da literatura** é fixa e não respeita grupos:
  com a regra nova, 11 grupos (25 linhas) a atravessam.

Tudo registrado no adendo de 10/11 do ADR 009, que continua proposto: ela
decidiu a correção, não o ADR.

### Os braços nas 30 partições

Relendo a mensagem dela antes de responder, vi que o passo 3 pedia
regenerar "o que já rodou do Estágio 2, nas mesmas seed_split 0–29". Eu
tinha lido "o que já rodou" como "onde já tinha rodado" e refeito os braços
só na `seed_split` 0 (iPLS, VIP e GA-PLS) e nas 0 a 9 (CARS). Rodei as 30.

`scripts/rodar_bracos_tecator_30.py`, com desenho fixado antes de rodar:
`evaluate()` com SNV e partição agrupada, `seed_split` 0 a 29, `seed_algo`
0, configurações padrão. Comparação pareada com o PLS completo. Resultados
em `results/bracos_tecator_30_particoes.csv`, uma semente por vez, sem
paralelismo (21,6 min no total).

**Conferência antes do resumo:**
- a `seed_split` 0 reproduz os números da manhã nos quatro braços;
- as `seed_split` 0 a 9 do CARS reproduzem a comparação em 10 partições:
  +0,0012 no `protocolo` (p = 0,232) e +0,00185 no `fiel` (p = 0,037). O
  ADR 016 tinha arredondado esta mediana para +0,0018; o CSV guarda seis
  casas e cai no limite.

**Piloto** (`seed_split` 0–29, faixa de exploração: não é resultado; rótulo acrescentado em 12/11 a pedido da orientação)

| braço | R² mediano | ΔR² mediano | faixa do ΔR² | não abaixo do PLS | Wilcoxon p | bandas | tempo mediano |
|---|---|---|---|---|---|---|---|
| PLS completo | 0,9662 | — | — | — | — | 100 | 0,3 s |
| iPLS | 0,9632 | −0,0011 | −0,0561 a +0,0049 | 12 de 30 | 0,070 | 20 | 17,5 s |
| VIP | 0,9682 | +0,0015 | −0,0150 a +0,0102 | 19 de 30 | 0,135 | 17 | 0,3 s |
| GA-PLS | 0,9669 | +0,0016 | −0,0101 a +0,0081 | 20 de 30 | 0,092 | 13 | 8,1 s |
| CARS `protocolo` | 0,9673 | +0,0008 | −0,0124 a +0,0090 | 20 de 30 | 0,382 | 8 | 13,8 s |
| CARS `fiel` | 0,9687 | +0,0020 | −0,0518 a +0,0088 | 20 de 30 | 0,164 | 12 | 2,3 s |

- **Nenhum braço se distingue do PLS completo** no Tecator. Em todos, a
  faixa do ΔR² cruza o zero.
- **O iPLS é o único com mediana abaixo do PLS.** O pior caso é a
  `seed_split` 19 (−0,056). O CARS `fiel` tem uma queda parecida na
  `seed_split` 23 (−0,052). Não investiguei as duas.
- **CARS:** o `protocolo` fica 0,0011 abaixo do `fiel` na mediana (de
  −0,0179 a +0,0522), como nas 10 partições.

Registrado nas notas de 10/11 dos ADRs 012, 014, 015 e 016 e no adendo de
10/11 do ADR 009.

### O Gasoline nas 30 partições

A orientação pediu as 30 partições só no Tecator. Rodar os outros
conjuntos foi decisão minha, para seguir enquanto ela não responde. O
Gasoline não depende da regra de réplicas.

`scripts/rodar_bracos_30_particoes.py` generaliza o script do Tecator com o
mesmo desenho, fixado antes de rodar: `evaluate()` com SNV e partição
agrupada, `seed_split` 0 a 29, `seed_algo` 0, configurações padrão e
comparação pareada com o PLS completo. A diferença é que cada partição roda
inteira num processo próprio, várias ao mesmo tempo. Resultados em
`results/bracos_gasoline_30_particoes.csv` (180 linhas, sem duplicata).

**Conferência do paralelismo:**
- no Tecator, as `seed_split` 0 a 3 com 2 processos deram as mesmas 24
  linhas do CSV de antes;
- no Gasoline, com 4 processos, a rodada levou 9,2 min. Rodei de novo
  num processo só, um braço de cada vez: 28,7 min, e nenhum dos 180 R²
  mudou na sexta casa. O tempo em sequência foi de 13,8 min no iPLS,
  7,4 min no CARS `protocolo`, 5,8 min no GA-PLS, 1,3 min no CARS `fiel`
  e 0,1 min no PLS e no VIP.

**Conferência com o que já tinha rodado:**
- a `seed_split` 0 reproduz as medidas anteriores (PLS 0,9839, GA-PLS
  0,9755 com 40 bandas, CARS `protocolo` 0,9667 com 11, `fiel` 0,9706
  com 33);
- as `seed_split` 0 a 9 do CARS reproduzem a comparação de 06/11 (−0,0048
  no `protocolo`, p = 0,193; −0,0123 no `fiel`, p = 0,020).

**Piloto** (`seed_split` 0–29, faixa de exploração: não é resultado; rótulo acrescentado em 12/11 a pedido da orientação)

| braço | R² mediano | ΔR² mediano | faixa do ΔR² | não abaixo do PLS | Wilcoxon p | bandas | tempo mediano |
|---|---|---|---|---|---|---|---|
| PLS completo | 0,9748 | — | — | — | — | 401 | 0,3 s |
| iPLS | 0,9611 | −0,0071 | −0,0409 a +0,0311 | 8 de 30 | 0,002 | 160 | 32,3 s |
| VIP | 0,9700 | −0,0020 | −0,0217 a +0,0142 | 10 de 30 | 0,084 | 112 | 0,3 s |
| GA-PLS | 0,9710 | −0,0030 | −0,0249 a +0,0279 | 12 de 30 | 0,164 | 46 | 15,3 s |
| CARS `protocolo` | 0,9663 | −0,0044 | −0,0411 a +0,0249 | 12 de 30 | 0,035 | 15 | 16,2 s |
| CARS `fiel` | 0,9603 | −0,0137 | −0,1020 a +0,0141 | 6 de 30 | < 0,001 | 20 | 2,8 s |

Os tempos medianos da tabela são da rodada com 4 processos, que dividem a
CPU; em sequência cada braço é um pouco mais rápido.

- **Todos os braços ficam abaixo do PLS completo na mediana,** ao
  contrário do Tecator. O iPLS e os dois modos do CARS se distinguem do
  PLS (p = 0,002, 0,035 e < 0,001); o VIP e o GA-PLS não.
- **Piores casos:** iPLS na `seed_split` 4 (−0,041), VIP na 25 (−0,022),
  GA-PLS na 1 (−0,025), CARS `protocolo` na 28 (−0,041) e CARS `fiel` na
  22 (−0,102, com R² 0,8611 e RMSEP 0,559). Não investiguei nenhum.
- **CARS:** o `protocolo` fica 0,0059 acima do `fiel` na mediana (de
  −0,0111 a +0,0976), como nas 10 partições. O RMSEP mediano do
  `protocolo` é 0,259 (de 0,167 a 0,360); o 0,240 de Zhong et al. (2023)
  cai dentro da faixa, e lá também o CARS fica abaixo do PLS completo.

O Mango fica para depois: com 4 processos, a estimativa é de 5 a 6 horas.

Registrado nas notas de 10/11 dos ADRs 012, 014, 015 e 016.

## 2026-11-12

### O Mango nas 30 partições

Mesmo script e mesmo desenho do Gasoline (`scripts/rodar_bracos_30_particoes.py`,
4 processos), também por decisão minha, não pedida pela orientação.
Resultados em `results/bracos_mango_30_particoes.csv`.

**Correção da entrada de 10/11:** ali escrevi que a estimativa era de 5 a 6
horas. Estava errada. Cada leva de 4 partições levou cerca de 1h50, e as 30
somariam umas 14 horas.

**Por que demorou tanto:** cada processo abre várias threads de cálculo.
Com 4 processos, eram 152 threads para 16 núcleos, e a carga do sistema
ficou em torno de 42. Boa parte do tempo foi disputa pela CPU. No Gasoline
isso não apareceu porque cada ajuste é pequeno. Não mexi no número de
threads no meio da rodada para não mudar a forma de calcular entre as
partições.

**A rodada foi feita em três partes,** porque precisei do notebook:
- noite de 10 para 11/11: partições 0 a 19, parada de manhã com as 20 a 23
  pela metade;
- tarde de 11/11 (13h27 às 17h39, com o notebook em uso): 20 a 23, cada
  leva mais lenta, perto de 2h20; parada com as 24 a 27 pela metade;
- noite de 11 para 12/11: 24 a 29, em 2h53.

O script pula o que já está no CSV, então cada parte continuou de onde a
anterior parou. Partições perdidas no meio foram refeitas do zero.

**Conferência:**
- 180 linhas (30 partições × 6 braços), sem duplicata;
- a `seed_split` 0 reproduz as medidas anteriores do Mango (PLS 0,8676,
  CARS `protocolo` 0,8771 com 77 bandas, `fiel` 0,8788 com 80; entrada de
  05/11) e as 143 bandas do VIP no ADR 014;
- as medianas quase não mudaram entre as 20 primeiras partições e as 30.

**Piloto** (`seed_split` 0–29, faixa de exploração: não é resultado; rótulo acrescentado em 12/11 a pedido da orientação)

| braço | R² mediano | ΔR² mediano | faixa do ΔR² | não abaixo do PLS | Wilcoxon p | bandas |
|---|---|---|---|---|---|---|
| PLS completo | 0,8607 | — | — | — | — | 281 |
| iPLS | 0,8725 | +0,0110 | +0,0037 a +0,0180 | 30 de 30 | < 0,001 | 140 |
| VIP | 0,8496 | −0,0113 | −0,0176 a −0,0078 | 0 de 30 | < 0,001 | 146 |
| GA-PLS | 0,8714 | +0,0100 | +0,0019 a +0,0159 | 30 de 30 | < 0,001 | 50 |
| CARS `protocolo` | 0,8728 | +0,0114 | +0,0076 a +0,0159 | 30 de 30 | < 0,001 | 78 |
| CARS `fiel` | 0,8756 | +0,0131 | +0,0080 a +0,0186 | 30 de 30 | < 0,001 | 82 |

Não pus tempo na tabela: com a disputa pela CPU, os tempos medidos não são
o custo dos braços.

- **iPLS, GA-PLS e os dois modos do CARS ficam acima do PLS completo em
  todas as 30 partições,** com ganho de cerca de 0,01 de R².
- **O VIP fica abaixo em todas as 30.** Pode ser o limiar padrão (ADR 014);
  não verifiquei.
- **CARS:** o `protocolo` fica 0,0020 abaixo do `fiel` na mediana (de
  −0,0069 a +0,0024), ao contrário do Gasoline.

**Os três conjuntos juntos:** no Tecator nenhum braço se distingue do PLS;
no Gasoline todos ficam abaixo; no Mango todos menos o VIP ficam acima, sem
exceção. O mesmo método ajuda, atrapalha ou não muda nada conforme o
conjunto.

**Em aberto:**
- os piores casos do Gasoline (CARS `fiel` na `seed_split` 22) e do Tecator
  (iPLS na 19, CARS `fiel` na 23), que não investiguei;
- o custo dos braços no Mango, que precisa ser medido sem processos em
  paralelo;
- conferir no Mango que rodar em partes não muda nada, rodando as 30 de
  novo de uma vez (no Gasoline já está conferido);
- o bioprocess nas 30 partições.

Registrado nas notas dos ADRs 012, 014, 015 e 016.

### Os piores casos e as threads

**Os piores casos** (pedido meu de investigar, item em aberto acima). Rodei
de novo os três e eles se repetiram iguais ao CSV. Nenhum é defeito do
código; são traços dos métodos:
- **CARS `fiel`** (Gasoline 22, −0,102; Tecator 23, −0,052): o `fiel`
  escolhe os componentes pelo mínimo do RMSECV, como o artigo (conferido em
  `src/tcc/arms/cars.py`), e não pela regra de um erro-padrão do PLS. Usa
  sempre mais componentes que o PLS completo: mediana de 4,5 a mais no
  Tecator, 5 no Gasoline e 8 no Mango. Nos piores casos o excesso explode:
  12 contra 4 no Gasoline 22, 20 contra 11 no Tecator 23. O excesso
  acompanha a perda no Tecator (correlação −0,42) e no Gasoline (−0,36), e
  o ganho no Mango (+0,63). É o mesmo padrão do bioprocess em 06/11 (18
  componentes, pior R²).
- **iPLS** (Tecator 19, −0,056): nessa partição, o RMSECV do iPLS já ficou
  14% acima do RMSECV do PLS completo. O iPLS não compara a escolha com o
  espectro inteiro. Isso acontece em 17 de 30 partições no Tecator, 21 de
  30 no Gasoline e nenhuma no Mango. Acompanha a perda no Tecator
  (correlação −0,52), mas não no Gasoline (+0,11), então explica o caso do
  Tecator e não todos. O RMSECV do iPLS é aninhado e o do PLS não, então a
  comparação favorece um pouco o PLS.

As duas observações podem virar perguntas à orientação: se o `fiel` deve
usar a regra de um erro-padrão, e se o iPLS deve ser comparado ao espectro
inteiro antes de aceitar a seleção. Não mudei nada.

**As threads.** O numpy, o scipy e o scikit-learn abrem 16 threads cada um
por processo; o R do iPLS usa o BLAS de referência, de uma thread. Testei
limitar a 4 threads por processo (`OMP_NUM_THREADS`,
`OPENBLAS_NUM_THREADS` e `MKL_NUM_THREADS` = 4), com 4 processos:
- Gasoline, `seed_split` 0 a 3, os seis braços: os 24 R², RMSEP e bandas
  iguais ao CSV; mesma velocidade (1,5 min), porque o Gasoline é pequeno;
- Mango, `seed_split` 0 a 3, PLS, VIP, GA-PLS e CARS `fiel`: os 16
  resultados iguais ao CSV, em 9,5 min. Os mesmos braços somaram 7.884 s
  na rodada original e 2.131 s agora, cerca de 3,7 vezes menos.

Limitar as threads não muda os números e acelera o Mango umas 3,5 vezes.
O iPLS não ganha nada com isso (o R já usa uma thread), e é ele que pesa no
bioprocess.

Depois medi uma leva completa do Mango do jeito da rodada real
(`seed_split` 0 a 3, os seis braços, cada partição inteira num processo,
4 processos com 4 threads): 43,1 min, contra cerca de 1h50 na rodada
original, e os 24 resultados iguais ao CSV. O CARS `protocolo` caiu de
cerca de 2.750 s para 630 a 710 s por partição; o iPLS ficou igual (1.270
a 1.400 s) e virou o braço que define a duração. Pela medida, as 30
partições levariam umas 8 levas × 43 min, perto de 5h45.

### A resposta da orientação (12/11, 9h27)

Ela respondeu à mensagem de 10/11 e mandou um script novo,
`verify_b5_logit_scale.py` (varredura do `c` do B5). Em resumo:
- **ADR 009 aceito**, com a regra das três relações e o limiar 0,30. Pediu
  a regra em vigor no começo da Decisão e a ressalva do ADR 013 com os dois
  números.
- **Os braços nas `seed_split` 0–29 são piloto.** Nenhum número dessa faixa
  entra no texto como resultado, e nada do protocolo pode mudar com base
  neles. Wilcoxon sem diferença não é equivalência (é o TOST com δ, na
  grade), e os cinco testes contra o PLS ou levam correção de
  multiplicidade ou são declarados piloto.
- **O δ:** o piso do Tecator subiu de ~7,7% para ~8,9% e o limite inferior
  dele tem de ser redeclarado; o Tecator não tem resolução para separar os
  braços, e o poder discriminante do trabalho está no Mango e no
  bioprocess. Escrever isso antes da grade.
- **A CV interna:** declarar a planura do PLS em H como achado e o efeito
  nos braços de seleção como não medido. E a frase do pré-processamento:
  o sinal que inverte com a partição é a melhor evidência de que o efeito
  não existe.
- **B3 e B5 com a porta isenta:** concorda, porque o L2 na porta é um
  regularizador duplicado e não declarado.
- **O `c` do B5:** critério pela porta isenta, por conjunto, e `c` como
  eixo varrido com grade declarada; um valor por conjunto para o TOST. A
  varredura dela é piloto e tem de ser refeita sob o protocolo.
- **O custo do iPLS:** paralelismo por partição com 4 processos, agora
  (já é o que fazemos). OpenBLAS no R só se as seleções das `seed_split` 0
  a 4 forem idênticas nos dois BLAS; se adotar, threads em 1, porque o
  `wall_time` é resultado declarado e tempo medido com a CPU disputada não
  é comparável entre braços.
- **Os scripts dela:** versionar, num diretório próprio, com a data de
  chegada, a nota de origem e o ambiente, sem nunca alterar o original.

**O que fiz hoje, depois da resposta:**
- ADR 009 com status **aceito** (a palavra dela), a linha "Regra em vigor
  (10/11)" no começo da Decisão, o parágrafo antigo marcado como superado
  para o Tecator, e um adendo de 12/11.
- ADR 013: a ressalva ganhou os 11 grupos (25 linhas) da regra nova ao lado
  dos 7 pares de espectros idênticos, cada número com a sua regra.
- **Rótulo de piloto:** acrescentei a linha "Piloto" antes das três
  tabelas das 30 partições (Tecator e Gasoline na entrada de 10/11, Mango
  nesta). É a única mudança em entrada antiga, feita a pedido dela, e não
  altera nenhum número. Os ADRs 012, 014, 015 e 016 ganharam um parágrafo
  de piloto, e o ADR 009, a palavra na linha dos braços.
- **Vale para todos os números de braço deste diário** medidos nas
  `seed_split` 0–29, inclusive a partição 0 e as 10 partições de outubro e
  novembro: são piloto.
- PROTOCOLO: status, CV interna, sinal do pré-processamento, δ
  (redeclaração do Tecator e poder discriminante), faixas de `seed_split`
  (braços piloto), B3 e B5 com a porta isenta, o `c` como eixo varrido, e a
  pergunta 14 respondida em parte.

**Correção desta entrada, na seção dos piores casos:** escrevi que as duas
observações (o `fiel` com a regra de um erro-padrão e o iPLS comparado ao
espectro inteiro) "podem virar perguntas à orientação". Pela regra de
piloto, elas vieram das `seed_split` 0–29 e **não podem** mudar o
protocolo. Ficam como observação do piloto. Se algum dia um desses ajustes
entrar, terá de ser por um motivo de desenho, declarado antes da grade, e
não por esses números.

**O teste de threads, à luz da resposta:** ela recomenda uma thread por
processo, com o paralelismo só entre partições, para os tempos serem
comparáveis entre braços. O teste de hoje usou 4 threads por processo; os
números ficaram iguais, mas os tempos medidos assim também disputam CPU.
A configuração do script ainda não mudou.

**Falta, da lista dela:** declarar a grade de `c` e o valor do TOST por
conjunto; implementar os braços da porta e refazer a varredura sob o
protocolo; a checagem de seleção do BLAS, se formos por esse caminho;
versionar os scripts dela; e os ADRs do VIP, do GA-PLS e do CARS quando o
CARS fechar. Depois, mandar o protocolo para congelamento.

**A grade de `c` (12/11, depois da resposta).** Declarei no PROTOCOLO a
grade da orientação, {1; 0,5; 0,3; 0,17; 0,10; 0,054; 0,026; 0}, igual em
todo conjunto, mais um `c` do TOST por conjunto: o maior deslocamento da
porta em `c` = 1, com a porta isenta e sob o nosso protocolo (mediana das
`seed_split` 0–29), dividido pela distância inicial entre os dois primeiros
logits. Esse valor usa só o deslocamento, nunca o desempenho no teste, e
vai para o protocolo antes de rodar a varredura. O `c` do Gasoline pela
conta dela (0,04 a 0,05) cai fora da grade, por isso a regra acrescenta o
valor medido. Também deixei escrito que o `c` = 0 não é o B3: o KL continua
ancorado no prior. Para medir o `c` do TOST, os braços da porta precisam
existir no nosso código.

### Os scripts da orientação versionados

Com a autorização de hoje, os quatro scripts dela foram para
`scripts/orientacao/`: `verify_plaincnn.py` (29/10), `verify_wd_on_gate.py`
(30/10), `verify_tecator_replicates.py` (09/11) e `verify_b5_logit_scale.py`
(12/11). As condições dela:
- **Nomes e conteúdo originais:** copiados do export da conversa, com o
  SHA-256 de cada cópia igual ao do arquivo recebido.
- **Byte a byte também no git:** os arquivos vieram com quebra de linha do
  Windows, e o `* text=auto` do `.gitattributes` converteria no commit,
  mudando o hash. Acrescentei `scripts/orientacao/*.py -text`.
- **Data, origem e ambiente:** no `scripts/orientacao/LEIA-ME.md`, com o
  hash de cada um. Onde as versões dos pacotes não foram anotadas no dia
  (o `verify_tecator_replicates.py`, rodado em 10/11), o LEIA-ME diz isso.
  O `verify_b5_logit_scale.py` ainda não rodou aqui.

**Correção de hoje:** quando listei os scripts, pus o
`verificar_varredura_treino.py` entre os dela. Não é: ele e o
`verificar_pipeline_tecator.py` são meus, enviados a ela em 01/10, e
aparecem no export por isso. Continuam em `scripts/`.

**O teste de argumento nomeado** (`tests/test_named_arguments.py`) varre
`scripts/` e reprovou três chamadas posicionais nos scripts dela, uma delas
a do erro de 29/10, que o `verify_plaincnn.py` reproduz de propósito. Como
os originais não podem mudar, o teste passou a pular `scripts/orientacao/`,
com o motivo no código. A regra continua valendo para o código deste
trabalho. Suíte: 174 passaram, 1 pulado.

**Em aberto:** o relatório 3 ainda cita o `verify_plaincnn.py` como "não
versionado aqui". Não mexi no relatório.

### Uma thread por processo no script de rodar

Como a orientação pediu, `scripts/rodar_bracos_30_particoes.py` passou a
fixar uma thread por processo (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` e
`MKL_NUM_THREADS` = 1) antes de carregar o numpy, com o paralelismo só
entre partições. Conferido com a própria função do script, sem gravar no
CSV oficial:
- os processos filhos rodam com uma thread (OpenBLAS e OpenMP);
- Gasoline, `seed_split` 0 a 3, os seis braços: 24 de 24 iguais ao CSV
  (R², RMSEP, RMSECV, bandas, componentes e ajustes);
- Mango, `seed_split` 0 a 3, PLS, VIP, GA-PLS e CARS `fiel`, 4 processos:
  16 de 16 iguais, em 7,5 min. Com 4 threads o mesmo teste levou 9,5 min,
  e na rodada original os mesmos braços somavam 7.884 s; agora somam
  1.744 s.

Uma thread por processo saiu mais rápida que quatro. Os tempos por braço
também ficaram estáveis entre partições (o PLS de 75 a 77 s, o GA-PLS de 145
a 150 s), o que é o que se quer de um tempo que é resultado. O iPLS e o
CARS `protocolo` não entraram neste teste.

### A busca de uma referência publicada para o iPLS (feita em 10/11)

Registro atrasado: a busca foi em 10/11, e eu tinha deixado para depois.
Procurei um RMSEP publicado de iPLS no Tecator ou no Gasoline, para o
portão do Estágio 2 (pergunta 11). Não achei:
- **O artigo do iMWPLS** (*Chemom. Intell. Lab. Syst.*, 2023, DOI
  10.1016/j.chemolab.2023.104976) era o candidato mais próximo. O link do
  DOI e o da CAPES chegam à página, mas o PDF não estava disponível. Uma
  fonte secundária indica que ele usa outros conjuntos (milho/amido,
  comprimidos e solo), não o Tecator nem o Gasoline; não confirmei no
  próprio artigo.
- **Um pacote de iPLS baixado do site da MathWorks** trazia só os dados de
  milho. Foi apagado depois de conferido, sem entrar no projeto.

A pergunta 11 continua de pé para o iPLS. Para o CARS, o Gasoline já tem
referência (Zhong et al., 2023, ADR 016); o Tecator continua sem RMSEP
publicado de CARS.

**Relatórios:** os relatórios 3 e 3b diziam que o `verify_plaincnn.py` e o
`verify_wd_on_gate.py` não estavam versionados. Acrescentei nos dois uma
atualização de 12/11, sem apagar a frase original, apontando para
`scripts/orientacao/`.

### Revisão dos ADRs 014, 015 e 016 para mandar à orientação

Reli os três inteiros. O 014 (VIP) e o 015 (GA-PLS) estão prontos; no 014
só corrigi a quebra de uma linha. O 016 (CARS) precisava de atualização:
- **O `protocolo` contra o `fiel`, nas 30 partições (piloto):** no
  Gasoline o `protocolo` fica acima (+0,0059, não abaixo em 24 de 30,
  p < 0,001); no Tecator não há diferença (−0,0011, 13 de 30, p = 0,441);
  no Mango fica abaixo (−0,0020, não abaixo em só 7 de 30, p = 0,001). A
  frase de 10/11, de que não havia indício de as adaptações enfraquecerem
  o método, valia para o Tecator e o Gasoline. Com o Mango deixa de valer:
  lá elas custam pouco, mas de forma consistente. Registrado no ADR como
  item 4 de "Em aberto", para a orientação. Pela regra de piloto, nada
  muda no braço.
- **O item 1 de "Em aberto"** (componentes pelo menor RMSECV, como no
  artigo, ou pela regra de um erro-padrão) ganhou uma nota: a observação
  do piloto sobre os componentes do `fiel` não entra nessa decisão.
- **O uso previsto dos dois modos** passou a citar as 30 partições.

### Quantos processos, com uma thread cada

Como a orientação pediu ("se o custo por ajuste cair, remeça o perfil de
paralelismo"), comparei 8 e 4 processos com uma thread cada: Mango,
`seed_split` 0 a 7, PLS, VIP, GA-PLS e CARS `fiel`, pela função do script,
sem gravar no CSV oficial.

| processos | tempo total | PLS | VIP | GA-PLS | CARS `fiel` | pico de memória |
|---|---|---|---|---|---|---|
| 8 | 15,6 min | 175 s | 191 s | 254 s | 301 s | ~4,5 GB |
| 4 | 14,6 min | 78 s | 89 s | 145 s | 121 s | ~2,8 GB |

Os 32 resultados ficaram iguais ao CSV nas duas configurações. Com 8
processos cada braço levou cerca do dobro do tempo, e o total não caiu: a
máquina tem 16 threads, mas não 16 núcleos completos, e os processos passam
a disputar memória e núcleo. **Fica em 4 processos**, como a orientação
tinha dito. Com 8, além de não ganhar, o tempo de cada braço volta a ser
medido com a CPU disputada. Memória não é limite: o pico ficou bem abaixo
dos 16 GB.

### O desenho dos braços neurais (ADR 017, proposto)

Comecei o Estágio 3 pelo desenho, antes de código. Li o modelo leve, o
`train_light.py`, o cálculo do prior e o pré-processamento do código do
artigo, sem alterar nada, e escrevi o ADR 017 como proposta. Três achados
no código que pesam no desenho:
- o `train_light.py` avalia os pesos da última época, 30 épocas depois do
  melhor ponto, e não os da melhor;
- sem prior, a porta começa em `randn × 0,01`, sorteada antes da `fc1`:
  um B3 assim teria a `fc1` diferente da do B4 com a mesma semente, contra
  a regra do pipeline de regressor byte a byte igual;
- a referência do KL é o prior com `clip`, não normalizado.

Propostas principais: construir o modelo do mesmo jeito em todo braço e
escrever a porta depois; B3 no uniforme exato; parada na primeira fold
interna, com o prior calculado só nas linhas que ajustam a rede (resposta
proposta à pergunta 7); pesos da melhor época; uma thread no torch.

Antes de implementar, cinco pontos ficam para decidir, três deles antes da
F2: vendorizar o arquivo do artigo (a cópia não tem licença), melhor ou
última época, e a definição exata do `c` do TOST, porque `g` muda com a
partição.

Decidi dois dos pontos em aberto do ADR 017, a confirmar com a orientação:
os braços de rede ficam com os pesos da **melhor época** no conjunto de
parada, e o `c` do TOST é a **mediana de `d_s / g_s`**, calculada partição a
partição nas `seed_split` 0–29. O PROTOCOLO ganhou essa forma, com a nota de
que foi fixada antes de medir. A vendorização do arquivo do artigo continua
dependendo dela.

### Os braços neurais implementados (F2)

Segui pela reimplementação do modelo, sem copiar o arquivo do artigo, que
não tem licença. `src/tcc/arms/gate.py` tem os sete braços, e
`tests/test_gate.py`, 18 testes, entre eles a equivalência bit a bit com o
original (parâmetros, KL, saída e dez passos de treino), o regressor igual
nos sete braços e o prior que não vê a fold de parada. Oito mutações, todas
pegas. O torch entrou no `requirements.txt`, onde faltava. Detalhes no ADR
017, seção "Implementação".

Dois tropeços meus no caminho, nenhum no braço: o deslocamento da porta
congelada saía 1,8e-7, porque eu comparava o θ inicial em float64 com o da
rede em float32 (agora o θ inicial é lido da rede); e a comparação de
hiperparâmetros falhava em `nan == nan`.

Ponta a ponta no Tecator, `seed_split` 0, para conferir o encanamento: no
B4-limpo, `g` = 11,96 e `d` = 0,344, perto dos ~11,6 e ~0,30 da orientação;
no B4-fiel, com L2 na porta, `d` = 0,981, inflado pelo encolhimento, como
em 04/11. Uma partição, piloto.

**Próximo (F3):** medir `d_s / g_s` no B4-limpo nas `seed_split` 0–29 dos
quatro conjuntos e escrever o `c` do TOST no PROTOCOLO, antes da varredura.

### O `c` do TOST medido (F3)

`scripts/medir_c_tost.py`, no B4-limpo, `seed_split` 0–29, sem gravar nem
olhar o teste. Levou poucos minutos nos quatro conjuntos.

| conjunto | `d` mediano | `g` mediano | `c_TOST` | o topo trocou |
|---|---|---|---|---|
| Tecator | 0,351 | 11,67 | 0,0306 | 0 de 30 |
| Gasoline | 0,462 | 16,01 | 0,0289 | 0 de 30 |
| Mango | 0,486 | 11,50 | 0,0417 | 0 de 30 |
| bioprocess | 1,603 | 14,15 | 0,1140 | 0 de 30 |

- **Tecator:** perto do 0,026 da orientação; o deslocamento é quase o
  dela (0,35 contra ~0,30).
- **Gasoline:** menor que os 0,04 a 0,05 dela. O deslocamento é parecido,
  mas a distância inicial do topo é maior aqui (16,0 contra 12,2): ela
  usou a partição fixa do artigo, sem SNV, e o nosso prior vem só das
  linhas que ajustam a rede. É o motivo de o protocolo usar o valor medido
  sob ele.
- **Nenhum valor coincide com a grade,** então cada conjunto roda a grade
  mais o seu `c_TOST`. Escritos no PROTOCOLO antes da varredura.
- **A banda do topo não trocou em nenhuma das 120 partições.**

**Achado no Mango:** em 7 de 30 partições a melhor época no conjunto de
parada foi cedo (1, 1, 2, 10, 14, 16 e 18), e nelas a porta quase não
treinou (`d_s / g_s` de 0,0008 a 0,0138). A mediana absorve, e não mudei a
regra depois de medir. Mas a receita do artigo, feita para 172 amostras,
às vezes corta o treino na primeira época num conjunto com milhares. Vai à
orientação como questão de desenho.

**Próximo (F4):** a varredura de `c` sob o protocolo, piloto.

### A varredura de `c` sob o protocolo (F4, piloto)

`scripts/varrer_c.py` (`results/varredura_c.csv`): em cada conjunto,
`seed_split` 0–29, `seed_algo` 0, B2'(c) e B5(c) em cada `c` da grade mais
o `c_TOST`, e o B3. 2.280 treinos, 30 min com quatro processos de uma
thread. Antes de rodar, o braço passou a registrar quantas das 10 bandas
iniciais do topo seguem no top-10 final, a medida "top10 kept" da
orientação (os 18 testes continuam passando). **Tudo piloto.**

**O deslocamento não depende de `c`,** como a orientação mediu: o `d`
mediano fica entre 0,33 e 0,40 no Tecator, 0,42 e 0,47 no Gasoline, 0,46 e
0,50 no Mango e 1,31 e 1,60 no bioprocess, em toda a grade.

**A banda do topo** (partições em que trocou, de 30; em `c` = 0 a porta
começa uniforme e a "troca" não tem sentido):

| `c` | Tecator | Gasoline | Mango | bioprocess |
|---|---|---|---|---|
| 1 a 0,10 | 0 | 0 | 0 | 0 |
| `c_TOST` | 0 | 1 | 2 | 0 |
| 0,054 | 0 | 0 | 0 | 12 |
| 0,026 | 7 | 2 | 18 | 30 |

No `c_TOST`, em que `g·c` fica na ordem de `d`, o topo quase não troca, como
a orientação viu. **Diferente da varredura dela:** um pouco abaixo do
`c_TOST`, quando a distância do topo fica menor que o deslocamento, o topo
passa a trocar (7 de 30 no Tecator em 0,026, onde ela viu 0 de 10; 18 de 30
no Mango; 12 e 30 de 30 no bioprocess). Sob este protocolo, o topo é
móvel, mas só com a massa da porta já quase uniforme.

**O Δ = R²(B5(c)) − R²(B2'(c))** fica perto de zero em todo `c`, no
Tecator, no Gasoline e no bioprocess:
- Tecator: mediana de −0,0002 a +0,0006, nenhum p abaixo de 0,1;
- Gasoline: de +0,0001 a +0,0014, com p < 0,05 em quatro dos nove `c`
  (1, 0,17, 0,10 e o `c_TOST`, onde é +0,0014, 24 de 30, p = 0,003): um
  ganho pequeno e consistente de treinar a porta;
- bioprocess: de −0,0012 a +0,0033, p < 0,05 só em 0,17.

São nove testes por conjunto, de piloto, sem correção de multiplicidade.

**O Mango falha.** Os 570 treinos de rede no Mango deram R² de teste
abaixo de 0,7: mediana em torno de 0,5, contra 0,86 do PLS completo. Em
114 deles a melhor época no conjunto de parada foi até a 20, e o R²
mediano desses é 0,002: a rede quase não treinou. O Δ do Mango vai de −0,59
a +0,62 e não significa nada. É o mesmo sinal que apareceu na F3 (7 de 30
partições com parada cedo), agora visto também no teste. A receita do
artigo (lr 0,01, lote único, 16 unidades, dropout 0,5, até 200 épocas,
paciência 30) foi feita para 172 amostras e não serve ao Mango como está.
Consequência direta: **o `c_TOST` do Mango (0,0417) foi medido num treino
que falha** e não deve ser usado antes de a orientação decidir o que fazer
com a receita no Mango. Não mudei nada: é decisão de desenho, e o Mango é
justamente um dos dois conjuntos com poder de distinguir os braços.

### Por que a rede falha no Mango (diagnóstico só no treino)

`scripts/diagnosticar_rede_mango.py`: a partição e as folds do
`evaluate()`, mas só as linhas que ajustam a rede e a fold de parada; o
teste nem é separado. RMSE em y padronizado (1 = prever a média). Referência:
o PLS completo ajustado nas mesmas linhas, medido na mesma fold de parada.
Variações no B4-limpo, uma de cada vez. Mango `seed_split` 0 a 2, Tecator 0
como controle.

| | Tecator 0 | Mango 0 | Mango 1 | Mango 2 |
|---|---|---|---|---|
| PLS completo | 0,155 | 0,380 | 0,363 | 0,372 |
| receita do artigo | 0,125 (ép. 157) | 0,855 (ép. 91) | 0,686 (ép. 122) | 1,016 (ép. 8) |
| B1, sem porta | 0,133 (ép. 80) | 0,728 (ép. 198) | 0,671 (ép. 195) | 0,725 (ép. 199) |
| sem dropout | 0,147 | 0,783 | 0,734 | 0,678 |
| até 2.000 épocas | 0,106 (ép. 1.222) | 0,377 (ép. 1.459) | 0,352 (ép. 1.813) | 0,355 (ép. 1.708) |

O que isso mostra:
- **É falta de ajuste, não excesso:** no Mango o erro de treino fica perto
  de 1 nas primeiras 50 épocas e acompanha o da parada. A rede não aprende
  nem o treino.
- **200 passos em lote único não bastam no Mango:** o B1, sem porta, ainda
  está melhorando na época 195 a 199 quando o orçamento acaba.
- **Com a porta, o começo é um platô:** a porta multiplica cada banda por um
  peso pequeno, e o erro fica em ~1 por dezenas de épocas. A paciência de 30
  acaba no platô, e a parada corta o treino (época 8 na `seed_split` 2).
- **O dropout não é a causa:** sem ele, o quadro é o mesmo.
- **Com até 2.000 épocas a rede chega ao nível do PLS** (0,35 a 0,38), mas
  o treino tem saltos: o erro vai a 6,7 e 9,3 em algumas épocas antes de
  voltar. A taxa de 0,01 em lote único fica instável quando o treino é
  longo.

No Tecator, com 128 linhas de ajuste, a receita funciona; no Mango, com
cerca de 7.000 e um alvo que o PLS só resolve com uns 30 componentes, não.
Isso é diagnóstico, não escolha: nenhuma receita foi adotada. A correção é
decisão de desenho, para os sete braços ao mesmo tempo, escolhida pela
validação interna e declarada antes da grade (ADR 017, item 7).

### O B4 contra o artigo (critério 2 do Estágio 3)

`scripts/reproduzir_b4_artigo.py`: a reimplementação treinada no protocolo
do próprio artigo (dados do repositório dele, 172/43 com `random_state=42`,
prior no treino inteiro, L2 em todos os parâmetros, paciência olhando o
teste, última época), lado a lado com o `BandSelectNetLight` original, 10
sementes por coluna. Não passa pelo `evaluate()`, porque o protocolo não
deixa um braço ver o teste e o artigo deixa.

Para reproduzir semente a semente, a rede ganhou `draw_gate=False`: o
original construído com prior não sorteia a porta, e a `fc1` nasce de outro
ponto da sequência aleatória. Os braços continuam sorteando. Teste novo
confere a construção contra o original (19 testes no braço).

| | água (o que foi publicado) | gordura |
|---|---|---|
| idêntico ao original, por semente | 10 de 10 | 10 de 10 |
| uma thread | 0,916 [0,89; 0,95] | 0,932 [0,87; 0,97] |
| threads padrão (8) | 0,922 [0,80; 0,96] | 0,922 [0,84; 0,94] |
| relatório 3 (código do artigo) | 0,922 [0,80; 0,96] | 0,922 [0,84; 0,94] |
| Tabela 1, "Ours (ANOVA)" | 0,941 | — |

- **O B4 reproduz o artigo:** R² idêntico ao do código original em todas as
  sementes, e o 0,941 publicado cai na faixa entre sementes, nas duas
  configurações de thread. O critério 2 do pipeline está cumprido.
- **O número de threads muda o resultado do treino de rede:** com 8
  threads sai exatamente o relatório 3; com uma, outra mediana. A soma em
  ponto flutuante muda de ordem, e o treino amplifica a diferença. É mais um
  motivo para o protocolo fixar uma thread, e para declarar a contagem de
  threads junto com as versões dos pacotes, como a orientação pediu.

### Quanto o prior muda entre partições (pendência da H5)

O PROTOCOLO deixava pendente, na reinterpretação da H5, medir o quanto o
prior varia de uma partição para outra. `scripts/medir_variacao_prior.py`:
o prior ANOVA do braço, nas linhas de ajuste da rede de cada `seed_split`
0–29, sem treinar nada e sem olhar o teste.

| conjunto | p | banda do topo | Jaccard do top-10 entre pares | acaso | correlação do prior entre pares |
|---|---|---|---|---|---|
| Tecator | 100 | 13 em 14 de 30, 40 em 11, 14 em 3, 12 em 2 | 0,67 [0,25; 1,00] | 0,055 | 0,985 [0,899; 1,000] |
| Gasoline | 401 | 225 em 30 de 30 | 0,82 [0,54; 1,00] | 0,013 | 0,954 [0,692; 0,995] |
| Mango | 281 | 66 em 21 de 30, 65 em 9 | 0,82 [0,67; 1,00] | 0,019 | 0,989 [0,895; 0,999] |
| bioprocess | 1.870 | 346 em 30 de 30 | 1,00 [1,00; 1,00] | 0,003 | 0,996 [0,983; 0,999] |

- **O prior quase não muda entre partições.** O Jaccard do top-10 fica
  de 12 a mais de 300 vezes o do acaso, e a correlação mediana passa de 0,95 em
  todo conjunto. No bioprocess o top-10 é o mesmo nas 30 partições.
- **O Tecator é o único em que o topo alterna,** e entre regiões distantes:
  a banda 13 (com 12 e 14 vizinhas) ou a banda 40.
- **Consequência para a H5:** a porta parte de quase o mesmo lugar em toda
  partição, e na varredura ela quase não sai dele (o topo não troca no
  `c_TOST` nem acima). Um Jaccard alto da porta entre partições, então, já
  vem em boa parte do prior. Sugestão para levar à orientação: reportar a
  H5 com o Jaccard do próprio prior ao lado, como linha de base: só a
  estabilidade da porta acima da do prior conta a favor dela. Não mudei
  nada no protocolo.

### A resposta à orientação, enviada (12/11)

Mandei três mensagens, com os ADRs 009, 012, 013, 014, 015, 016 e 017 e o
`PROTOCOLO.md` em anexo, e os resultados por link fixado em `83856b7`:
1. o que ela pediu em 12/11, item por item (piloto, δ, ADRs 009 e 013,
   grade e `c_TOST`, BLAS, ADRs dos braços clássicos, scripts versionados);
2. os braços neurais (ADR 017), com a reprodução do B4 contra o artigo;
3. a varredura de `c`, a receita de treino que falha no Mango, a variação
   do prior entre partições, o CARS no Mango e o Gasoline e o Mango nas 30
   partições.

Ficaram perguntados:
- vendorizar o arquivo do artigo ou ficar com a reimplementação;
- melhor época em vez da última;
- o `c_TOST` como mediana de `d_s / g_s`;
- uma fold de parada sem reajuste, e `n_fits` = 1;
- a receita de treino no Mango (proposta: candidatos declarados antes,
  escolhidos pela fold de parada nas `seed_split` 0–29).

O protocolo vai para congelamento depois da receita do Mango.

## 2026-11-13

### A camada de seleção (Estágio 4, ADR 018 proposto)

Sem resposta da orientação ainda, segui pelo que não depende dela: o
Estágio 4 do pipeline. `src/tcc/selection.py`:
- o `evaluate()` passa a gravar em `Result.selection` a seleção explícita
  dos braços que selecionam (iPLS, VIP, GA-PLS, CARS); antes ficava
  `None`. Nenhum número muda;
- `to_selection(result, k)`, pela regra do pipeline: quem tem escore por
  banda (VIP e portas) dá as `k` de maior escore, com empate decidido pela
  banda de menor índice; quem só tem seleção explícita (iPLS, GA-PLS e
  CARS) dá o próprio conjunto; PLS completo e MLP sem porta ficam de fora;
- `paired_k`, a média de bandas retidas por iPLS, VIP, GA-PLS e CARS
  `protocolo` (o `fiel` fica de fora, porque é o portão contra o artigo);
- `k_grid`, a faixa de sensibilidade de 0,5 a 1,5 vez o `k`.

20 testes e sete mutações, todas pegas. Suíte inteira: 213 passaram, 1
pulado.

Ficam para a orientação: de onde sai o `k` (proposta: das execuções
clássicas da grade, e não do piloto, para nenhum parâmetro do protocolo
depender de números de piloto), média de todas as execuções ou das
medianas por braço, a ressalva de que os tamanhos explícitos não são `k`,
e os fatores da faixa.

### As métricas (Estágio 6, ADR 019 proposto)

`src/tcc/metrics.py`, funções puras sobre resultados gravados: desempenho
(R², RMSE e RMSEP); Jaccard e Jaccard médio par a par; reprodutibilidade
nos dois eixos de semente, passando pela camada de seleção, com a semente
do outro eixo fixa; o Jaccard esperado pelo acaso, exato, pela interseção
hipergeométrica; a fração de bandas em janelas químicas; e o custo pela
mediana de `n_fits` e `wall_time`.

14 testes, todos com entrada sintética de resposta conhecida, como o
pipeline exige. Errei uma conta de cabeça num teste (o Jaccard de {2,3,4} e
{4,5,6} é 1/5, não 1/4); a função estava certa. Oito mutações: sete pegas
de primeira; a de trocar a mediana do custo pela média escapou, porque os
dados do teste tinham média igual à mediana, e passou a ser pega com dados
assimétricos. Suíte inteira: 227 passaram, 1 pulado.

Ficam em aberto: a tabela de janelas químicas com as fontes (é leitura,
nenhuma janela escolhida), reportar sempre o Jaccard do acaso ao lado, a
linha de base do prior para a H5 e como agregar quando a semente fixa tem
vários valores.

### Conferência das métricas e da seleção

Para não ficar só nos testes sintéticos:

**Contra bibliotecas independentes** (testes permanentes em
`tests/test_metrics.py`, agora 16): o Jaccard bate com o `jaccard_score` do
scikit-learn em 500 pares sorteados, e o Jaccard do acaso bate com a
hipergeométrica do scipy em quatro casos, inclusive tamanhos do Mango e do
Gasoline.

**Em dados reais** (`scripts/conferir_metricas_tecator.py`; Tecator,
`seed_split` 0–9 com `seed_algo` 0, e `seed_split` 0 com `seed_algo` 0–4
nos braços estocásticos; 106 resultados; piloto, só para ver se os números
fazem sentido):
- **desempenho:** a métrica recalcula o R² e o RMSEP de cada `Result` com
  diferença zero nos 106;
- **k pareado** desta amostra: 14 (iPLS 10 a 28 bandas, VIP 14 a 21, GA-PLS
  9 a 18, CARS 3 a 16);

| braço | Jaccard entre partições | acaso | Jaccard entre sementes do algoritmo |
|---|---|---|---|
| iPLS | 0,353 | 0,102 | — |
| VIP | 0,837 | 0,078 | — |
| GA-PLS | 0,193 | 0,077 | 0,097 |
| CARS | 0,227 | 0,033 | 0,165 |
| B2 (porta congelada) | 0,835 | 0,078 | — |
| B3 (porta uniforme) | 0,630 | 0,078 | 0,394 |
| B4-limpo | 0,867 | 0,078 | 1,000 |
| prior, top-k | 0,835 | 0,078 | — |

As métricas se comportam como deveriam:
- **o B2 dá exatamente o Jaccard do prior** (0,835 nos dois): a porta
  congelada é uma função monótona do prior e tem o mesmo top-k. É a
  conferência mais forte de que a seleção e o Jaccard estão encadeados
  certo;
- **o B4 fica pouco acima do prior** (0,867 contra 0,835), e entre sementes
  do algoritmo na mesma partição dá 1,000: a porta quase não sai do prior,
  como na varredura de `c`. É o ponto que sugerimos à orientação para a H5;
- **o B3, partindo do uniforme, chega a 0,630** entre partições, bem acima
  do acaso;
- **GA-PLS e CARS, estocásticos, ficam baixos** nos dois eixos; o GA-PLS
  entre sementes do algoritmo fica perto do acaso (0,097 contra 0,077);
- os braços sem seleção ficam de fora, e os determinísticos não aparecem
  no eixo do algoritmo, porque só rodaram nele os estocásticos.

### Decomposição e equivalência (Estágio 7, ADR 020 proposto)

`src/tcc/decomposition.py`: os termos Δ por (conjunto, `seed_split`), com o
B4-limpo; a identidade aditiva; diferenças pareadas entre braços
quaisquer; o TOST de teste t, com o intervalo de 1 − 2α; Holm, Friedman e o
pós-teste de Wilcoxon com Holm. Uma partição sem algum dos cinco braços sai
de todos os termos, e célula repetida (mais de um `seed_algo`) é erro até a
pergunta 8 ser decidida.

Instalei o `statsmodels` 0.15.0 no `~/venv-tcc` para conferir o TOST e o
Holm contra uma implementação independente: os dois dão o mesmo resultado
que o `ttost_paired` e o `multipletests`. Entrou no `requirements.txt`,
com as três dependências que trouxe; na primeira tentativa minha
reordenação mexeu em três linhas do jupyter, e refiz inserindo só as
novas.

12 testes, oito mutações, todas pegas. Suíte inteira: 241 passaram, 1
pulado.

Ficam para a orientação: em que métrica vai o δ (o protocolo o declara
pelo RMSEP, e a decomposição do pipeline é em R²), a pergunta 8, o TOST de
teste t, os blocos do Friedman (com 4 conjuntos, o menor p de um Wilcoxon
pareado é 0,125 e nenhum pós-teste passaria por Holm) e o α.

### Conferência da decomposição e do TOST

**Contra o R base**, outra linguagem e outra implementação, sem pacote
novo (quatro testes permanentes em `tests/test_decomposition.py`, agora
16): o TOST bate com dois `t.test` unilaterais, inclusive o intervalo de
90%; o Holm, com o `p.adjust`; o Friedman, com o `friedman.test`, até com
12 braços; e o Wilcoxon do pós-teste, com o `wilcox.test` pareado.

**Em dados reais** (`scripts/conferir_decomposicao_tecator.py`; Tecator,
`seed_split` 0–9, os cinco braços; piloto, com um δ de 0,01 em R² **só
ilustrativo**, que não é o do protocolo):
- as 10 partições completas, e a identidade aditiva fecha com diferença
  zero;

| termo | mediana | faixa | IC90 | TOST, δ ilustrativo |
|---|---|---|---|---|
| não-linearidade (B1 − A1) | +0,0013 | −0,024 a +0,023 | −0,010 a +0,009 | não equivalente (p 0,057) |
| ponderação (B2 − B1) | +0,0075 | −0,011 a +0,029 | −0,000 a +0,016 | não equivalente |
| aprendizado (B4 − B2) | +0,0001 | −0,023 a +0,001 | −0,006 a +0,002 | equivalente (p 0,004) |
| prior (B4 − B3) | +0,0025 | −0,017 a +0,008 | −0,005 a +0,005 | equivalente (p 0,003) |
| total (B4 − A1) | +0,0066 | −0,018 a +0,032 | −0,003 a +0,013 | não equivalente |

- o Friedman com as 10 partições como blocos não acha diferença entre os
  cinco braços (p = 0,55), e nenhum par passa por Holm.

Os números são coerentes com o que já se sabia: o aprendizado da porta
perto de zero, como na varredura de `c`; a ponderação pelo prior com um
ganho pequeno; e o Tecator sem resolução para separar braços, como a
orientação apontou no δ. Nada disso é resultado.

### O executor da grade (Estágio 5, ADR 021 proposto)

`src/tcc/grid.py`: a grade como configuração (conjuntos, braços, partições,
e o eixo `seed_algo` só para os estocásticos), um arquivo JSON por execução
com o resultado inteiro e a proveniência (commit, versões, processador,
threads), retomada pulando o que já existe, falha gravada sem derrubar a
grade, e o detector de réplicas idênticas com a exceção dos braços
determinísticos. Uma thread por processo.

12 testes, inclusive o critério de aceitação do pipeline: rodar a mesma
grade do zero em outra pasta dá os mesmos hashes. Nove mutações; uma
escapou na primeira rodada (perder a seleção na leitura), porque a grade
de teste não tinha braço com seleção explícita, e o VIP entrou nela. O teste
de argumento nomeado do projeto pegou duas chamadas posicionais minhas.
Suíte inteira: 257 passaram, 1 pulado.

Dois tropeços de ambiente: minhas edições pelo Python do Windows deixaram
três arquivos com quebra de linha CRLF (`grid.py`, `selection.py` e
`test_selection.py`), que o git normaliza no commit sem mudança de
conteúdo; voltei os três para LF. E um script de mutação escrito por
heredoc do Git Bash não achava um padrão, pelo CRLF; refiz.

Com os Estágios 4 a 7 prontos, o que falta para a grade final são as
decisões da orientação e o congelamento do protocolo.

### Conferência do executor contra o que já foi medido

`scripts/conferir_executor.py`, Tecator, `seed_split` 0–29, piloto, em
três etapas:

1. **Grade:** 840 execuções pelo executor (os seis braços clássicos e os 22
   braços de rede da varredura de `c`), 8,9 min com quatro processos.
   Comparadas com o que outros scripts já tinham medido:
   - os 180 resultados clássicos contra `bracos_tecator_30_particoes.csv`
     (R², RMSEP, bandas, componentes e ajustes): **0 campos diferentes**;
   - as 570 execuções de rede contra `varredura_c.csv` (R², RMSEP,
     deslocamento da porta e melhor época): **0 campos diferentes**.
2. **Interromper:** a grade de rede (660 execuções) foi morta com SIGKILL,
   no meio, com 220 gravadas: nenhum arquivo corrompido e nenhum
   temporário sobrando. Retomada, rodou só as 440 que faltavam, e as 660
   ficaram idênticas, pelo hash, às da grade sem interrupção.
3. **Cadeia:** os resultados lidos de volta, passados pelas métricas e pela
   decomposição, dão os mesmos números tirados por fora do executor: `k`
   pareado 14; Jaccard do VIP 0,837, do iPLS 0,353, do GA-PLS 0,193, do
   CARS 0,227, do B2 0,835, do B3 0,630 e do B4 0,867; identidade aditiva
   0; medianas dos termos +0,0013, +0,0075, +0,0001 e +0,0025.

### A tabela de janelas químicas (começo, rascunho)

`docs/janelas_quimicas.md`, só com posição lida na fonte e a frase
conferida no texto:
- **Tecator, confirmado:** ElMasry e Nakauchi (2016), *Food Science &
  Nutrition*, acesso aberto, lido inteiro: gordura em 930 e 1040 nm
  (combinações de estiramento e deformação de CH2 e CH3), água em 970 nm
  (combinações de O–H). Um primeiro leitor automático só tinha o resumo da
  segunda metade do artigo; li a página inteira pelo navegador e confirmei
  as três frases.
- **Bioprocess, confirmado:** Dumouilla e Dussap (2021), *Bioengineered*,
  acesso aberto, Tabela 1 lida: as bandas Raman da glicose em solução, com
  a atribuição. Duas ressalvas da própria fonte registradas (850 e 918
  cm⁻¹ aparecem também na manose; o resumo contradiz a tabela sobre 974
  cm⁻¹).
- **Gasoline e Mango, sem fonte lida:** o Kelly et al. (1989), a
  referência da octanagem no NIR, e a revisão de Walsh et al. (2020), a da
  matéria seca de frutas, são pagos. O que apareceu de graça foram patentes
  e material de fabricante, com faixas que discordam entre si, e não
  entrou.

Em aberto: a largura das janelas (as fontes dão o pico, não a largura),
quais bandas contam (só o alvo ou também interferentes) e a leitura dos
dois artigos pagos pela CAPES.

**Revisão das fontes (pedido meu de conferir se eram as melhores):**
- **Tecator:** o ElMasry e Nakauchi (2016) é fonte secundária (cita
  Ozanich et al., 1992). As posições batem com outras fontes, mas a
  atribuição varia entre elas (combinação, harmônica de C–H, até "quarta
  harmônica" para 930 nm); a tabela registra posição e frase da fonte, sem
  afirmar a ordem da harmônica. A referência padrão seria o livro de
  Workman e Weyer, pago.
- **Bioprocess:** achei uma segunda fonte aberta e independente, Du et al.
  (2026), *Communications Chemistry*, com DFT e experimento, que concorda em
  1125, ~1060 e ~1020 cm⁻¹. É a parte mais sólida da tabela. A clássica,
  Mathlouthi e Vinh Luu (1980), é paga.
- **Mango:** achei uma fonte primária melhor que a revisão paga de 2020:
  Golic, Walsh e Lawson (2003), *Applied Spectroscopy*, com o resumo lido no
  PubMed: C–H de açúcares em 910 nm; O–H em 750, 840, 960 e 985 nm. É de
  soluções de açúcar, não de fruta, e não traz a banda de amido.
- **Gasoline:** continua dependendo do texto completo do Kelly et al.
  (1989).
- **Gasoline, resolvido:** baixei pela CAPES o Bohács, Ovádi e Salgó (1998),
  *Journal of Near Infrared Spectroscopy* 6:341–348, que usa a mesma faixa
  do conjunto (900–1700 nm, 401 pontos). Lido inteiro: C–H aromático em
  1144 nm (segunda harmônica) e 1674 nm (primeira), C–H de metila em 1190
  nm (segunda), combinação de C–H de metileno em 1395 nm. O PDF ficou em
  `docs/privado/`, fora do git. Com isso, os quatro conjuntos têm posições
  com fonte; o Mango, pelo resumo.
- **Gasoline, a ligação com a octanagem:** o Benavides et al. (2023),
  *Processes* 11:1437 (acesso aberto), é de infravermelho médio, então as
  bandas dele não servem; mas diz que isoparafinas rendem mais octanagem
  que n-alcanos e que a gasolina de octanagem maior tem mais aromáticos e
  isoparafinas multirramificadas. Juntar isso às bandas de aromático e de
  metila do Bohács et al. é leitura minha, registrada como tal. PDF em
  `docs/privado/`.
- **Mango, texto completo:** baixei o Golic, Walsh e Lawson (2003). O PDF é
  escaneado, então li pelas imagens das páginas. A Tabela I dá as
  atribuições de O–H e C–H em açúcares e água por harmônica (O–H em 970 e
  738 nm; C–H em 910 nm; CH2 em 930 nm). Isso também dá uma atribuição de
  referência para o Tecator (930 nm, 3ª harmônica do CH2; 970 nm, 2ª
  harmônica do O–H), diferente da do ElMasry ("combinations"); ficaram as
  duas. E o artigo dá às bandas de onda curta uma largura aproximada de 50
  nm, o primeiro número com fonte para a largura das janelas.
- **Mango, o amido:** a revisão de Walsh et al. (2020), *Postharvest
  Biology and Technology* 168:111246, diz que os espectros de amido e de
  açúcar em água são parecidos, e por isso os modelos de matéria seca são
  robustos à proporção entre eles: não há banda de amido separada. Confirma
  o C–H em 910 nm. Numera as harmônicas de O–H ao contrário da Tabela I do
  Golic (as posições batem); ficou o Golic, fonte primária. Traz também as
  bandas de pigmento (clorofila em 680 nm, carotenoides de 420 a 503 nm),
  que estão na faixa do Mango mas não são da matéria seca.
- **A referência padrão do NIR:** consegui o livro de Workman e Weyer
  (*Practical Guide to Interpretive Near-Infrared Spectroscopy*, CRC Press,
  2008). Na tabela do apêndice: 930 nm é 3ª harmônica do CH2 (p. 240) e
  1041 nm é combinação de estiramento e deformação do CH2 (p. 242). As duas
  fontes do Tecator estavam certas, cada uma numa banda: o Golic para a de
  930 nm e o ElMasry para a de 1040 nm (ele chamava as duas de combinação).
  O livro também confirma as bandas do Gasoline do Bohács (aromático em
  1142–1143 e 1680–1685 nm, metila em 1194–1195 nm, metileno em 1395 nm) e
  dá o pico da água líquida em 976 nm. Cópia em `docs/privado/`.

### A receita de treino configurável (para o Mango)

O braço neural passou a aceitar uma receita de treino (taxa, épocas,
paciência e lote), com a do artigo como padrão. Não escolhi nenhuma: é a
estrutura para, quando a orientação responder sobre o Mango, declarar os
candidatos e rodar a escolha pela fold de parada. O teste mais importante
confere que, com a receita padrão, os números são os mesmos gravados na
varredura de `c`. Uma mutação (trocar os mini-lotes por um passo só) escapou
na primeira rodada, porque o embaralhamento já mudava os números de
qualquer jeito; o braço passou a registrar quantos passos de otimização
deu, e o teste confere 4 por época com lotes de 16. Suíte: 267 passaram, 1
pulado. Detalhes no ADR 017.

**Conferência da receita** (`scripts/conferir_receita.py`): as 660
execuções de rede do Tecator com o código novo ficaram idênticas às de
antes da receita; e, no Mango, o braço com a receita "até 2.000 épocas"
refaz exatamente o laço à mão do diagnóstico (melhor época 1459, 1813 e
1708; RMSE na fold de parada igual até a décima casa).

### O checklist de reprodutibilidade e o README

`docs/checklist_reprodutibilidade.md`: os dez itens do checklist do
pipeline, cada um com onde está a prova. Sete feitos; dois em parte (a
validação dos braços clássicos contra valores publicados, que só o CARS e o
B4 têm, e o `k` pareado, cujo código existe mas a origem e a análise de
sensibilidade não); e um que falta, o protocolo congelado com o δ declarado.

O README estava desatualizado: o progresso ainda marcava os Estágios 2 a 7
como não feitos, e dizia que os quatro primeiros termos somam B4 − A1,
quando são os três primeiros (o Δ prior é contraste complementar, fora da
soma, como o pipeline diz). Atualizei o progresso, os braços (B4-fiel e
B4-limpo, B5 e B2'), a estrutura de pastas e as dependências, e acrescentei
como rodar, com as versões do R e dos pacotes conferidas no ambiente.

### As janelas químicas no código

`src/tcc/windows.py`: as bandas de `docs/janelas_quimicas.md`, cada uma com
a fonte, separadas por papel (alvo, água, pigmento, outras bandas da
glicose). A largura é parâmetro obrigatório, sem padrão, porque ainda não
foi decidida; por padrão só conta o alvo. 12 testes, entre eles um que
falha se as posições do alvo no código divergirem das do documento, e a
fração calculada no eixo real do Tecator. Seis mutações, todas pegas.

Dois tropeços meus: um teste errado na conta (a janela de 899 cm⁻¹ com meia
largura 10 começa em 889, não em 890), e o teste de argumento nomeado do
projeto pegou 25 chamadas `Band(...)` posicionais, que passaram a usar nome.

### Conferência das janelas contra as fontes

Os testes conferem o código contra o documento, mas não o documento contra
as fontes. Conferi cada banda no texto da fonte, procurando o número junto
da atribuição:
- **texto local** (Bohács, Walsh e o livro de Workman e Weyer): 17
  conferências. Na primeira rodada, duas foram falsos acertos (o "930" e o
  "1143" do livro caíram em tabelas de compostos, com a palavra-chave
  perto por acaso); com a busca presa às linhas da tabela de atribuições
  (posição, número de onda e grupo juntos), as 17 conferem;
- **acesso aberto, pelo navegador:** ElMasry e Nakauchi (930 e 1040 nm,
  metileno; 970 nm, O–H), as 11 bandas da glicose na coluna da D-glicose
  da Tabela 1 do Dumouilla e Dussap, com a atribuição, e as três do Du et
  al. (1125, 1040–1060 e 1022 cm⁻¹);
- **Golic et al.:** escaneado, conferido pela imagem da Tabela I (970 e
  738 nm, O–H; 840 nm, combinação de O–H; 910 nm, C–H; 930 nm, CH2).

Achado: as posições batem em todas, mas a **atribuição da banda de 1125
cm⁻¹ diverge** entre o Dumouilla e Dussap (δ(COH)) e o Du et al.
(estiramento C–C do anel de piranose). O código dizia só δ(COH) citando as
duas; agora registra as duas. A janela não muda.

### As bandas das fontes nos nossos espectros

Preocupação levantada hoje: as fontes mediram outras amostras e outros
instrumentos (açúcar em água contra manga inteira, glicose pura contra meio
de cultura), e as bandas se deslocam com a matriz. As janelas continuam
vindo das fontes, porque a plausibilidade química precisa de referência
externa, senão fica circular. Mas medi o deslocamento:
`scripts/conferir_janelas_espectro.py`, na segunda derivada do espectro
médio, só com X. Gasoline e Bioprocess: todas as bandas a até 4 nm e 6
cm⁻¹. Tecator: 930 → 932 e 970 → 962, mas a de 1040 nm não aparece na média
(é um pico das amostras de muita gordura). Mango: o açúcar de 910 aparece em
891 (−19), e a de 738 não aparece. Para a largura: ±10 não cobre o Mango;
±25 cobre tudo e coincide com o Golic. Tabela em `docs/janelas_quimicas.md`.

### As figuras (Estágio 8, ADR 022 proposto)

O Estágio 8 do pipeline pede sete figuras: a cascata da decomposição, os
intervalos contra a margem ±δ, desempenho × reprodutibilidade, o Jaccard
nos dois eixos de semente, as bandas sobre o espectro, o custo e a
decomposição por regime. As finais só saem da grade final, então fiz o
código: `src/tcc/figures.py`, uma função por figura, que recebe o que as
métricas e a decomposição já calcularam e só desenha.

Rodei com o piloto do Tecator (`scripts/figuras_piloto.py`, PNG em
`results/figuras_piloto/`, fora do git) só para olhar, com δ e janelas
ilustrativos. Olhar as figuras achou erros que nenhum teste pegaria, porque
não havia teste ainda para o que estava errado:
- na figura 3, os rótulos dos pontos da direita se sobrepunham; passaram
  para o lado esquerdo do ponto;
- na figura 4, o B2 (`mlp_weighted`) saía como "determinístico". Não é: a
  porta é fixa, mas a rede nasce de pesos sorteados. Rodado no eixo
  `seed_algo`, o Jaccard dele é 1,00 no piloto, que não é o mesmo que não
  ter barra;
- o traço do acaso aparecia nos braços sem barra;
- a figura de custo usava o `n_fits`, que não compara rede com clássico
  (ADR 017); passou para o tempo. E os traços menores da escala log
  continuavam lá, porque eu os desligava antes de ligar a escala log;
- na figura por regime, o título geral cobria o título do painel.

O mais sério veio depois: a cascata somava as **medianas** dos termos.
Mediana não é aditiva, então a barra do B4 (A1 + soma) não era o B4: 0,97088
na figura contra 0,97305 de mediana real. Com a média, as duas contas dão
0,97112, e a média é o que o TOST testa. A cascata e a figura por regime
passaram para a média.

25 testes com entrada sintética, que leem de volta o que foi desenhado
(bases e alturas das barras, faixa ±δ, ordem, cores, escala, rótulos), e 19
mutações, todas pegas. Suíte inteira: 304 passaram, 1 pulado.

Para a orientação: a métrica das figuras segue a do δ; vírgula decimal
também nos eixos; PDF vetorial para o manuscrito.

## 2026-11-14

### O Mango refeito de uma vez

O Mango nas 30 partições tinha rodado em três partes, de 10 a 12/11, com
os processos abrindo muitas threads cada. Rodei tudo de novo do zero, numa
vez só, com a configuração de produção (4 processos, 1 thread por
processo), no commit dcab80d: 4h35, das 03h31 às 08h07. O CSV antigo ficou
guardado como `results/bracos_mango_30_particoes_antes.csv`, fora do git,
para a comparação.

Resultado: as mesmas 180 linhas (30 partições × 6 braços), e **nenhuma
diferença** em R², RMSEP, RMSECV, número de bandas, número de componentes e
`n_ajustes`. Rodar em partes e com outro número de threads não mudou nada.

Só o tempo mudou, como esperado: o antigo foi medido com a CPU
superassinada. Mediana por partição, antes e agora: PLS 376 → 72 s; iPLS
1325 → 1077 s; VIP 345 → 68 s; GA-PLS 515 → 116 s; CARS 2769 → 513 s; CARS
fiel 664 → 125 s. O `wall_time` é resultado declarado, então fica o CSV
novo, medido como o protocolo manda. O iPLS quase não muda porque o R já
rodava com uma thread.

## 2026-11-16

### Quanto a grade final deve custar (estimativa)

Uma conta com os tempos já medidos, sem rodar nada novo, para planejar a
grade final e levar à orientação. É estimativa, não medida.

**Por partição, os braços clássicos em sequência** (mediana; Tecator,
Gasoline e Mango das 30 partições com 1 thread por processo):
- Tecator: 0,7 min;
- Gasoline: 1,1 min;
- Mango: 32,7 min, dos quais o iPLS leva 18 min e o CARS 8,5 min;
- Bioprocess: só a `seed_split` 0 foi medida, braço a braço. O iPLS levou
  9.059 s (28/10) e o GA-PLS 480 s; o PLS levou 275 s. O iPLS e o PLS
  rodaram com o Mango ao mesmo tempo, então podem estar inflados. O CARS e o VIP nunca foram medidos no
  bioprocess. Estimando pela proporção do Mango (o CARS custa 7 vezes o
  PLS, o CARS fiel 1,7 vez), a partição fica entre 2h40 (só o iPLS e o
  GA-PLS, que foram medidos) e umas 3h30.

**Os braços neurais pesam pouco:** pela varredura de `c`, um treino leva
0,2 s no Tecator e no Gasoline, 2,5 s no Mango e 13 s no bioprocess. Os 23
treinos de uma partição (B1, B2, B3, os dois B4 e as 9 posições da grade de
`c` no B2' e no B5) somam uns 5 min no bioprocess e 1 min no Mango.

**A grade com 100 partições e 4 processos:**

| conjunto | horas |
|---|---|
| Tecator e Gasoline | menos de 1 |
| Mango | ~15 (a medida das 30 partições foi 4h35) |
| Bioprocess | ~70 a 90 |
| **total** | **~85 a 105** |

O iPLS do bioprocess sozinho dá umas 63 h, cerca de dois terços da grade
inteira. O eixo `seed_algo` depende de quantas sementes forem declaradas:
com 10, os braços estocásticos (GA-PLS, os dois CARS e as redes) somam umas
3 h a mais. Rodando só de noite, umas 10 noites; rodando direto, uns 4
dias.

Isso reforça a pergunta que já está com a orientação: aceitar o custo do
iPLS no bioprocess, ou reduzir a faixa de `int_num` ou a busca. As 30
partições piloto do bioprocess, que vou rodar agora, medem o CARS e o VIP e
deixam a conta mais firme.

### Revisão do caminho inteiro, do dado à figura

Cada estágio foi conferido sozinho; faltava olhar as emendas entre eles,
antes da grade final, que é cara de refazer. Li `evaluate()`, o executor,
a seleção, as métricas, a decomposição e as figuras procurando onde a
saída de um não casa com a entrada do outro. Três problemas, nenhum em
número já medido, porque aparecem em situações que ainda não rodaram:

1. **A grade quebrava com outra receita de treino.** O executor grava os
   argumentos da fábrica no JSON, e a receita (`TrainRecipe`) não é
   serializável: rodei e deu `TypeError`. O erro acontecia no processo
   principal, então derrubava a grade inteira, e não só aquela execução, na
   primeira rede do Mango quando a receita dele for decidida. Corrigido: a
   receita é gravada pelos campos, e uma falha ao gravar vira erro só da
   execução, sem sobrar arquivo temporário.
2. **Nome do braço.** O arquivo grava o nome que o script dá ao braço; o `k`
   pareado e a decomposição procuram o nome que o braço dá a si mesmo. Hoje
   batem (conferi a grade de conferência inteira), mas se não batessem o `k`
   sairia de menos braços sem aviso. Agora a execução falha, com arquivo de
   erro. Fica uma decisão para quando houver receita do Mango: o braço com
   outra receita se chama `gate_prior[receita]`, e a decomposição vai
   precisar desse nome no Mango.
3. **Cores da cascata.** Azul era termo positivo. No R² está certo, mas o
   protocolo declara o δ pelo RMSEP, em que menor é melhor: um termo
   positivo é piora e sairia azul. Agora a cor segue o sentido da métrica
   (melhora azul, piora laranja), e métrica de sentido desconhecido é
   recusada até o sentido ser dito.

Duas observações sem correção: a primeira chamada ao R em cada processo
carrega o pacote (1,2 s no iPLS) dentro do tempo medido daquela execução,
o que a mediana do custo absorve; e a decomposição recusa a pasta inteira
da grade final, porque o eixo `seed_algo` repete braços na mesma partição
(de propósito: como reduzir as sementes é a pergunta 8 do protocolo).

Seis testes novos e oito mutações, todas pegas (uma escapou na primeira
rodada, porque o teste falhava antes de criar o arquivo temporário; o teste
passou a simular uma gravação pela metade). Suíte inteira: 310 passaram, 1
pulado. Notas nos ADRs 021 e 022.

### A grade final montada, e um ensaio dela na partição piloto 0

Cada parte da grade tinha sido conferida sozinha, mas a grade final, montada
inteira, nunca tinha rodado. Escrevi a configuração dela em
`src/tcc/final_grid.py`:
- os quatro conjuntos;
- os seis braços clássicos e os 23 de rede por conjunto (B1, B2, B3, os
  dois B4 e as nove posições da grade de `c` no B2' e no B5, cada conjunto
  com o seu `c_TOST`);
- as partições e o eixo `seed_algo`.

O que a orientação ainda não decidiu fica marcado "a decidir": o `c_TOST` e
a receita do Mango, o número de partições, a partição e as sementes do eixo
`seed_algo`. O modo final se recusa a montar a grade enquanto houver algum,
e lista o que falta. Também se recusa a usar partição do piloto, e o ensaio
se recusa a tocar as da grade final (≥ 100). 14 testes e 10 mutações, todas
pegas.

O ensaio (`scripts/rodar_grade_final.py ensaio`) roda a grade inteira na
`seed_split` 0, com o eixo `seed_algo` nas sementes 0 a 2, no Tecator, no
Gasoline e no Mango. O bioprocess fica de fora, porque uma partição dele
leva ~3 h, e as 30 partições piloto dele testam esses braços. No Mango, as
redes usam uma receita de nome "ensaio" com os valores da do artigo, para
exercitar o caminho do nome com receita sem mudar número.

Resultado, em 19,6 min com 4 processos: 243 de 243 execuções, nenhuma com
erro, e nenhum problema nas conferências:
- os 18 resultados clássicos iguais aos CSVs das 30 partições;
- as 57 redes da varredura de `c` iguais à `varredura_c.csv`, inclusive as
  do Mango com o nome `[ensaio]`: o nome da receita não muda nenhum número;
- no Tecator, os 28 braços que a grade de conferência tem, iguais pelo
  hash das predições;
- nenhuma réplica idêntica;
- a decomposição fecha nos três conjuntos (desvio da soma 0), com os nomes
  de cada conjunto, inclusive os do Mango com a receita no nome;
- o `k` pareado e o Jaccard no eixo `seed_algo` saem para os 25 braços que
  selecionam.

Quando a orientação decidir os valores, falta só preenchê-los em
`final_grid.py` e rodar.

### Retomada da grade montada, e um clone limpo do GitHub

**Retomada.** Rodei o ensaio de novo: pulou as 243 execuções. Apaguei seis
(dos três conjuntos, inclusive redes do Mango com a receita no nome e
execuções do eixo `seed_algo`) e rodei: refez só as seis, e os 243 hashes
ficaram iguais aos de antes.

**Clone limpo.** Clonei o repositório do GitHub numa pasta nova e rodei os
testes, para pegar arquivo esquecido fora do git e ver o que quem reproduzir
o trabalho encontra. 306 passaram e 3 foram pulados: os dois de comparação
com o código do artigo, que fica fora do git, e o de sempre. Nenhum arquivo
faltando. Mas os 12 testes que carregam o Mango falharam: o Mendeley Data
respondeu **HTTP 403** ao download automático. Aqui não aparecia porque o
arquivo já estava em `data/`.

Não mudou nenhum número: o arquivo daqui é o mesmo, conferido pelo hash que
o Mendeley publica. Corrigi a reprodução: o código continua tentando baixar,
e se o site recusar explica o download manual (o arquivo, a página da
versão 6 e onde pôr), sem deixar arquivo pela metade; o hash continua
conferido. O README diz o mesmo. Dois testes novos: o download recusado, e
um arquivo com hash errado recusado.

### Bioprocess, os cinco braços sem o iPLS (partições 0 a 3)

Com duas horas livres à tarde, acrescentei ao script das 30 partições a
opção `--sem <braço>`, para rodar os outros cinco braços sem o iPLS, que
sozinho leva ~2h30 por partição. Rodando depois sem a opção, só o que falta
é rodado. Conferido numa cópia, no Tecator, partições 0 a 3: sem o iPLS,
de novo (nada a rodar) e completa (só o iPLS); os 24 valores iguais ao CSV.

O processo foi encerrado de fora por volta das 16h28, ligado à sessão em
que rodava, com as partições 0 a 3 gravadas (20 linhas) e a leva seguinte
perdida. Na próxima vez roda desligado da sessão. Saíram os tempos que
faltavam no bioprocess, mediana de 4 partições: PLS 314 s, VIP 332 s,
GA-PLS 475 s, CARS 1.715 s e CARS fiel 663 s, uns 58 min por partição.
Com o iPLS (9.059 s em 28/10, medido com outro processo rodando junto), a
partição fica em ~3h30, no topo da faixa da estimativa de hoje.

### A resposta da orientação (16/11)

Mandei uma mensagem curta lembrando a receita do Mango, e a orientação
respondeu as mensagens de 12/11 em dez itens, com um script novo,
`verify_plateau_vs_gate.py`, guardado em `scripts/orientacao/` byte a
byte (SHA-256 igual ao do arquivo recebido). Em resumo:
1. **Receita do Mango:** é um parâmetro escolhido por conjunto, como o H\*
   do PLS, por procedimento declarado na fold de parada. Só candidatos de
   lote único (mini-lote muda o orçamento de passos, que é o objeto da
   tese); escolha pela regra de um erro-padrão, ficando com o mais barato;
   filtro de admissibilidade declarado antes de rodar (a faixa de
   `d_s / g_s`, que no Mango é 70×, contra 1,5× a 3,4× nos outros, e
   nenhum treino com a melhor época na janela da paciência). Ordem:
   receita, `c_TOST` dos quatro conjuntos, varredura, congelamento.
2. **A minha hipótese do platô estava errada, e ao contrário.** A
   orientação mediu no Tecator e no Gasoline: o platô aparece em todo `c`,
   então vem da receita; e a ponta saturada (`c` = 1) é a que nunca para
   cedo. Comparar no mesmo `c` é limpo; entre valores de `c`, com ressalva.
   Previsão para eu conferir no Mango: as paradas precoces no `c` baixo.
3. **Ficar com a reimplementação,** sem copiar o código do artigo.
4. **Melhor época, sim,** e uma frase sobre o que "B4-fiel" quer dizer.
5. **A fold de parada muda:** reajuste no treino inteiro, no número de
   passos escolhido (`n_fits` = 2), com o `d` do reajuste. Sem isso, a rede
   treinaria em 80% do treino e os clássicos em 100%, um viés a favor da
   conclusão deste trabalho.
6. **`c_TOST` confirmado.**
7. **VIP no Mango:** o limiar escolhido é 0,8, o menor da grade (borda).
   Aviso de borda em todo hiperparâmetro escolhido de grade, e alargar a
   grade do VIP agora, antes da grade final.
8. **H5 com o Jaccard do prior como linha de base: sim,** com três
   referências (prior, porta e B3), e o item do prior entre partições
   fechado.
9. **Gasoline +0,0014:** sobrevive a Bonferroni, mas está dentro do ruído;
   nada muda. **Threads:** explicam em parte a diferença do relatório 3,
   sem fechá-la.
10. **Mandar os ADRs 018 a 022 de uma vez,** com a pergunta de cada um numa
    linha.

Feito hoje, do que não espera a receita: a frase do B4-fiel (PROTOCOLO e
ADR 017); o item do prior fechado e a H5 com três referências (PROTOCOLO);
a ressalva "mesmo `c`" contra "entre `c`" com o motivo medido pela
orientação (PROTOCOLO); a nota das threads no relatório 3; e a resposta
item a item no ADR 017, sem mudar o status, porque a orientação não disse
"aceito".

### A previsão do platô no Mango: não se confirma

Cruzei os 570 treinos de rede do Mango (`results/varredura_c.csv`, receita
do artigo) por braço e por `c`. Melhor época até a 20: 114 treinos; dentro
da janela da paciência (até a 30, a definição do script da orientação):
127. No B2' e no B5 juntos, 60 treinos por `c`, as paradas até a 30 foram:

| `c` | 1 | 0,5 | 0,3 | 0,17 | 0,1 | 0,054 | 0,0417 | 0,026 | 0 |
|---|---|---|---|---|---|---|---|---|---|
| paradas | 15 | 11 | 17 | 15 | 15 | 12 | 10 | 14 | 13 |

No B3, 5 de 30. **As paradas não se concentram no `c` baixo:** a proporção
não difere entre os nove `c` (qui-quadrado, p = 0,87), e a tendência, se
houvesse, iria para o lado oposto (Spearman entre a proporção e o `c`,
+0,39, p = 0,30). **O que concentra é a partição:** 15 das 30 não têm
nenhuma parada; nas partições 19 e 23 os 19 treinos param cedo, e cinco
partições (1, 3, 11, 19 e 23) somam 84 das 127. Com `seed_algo` 0 em
todos os treinos, a partição e a inicialização da rede andam juntas, e não
dá para separar as duas aqui.

Leitura: no Mango, com a receita do artigo, a parada precoce é coisa da
partição, e não do `c`. Não contradiz a medida da orientação, que é de
outros dois conjuntos, em que o treino funciona. Vai na mensagem, como ela
pediu ("se a previsão falhar quero saber").

### O script do platô rodado aqui

Rodei o `verify_plateau_vs_gate.py` da orientação sem alteração, fora do
repositório, com o código do artigo da cópia local e uma thread. No
Gasoline precisei passar `--col 0`: o padrão do script é `--col 1`, e o
Gasoline tem um alvo só. As conclusões dela se repetem nos dois conjuntos:

| | orientação (Tecator / Gasoline) | aqui (Tecator / Gasoline) |
|---|---|---|
| RMSE de parada nas épocas 1 a 20 | 0,906–0,910 / 1,27–1,33 | 0,900–0,909 / 1,27–1,33 |
| parada na janela da paciência, `c` = 1 | 0% / 0% | 0% / 0% |
| idem, `c` < 1 | 10–50% / 20–30% | 20–40% / 10–30% |
| R² de treino, Tecator | 0,918 em `c` = 1; 0,41–0,85 abaixo | 0,926; 0,76–0,86 abaixo |
| massa inicial no topo, `c` = 0 | 0,0100 / 0,0025 | 0,0100 / 0,0025 |

Os números não são idênticos aos da máquina dela, como nos scripts
anteriores; a maior diferença é o R² de treino do Tecator abaixo de `c` =
1, que ela mediu mais espalhado.

### A grade do VIP alargada (ADR 014)

O VIP escolhia 0,8, o menor limiar da grade, nas 30 partições do Mango. Como
a orientação preferiu, alarguei a grade agora, antes da grade final: para
baixo até 0,2, no passo de 0,2. A conferência
(`scripts/conferir_grade_vip.py`) mostrou que o Mango saiu da borda (0,6 em
30 de 30, 256 a 260 bandas de 281), mas que o bioprocess escolhia 1,5, a
borda de cima, em 3 das 4 partições, e já escolhia com a grade antiga.
Alarguei também para cima, até 3,0 (limiar que esvazia algum fold sai da
disputa). Grade: {0,2; 0,4; 0,6; 0,8; 1,0; 1,2; 1,5; 2,0; 2,5; 3,0}.

Na segunda conferência, nenhum conjunto escolhe na borda. Fora do Mango, a
escolha é a mesma da grade antiga, com uma exceção: na partição 9 do
Tecator, o menor RMSE da CV passou a um limiar novo, isso move o limite de
um erro-padrão, e a escolha foi de 1,2 para 0,8. Um teste fixa a grade
declarada.

Piloto, só para registro: com a grade nova, o VIP no Mango continua abaixo
do PLS nas 30 partições, mas a diferença mediana cai de −0,0113 para
−0,0023 em R². Os CSVs das 30 partições continuam com a grade antiga.

### O WSL desliga quando o último terminal fecha

A primeira conferência do VIP morreu: o processo rodava com `nohup`, mas o
WSL reiniciou às 16h56. Quando o último `wsl.exe` aberto pelo Windows
fecha, o Windows desliga o Ubuntu e mata o que estiver rodando. Rodadas
longas passam a ser abertas por um `wsl.exe` próprio, escondido, iniciado
pelo Windows, que vive enquanto a rodada durar.

## 2026-11-17

### A receita de treino declarada (antes de rodar)

A banca ficou marcada para 07/12, às 15h15, online.

Declarei no PROTOCOLO o procedimento de escolha da receita de treino das
redes, como a orientação pediu em 16/11, e escrevi a regra em
`src/tcc/recipe_selection.py`, sem rodar:
- **oito candidatos, todos em lote único:** taxa 0,01 (a do artigo) ou
  0,003, orçamento de 200, 500, 1.000 ou 2.000 épocas, paciência de 10% do
  orçamento e no mínimo 30. Os orçamentos e a taxa menor vêm do diagnóstico
  do Mango de 12/11;
- **admissibilidade:** faixa de `d_s / g_s` do B4-limpo de no máximo 5
  vezes, e nenhum treino com a melhor época dentro da paciência;
- **escolha:** o candidato mais barato dentro de um erro-padrão do melhor,
  no RMSE da fold de parada médio entre B1, B2, B3 e B4-limpo, nas
  `seed_split` 0–29.

Antes de declarar o filtro de paradas, conferi nos dados que ele separa o
que deve separar. A própria medida da orientação, com outra partição,
tinha paradas cedo com `c` < 1 no Tecator. Mas sob este protocolo, com a
receita do artigo, nenhum dos 570 treinos de rede do Tecator, do Gasoline
e do bioprocess tem a melhor época dentro da paciência, e 127 dos 570 do
Mango têm. O filtro estrito ("nenhum treino") deixa passar a receita do
artigo onde ela funciona e barra o Mango.

13 testes com entrada sintética e 11 mutações, todas pegas. Uma escapou na
primeira rodada (tirar a paciência da ordem de custo), porque na grade
declarada a paciência acompanha o orçamento; um teste com receitas fora da
grade passou a pegá-la. Três testes meus falharam antes, por erro meu nos
dados: melhores épocas abaixo da paciência dos candidatos longos, e 69,9
escrito como 70.

A escolha roda depois do reajuste no treino inteiro e de a orientação ver
a declaração. O limite de 5 vezes é escolha minha, a confirmar.

### O reajuste no treino inteiro (item 3 da resposta de 16/11)

Cada braço de rede passou a treinar duas vezes. O treino de parada é o de
antes: ajusta nas linhas de ajuste e para pela fold de parada, na melhor
época; dele saem a melhor época e o `rmse_cv`. O reajuste treina de novo em
todas as linhas do treino, com o prior e a padronização recalculados nelas,
a mesma semente do torch e exatamente o número de épocas da melhor época,
sem parada. É o modelo entregue: predições, porta e `d` saem dele; as
medidas da porta do treino de parada ficam com o prefixo `stop_`. `n_fits`
passou a 2. Sem o reajuste, a rede treinava em 80% do treino e os
clássicos em 100%.

Conferências:
- **o treino de parada não mudou:** no Tecator `seed_split` 0, a melhor
  época e o deslocamento da porta na parada são os gravados na varredura de
  12/11. Era o teste de regressão da receita; passou a comparar o treino de
  parada, porque o R² agora vem do reajuste;
- **o reajuste refeito por fora**, sem passar pelo braço, dá as mesmas
  predições (diferença de 1e-7, o arredondamento de float32 numa conta que
  o teste faz em float64) e o mesmo `d`;
- dez mutações no reajuste, todas pegas;
- suíte inteira: 340 passaram, 1 pulado.

Dois tropeços meus: a primeira recontagem por fora não fixou uma thread no
torch e não bateu (o número de threads muda o treino, como já se sabia); e o
ensaio da grade final, rodado de novo na mesma pasta, reaproveitaria os
resultados de rede de antes do reajuste, porque o executor pula o que já
tem arquivo. Apaguei a pasta do ensaio e rodei do zero. **Na grade final,
qualquer mudança de código antes de rodar pede pasta nova.**

**O ensaio da grade final de novo** (partição piloto 0, Tecator, Gasoline e
Mango, 243 execuções, 22 min): nenhuma falha. As conferências do ensaio
mudaram com o reajuste e com a grade nova do VIP: nas 57 redes da
varredura de `c`, compara-se o treino de parada (melhor época e
deslocamento da porta), idêntico ao de 12/11 nos três conjuntos; o VIP é
comparado à conferência da grade alargada (R² e ajustes; essa conferência
não gravou o RMSEP), e não aos CSVs das 30 partições, que são da grade
antiga; a comparação por hash com a grade de conferência fica só para os
braços clássicos. Nenhum problema. O `k` pareado do Mango foi de 104 para
132, porque o VIP passou a ficar com cerca de 258 bandas.

Todos os números de rede medidos antes (`c_TOST`, varredura de `c`, grade de
conferência) são do desenho sem reajuste. Os `c_TOST` e a varredura são
medidos de novo depois da receita.

### O reajuste piora a rede: uma interação que a orientação pediu para saber

Depois de implementar o reajuste, conferi se ele faz sentido nos dados, e
não só se o código faz o que foi declarado. Na partição piloto 0, as 57
redes do ensaio ficaram quase todas piores no teste do que sem o reajuste,
e no Mango muito piores.

**Por quê** (diagnóstico no B4-limpo, partição 0): com a receita do artigo
(lr 0,01, lote único, dropout 0,5), o erro de treino oscila de uma época
para outra. Nas 20 últimas épocas do reajuste ele vai de 0,157 a 0,272 no
Tecator, de 0,172 a 0,239 no Gasoline e de 0,708 a 1,939 no Mango (y
padronizado). O treino de parada se protege disso ficando com a melhor
época. O reajuste roda o número de épocas da parada e fica com a última,
que cai num ponto qualquer da oscilação.

**Medido nas 30 partições** (`scripts/conferir_reajuste.py`, B1, B2, B3 e
B4-limpo, Tecator, Gasoline e Mango, receita do artigo, piloto), três
versões do modelo entregue: (a) o da parada, sem reajuste; (b) o reajuste
com a última época, o implementado; (c) o reajuste com a época de menor
erro nas próprias linhas do treino, medido sem dropout. A versão (b) do
script é igual ao braço nas 360 execuções. Diferença mediana de R² de
teste:

| conjunto | (b) − (a): B1 / B2 / B3 / B4 | (c) − (a): B1 / B2 / B3 / B4 |
|---|---|---|
| Tecator | −0,008 / −0,006 / −0,009 / −0,006 | −0,000 / +0,001 / −0,004 / −0,001 |
| Gasoline | −0,005 / −0,010 / −0,005 / −0,010 | +0,007 / −0,006 / 0,000 / −0,005 |
| Mango | −0,015 / −0,214 / −0,518 / −0,107 | +0,006 / −0,010 / −0,029 / −0,016 |

- o reajuste implementado (b) piora em todos os 12 casos, e ganha de (a)
  em só 2 a 12 das 30 partições. O viés que ele cria vai **contra a rede**,
  a mesma direção que o reajuste devia tirar;
- a versão (c) é melhor que (b) nos 12 casos (mediana de +0,002 a +0,38) e
  fica perto de (a), mas não ganha com os 20% de dados a mais: nesta
  receita, o ruído do fim do treino pesa mais que os dados.

Não mudei o código: o reajuste está como a orientação definiu, e a escolha
entre (b), (c) ou voltar a (a) com o handicap declarado é dela. Vai na
próxima mensagem, como ela pediu ("se o reajuste interagir com alguma coisa
que eu não estou vendo, me diga"). Piloto, com o Mango ainda na receita
quebrada.

### O aviso de borda de grade (item 7 da resposta de 16/11)

Todo hiperparâmetro escolhido de grade declarada passou a registrar, em
`hyperparams`, se a escolha caiu num extremo da grade (`*_edge`), e a
avisar: o limiar do VIP, o `int_num` do iPLS, a (população, gerações) do
GA-PLS, o número de componentes do PLS (só a borda de cima, que já tinha
aviso desde outubro, agora também registrado) e a receita das redes
(orçamento e taxa). O resumo por conjunto e braço é
`tcc.metrics.edge_summary`. O CARS não escolhe de grade declarada.

14 testes e 11 mutações, todas pegas. Suíte inteira: 350 passaram, 1
pulado; um teste antigo do PLS esperava `hyperparams` sem a chave nova e foi
atualizado.

**O que o aviso mostra nos dados.** No ensaio da grade final (partição 0):
o VIP, com a grade alargada, fica no meio nos três conjuntos; o GA-PLS cai
sempre numa borda, porque a grade dele tem dois candidatos; e **o iPLS
escolhe `int_num` = 10, o menor candidato, nos três conjuntos.** Nas 30
partições piloto (`scripts/conferir_borda_ipls.py`): na borda de baixo em
20 de 30 no Tecator e 24 de 30 no Gasoline (o Mango, a ~18 min por
partição, não rodou). Isso encontra a pergunta 12: a regra de um
erro-padrão do iPLS fica com o menor `int_num` dentro do limite, o que
retém mais bandas, e com o que está gravado não dá para separar se a borda
vem da grade ou da direção do desempate. Alargar a grade para baixo ou
inverter o desempate é decisão da orientação; não mudei nada, e entra na
mensagem.

### Por que o iPLS cai na borda: a curva de erro é plana

A borda do iPLS ficou com a pergunta em aberto: o ótimo está abaixo de 10
(a grade) ou o 10 só ganha pela direção do desempate? Para separar, rodei o
mesmo braço, sem mudança, com dois candidatos a mais embaixo (5 e 8),
gravando o erro médio e o erro-padrão de cada candidato, nas `seed_split`
0–29 do Tecator e do Gasoline (`scripts/conferir_causa_borda_ipls.py`,
piloto, 9 min). Conferência: restrita à grade declarada, a regra
reproduzida escolhe o mesmo `int_num` da rodada anterior nas 60 partições.

- **Nas partições em que a escolha foi 10**, o mínimo do erro também estava
  em 10 em 6 de 20 no Tecator e 13 de 24 no Gasoline; nas outras, estava
  acima, e o 10 entrou pelo desempate.
- **Com 5 e 8 na grade**, o mínimo cai em 5 ou 8 em 10 de 30 no Tecator e
  19 de 30 no Gasoline, e a escolha vai para o 5, a nova borda, em 22 de
  30 e 25 de 30.
- **Com o desempate invertido** (o maior `int_num` dentro do limite), sobre
  o erro já gravado, a escolha vai para o 30, a borda de cima, em 14 de 30
  no Tecator e 7 de 30 no Gasoline.
- **A curva é plana:** dos 7 candidatos, a mediana dentro de um erro-padrão
  do mínimo é 5 no Tecator e 3 no Gasoline; a distância entre o pior e o
  melhor candidato é, na mediana, 1,8 erro-padrão no Tecator e 3,2 no
  Gasoline.

Ou seja, as duas causas existem, mas nenhuma das duas saídas tira a escolha
da borda: alargar só leva a borda para o 5, e inverter leva para o 30. A
borda vem de o `int_num` quase não mudar o erro de validação, e a regra de
um erro-padrão então fica com o extremo que a direção do desempate manda.
A decisão continua com a orientação; não mudei nada.

## 2026-11-18

### O custo do iPLS já tinha resposta

Na entrada de 16/11 escrevi que aceitar o custo do iPLS no bioprocess era
"pergunta que já está com a orientação". Não estava: a orientação já tinha
respondido em 05/11 (entrada daquele dia). O custo é resultado, e não
obstáculo; nada de cortar sementes ou a busca sem declarar antes;
paralelismo por partição com 4 processos, que já é o que fazemos; e o
OpenBLAS no R só se as seleções das `seed_split` 0 a 4 saírem idênticas
nos dois BLAS, conferência que não fiz. Então o iPLS do bioprocess roda com
a busca completa, e a pergunta saiu da mensagem. O que segue em aberto no
iPLS é só a borda do `int_num`, que é de 17/11.

## 2026-11-19

### Bioprocess: os cinco braços sem o iPLS nas 30 partições, e o iPLS nas 4 primeiras

Entre 18/11 e a madrugada de 19/11 rodei, em levas de 4 partições em
paralelo (uma thread por processo), as `seed_split` 4 a 29 dos cinco braços
sem o iPLS (`rodar_bracos_30_particoes.py rodar bioprocess ... --sem ipls`)
e depois o iPLS nas partições 0 a 3. Piloto: decisão de método, nada daqui
entra no texto.

**Execução.** Cada leva de quatro partições sem o iPLS levou de 49 a 72 min
(30 min a última, com duas). Interrupções, nenhuma do código: o processo
encerrado de fora junto com a sessão em que rodava três vezes (18/11 às
03h21 e logo depois de reiniciado; 19/11 às 03h38), a janela do terminal
fechada sem querer uma vez, e uma falha do serviço do WSL
(`Wsl/Service/E_UNEXPECTED`), resolvida reiniciando o WSL. Como o script grava cada partição ao terminar e pula as
gravadas, só se perderam as partições em andamento, rodadas de novo; o CSV
ficou íntegro, com uma linha por braço e partição. O iPLS levou de 8.503 a
11.367 s por partição (2h22 a 3h09), com quatro em paralelo.

**Os cinco braços, 30 partições, contra o PLS na mesma partição** (R² de
teste; Wilcoxon pareado):

| braço | R² mediano | ΔR² mediano | faixa do ΔR² | ≥ PLS | Wilcoxon p | bandas | tempo mediano |
|---|---|---|---|---|---|---|---|
| PLS | 0,8853 | — | — | — | — | 1.870 | 324 s |
| VIP | 0,8844 | −0,0024 | −0,0105 a +0,0076 | 12/30 | 0,096 | 141 | 352 s |
| GA-PLS | 0,8810 | −0,0029 | −0,0139 a +0,0084 | 9/30 | 0,0013 | 198 | 467 s |
| CARS | 0,8928 | +0,0077 | +0,0005 a +0,0197 | 30/30 | 2×10⁻⁹ | 89 | 1.555 s |
| CARS fiel | 0,8540 | −0,0296 | −0,7624 a −0,0030 | 0/30 | 2×10⁻⁹ | 248 | 545 s |

O CARS `protocolo` fica acima do `fiel` nas 30 partições (ΔR² mediano
+0,0346), o contrário do Mango, onde o `protocolo` ficou abaixo do `fiel`
em 23 de 30 (ADR 016). **O CARS fiel tem duas partições
destoantes:** R² 0,129 na `seed_split` 10 e 0,497 na 16, contra 0,83 a
0,89 nas outras. A mediana não se move com elas, mas a faixa sim. Não
investiguei a causa; fica anotado para olhar antes da grade final.

O iPLS, nas 4 partições: ΔR² mediano +0,0023 (−0,0002 a +0,0063), 842
bandas na mediana. Faltam as partições 4 a 29, umas 7 levas de ~3h20.

### Por que o CARS fiel cai nas partições 10 e 16: um espectro com pico

Rodei o mesmo braço, sem mudança, nas partições 10 e 16 e em duas normais
(0 e 7), gravando os resíduos de teste e o R² de teste contra o número de
componentes do modelo final (`scripts/conferir_cars_fiel_bioprocess.py`,
piloto). Conferência: o R² recalculado é igual ao do CSV nas quatro.

**Não é defeito do código, é uma amostra.** Nas duas partições ruins, o
pior resíduo é a **mesma linha, 3208**, que cai no teste nas duas: valor
real 0,71, previsto −213,7 na partição 10 e −144,1 na 16. Os cinco maiores
resíduos levam 87% do erro quadrático na 10 e 70% na 16, contra 16 a 17%
nas partições normais. A linha 3208 é um espectro com um pico estreito: o
máximo depois do SNV é 20,2, contra 4,2 na mediana dos espectros, em duas
bandas (em torno da 1.481 de 1.870), e a distância ao espectro mediano é a
7ª maior de 6.472. A réplica dela (linha 3207, mesma mistura, mesmo valor)
é normal. O formato, estreito e numa réplica só, é o de um raio cósmico,
artefato comum em Raman; não conferi isso de outro modo.

**Por que só o CARS fiel sente.** O modo `fiel` fica com o número de
componentes de menor RMSECV dentro do teto, e escolheu 19 e 23 (teto 24),
contra 8 do PLS completo. Com tantos componentes, o modelo extrapola o
pico. O R² de teste contra o número de componentes, nas mesmas bandas,
mostra isso: na partição 10 ele chega a 0,885 com 6 componentes e cai a
0,129 com os 19 escolhidos; na 16, 0,836 com 7 e 0,497 com 23. O modelo
autoescalado, nas mesmas bandas, cai do mesmo jeito, então não é o modelo
só centrado. Nas partições normais a curva também tem o máximo em 6 a 8
componentes (0,867 na 0, 0,878 na 7) e cai devagar até o número escolhido
(0,836 e 0,848): o menor RMSECV sem a regra de um erro-padrão sobreajusta
em toda partição, e o pico só torna isso visível.

O RMSECV interno não vê nada disso, porque o espectro com pico estava no
teste. O que fazer com espectros com pico no bioprocess (deixar como está
e reportar, ou tirar picos antes do SNV para todos os braços, o que muda o
pré-processamento declarado) é decisão da orientação. Não mudei nada.

**Contraprova** (`scripts/conferir_cars_fiel_pico.py`, com o modelo
entregue pelo braço, sem mudança). A linha 3208 cai no teste em cinco das
30 partições: 10, 11, 14, 16 e 26. O CARS fiel só cai em duas, e são
exatamente as duas em que ele **selecionou a banda do pico** (a 1.481; o
pico ocupa a 1.480 e a 1.481). Nas outras três, a banda ficou de fora e o
R² é normal (0,826, 0,851 e 0,845), mesmo com 18 a 24 componentes. Nas
partições 10 e 16:

| | partição 10 | partição 16 |
|---|---|---|
| R² entregue | 0,129 | 0,497 |
| sem a linha 3208 no teste | 0,870 | 0,823 |
| espectro dela trocado pelo da réplica | 0,870 | 0,824 |
| só as duas bandas do pico trocadas | 0,869 | 0,822 |
| previsão da linha 3208 (real 0,71): entregue → pico trocado | −213,7 → −8,0 | −144,1 → −9,7 |

Os outros braços, nas mesmas duas partições, ficam entre 0,849 e 0,902.
Então a causa é a combinação das duas coisas: a banda do pico entre as
selecionadas e muitos componentes (com 6 a 7, nas mesmas bandas, o R²
seria 0,84 a 0,89, como acima). Uma ressalva: mesmo sem a banda do pico, o
CARS fiel prevê essa linha entre −20 e −8, longe do 0,71; o espectro dela
tem outras diferenças menores contra a réplica, e o erro dessa linha sozinha
não move o R² nessas partições.

### Quantos espectros do bioprocess têm pico: dois tipos

Para saber se a linha 3208 é caso único, comparei cada espectro com a(s)
réplica(s) da mesma mistura, depois do SNV, e contei os picos positivos
estreitos (até 5 bandas) acima de um limiar (`scripts/conferir_picos_bioprocess.py`,
piloto). Os 6.472 espectros têm réplica. A diferença típica entre réplicas
é pequena (mediana do maior |dif| por espectro: 0,13; percentil 99: 6,84).

| limiar (SNV) | picos estreitos | largos |
|---|---|---|
| > 3 | 75 | 1 |
| > 5 | 49 | 0 |
| > 10 | 23 | 0 |

**Os picos são de dois tipos.**

1. **Em posição solta, poucos:** a linha 3208 (banda 1.481, 2.928 cm⁻¹, 20,9),
   a 6387 (banda 242, 916 cm⁻¹, 19,5), a 3128 (banda 1.115, 8,3) e a 2083
   (banda 242, 3,8); mais três na última banda do eixo (1.869), a ponta do
   detector. O formato é o de raio cósmico; não conferi de outro modo.
2. **Sempre na mesma banda, a 663 (1.712,9 cm⁻¹):** 68 dos 75. Reconferido
   nos dados crus, antes do SNV (`scripts/conferir_pico_663_cru.py`), o
   quadro é outro do que a contagem sugere:
   o pico de uma banda só (passo do eixo ali: 1,74 cm⁻¹) está em **todos**
   os 6.472 espectros, com altura quase constante sobre as vizinhas (em
   contagens: percentis 1, 25, 50, 75 e 99 de 1.204, 1.520, 3.183, 3.235 e
   3.311; em dois grupos, 2.798 espectros entre 1.000 e 1.800 e 3.667 entre
   3.000 e 3.500, só 7 no meio e nenhum abaixo de 1.000; na banda 600, como
   controle, a mesma conta dá 99 na mediana). Entre as duas
   réplicas da mesma mistura, a altura crua difere 1,5% na mediana (5,7% no
   percentil 95). **A diferença entre réplicas vem do SNV:** a altura depois
   do SNV é a altura crua dividida pelo desvio-padrão do espectro
   (correlação 1,0), então o mesmo pico fica alto num espectro fraco e baixo
   num forte. Exemplo, linha 274 e a réplica 273: pico de ~3.260 e ~3.290
   contagens sobre fundos de ~1.250 e ~2.200. Um pico constante, de um pixel,
   em todo espectro, sem relação com a mistura (correlação da altura com a
   glicose: −0,07 na crua, 0,06 depois do SNV), tem jeito de pixel do detector; é leitura minha, não
   conferida.

Os espectros com pico alto na 663 depois do SNV também aparecem entre os
maiores resíduos do CARS fiel nas quatro partições conferidas hoje: 6 dos 12
maiores (linhas 4906, 989, 4603, 214, 615 e 5469). A banda 663 não foi
conferida contra a seleção de cada braço.

O pico da linha 3208, reconferido nos dados crus: 63.879 contagens acima da
réplica na banda 1.481 e 63.855 na 1.480, contra 38 de diferença típica
entre as duas; as bandas ao lado, 4.481 e 6.040.

Então a pergunta para a orientação não é só sobre uma amostra: há picos
soltos raros e um pico fixo de um pixel em todos os espectros, que o SNV
torna variável. As saídas que vejo (deixar como está e reportar; tirar
picos antes do SNV; ou tirar a banda 663 do eixo para todos os braços)
mudam o pré-processamento declarado, e são decisão da orientação. Não
mudei nada.

## 2026-11-21

### Bioprocess: o iPLS nas partições 4 a 23

Da noite de 20/11 à manhã de 21/11 rodei o iPLS do bioprocess nas
`seed_split` 4 a 23, em cinco levas de quatro partições em paralelo (uma
thread por processo; `rodar_bracos_30_particoes.py rodar bioprocess 4 <a>
<b>`). Piloto: decisão de método, nada daqui entra no texto.

**Execução.** Sem interrupção e sem erro: as cinco levas saíram com código
0 e o CSV ficou com uma linha por braço e partição (174 linhas: os cinco
braços nas 30 e o iPLS em 24). Cada leva levou de 2h13 a 3h06; cada
partição, de 6.331 a 11.095 s (1h46 a 3h05). A leva 24 a 27 estava
programada para depois, mas só começaria se desse para terminar até a hora
combinada, e não deu.

**O iPLS nas 24 partições (0 a 23), contra o PLS na mesma partição** (R² de
teste; Wilcoxon pareado):

| braço | R² mediano | ΔR² mediano | faixa do ΔR² | ≥ PLS | Wilcoxon p | bandas (mediana; faixa) | tempo mediano |
|---|---|---|---|---|---|---|---|
| iPLS | 0,8865 | +0,0032 | −0,0154 a +0,0072 | 16/24 | 0,12 | 748 (562 a 1.309) | 8.136 s |

As três piores diferenças são nas partições 16 (−0,0154), 11 (−0,0113) e 7
(−0,0086). Com as 4 primeiras, o ΔR² mediano era +0,0023; com 24, fica
+0,0032, e o Wilcoxon não separa o iPLS do PLS (p 0,12). Faltam as partições 24 a 29, duas
levas (umas 5 h).

## 2026-11-22

### Bioprocess: o iPLS nas partições 24 a 29, e os seis braços completos

Na madrugada de 22/11 rodei o iPLS do bioprocess nas `seed_split` 24 a 29:
24 a 27 com quatro processos (2h16) e 28 e 29 com dois (2h02), uma thread
por processo. Sem interrupção e sem erro. Cada partição levou de 5.135 a
7.461 s. Piloto: decisão de método, nada daqui entra no texto.

O CSV agora tem os seis braços nas 30 partições (180 linhas, nenhuma
repetida). Os outros cinco braços não mudaram (tabela de 19/11).

**O iPLS nas 30 partições, contra o PLS na mesma partição** (R² de teste;
Wilcoxon pareado):

| braço | R² mediano | ΔR² mediano | faixa do ΔR² | ≥ PLS | Wilcoxon p | bandas (mediana; faixa) | tempo mediano |
|---|---|---|---|---|---|---|---|
| iPLS | 0,8865 | +0,0028 | −0,0154 a +0,0081 | 21/30 | 0,07 | 748 (562 a 1.309) | 7.973 s |

As três piores diferenças são nas partições 16 (−0,0154), 11 (−0,0113) e 26
(−0,0093). Com 24 partições o ΔR² mediano era +0,0032; com as 30, +0,0028,
e o Wilcoxon ainda não separa o iPLS do PLS (p 0,07).

## 2026-11-23

### A borda do iPLS no Mango: aqui a curva não é plana

Na noite de 22 para 23/11 rodei no Mango o mesmo teste de 17/11 (o braço
sem mudança, com 5 e 8 a mais embaixo da grade, gravando o erro médio e o
erro-padrão de cada candidato), nas `seed_split` 0–29
(`scripts/conferir_causa_borda_ipls_mango.py`, piloto, 2h34 com quatro
processos, sem erro). Ficou de fora em 17/11 porque o iPLS leva ~18 min por
partição no Mango.

**Conferência.** O laço e a regra são os do script de 17/11, conferidos
contra o braço em 60 partições. A conferência nova (R² igual à produção nas
partições em que as duas grades escolhem o mesmo `int_num`) não cobriu
nenhuma partição: a grade alargada escolheu 5 em todas. Fica só a de 17/11.

- **Grade declarada:** escolha 10 e mínimo em 10 nas 30 partições.
- **Grade alargada:** mínimo em 5 em 29 de 30 (em 10 na outra), escolha 5
  nas 30.
- **A curva não é plana, ao contrário do Tecator e do Gasoline:** o erro
  médio (mediana nas 30) sobe de 0,881 em 10 para 0,904 em 15, 0,928 em 20
  e 0,960 em 30; a distância entre o pior e o melhor candidato é, na
  mediana, 7,1 erros-padrão (1,8 no Tecator e 3,2 no Gasoline). Só 5, 8 e
  10 ficam dentro de um erro-padrão do mínimo (mediana de 3 candidatos);
  de 10 para 5 o erro cai 1,2% na mediana (de −0,3% a 1,9%), menos de um
  erro-padrão.
- **Com o desempate invertido**, sobre o erro gravado, a escolha vai para
  10 em 22 de 30 (8 em 7, 5 em 1), não para a borda de cima.

Ou seja, no Mango a borda de baixo é onde está o ótimo: o erro cai até
perto de 10 intervalos e fica quase igual entre 5 e 10. Alargar a grade
leva a escolha para o 5 com ganho menor que um erro-padrão. A decisão
continua com a orientação; não mudei nada.

### OpenBLAS no R: seleções idênticas, mas sem ganho de tempo no iPLS

Em 12/11 a orientação deixou o OpenBLAS no R condicionado a as seleções das
`seed_split` 0 a 4 saírem idênticas nos dois BLAS. Conferi hoje
(`scripts/conferir_blas_ipls.py`, piloto): o iPLS sem mudança, com
`evaluate()` como na produção e uma thread por processo, nas partições 0 a
4 do Tecator, do Gasoline e do Mango, primeiro com o BLAS de referência
(o que o R usa) e depois com o OpenBLAS 0.3.26 (`libopenblas0-pthread`),
conferindo pelo `La_library()` qual o R carregou em cada rodada. O
bioprocess ficou de fora pelo tempo (1h26 a 3h09 por partição).

- **Conferência da base:** com o BLAS de referência, o R² e o número de
  bandas batem com os CSVs de produção nas 15 partições.
- **Seleções idênticas nas 15**, com o mesmo `int_num` e o mesmo número de
  componentes; o R² não muda nem na última casa (diferença zero).
- **Tempo somado das 5 partições:** Tecator 158 s contra 128 s; Gasoline
  266 s contra 214 s; Mango 5.385 s contra 5.415 s. O ganho de ~20% fica
  nos conjuntos em que o iPLS já é rápido; no Mango, onde o iPLS custa,
  não há ganho.

Com uma thread por processo, então, o OpenBLAS não reduz o custo do iPLS,
que era o motivo da pergunta. Voltei o R para o BLAS de referência
(desinstalei o pacote; o `La_library()` voltou ao LAPACK de referência) e
nada mudou na produção.

**Correção de data (entrada de 18/11).** Lá escrevi que a orientação
tinha respondido o custo do iPLS "em 05/11". Não foi bem assim: em 05/11
quem perguntou fui eu (paralelismo ou OpenBLAS). A resposta veio em duas
vezes: o custo como resultado, o paralelismo e nada de cortar sementes em
silêncio nas mensagens de 29/10 e 30/10; o OpenBLAS
condicionado às seleções idênticas na resposta de 12/11. A conclusão de
18/11 não muda.

### A resposta à orientação, enviada (23/11)

Mandei a resposta à mensagem de 16/11 em quatro mensagens, com o
`PROTOCOLO.md`, os ADRs 012, 014, 015, 017, 018, 019, 020, 021 e 022 e o
`docs/janelas_quimicas.md` em anexo, e os resultados por link fixado em
`aa13527`:
1. os ADRs 018 a 022 com a pergunta de cada um numa linha, como ela pediu,
   e as outras perguntas abertas (11 ao todo);
2. a rede e a receita: o reajuste no treino inteiro que piora a rede, a
   receita declarada sem rodar, a previsão do platô no Mango e os pontos
   da resposta de 16/11 já feitos;
3. as bordas de grade: o VIP alargado, o aviso de borda no código e a causa
   da borda do iPLS (curva plana no Tecator e no Gasoline, não plana no
   Mango);
4. o bioprocess nas 30 partições, o CARS fiel e os picos, e o OpenBLAS.

Ficaram perguntados:
- de onde sai o `k` (ADR 018), o Jaccard do acaso (ADR 019), RMSEP ou R²
  no δ e no TOST e o bloco do Friedman (ADR 020), as figuras (ADR 022) e a
  largura e o alcance das janelas químicas;
- se a receita declarada (8 candidatos, limite de 5× na faixa de d/g) pode
  rodar;
- o reajuste: (b) como está, (c) a época de menor erro de treino, ou (a)
  sem reajuste, com o handicap declarado;
- a borda do iPLS: manter a regra e reportar, alargar a grade ou inverter
  o desempate;
- os picos do bioprocess: deixar e reportar, tirar picos antes do SNV, ou
  tirar a banda 663 do eixo, para todos os braços.

A ordem depois da resposta continua a de 16/11: receita, `c_TOST` dos
quatro conjuntos, varredura, congelamento, grade final.

### Conferência do repositório depois do envio

Suíte inteira: 350 passaram, 1 pulado (os avisos são os de borda de grade
que os próprios testes provocam). README: a faixa dos ADRs passou para 001
a 022. Checklist de reprodutibilidade: a lista do que falta ficou na ordem
de 16/11 (receita, `c_TOST` dos quatro, varredura, congelamento) e ganhou o
ADR 022 e as perguntas de 23/11. O PROTOCOLO não mudou, porque acabou de
ir anexado.

### A revisão dirigida começa: fichas dos quatro seletores

Conferindo o que a proposta pede para o primeiro semestre (seção 6.1), a
revisão dirigida era o item que faltava, além do congelamento. Comecei
`docs/revisao_dirigida.md`, no formato proposto em 20/08: uma ficha por
método (iPLS, CARS, GA-PLS, VIP) e uma tabela comparativa. Só entra o que
foi lido, com a fonte ao lado. Li hoje, inteiro, o artigo do CARS (Li et
al., 2009) e a documentação do iPLS no `mdatools`; o resto vem dos registros
de outubro nos ADRs 014 e 015 (Mehmood et al., 2020; Scrucca, 2013). Os
originais do iPLS, do GA-PLS e do VIP não estão lidos: são de acesso
fechado, e a ficha de cada um diz o que falta. O mais urgente é o do iPLS
(Nørgaard et al., 2000), porque a grade de `int.num` do ADR 012 foi
declarada sem ele.

## 2026-11-25

### A resposta da orientação às 11 perguntas

A orientação respondeu a mensagem de 23/11 (export em `docs/orientacao/`,
com o script `verify_refit_viability.py`), em 12 pontos. As decisões:
1. **O reajuste sai**, opção (a), em definitivo; a (c) também. Ela mediu
   antes de responder: o déficit do reajuste sobrevive a todas as receitas,
   porque o orçamento de épocas transfere entre 80% e 100% das linhas, mas o
   estado de convergência não. A assimetria com os clássicos se conserta do
   outro lado: eles entregam também o modelo nas mesmas linhas das redes,
   com o de 100% ao lado.
2. **A receita está aprovada**, com três acréscimos: declarar o plano B
   agora, pôr 4.000 épocas na grade e contar com a receita mudando os quatro
   conjuntos.
3. **A previsão do platô falhou** (p = 0,87 entre os `c`); o que concentra as
   paradas é a partição. As 5 partições ruins do Mango ficam, declaradas, e
   a fold de parada única vai para as limitações.
4. **iPLS:** desempate pelo menor número de bandas retidas (não pelo
   `int_num`), aviso de borda duplo, `scale = TRUE`, `"min"` declarado; não
   alargar a grade.
5. **GA-PLS:** (população, gerações) é sensibilidade de dois pontos; a
   densidade 0,1 fica, declarada, e o Jaccard dele se lê contra o acaso
   casado em tamanho.
6. **CARS fiel:** a amostra com pico fica, e o colapso é resultado de
   robustez.
7. **Banda 663:** sai, com o motivo escrito antes de medir o efeito.
8. **δ:** principal em RMSEP relativo ao `MeanArm`, secundário em R².
9. **ADRs 018 a 022:** `k` do piloto; Jaccard do acaso ao lado; prior como
   resultado; média mais dispersão; `seed_algo` diagonal; t com bootstrap ao
   lado; Friedman com 4 blocos, descritivo; α = 0,05; grade em
   `seed_split` 100–129; vírgula, PDF e figura 3 pela média.
10. **Janelas:** ±25 nm no NIR, ±10 cm⁻¹ no Raman, só o alvo na métrica
    principal.
11. **OpenBLAS:** fica o BLAS de referência, e a invariância dos clássicos ao
    BLAS entra na proveniência.
12. **A ordem:** banda 663, reajuste e clássicos nas mesmas linhas, iPLS,
    receita, PROTOCOLO para congelamento, e só depois `c_TOST`, varredura e
    grade.

E a frase do fim: "Continue medindo antes de aceitar o que eu digo." Juntei
tudo num checklist temporário (`docs/tarefas_orientacao_25_11.md`), a ser
apagado quando cada item estiver registrado aqui, nos ADRs ou no PROTOCOLO.

### A banda 663 sai do eixo (passo 1)

Escrevi o motivo no ADR 007 **antes** de medir qualquer efeito (adendo de
25/11): depois do SNV, a banda 663 mede o fator de escala do espectro, e não
a amostra. A orientação mandou aplicar a mesma regra às bandas da ponta "se
se comportarem igual", e medi antes de mexer
(`scripts/conferir_bandas_ponta_bioprocess.py`, dados crus): as bandas do
início do eixo não têm pico, e só a última, a 1.869, tem pico fixo (96% dos
espectros, réplicas a 0,057). Mas ela **não** se comporta igual: a altura
acompanha a glicose (−0,25, contra −0,07 na 663). Pela regra, a 1.869 fica,
e a pergunta vai à orientação.

A retirada está em `_load_bioprocess`, antes do `sha256`, com uma trava que
falha se o eixo da fonte mudar ou se o pico sumir; o eixo vai de 1.870 para
1.869 bandas. Os sete scripts de conferência que indexam bandas pelo número
passam `load("bioprocess", drop_artifact_bands=False)`, para continuar
reproduzindo as saídas de 19/11. Testes: só a 663 sai, as duas travas, e a
opção só vale no bioprocess; a mutação na retirada foi pega por 3 testes. Suíte: 354 passaram, 1 pulado. O efeito sobre o R² ainda não foi
medido (item 1.5, com o escopo a decidir).

### Os documentos da resposta

- **PROTOCOLO:** a ressalva do platô corrigida; as 5 partições ruins do
  Mango declaradas e mantidas; a fold de parada única nas limitações; o δ em
  RMSEP relativo, isto é, dividido pelo RMSEP médio do `MeanArm` de cada
  conjunto (Gasoline 1,4772; Tecator 12,6753; Mango 2,4585; bioprocess
  6,2422), e em R²; o teste t com bootstrap e α = 0,05.
- **ADR 015** (sensibilidade de dois pontos, densidade, Jaccard contra o
  acaso), **016** (colapso do CARS fiel como robustez), **018** (`k` do
  piloto), **019** (Jaccard do acaso, prior, dispersão), **020** (os cinco
  itens), **021** (grade 100–129, diagonal, BLAS na proveniência) e **022**
  (figuras), cada um com a seção de 25/11.
- **`janelas_quimicas.md`:** a seção "Decidido pela orientação".
- **Status:** nenhum ADR passou a "aceito". A orientação escreveu
  "aprovado" em itens soltos (018/2, 018/4, 019/2, 019/3, 020/5, 021/3, a
  receita, o piloto do bioprocess), e não "aceito" em ADR nenhum; os
  status seguem a palavra dela.

### Código pequeno: janelas por unidade e a dispersão do Jaccard

- **Janelas:** `windows()` passou a usar a meia largura declarada por
  unidade do eixo (`HALF_WIDTH`: 25 em nm, 10 em cm⁻¹); um teste confere que
  a unidade declarada de cada conjunto é a do eixo carregado. Duas mutações
  pegas.
- **Reprodutibilidade:** `reproducibility_spread` devolve, por braço, a
  média do Jaccard entre os grupos, o desvio-padrão amostral e o número de
  grupos; a `reproducibility` antiga ficou igual. A primeira versão do
  teste tinha 2 grupos, em que média e mediana coincidem, e a mutação
  "mediana no lugar da média" passava; com 3 grupos ela é pega.

Suíte no fim do dia: 361 passaram, 1 pulado.

## 2026-11-26

### O reajuste sai da rede (passo 2 da resposta de 25/11)

A orientação decidiu em 25/11: sem reajuste, em definitivo (ADR 017, seção
de 25/11). Tirei o reajuste do `GateArm.fit`: a rede volta a treinar uma vez,
nas 4 folds internas que não são a de parada, parando pela fold de parada e
ficando com a melhor época; `n_fits` volta a 1; a receita configurável fica.
O `tests/test_gate.py` voltou byte a byte ao de `cd68ddb`, o último antes do
reajuste, e o `rodar_grade_final.py` voltou a conferir o R² das redes contra
a varredura de 12/11.

**Conferência.** A varredura de 12/11 foi gravada antes de o reajuste
existir, então, sem ele, os números têm de voltar exatamente. Voltaram: as
76 redes da `seed_split` 0 da varredura (B3, B2' e B5, nos quatro conjuntos;
o bioprocess com o eixo completo, como na varredura) dão R², `d` e melhor
época iguais até a 6ª casa, com `n_fits` = 1. A conferência do
`rodar_grade_final.py`, rodada sobre o ensaio de 17/11 (com o reajuste),
acusou o R² das 57 redes e o `d` das 30 de porta treinável, e deixou passar
os clássicos. Três mutações (prior de todas as linhas, dois ajustes,
padronização do treino inteiro), todas pegas. Suíte: 357 passaram, 1 pulado
(os 4 a menos são os testes do reajuste).

### Os clássicos nas linhas das redes: (a) ou (b)?

A outra metade do passo 2: os clássicos passam a entregar também o modelo
ajustado nas mesmas 4 folds que as redes usam. A mensagem deixa duas
leituras: (a) as bandas do modelo de 100% com o PLS reajustado nas 4 folds;
(b) a seleção também feita nas 4 folds. Medi antes de escolher
(`scripts/medir_classicos_80_100.py`, `results/medida_classicos_80_100.csv`;
`seed_split` 0 do Tecator, do Gasoline e do Mango, seis braços; piloto):
- os modelos de 100% batem com os CSVs das 30 partições;
- a seleção da (b) é a que a busca já faz na fold 0 para o hiperparâmetro
  escolhido, nos 15 casos (os cinco braços que selecionam, nos três
  conjuntos): as duas custam o mesmo, um PLS a mais;
- |ΔR²| entre (a) e (b) ≤ 0,007, sem direção;
- iPLS e VIP dão as mesmas bandas nos dois modelos (Jaccard 0,98–1,00),
  menos o iPLS no Gasoline (0,67, de 80 para 120 bandas); no GA-PLS e no
  CARS o Jaccard entre 100% e (b) fica entre 0,12 e 0,42, a mesma faixa de
  duas sementes nas mesmas linhas no ensaio de 17/11 (0,07 a 0,50).

## 2026-11-27

### Os clássicos entregam dois modelos (opção (b))

Com custo e desempenho iguais, fiquei com a (b), a leitura estrita de "todo
modelo entregue vê as mesmas linhas": nenhuma banda do modelo das 4 folds
viu a fold de parada. Fica para confirmar com a orientação, junto com a
pergunta de qual modelo dá a seleção do Jaccard e do `k` (por ora, o de
100%).

- `FitRowsModel` e `fit_rows_model` nos seis braços clássicos; o modelo de
  100% não mudou (R² igual aos CSVs, `n_fits` com um a mais, e o de 80%
  igual à medida da (b), nos 12 casos do Tecator e do Gasoline).
- `Result` com os campos `*_fit_rows`, gravados e lidos pelo executor
  (arquivo antigo volta com None); nas redes, são o próprio modelo.
- A decomposição usa o modelo das 4 folds por padrão (`model="fit_rows"`),
  o de 100% com `model="full"`, e recusa campo ausente nos braços da conta
  em vez de trocar de modelo em silêncio. Os scripts que decompõem
  resultados antigos passam `model="full"`.
- Uma falha minha, achada na conferência: a primeira versão recusava campo
  ausente em qualquer braço, até nos que não entram na conta (o CARS, o
  `MeanArm`). Corrigi, com teste.
- Testes de ponta a ponta no Tecator: clássico e rede recebem a mesma fold
  0, e cada termo da decomposição é a diferença exata dos R² dos modelos
  das 4 folds, com a soma fechada. Mutações: 5 no modelo das 4 folds, 6 no
  `Result`, no executor e na decomposição, 3 de ponta a ponta, todas pegas.
  Suíte: 377 passaram, 1 pulado.

### O ensaio da grade refeito

Rodei o ensaio de novo, em pasta nova (`results/grade_ensaio_27_11`; o de
17/11 ficou em `grade_ensaio`): 243 de 243, 0 erro, 18,5 min, e a
conferência sem problema (clássicos iguais aos CSVs com um ajuste a mais,
redes iguais à varredura de 12/11 também no R², decomposição fechada, hash
do Tecator, nenhuma réplica idêntica, `k` 14, 60 e 132 como antes). Contra o
ensaio de 17/11, os 36 clássicos têm predições idênticas, e as 207 redes
mudaram. B4 − A1 na partição 0 (piloto, só leitura): Tecator −0,0035 →
−0,0039; Gasoline −0,0223 → −0,0101; Mango −1,3424 → −0,2554. No Mango, quase
toda a diferença vem de tirar o reajuste.

O `.gitignore` passou a incluir `results/medida_classicos_80_100.csv`, que um
teste lê.

## 2026-11-30

*(Entrada escrita em 01/12, ao notar que o dia 30/11 tinha ficado sem
registro no DIARIO; os detalhes e as contagens estão nos itens 3.1 a 3.6 do
checklist de 25/11 e no ADR 012, de onde vêm os números abaixo.)*

### O iPLS na forma decidida em 25/11

- **Desempate pelo menor número de bandas** (`fewest_bands_within_one_se`,
  agora em `base.py`); o antigo fica como `tie_break="smallest_int_num"`.
  Medido no piloto (Tecator e Gasoline, partições 0–4): a escolha muda em 9
  de 10, quase sempre para a borda de cima da grade de `int_num`; bandas
  menos numerosas; R² parecido em 7, com quedas na Gasoline (partição 1:
  0,9805 → 0,8876; partição 2: 0,9745 → 0,9418).
- **`scale = TRUE`** repassado ao `mdatools` na busca e no ajuste final.
  Com `scale=False` os 10 casos batem com os CSVs; com `TRUE`, o Tecator
  igual em 3, a Gasoline muda nas 5.
- **Aviso de borda duplo** (`int_num_edge` e `n_bands_edge`).
- **`NCOMP_SELCRIT = "min"` passado explicitamente.** O ADR 012 dizia que o
  parâmetro estava exposto, e ele nunca foi passado (valia o default, que é
  o mesmo "min"; conferido). Corrigido no ADR.
- Regressão no Tecator real, partição 0: a versão antiga reproduz o CSV de
  produção (R² 0,955589, `n_ajustes` + 1); a nova dá `int_num` 30, as
  bandas {13, 14, 15, 34, 35, 36}, as duas bordas e R² 0,964297.
- Os 5 scripts antigos do iPLS pedem `scale=False` e o desempate antigo,
  para reproduzir o que está escrito antes.
- Suíte ao fim do dia: 384 passaram, 1 pulado.

### O piloto clássico refeito: Tecator e Gasoline

`rodar_bracos_30_particoes.py` ganhou `--versao` (grava em CSV novo, sem
tocar no piloto antigo) e as colunas `int_num` e `bordas`. Tecator e
Gasoline nas 30 partições (`_30_11`): PLS, GA-PLS, CARS e CARS fiel iguais
ao piloto antigo com `n_ajustes` + 1, e o VIP igual à conferência da grade
nova, em 30/30 nos dois. iPLS: bandas medianas 20 → 8 (Tecator) e 160 → 48
(Gasoline); R² novo − antigo mediano +0,0013 e +0,0007, com uma partição da
Gasoline em −0,170. O Mango começou (partições 0–3) e continuou na noite
de 30/11 para 01/12 (entrada de 01/12).

## 2026-12-01

### O piloto clássico refeito (rodada da noite de 30/11 para 01/12)

O piloto clássico refeito nas `seed_split` 0–29, com o código final de
25/11 (banda 663 fora, iPLS com `scale = TRUE` e desempate por menos bandas,
modelo das 4 folds), gravado sem tocar no piloto antigo
(`results/bracos_<conjunto>_30_particoes_<versão>.csv`):

- Tecator e Gasoline (`_01_12`, com as colunas `int_num` e `bordas`):
  iguais aos de 30/11 em 180/180 linhas. Borda do iPLS: dupla em 19 de 30
  no Tecator e em 4 de 30 na Gasoline.
- Mango (`_30_11`), completo: PLS, GA-PLS, CARS e CARS fiel iguais ao
  piloto antigo com `n_ajustes` + 1 em 30/30; VIP igual à conferência da
  grade nova em 30/30. iPLS com `int_num` 10 (borda de baixo) em 23 de 30 e
  nenhum na borda de bandas.
- Bioprocess sem o iPLS (`_30_11`): partições 0–18, parado no prazo.

O bioprocess parou duas vezes por falta de memória no WSL. A causa: o
`ProcessPoolExecutor` reaproveitava os processos, e a memória acumulava de
uma partição para a outra (10,4 GB na 1ª leva, 15,6 GB de 16 GB na 2ª).
Depois de cada OOM, o serviço do WSL caía até um `wsl --shutdown`. Correção
em `scripts/rodar_bracos_30_particoes.py`: um processo novo por partição
(`max_tasks_per_child=1`); nenhum número muda. Depois dela, pico de 10,5 GB.
Suíte: 384 passaram, 1 pulado.

### O `k` escrito no PROTOCOLO

Pela regra do ADR 018 (`paired_k`: média agrupada do tamanho das seleções
do iPLS, VIP, GA-PLS e CARS `protocolo`, nas 30 partições do piloto), com o
piloto refeito: Tecator 14, Gasoline 61, Mango 137. O bioprocess fica
pendente até o piloto dele fechar. No ensaio de 27/11, com o piloto antigo,
eram 14, 60 e 132: a mudança vem do iPLS novo e da grade nova do VIP. Os
tamanhos são os do modelo de 100% das linhas; se a decisão em aberto 16
mandar usar o das 4 folds, o `k` é recalculado pela mesma regra.

### A receita: o 4.000 e o plano B (item 4.1)

Os dois acréscimos que a orientação pediu em 25/11 antes de rodar a
escolha da receita, em `src/tcc/recipe_selection.py`:

- **4.000 épocas, paciência 400**, na grade de orçamento: dez candidatos.
  Sem ele, o 2.000 que o Mango parece precisar seria escolhido na borda.
- **Plano B**, na regra dela: se nenhum candidato for admissível, fica o
  de menor número de treinos com a melhor época dentro da paciência, com a
  contagem declarada (`plan_b` e `early_stops` na saída de `choose()`).
  Duas leituras minhas, a confirmar (decisão em aberto 21 do PROTOCOLO): o
  filtro de `d_s / g_s` continua valendo no plano B, porque é ele que pega
  o treino quebrado; e o empate na contagem vai à regra de um erro-padrão.

Conferido em quatro casos montados (plano B, empate, nenhum no filtro 1,
escolha normal na borda de 4.000). Testes ajustados às contagens e à borda
nova. Suíte: 384 passaram, 1 pulado, a mesma contagem.

A suíte da tarde travou numa conexão ao Hugging Face: depois do reinício
do WSL, o DNS resolve mas nenhuma conexão TCP sai do WSL (o Windows tem
rede). Os dados estão em cache, e a suíte rodou com `HF_HUB_OFFLINE=1
HF_DATASETS_OFFLINE=1`. Um teste que depende de rede para ler dado em cache
é fragilidade a resolver.

### Testes e mutações do plano B (item 4.2)

Oito testes novos em `tests/test_recipe_selection.py` (13 → 21): o 4.000
com paciência 400; a escolha normal não é plano B e declara contagem 0; um
candidato admissível sempre ganha de qualquer um do plano B, mesmo pior no
RMSE; o plano B pega a menor contagem e a declara; ele mantém o filtro de
`d_s / g_s`; o empate na contagem vai à regra de um erro-padrão; sem nenhum
candidato no filtro 1, `None`; e o plano B nunca escolhe com contagem zero.

Oito mutações, todas pegas, com o arquivo restaurado e o hash conferido:
tirar o 4.000; plano B sem o filtro 1; plano B pelo menor RMSE em vez da
contagem; `plan_b` sempre falso; contagem declarada sempre 0; empate sem a
regra de um erro-padrão; `<` no lugar de `<=` na janela da paciência; plano
B devolvendo candidato sem filtro nenhum. Suíte (offline, a rede do WSL
segue fora): 392 passaram, 1 pulado.

### O script da escolha da receita (item 4.3)

`scripts/escolher_receita.py`: roda os quatro braços da decomposição de
rede (B1, B2, B3, B4-limpo) com cada um dos dez candidatos, nas `seed_split`
0–29 com `seed_algo` 0, pelo `evaluate()`, e grava só o que a escolha usa:
o RMSE na fold de parada na melhor época, a melhor época e, no B4-limpo, o
`d`, o `g` e o `d/g`. Nenhuma métrica de teste é gravada nem impressa. O
`resumo` monta os `CandidateResult` (o RMSE de cada partição é a média dos
quatro braços) e chama `choose()`, com o plano B.

Ensaio no Tecator, partições 0 e 1, receitas `artigo` e
`lr0.01_e500_p50` (`results/ensaio_receita_01_12.csv`): o B4-limpo com a
receita do artigo repete o `results/c_tost.csv` de 12/11 em `d`, `g`, `d/g`,
melhor época e épocas, nas duas partições. A média, o erro-padrão e o
limite do resumo batem com a conta à mão. Apaguei um braço do CSV e rodei de
novo: só ele rodou, com o mesmo valor.

Estimativa do 4.4 antes de rodar, no pior caso (todo treino até o fim do
orçamento, com os ms por época do `c_tost.csv`): 41 h de CPU, cerca de
10,3 h com 4 processos; o bioprocess é três quartos disso.

Uma diferença de contagem a registrar: a orientação falou em "570 por
candidato" ao propor o plano B, que era o número de treinos da varredura de
`c` (19 braços × 30). A escolha, como o PROTOCOLO declarou em 17/11, roda 4
braços, então são 120 treinos por candidato e conjunto. A regra do plano B
não muda com isso.

### A escolha da receita: primeira rodada travou (item 4.4)

Começou às 18:51, depois da suíte com rede, pelo Tecator (300 tarefas; os
orçamentos de 4.000 épocas primeiro). Meio minuto depois o pool parou em 32
tarefas, exatamente 4 processos × 8 tarefas cada, e ficou parado até o
prazo das 22:20, sem erro e com a máquina ociosa (carga 0, memória livre).

A causa, medida: no Python 3.12.3 do WSL, o `ProcessPoolExecutor` com
`max_tasks_per_child` maior que 1 trava quando os processos chegam ao limite
e precisam ser trocados. Reproduzido fora do TCC, com uma função que só
dorme 0,05 s, 4 processos e 60 tarefas: com 2, 4 e 8 tarefas por processo
trava sempre; com 1 termina. O `rodar_bracos_30_particoes.py` usa 1 e
rodou a noite inteira; o `escolher_receita.py` tinha ficado com 8.
Corrigido para 1 (`TAREFAS_POR_PROCESSO`, com o motivo no comentário).
Conferido: 8 tarefas do Tecator com 4 processos, todas terminaram.

O que ficou gravado em `results/escolha_receita.csv` vale (cada linha só
entra quando os 4 braços da tarefa terminam, e a retomada pula o que já
está lá):
- Tecator, `lr0.01_e4000_p400` e `lr0.003_e4000_p400`, partições 0–15;
- Tecator, `artigo`, partições 0–7 (as 8 da conferência da correção).

Conferência dos valores:
- B4-limpo com a receita do artigo contra `results/c_tost.csv` (12/11):
  d, g, d/g, melhor época e épocas iguais nas 8 partições;
- os 4 braços com a receita do artigo, partição 0, contra o ensaio da
  grade de 27/11 (`seed_algo` 0): melhor época e RMSE na fold de parada
  iguais nos 4;
- nenhuma linha repetida.

Primeira observação, ainda sem escolha (faltam candidatos e partições):
os dois candidatos de 4.000 épocas param cedo no Tecator. Em 64 treinos
cada (16 partições × 4 braços), a melhor época ficou dentro da paciência
(≤ 400) em 18 (`lr0.003`) e 21 (`lr0.01`) treinos, nos quatro braços.
O artigo, nas 8 partições, nenhum. Pelo filtro 2, os candidatos de
4.000 épocas já não são admissíveis no Tecator.

Falta o resto do 4.4: Tecator (oito candidatos e as partições que faltam),
Gasoline, Mango e bioprocess. Retoma com o mesmo comando, de onde parou.

## 2026-12-02

### A escolha da receita: Tecator, Gasoline e Mango (item 4.4)

Rodada da noite, de 02:40 em diante, com o pool corrigido (um processo por
tarefa). Um conjunto de cada vez: Tecator terminou às 02:46, Gasoline às
02:53, Mango às 03:42; o bioprocess começou às 03:42. Às 02:39 a rodada
começou com prazo 10:15 e foi parada e retomada às 02:40 com prazo 11:15,
a pedido; perdeu só as tarefas em andamento, refeitas pela retomada.

Conferência dos três conjuntos:
- completude: 1.200 linhas cada (10 receitas × 30 partições × 4 braços),
  nenhuma repetida;
- B4-limpo com a receita do artigo contra `results/c_tost.csv` (12/11):
  d, g, d/g, melhor época e épocas iguais em 30/30 nos três;
- os 4 braços com a receita do artigo, partição 0, contra o ensaio de
  27/11: 4/4 no Tecator e no Gasoline. No Mango não há o que comparar: o
  ensaio de 27/11 rodou as redes do Mango em modo de ensaio (braços com
  `[ensaio]` no nome), não na forma da escolha.
- a escolha refeita à mão, pela regra declarada, a partir da tabela do
  `resumo`: mesma receita e mesmo limite nos três.

Resultado (`python -B escolher_receita.py resumo`; RMSE na fold de parada,
média das 30 partições, média dos 4 braços):

| Conjunto | Escolha | Plano B | Admissíveis | Limite de 1 EP | Borda |
|---|---|---|---|---|---|
| Tecator | `lr0.01_e1000_p100` | não | 3 de 10 | 1,5816 | lr na inferior |
| Gasoline | `artigo` | sim (14 paradas cedo) | 0 de 10 | 0,2967 | as duas inferiores |
| Mango | `lr0.003_e4000_p400` | não | 5 de 10 | 0,9741 | as duas superiores |

O que explica cada uma:
- Tecator: os candidatos de 2.000 e 4.000 épocas param cedo (13 a 33
  treinos) e três deles passam de 5× na faixa de d/g. Entre os admissíveis,
  o de 1.000 épocas tem o menor RMSE (1,5340) e é o único dentro de um
  erro-padrão. O artigo cai pelo filtro 2 por 1 treino só.
- Gasoline: todos os dez têm treinos com a melhor época dentro da
  paciência (14 a 94), então vale o plano B. Fica fora só o
  `lr0.003_e4000_p400` (faixa de d/g 10×); dos outros, o artigo tem menos
  paradas cedo (14) e é escolhido. As 14 são todas do B1 (`mlp_full`),
  como o ensaio de 27/11 já mostrava (melhor época 28 e 27 com a paciência
  30). Os candidatos maiores dão RMSE menor (0,2267 contra 0,2826), mas o
  plano B olha primeiro as paradas cedo.
- Mango: o artigo cai pelos dois filtros (faixa de d/g 66,6×, a mesma do
  `c_tost.csv`, e 20 paradas cedo). O de 4.000 épocas com lr 0,003 é
  admissível e o de menor RMSE entre os admissíveis (0,9677), e é o único
  dentro de um erro-padrão.

Avisos de borda, que o `choose()` emite como declarado: no Mango a escolha
ficou na borda superior nos dois eixos (4.000 épocas, o maior orçamento, e
lr 0,003). Os RMSE ainda caíam do 2.000 para o 4.000 no Mango (1,10 para
0,97). Isso vai para a orientação junto com o plano B do Gasoline.

### A escolha da receita: bioprocess (item 4.4 completo)

O bioprocess terminou às 06:24, na primeira tentativa, sem nenhuma parada.
O 4.4 está completo: 4 conjuntos × 10 receitas × 30 partições × 4 braços,
1.200 linhas por conjunto, nenhuma repetida.

| Conjunto | Escolha | Plano B | Admissíveis | Limite de 1 EP | Borda |
|---|---|---|---|---|---|
| Bioprocess | `lr0.003_e500_p50` | não | 6 de 10 | 1,8515 | lr na superior |

Os seis admissíveis são os de até 1.000 épocas; os de 2.000 e 4.000 param
cedo (35 a 93 treinos), quase tudo nos braços com peso por banda (B2, B3 e
B4-limpo). Nenhum passa de 1,8× na faixa de d/g. O menor RMSE entre os
admissíveis é o `lr0.003_e1000_p100` (1,8234); dentro de um erro-padrão
ficam ele, o `lr0.01_e1000_p100` e o `lr0.003_e500_p50`, e o mais barato é
o de 500 épocas. As diferenças entre todos os dez são pequenas (1,81 a
1,93). Escolha refeita à mão a partir da tabela do `resumo`: a mesma.

**O B4-limpo do artigo no bioprocess não repete o `c_tost.csv` (0/30), e a
causa foi medida.** O `c_tost.csv` é de 12/11, com o eixo inteiro (1.870
bandas); a banda 663 saiu do bioprocess em 25/11 (adendo ao ADR 007), e a
escolha roda com 1.869. Conferido rodando o B4-limpo com a receita do
artigo nas partições 0 e 4 dos dois jeitos:
- com o eixo inteiro (`load(..., drop_artifact_bands=False)`): d/g 0,085943
  e 0,132650, melhor época 115 e 170, exatamente o `c_tost.csv`;
- sem a banda 663: 0,123500 e 0,107035, épocas 151 e 127, exatamente a
  rodada nova.
A diferença é só a retirada da banda. A consequência a registrar: o
`c_tost.csv` do bioprocess é de antes da banda 663 sair; o `c` do TOST
calculado com ele não é o do eixo de agora. (O ensaio de 27/11 não tem o
bioprocess, então não há o que comparar na partição 0.)

Resumo das quatro escolhas:

| Conjunto | Receita escolhida | Como |
|---|---|---|
| Tecator | `lr0.01_e1000_p100` | regra normal |
| Gasoline | `artigo` | plano B (nenhum admissível) |
| Mango | `lr0.003_e4000_p400` | regra normal, borda superior nos dois eixos |
| Bioprocess | `lr0.003_e500_p50` | regra normal |

Para a orientação: o plano B no Gasoline, a borda superior no Mango e o
`c_tost.csv` do bioprocess anterior à retirada da banda 663.

### A receita por conjunto no PROTOCOLO (item 4.5)

Subseção "A receita escolhida" na seção da receita do PROTOCOLO: a tabela
das quatro escolhas (receita, como, admissíveis, RMSE e erro-padrão, limite,
paradas cedo, faixa de d/g), o plano B do Gasoline com a contagem declarada
(14 de 120) e a observação de que a regra literal da orientação daria a
mesma receita, a borda do Mango e as consequências (a receita do artigo
fica só no Gasoline e no modo da literatura; os `c_TOST` são medidos de
novo). Em "Decisões em aberto", adendo à 21 e a pergunta 22 (a borda do
Mango: fica ou a grade se estende).

### O `k` do bioprocess vai pendente

Decidido pelo Rodrigo: o PROTOCOLO vai para congelamento com o `k` do
bioprocess pendente, escrito como "sai da regra quando o piloto terminar".
Medido antes, para ver se dava para adiantar um número: no piloto antigo
(com a banda 663 e o iPLS antigo), a média dos quatro braços era 334, com o
iPLS em 802 bandas, o VIP em 240, o GA-PLS em 200 e o CARS em 94. No piloto
novo, partições 0–18, o VIP dá 258, o GA-PLS 200 e o CARS 92, e o iPLS não
rodou. Como o iPLS pesa mais que os outros três juntos e mudou de regra em
30/11, qualquer número hoje seria palpite.

### O valor do δ: o próprio piso (pergunta 19)

Decidido pelo Rodrigo, antes da grade final: δ = o próprio piso de ruído de
cada conjunto. Principal, em RMSEP relativo ao `MeanArm` (desvio-padrão ÷
média nas 100 partições): Gasoline 0,1185, Tecator 0,0891, Mango 0,0160,
bioprocess 0,0125 (contas refeitas da tabela do piso: 0,11847, 0,08906,
0,01599, 0,01253). Secundário, em R²: o desvio-padrão do R² do `MeanArm`
(0,1466, 0,0517, 0,0023, 0,0030).

O motivo: é o menor δ que a regra do PROTOCOLO permite (abaixo do piso é
ruído de partição); é o lado conservador contra a tese, que é deflacionária
(δ maior facilita declarar equivalência); e não acrescenta número livre, porque
um δ acima do piso pediria uma justificativa de relevância prática para a
qual não há medida nem fonte lida. Os valores já estavam medidos e não
dependem de resultado de braço.

O PROTOCOLO dizia que o piso era limite inferior "não o próprio δ", e que o
δ consideraria o custo/benefício prático. A frase ficou registrada, marcada
como substituída em 02/12. O código não muda: o `tost()` recebe o δ como
argumento. Vai à orientação para confirmação, com o protocolo.

### Trechos desatualizados do PROTOCOLO e do checklist (antes de mandar)

Conferência do TCC 1 contra o pipeline (Estágios 0–4, fatia mínima,
protocolo congelado com δ, piloto). Os critérios dos Estágios 0, 1, 3 e 4
têm teste; a fatia mínima foi além (decomposição inteira no Tecator); o
piloto cobre os quatro conjuntos. Faltam o congelamento, o portão do
Estágio 2 (pergunta 11) e duas perguntas de 21/09 sem resposta (ADR 007,
aprovação definitiva; ADR 008, R pelo `rpy2`).

Corrigido, sem apagar o texto antigo (cada troca marcada com a data):
- "Status" do PROTOCOLO: dizia que o congelamento esperava a pergunta 14
  (respondida em 12/11); agora diz o que fechou e o que bloqueia (16, 19,
  21, 22 e 11);
- seção "Hipóteses e braços": "Nada aqui foi aprovado" deixou de valer em
  12/11; agora com as palavras da orientação ("aceita", "eu confirmo
  também"), sem trocar o status por "aceito";
- seção "Partição": o ADR 009 aparecia como "proposto, pendente de
  aprovação"; é aceito desde 12/11 (palavra da orientação);
- checklist de reprodutibilidade: situação de 02/12, item 9 com os `k`, e
  "O que falta" refeito.

Ficou como está, de propósito: o título "Partição (provisório)", porque a
estratificação por quantil de `y` continua "em aberto" na seção e não está
na tabela de decisões em aberto.

### Escopo do congelamento e a estratificação

Decidido pelo Rodrigo: o PROTOCOLO congela quando o que é do TCC 1 pelo
pipeline estiver correto (Estágios 0 a 4, δ, piloto); o que é do TCC 2 e
estiver em aberto fica declarado e o protocolo é reaberto depois, com cada
mudança declarada, antes da grade final. Escrito no "Status" do PROTOCOLO.
Pela regra, bloqueiam: a estratificação (Estágio 0), a pergunta 11 (portão
do Estágio 2), o ADR 007 (Estágio 1), o ADR 008 (Estágio 2) e a confirmação
do δ. Ficam para reabrir: 16, 21, 22, o `k` do bioprocess, 17, 18 e 20.

Estratificação por quantil de `y`: **não**, decidido pelo Rodrigo. Motivo
medido: o piso de ruído das 100 partições do `MeanArm`, e o δ, que é o
próprio piso, saíram da partição sem estratificação (`_split_train_test` em
`src/tcc/protocol.py` é uma permutação por grupos); estratificar mudaria as
partições e pediria medir de novo o piso e o δ. A seção "Partição" deixou
de ser provisória.

### Busca de valores publicados para o portão do Estágio 2 (pergunta 11)

Busca na web (02/12), por iPLS, VIP e GA-PLS no Gasoline (60 amostras,
octano, 401 bandas) e no Tecator (gordura). Achado e conferido no PDF:

- **Zhong et al. (2023), *Molecules* 28(15):5672, Tabela 3, Gasoline** (a
  mesma referência do CARS, ADR 016), lida no texto do PDF:
  FULL-PLSR RMSEP 0,180 (401 variáveis, 6 componentes); **VIP-PLSR RMSEP
  0,184 (82 variáveis, 6 componentes)**; **BIPLS RMSEP 0,144 (162
  variáveis, 3 componentes)**; CARS-PLSR 0,240 (7, 4). Divisão: 45/15 pelo
  Kennard-Stone (Seção 4.3). Regra do VIP, na introdução: variável
  significativa quando a média do VIP e um desvio-padrão do bootstrap passam
  de 1,0. O BIPLS é o iPLS para trás (deixa um intervalo de fora por vez); o
  número de intervalos não é dito. O pré-processamento do Gasoline não é
  dito (a centragem é o padrão declarado na Seção 2.1, para o solvente).
- **Tecator:** nenhum valor publicado de iPLS, VIP ou GA-PLS achado. Um
  candidato, Xu et al. (2007), "Variable-weighted PLS", *Chemom. Intell.
  Lab. Syst.*, pp. 140–143, cita i-PLS, GA e VIP, mas está atrás de
  paywall (403) e o resumo não diz quais conjuntos usa.
- **GA-PLS:** nenhum valor publicado nos dois conjuntos.

Limites da busca: só web, artigos pagos não lidos. Fica escrito como busca
feita, não como prova de que não existe.

### O VIP contra Zhong et al. (2023) (portão do Estágio 2)

`scripts/comparar_vip_zhong.py`, na divisão Kennard-Stone 45/15 do Zhong
(o controle reproduz o PLS completo: 0,150 / 0,252 / 0,180). Três leituras
da regra do VIP declaradas antes de rodar: A (VIP > 1) RMSEP 0,236 com 79
variáveis; B1 (média − dp do bootstrap > 1) mediana 0,223 com 76; B2 (média
> 1) 0,187 com 84 e 7 componentes. Publicado: 0,184, 82 variáveis, 6
componentes. Pelo critério declarado (não acima do publicado), não passa.

Diagnóstico depois de ver o resultado: B2, semente 0, dá 82 variáveis, e
com 6 componentes RMSECV 0,260 e RMSEP 0,184, os três números da Tabela 3.
A diferença é só a escolha de componentes (nossa regra: menor RMSECV, 7
componentes, 0,257; a do artigo admite o ponto de inflexão, 6, 0,260).
Escrito no ADR 014, com a decisão do portão para a orientação.

Decidido pelo Rodrigo: o portão do Estágio 2 (pergunta 11) fecha com o
artigo como evidência, e a pergunta sai da mensagem à orientação. Registrado
no PROTOCOLO, no ADR 014 e no checklist, com os números, inclusive o de que
o critério declarado do VIP não passou e a reprodução exata é do diagnóstico.

### ADR 008: a linguagem dos clássicos era decisão do Rodrigo

O Rodrigo contou que a orientação, em conversa presencial (data não
registrada), disse que a escolha da linguagem dos braços clássicos era
dele, por qual implementação desse valores melhores e corretos. Registrado
no ADR 008 e na pergunta 6 do PROTOCOLO como decisão dele por delegação,
com a evidência do portão do Estágio 2. O status do ADR passou a
"decidido pelo Rodrigo, por delegação da orientação" (nem "proposto", que
sugere pendência, nem "aceito", que sugere aprovação escrita dela). Sai da
mensagem.

### O efeito da banda 663 no bioprocess (item 1.5) e o piloto 3.6 completo

A rodada das partições que faltavam (19–29, sem o iPLS, 3 processos)
terminou às 17:13 com código 0: `results/bracos_bioprocess_30_particoes_30_11.csv`
tem as 30 partições × 5 braços (PLS, VIP, GA-PLS, CARS, CARS fiel). Log em
`results/piloto_30_11_bioprocess.log`.

O efeito, como informação e não como justificativa (a banda saiu pelo
motivo escrito antes de medir, ADR 007): sem a banda menos com a banda,
contra `results/bracos_bioprocess_30_particoes.csv` (piloto antigo, "com a
banda 663 presente"), nas mesmas 30 partições.

| Braço | ΔR² mediano | faixa ΔR² | partições em que o R² sobe | R² mediano (sem / com) |
|---|---|---|---|---|
| PLS | +0,0001 | −0,005 a +0,007 | 16/30 | 0,886 / 0,885 |
| GA-PLS | −0,0015 | −0,164 a +0,016 | 9/30 | 0,882 / 0,881 |
| CARS | +0,0009 | −0,002 a +0,006 | 24/30 | 0,894 / 0,893 |
| CARS fiel | −0,0027 | −0,137 a +0,321 | 11/30 | 0,856 / 0,854 |
| VIP | −0,0021 | −0,020 a +0,003 | 12/30 | 0,883 / 0,884 |

No PLS, GA-PLS, CARS e CARS fiel a única diferença entre as duas rodadas é
a banda (no Tecator e no Gasoline esses quatro repetiram o R² antigo em
30/30). No VIP a diferença mistura a banda com a grade nova do braço.
Leitura: o efeito mediano fica abaixo de 0,003 de R² em todos os braços;
as faixas largas do GA-PLS e do CARS fiel são desses braços estocásticos
(seleção muda de partição para partição), não de um efeito sistemático. O
iPLS do bioprocess não rodou (cerca de 22 h); com ele sai o `k` do
bioprocess, que segue pendente.

## 2026-12-03

### Status do PROTOCOLO: 16, 21 e 22 não bloqueiam

Varredura depois do envio: o primeiro parágrafo do Status do PROTOCOLO
ainda dizia que o congelamento esperava "as decisões em aberto que o
bloqueiam (16, 19, 21 e 22)", o que contradizia o parágrafo do escopo logo
abaixo (o que é do TCC 2 não bloqueia). Corrigido no PROTOCOLO e no item 1
de "O que falta" do checklist, e na coluna "o que bloqueia" da pergunta 22
(dizia "Congelamento do protocolo"; agora a grade final): o congelamento espera só a resposta ao
pedido de 02/12 (congelar, confirmar o δ, aprovar o ADR 007). A versão
mandada à orientação em 02/12 tem a frase antiga. Suíte inteira antes da
correção (só texto mudou): 392 passaram, 1 pulado.

### Varredura final antes dos slides

Conferido contra o pipeline (Estágios 0–4, checklist de reprodutibilidade)
e contra os arquivos: a escolha da receita recalculada do
`results/escolha_receita.csv` dá as mesmas quatro receitas da tabela do
PROTOCOLO; o `k` recalculado dos três CSVs do piloto dá 14, 61 e 137
(médias 13,59, 60,92, 137,42), igual ao PROTOCOLO; o `p` dos quatro
conjuntos (100, 401, 281, 1.869) igual à tabela do `k`. Status dos ADRs
pela palavra da orientação (nenhum novo "aceito"). Corrigido um trecho que
ficou para trás na seção do `k`: dizia que faltavam as partições 19–29 dos
braços baratos do bioprocess, que terminaram em 02/12.
