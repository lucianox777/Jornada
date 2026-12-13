# Mandato V9 incremental até o aceite E2E e a escala

> **Precedência operacional posterior,13/12/2026:** [fechamentoE2E e matriz completa](Matriz_Aceite_E2E_Incremental_20261213.md), preservandoP3/P4/A/D e seus limites. A frente inferior0,05 permanece suspensa. A autorização excepcional funcional única≤30min não cobre repetir10k nem ultrapassar6hB; A/P5 intactos. [Preparo70k](Plano_Escala_70k_20261213.md) não autoriza execução ou transferência de estado.

**DECIDIDO pelo PO em 04/12/2026.** Refazer no regime INCREMENTAL os dois aceites E2E e prosseguir para a escala. Autonomia total em DEV dentro dos limites abaixo.

Esta versão substitui os planos anteriores nos pontos de conflito. A linha de base histórica da série permanece na [#1851](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7397309887).


## Retomada, orçamento por finalidade e escala diagnóstica até 100k

**DECIDIDO pelo PO em 06/12/2026.** P4 está integrado e validado pela #2030. A #2031 tem evidência de candidata. A pausa anterior por cota foi superada. Este aditivo prevalece quanto ao perímetro de despesas, ao desenho inicial de P5 e à espera por CI. Os demais critérios continuam vigentes. [Checkpoint de partida](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7452784070).

**Orçamento.** Reconciliar por run, tentativa e job, preservando recibos, preparos, falhas e interrupções. Manter três contadores: A, medições dedicadas com teto cumulativo de 48 horas-runner; B, engenharia e CI rotineira obrigatória; C, consumo efetivo A+B. Classificar pela finalidade pré-registrada. CI completa manual e smokes canônicos pertencem a B. Job misto inseparável com medição dedicada pertence integralmente a A. Não transferir campanhas para CI. Publicar a ponte do perímetro anterior sem reiniciar os contadores. Antes de cada medição, incluir custo já incorrido e em andamento, previsão total, margem vigente de 25%, encerramento e reserva das provas restantes. Se não couber, apresentar alternativa antes do despacho. A autorização de CI cobre suítes aplicáveis e repetições justificadas neste mandato.

**Sequência.** Após integrar esta decisão pelo fluxo protegido, reconciliar e integrar a #2031 por squash com gates aprovados. Validar pós-merge, Diagnostics, instalação, reaplicação, rollback, concorrência e integridade. Executar o confronto classe A nas ordens A, C e B. Conferir em cada corte campos, vínculos, unicidade e multiplicidades contra o oráculo integral, os 168 digests da referência histórica e as provas factuais e funcionais pertinentes. Investigar qualquer divergência sem alterar a régua. Aproveitar referências válidas. Em seguida, implementar em PR própria somente a reancoragem pelo CPF vigente da #2023, com todos os controles e casos discriminantes ali registrados. Exigir regressões 1k e 10k, conformidade das mudanças autorizadas e ausência de regressões externas. Preservar associação CPF/UUID, ordem durável, idempotência, histórico, atomicidade, fatos, Gold, índice, Serving, modelo #38, scorer, limiar e margem. A dispensa dos resíduos do P3 permanece histórica. Registrar o runtime e a referência aceitos.

**P5 diagnóstico.** Após A e D validadas, escolher prospectivamente uma trajetória representativa de estresse pelos custos e perfis do 10k final. Pré-registrar trajetória, população, marcos até 100k, pacotes e paradas. Manter pacotes de prova comparáveis e formar estoque sequencialmente. Separar formação do estoque e custo dos pacotes de prova. Medir duração por fase, leituras, memória, volume, registros e identidades afetados, distinguindo novas origens, versões, confirmações, propagações e pendências reavaliadas. Investigar varreduras globais e custo em função do estoque. Fundamentar viabilidade além de extrapolação linear. Conclusões limitadas à trajetória, ambiente, carga e runtime medidos. Manter a trajetória escolhida mesmo com resultado desfavorável. Uma lacuna que exija outra trajetória requer proposta do menor ensaio adicional. Permanecem obrigatórias as três ordens do 10k.

**Limites e custódia.** Até 330 minutos totais por job, incluindo preparo, comparação, recibos e limpeza. Aplicar 98 minutos por variante somente aos confrontos previstos. Se necessário, pré-registrar custos por bloco contíguo e totais. Antes de avançar entre jobs, provar recuperação e integridade da transferência, mesma população, sequência, gabarito, modelo, runtime, banco, cursor, vínculos e índice; conferir ausência de duplicação e perda de efeitos. Proteger e descartar material privado. Igualdade de contagens é insuficiente. Sem desenho viável, registrar alternativa antes de despachar.

**Continuidade.** Usar um único observador por run com repositório, SHA e tentativa conferidos, preferencialmente `gh run watch <ID> --repo lucianox777/Jornada --interval 300 --exit-status --compact`. A cadência de cinco minutos substitui a anterior. Aproveitar trabalho independente ou aguardar na mesma sessão. Recuperar o observador se falhar, sem inferir resultado, cancelar ou redisparar o workflow. Confirmar jobs, Diagnostics, recibos, digests, custos e condições de aceite antes de prosseguir. Preservar limites de repetição, causas e evidências; distinguir preparo, instrumento, falha funcional e resultado científico. Consolidar correções relacionadas antes dos gates caros.

**Encerramento e matérias reservadas.** Trabalho somente em DEV sintético. Distinguir DECIDIDO, IMPLEMENTADO, INTEGRADO, VALIDADO e ATIVADO. Continuar até P5, determinação do PO ou bloqueio efetivo de governança, segurança, custódia, orçamento, autorização ou ambiente. Em impedimento técnico registrar estado, run, tentativa, SHA, trabalho preservado, próxima ação e condição de retomada. No fechamento da #1851 consolidar implementação, PRs, equivalência, conformidade, qualidade, escala, limitações, A/B/C, saldo e pendências. P6 depende de nova autorização. Modelo, scorer, limiares, margem, critérios científicos, políticas além da #2023, dispensas, ampliação do teto, infraestrutura paga, dados reais, HML, produção, ativação e incidentes permanecem reservados ao PO.

## DECISÕES DO PO (não rediscutir)

**D1.** Retirada do replay histórico operacional; a função passa à infraestrutura de backups e restauração.

**D2.** Campo obrigatório "dataReferenciaCadastral" em cada registro de pessoas.jsonl: carimbo completo de data, hora e fuso (timestamp ISO 8601 com offset), mesmo tipo da dataReferencia do manifesto (DATETIMEOFFSET), em nova versão do contrato. A dataReferencia do pacote também passa a exigir o carimbo completo. Sem data própria, o gestor informa o carimbo do pacote; o Jornada não preenche nem infere. Ausente, inválido ou posterior à dataReferencia do pacote: pacote inteiro REJEITADO por erro de contrato, validado antes de qualquer efeito, inclusive com vários lotes. Em DEV, só a nova versão é aceita após migrar fixtures e geradores.

**D3.** dataReferenciaCadastral fica fora do hash (exclusões de CanonicalJsonHash.ComputePerson). Conteúdo idêntico com carimbo novo é confirmação A7, sem nova versão; conteúdo diferente gera nova versão.

**D4.** Origem persistente (base_pessoa_origem_id, codigo_pessoa_origem):
- O source_as_of de cada nova observação é o carimbo informado, imutável.
- Vigente é o conteúdo confirmado pelo maior carimbo entre as confirmações A7 (inclusão, versionamento e retransmissão registram confirmação).
- Em empate exato de carimbo com conteúdo diferente, prevalece o último admitido na fila (ordem de recebido_em). Esta regra substitui a pendência por empate contraditório de 29/11. Eliminar o consenso entre versões do mesmo carimbo: representante por menor hash, evidência incompleta, decisões divergentes e vigente fora do run.
- Conteúdo de carimbo anterior fica no histórico, sem voto nem veto. UUID e versão interna nunca decidem.
- Todas as versões da origem são a mesma pessoa (DC-ID-01). Quando houver referência confiavelmente estabelecida para a origem, inclusive por informação posterior, resolver por propagação as observações e movimentações históricas pendentes da origem, sem alterar atributos históricos, sem violar vínculos protegidos e sem transformar associação probabilística em evidência determinística.

**D5.** Fila FIFO única por admissão (recebido_em), com um único executor global. Quarentena ou rejeição não param a fila: o cursor avança com recibo auditável e prova de ausência de efeitos parciais; o pacote recuperado volta ao fim da fila. Nenhum pacote é rejeitado por ser mais antigo; só erro de contrato rejeita.

**D6.** Gold: hierarquia documental da decisão de 10/10. Fatos conservam suas datas e continuam associados à observação cadastral da sua entrega. O estado corrente de cada fato é decidido pela data do próprio fato; em empate exato, prevalece o último admitido; chegada tardia vira histórico.

**D7.** Calibrador, modelo #38, scorer, limiar 0,95 e margem 0,5 congelados, no calibrador e no processamento incremental. Não haverá estudo de limiar ou margem.

## AVALIAÇÃO (régua do calibrador)

- Régua principal:
  - FDR na unidade da decisão GOV-V9-FASE-A de 28/11: versão-fonte elegível não protegida RESOLVIDA após r1, agrupada pela base; aceite verdadeiro somente em destino publicado com uma única base, a da fonte. Reutilizar o contador implementado.
  - Recall por fonte com a definição do calibrador (perdas de blocking, abstenções e pendências no denominador; fontes sem contraparte já recebida fora dele), com a reconciliação documentada e testada.
- Indicadores operacionais obrigatórios: métricas por par, fusões, bases divididas, pendências e pessoas-base afetadas.
- Medir cada ordem e cada corte. O consolidado A/B/C é apenas descritivo: as ordens compartilham a população. Apresentar também o pior resultado por ordem.
- Limite superior condicional de FDR por ordem, com o estimador vigente, cap 8 e multiplicidade pré-declarada para a nova família de comparações.
- Denominador zero é não calculável. A referência de comparação é a linha de base do P1; não há piso fixo de recall.

## GATES DE QUALIDADE EM DEV (decisão de 28/11 estendida ao incremental; teto de FDR de 1% inalterado), em cada ordem e corte:
- FDR observado ≤ 1% na unidade de 28/11, quando calculável;
- todas as fusões classificadas;
- zero erros de publicação e propagação, de política de identidade e de precedência temporal;
- vínculos protegidos preservados; cap 8 respeitado; contagens e denominadores reconciliados.
O limite condicional é calculado e publicado. Insuficiência estatística não é reprovação nem certificação; a certificação permanece no TEST lacrado do calibrador.

## CLASSES DE MUDANÇA (o Codex integra sem consultar o PO quando o critério da classe for cumprido)
A. Simplificação, refatoração ou desempenho: equivalência semântica de decisões, vínculos, partições, vigências e efeitos publicados.
B. Correção de defeito: prova causal, conformidade com a especificação, testes discriminantes, gates cumpridos, nenhuma regressão nos casos não afetados.
C. Melhoria experimental de qualidade:
  - fronteira de Pareto recall × FDR na régua do calibrador, contra a linha de base;
  - entre as não dominadas, o seletor do calibrador: menos falsos aceites, depois maior recall, depois menor limite condicional, depois SHA;
  - selecionar na seed 355 e confirmar em seed independente sob custódia, com a variante congelada antes da confirmação; se o vencedor mudar, mantém-se a referência.
D. Mudança funcional aprovada pelo PO (D1 a D6): conformidade com a nova regra, testes discriminantes, gates cumpridos, proteções preservadas e nenhuma regressão fora do comportamento alterado. Não exigir equivalência com a regra substituída nos pontos alterados.

## LIMITES (únicos motivos para parar e chamar o PO): alteração de D7; HML, produção ou dados reais; incidente de segurança ou custódia; teto de orçamento.

## PASSOS

### P1. Linha de base individual e diagnóstico (PR somente de instrumento, antes de qualquer mudança em Solution/src).
- Instrumento validado por testes dirigidos e prova de não interferência nas decisões. Acrescentar por corte:
  a) digests SHA-256 por componente (decisões por origem, partições de identidade, pendências, vigências, efeitos publicados, bases fundidas e divididas), com chaves semânticas estáveis e a normalização de UUIDs e relógios técnicos já aprovada;
  b) a régua do calibrador ao lado das métricas por par, sobre o mesmo estado operacional;
  c) diagnóstico das bases fundidas: corte de surgimento, presença da pessoa verdadeira em cada corte, candidatos recuperados e descartados pelo blocking, escores, posterior, margem, R1/b1/S4b, referências protegidas, intervalos de vigência do índice;
  d) decomposição dos falsos negativos, cada um atribuído a uma única causa, na primeira etapa do pipeline em que se perdeu: contraparte ainda indisponível; não recuperado pelo blocking; abaixo do limiar; barrado pela margem; abstenção por regra de resolução; versão histórica pendente de origem já resolvida; pendência não resolvida; referência estabelecida; causa múltipla ou indeterminada. A soma deve fechar com o total.
- Publicar somente agregados, digests e diagnósticos sanitizados.
- Rodar 10k A/B/C uma vez nessa SHA. As métricas por par devem ser idênticas às de 47228152911. Digests e régua passam a ser a linha de base.
- Relatar o efeito da unidade de medida (por par × por fonte no mesmo estado), o peso de cada causa de falso negativo e a classificação da fusão da ordem A, explicando por que B e C não fundiram.

### P2. PR única de simplificação (classes A e D), com commits separáveis e verificáveis. O Codex pode dividi-la se precisar isolar uma divergência.
- Retirada do replay operacional:
  - Remover o modo REPLAY do Runner e tudo o que for alcançável somente a partir dele, inclusive a captura histórica da DT-05 e os snapshots Parquet no NAS exclusivos desse modo.
  - Preservar: V9FrozenSourceResolveReplay (ReplayDev e ReplayTest); a reprodução científica do calibrador (#1830, #1835) e seus snapshots; o instrumento de reprodutibilidade; a idempotência de reenvio; retentativas, rollback, recuperação, recibos terminais, QUARENTENA, REJEITADA e cursor; ledger, UUIDs, auditoria, histórico e evidências.
  - Componente compartilhado ou de uso incerto: manter e listar.
- Carimbo cadastral (D2, D3) no contrato, na Solução de Apoio ao Gestor, nos geradores, na API, no Processor, na Silver e no A7 (aproveitar o útil da #1990).
- Prova de coerência temporal, substituindo a atual:
  a) carimbo informado ≤ carimbo do pacote;
  b) source_as_of da nova observação = carimbo informado;
  c) confirmação com o mesmo carimbo, hash, origem, lote e entrega;
  d) retransmissão confirma observação histórica sem alterá-la.
- Vigência (D4): manter o estado corrente transacionalmente via A7. Eliminar as reconstruções globais da vigência e o consenso entre versões do mesmo carimbo. Não conservar complexidade exigida apenas por regras revogadas.
- Resolução das pendências históricas por propagação (D4). Fila sem bloqueio e recuperação ao fim da fila (D5, aproveitando a #1990). Regra temporal dos fatos (D6).
- Testes obrigatórios:
  - prova discriminante: A em 01/10 10h, A em 01/12 10h (confirmação), B em 01/11 10h. Resultado: vigente A em 01/12, sem nova versão pela confirmação, B só no histórico; repetir em todas as ordens de admissão;
  - mesmo dia com horas diferentes (vence o carimbo maior); empate exato de carimbo (vence o último admitido); base compartilhada por dois gestores;
  - pacote antigo admitido depois de um novo; quarentena que avança o cursor; recuperado ao fim da fila sem efeito parcial;
  - propagação para versões históricas pendentes; fato tardio vira histórico;
  - carimbo ausente, inválido, sem hora ou fuso, ou posterior: rejeição sem efeito parcial, inclusive com vários lotes;
  - controles negativos: carimbo adulterado, hash divergente, confirmação ausente;
  - CPF tardio; reenvio idempotente; concorrência e rollback.
- Integrar com os gates ordinários e a CI completa.

### P3. Regressão e aceites E2E.
- Corpus v2 com dataReferenciaCadastral igual ao carimbo do pacote; preservar o v1; registrar digests, pins e relação com o gabarito.
- 1k: duas repetições idênticas entre si. 10k A/B/C contra a linha de base do P1:
  - a retirada do replay deve ser equivalente;
  - diferenças só são admitidas se causadas pelas mudanças D4 a D6, com causa demonstrada pela decomposição e pela comparação individual;
  - se algum digest divergir sem causa clara, rodar referência e candidata no mesmo job de custódia, comparar em privado e publicar só o diagnóstico sanitizado.
- Refazer no INCREMENTAL os dois aceites E2E da decisão do regime (integral 10k seed 355 e prova factual 1k: APIs, fatos, Monitor, Serving, AA01 e CRA1 do Apoio até o Serving), com os gates acima e as verificações funcionais originais. O Codex declara o aceite DEV pelos critérios e o registra.

### P4. Após os aceites E2E.
- Retirar o FULL V9 de código, workflows e gates, preservando o que o calibrador usa (MODEL_VALIDATION e reprodução científica) e o V8.
- Encerrar #1988, #1990 e #2001, registrando o que foi aproveitado.

### P5. Escala §3.5 até 100k, somente em DEV, após P3:
- pré-registro do §3.3, previsão de custo com dados medidos, limites por job e saldo cumulativo, custódia, isolamento e gates na SHA admitida;
- se couber em 330 min por job e no teto cumulativo, despachar; senão, registrar a previsão e o plano de particionamento;
- medição diagnóstica de desempenho, sem certificação e sem autorizar a campanha 100k do calibrador.

### P6. Se sobrar orçamento após P5: frente de recuperação de recall (classe C), guiada pela decomposição do P1.

## CONDUTA

- Não pedir autorização para o que este mandato abrange. Não reabrir decisões do PO.
- Após cada merge, confirmar gates pós-merge e Diagnostics na SHA admitida antes de despachar medição.
- Passo bloqueado não impede os independentes. Até duas repetições por etapa, com diagnóstico; duas falhas seguidas sem causa suspendem a etapa.
- Orçamento: teto cumulativo de 24 h de runner; consumidos 3h58min27s.
- Checkpoints na #1851 antes e depois de merges, despachos, falhas e resultados materiais. Pela manhã, checkpoint consolidado separando implementação, equivalência, qualidade observada, precisão estatística, aceite funcional e certificação.
Economizar créditos.

## Pré-registro do instrumento P1

A família simultânea contém 24 comparações (três ordens, oito cortes). Para cada comparação, aplicar o estimador do calibrador com alfa global 0,05 e cap 8 por pessoa-base. Publicar o limite como condicional às hipóteses do estimador. As três ordens compartilham o corpus. A comparação de não interferência exige igualdade das contagens por par nos 24 cortes com a tentativa 47228152911/1.

A avaliação usa o estoque já admitido em cada corte. O contador da Fase A inclui uma vez cada versão-fonte não protegida aceita e atribui falso aceite a todo destino impuro. No recall, a contraparte verdadeira deve pertencer a outro gestor já recebido, conforme o censo anterior ao blocking do calibrador. Um singleton puro pode contar como verdadeiro aceite no FDR, mas a recuperação exige a contraparte publicada no mesmo destino puro. Fontes sem contraparte recebida são inventariadas à parte. Para o limite condicional, as 10.000 bases pré-declaradas incluem grupos com zero aceites. A decomposição conserva separadamente os totais de FN por fonte e por par. A comparação de fusões acompanha a união das bases afetadas nas três ordens e só exporta resumos do conjunto.

## Complemento técnico do PO de 04/12/2026

Este complemento orienta o reaproveitamento nas etapas já autorizadas. A #2002 permanece instrumental. A sequência, os gates e D1–D7 continuam vigentes. O inventário identifica trabalho a verificar e evidências históricas a preservar.

| Etapa | Origem | Aplicação e prova exigida |
| --- | --- | --- |
| P2, A7 | #1990 | Aproveitar a migração `20261202_A7_Confirmacao_Cadastral.sql`, as confirmações duráveis e os testes do Processor. Simplificar `fn_vigencia_pessoa_cadastral` segundo D4, preservando as verificações de integridade. |
| P2, fila | #1986, #1970, #1990 | Reutilizar fila, cursor, publicação atômica, recuperação POISON, `V9DevQueueTerminal` e testes. D5 prevalece sobre o comportamento anterior da #1986. O cursor avança sob as guardas de D5 e o pacote recuperado retorna ao fim. Em igualdade exata de `recebido_em`, desempatar pelo ordinal durável da fila. |
| P2/P3, propagação | #540 | Preservar o ensaio físico de CPF tardio em três ondas. Demonstrar que a referência estabelecida alcança observações anteriores fora do run e suas movimentações, mantendo atributos históricos, vínculos protegidos e a contagem de decisões probabilísticas. |
| P2, replay e recuperação | #719, #1708, #1604, #1947, #1972 | Inventariar dependências exclusivas do replay. Preservar ledger, auditoria, backups e reprodução científica #1830/#1835. Separar ajustes DT-05 e de incidências do Calibrador na #1708. Preservar o diagnóstico SQL/C# da #1604 e o drill SQL + Bronze com objetos ausentes ou corrompidos. Recuperação em produção continua na #1972. |
| P2/P3, persistência | #1998, #1999, #2000, #1936 | Preservar as otimizações SQL. Verificar manifesto, instalação limpa, upgrade, reaplicação e DT-06 para `20261203_V9_Incremental_Corte_SQL.sql`. Comprovar atualização automática do índice no fluxo operacional. |
| P2/P3, corpus e fatos | #1941, #1946 | O corpus v2 deve ser idêntico ao v1 após excluir apenas `dataReferenciaCadastral`. Comprovar por digest dos demais campos e manter o v1 sob custódia. Adiar a #1941 para depois do P3 se ela mudar qualquer outro conteúdo do corpus. Reaproveitar a preparação de AA01/CRA1, identificando a prova offline e a evidência física do Apoio até Serving. |
| P4, consolidação | #1988, #1990, #2001, #1973 | Reconciliar o que foi aproveitado e os requisitos superados após os dois aceites. Preservar a evidência histórica do FULL. Avaliar cada componente pelo uso efetivo. |

## Primeira tentativa P1

A tentativa 47265243398/1 em `0397adc12` terminou com `measured=false`. O artefato 15808692248 preserva o corte 1 da ordem A com 4.915 versões e igualdade das contagens por par com a referência. Houve zero falsos aceites em 4.176 aceites por fonte. O denominador de recall intergestores foi zero. O corte 2 parou na validação de códigos do instrumento, e as ordens B e C foram puladas. Consumo da tentativa de 470 s e saldo da série de 19h53min43s.

O scorer congelado admite `motivo=NULL` para uma decisão bruta `RESOLVIDO`. O teste dirigido reproduziu a recusa `INCREMENTAL_ORDER_DECISION_REASON_CODE` nesse caso. O histograma usa a categoria explícita `RESOLVIDO_SEM_MOTIVO_RAW`. O digest da decisão conserva o NULL original, e o motivo de publicação continua obrigatório. A repetição depende da admissão de nova master.

A [linha de base individual P1](V9_Incremental_Linha_Base_Individual_P1_20261204.md) foi medida na segunda tentativa, com paridade por par em 24/24 cortes e 18h56min55s de saldo.

## Implementação parcial do P2 na candidata

D3 exclui apenas o carimbo na raiz de uma pessoa do hash de conteúdo. O teste discriminante falhou antes da alteração e passou depois. Os dez testes de hash passaram, incluindo a compatibilidade do hash legado e a detecção de mudanças em outros campos.

D5 reaproveita o cursor, os recibos terminais e a guarda de efeitos parciais da #1990. O ingresso HTTP normal reserva um ordinal por transação. Para uma única instrução SQL que admita várias entregas simultaneamente, a reserva ordena pela data de recebimento e pelos campos imutáveis da requisição (gestor, SHA e chave D8). Para recuperações simultâneas, usa o instante da autorização e o ordinal do recibo terminal anterior. O ordinal reservado fica persistido. A prova física local em SQL descartável passou em quatro casos, incluindo reabertura, concorrência, empate de horário com UUIDs invertidos, rejeição, quarentena, recuperação ao fim e recusa de avanço diante de efeito parcial. A prova da vigência cadastral com esse ordinal pertence a D4.

### P2 em DEV — contrato Pessoa e prova de paridade em seed independente

Pessoa v7 é o contrato do corpus v2. Os números de contrato 2 a 6 já identificaram checkpoints anteriores de DEV. O catálogo retém as referências históricas, encerra a admissão das versões anteriores e associa novas entregas à versão 7. O gabarito permanece externo ao ZIP. A #1941 continua separada da candidata.

No ensaio local com 128 pessoas-base da seed 31709, a mesma chave efêmera foi usada nas duas materializações. O comparador verificou as oito entregas e as 287 versões na ordem original. Em cada ZIP, removeu apenas o carimbo cadastral na raiz de cada pessoa antes de calcular o digest. Conferiu também os registros, todos os demais campos do manifesto, as entradas científicas e o gabarito. O nome físico de cada ZIP no gabarito foi conferido contra o pacote da respectiva onda e gestor.

| Onda | Gestor | Versões | SHA-256 dos demais campos, igual em v1 e v2 |
| --- | --- | ---: | --- |
| 01 | SEHAB | 59 | `1c06d5f68efc75e6ec3d3fed52a2524badca970d78c104e9372294b469e3e10f` |
| 01 | SMADS | 62 | `dd2d2b8853c85f6c508f4163f887761ae69d6c45989087eb02cb84252e2e70fa` |
| 01 | SMDET | 64 | `c37223f3aeb24902ffe63c29f962af8f75b0c3f1ac327f38e339e891b3fa0cde` |
| 01 | SMS | 60 | `10d88b26492518c6ac3dc6d0b2a8bab8fb2282f63ba3acb1e73e520601095404` |
| 02 | SEHAB | 6 | `351dfcc84400e740869495c0fe292fb48aa3c237e1da8081b22689b73427486e` |
| 02 | SMADS | 13 | `bb12872710029c7ba3d828e9c98fc28e6ceee85d351073dd7f747cbe2f054a77` |
| 02 | SMDET | 11 | `28b2917a10fca217c9f4b8680219427b3a7ed7578dc7127f52c657311be5f03d` |
| 02 | SMS | 12 | `1fe5cea7d089a559c325341f501855e8b191867c5693dcd00e3a19ef95921128` |

SHA-256 do recibo agregado local `0efa83ce5656d97eaf7b758642dc472de70030c7fe91bdab8803225c42ed6e29`. A paridade física da seed 355 permanece pendente do P3 sob custódia.

### P2 em DEV — confirmações A7 e admissão

A confirmação cadastral guarda o carimbo da pessoa, a observação e o hash efetivos, o lote, o horário de admissão e, na fila incremental, o ordinal durável. Uma recuperação após QUARENTENA recebe o horário e o ordinal da nova admissão. O índice ordena as confirmações por carimbo cadastral, admissão e ordinal. O Processor procura conteúdo idêntico em toda a origem e conserva o carimbo da primeira observação desse conteúdo. A prova física inicial cobriu a retransmissão e os dois caminhos de retorno terminal. A integração com a publicação e os aceites da cadeia continuam em P2/P3.

O gate TF LOCKED da candidata `a8f7d2438` reprovou a alteração do empacotamento dentro da árvore congelada. A correção restitui o arquivo histórico e deriva o corpus v2 depois da geração v1, antes da ingestão. A auditoria histórica voltou a confirmar os dois pins localmente. Com os mesmos ZIPs v1 da seed 31709, os oito digests de campos, os dados científicos e o gabarito coincidiram no segundo ensaio. SHA-256 do novo recibo agregado `a21606f9af5b2524ab09204bd814be587a17e33d9b834dc51bf4eddb242f531a`. A divergência da primeira candidata e seu recibo permanecem no histórico.

### P2 em DEV — consolidação da publicação incremental

A candidata instala a migração da #2000 pelo manifesto canônico 3.70. O pré-requisito físico é o índice corrente e as funções utilizadas pela publicação. Na instalação limpa e no upgrade da base 3.69, o aplicador confirmou as 82 migrações, a reaplicação preservou os checksums e o DT-06 passou nas duas bases. O fingerprint estrutural foi idêntico nos dois caminhos. As extensões administrativas de publicação em lote continuam separadas. O hint da #2000 mantém o escopo da consulta aprovada.

O job 144882189977 em `700afa5c4` recusou o digest antigo do catálogo com `RUNNER_V9_DEV_E2E_CATALOG_PIN_MISMATCH`. A candidata vincula o Runner e o teste de catálogo ao mesmo payload revisado com Pessoa v7. A aceitação física da cadeia continua pendente. Na #1941, a proposta admite diferenças de metadados de manifesto; sua integração continua posterior à comprovação da equivalência exigida para o P3.

Na seed independente 31709 (128 bases, 287 versões), o recibo `V9_CORPUS_V2_PARITY_V2` cobre também todos os arquivos do corpus, todos os campos do plano, os metadados de cada onda e a ordem dos pacotes. Digest comum dos metadados `f00ce66dee5f152c4dc4c7e59faf32d149370c431a6b549648753f1135d846c3`; SHA-256 do recibo agregado `62cfeb03025b19540b34930a6cb4d0d598bb06d50e0d2d25240ab128c755d932`. Os controles negativos detectaram metadado adicional, permutação dos pacotes e alteração do manifesto do gerador, inclusive quando os hashes de transporte foram refeitos. A igualdade das 23.204 versões da seed 355 terá recibo próprio no P3.

Na revisão seguinte, o teste físico identificou que o instalador administrativo da extensão V2 sobrescrevia o trigger Gold canônico da #2000. O instalador DEV agora reaplica o mesmo arquivo normativo do trigger após V2/V3. O teste discriminante passou com o corpo SQL canônico, recomposição por UUID, rollback e bloqueio concorrente. Os dois caminhos de instalação passaram em DT-06 com 83 migrações; o fingerprint final foi `33d0408a12dfa7a26cd77a11d05ebedd5afd342c496df504d8621b9e9105ae5f`.

A execução 47288121262/1 da candidata ultrapassou a instalação do catálogo e reprovou no censo de projeções com `PERSON_SCHEMA_DIVERGENCE`. O oráculo de leitura ainda exigia o schemaRef v1. A candidata passa a exigir exatamente o schemaRef v7 do gestor do ensaio. O controle negativo mantém a recusa ao schemaRef v1. Esse resultado parcial preserva a obrigação de validar a projeção completa no ensaio físico.

### P2 em DEV — captura A7 no corte e atribuição dos fatos históricos

O corte captura as confirmações das origens presentes no universo e guarda o recibo que determinou a vigente. Uma retransmissão pode confirmar conteúdo anterior à última versão física. O item detalhado e a confirmação vinculam o carimbo declarado, o conteúdo, a observação e o lote da entrega. A confirmação durável suporta a retenção do detalhe. Na prova SQL, carimbo adulterado, hash divergente e item sem confirmação produziram `EVIDENCIA_INCOMPLETA`. O resultado do corte de uma origem que continha apenas a observação histórica foi `SEM_PROPOSTA_VIGENTE`.

A publicação usa a observação confirmada para decidir. Uma referência estabelecida no ledger alcança as movimentações anteriores da origem por `PROPAGACAO_NA_ORIGEM`. O vínculo derivado identifica a referência de origem e o run que a estabeleceu, quando aplicável. O teste SQL verificou que o benefício vinculado à observação fora do run recebeu o UUID em Gold e Serving, preservou a data factual e os atributos cadastrais daquela observação e teve zero resultados probabilísticos próprios. O caso de CPF tardio verificou também a atribuição de uma movimentação posterior da mesma origem. Os recibos locais dessas provas estão nos TRX `p2-afe7008708ba4bb0a586dac30ba9b01d` e `p2-a232aef10c3f4a4fb09e7fd7b250ce30`. A suíte unitária passou com 2.527 testes.

O gate da candidata 748a32855 comprovou o censo físico de pessoas em v7 (47289012324/1). O gate 47289012514/1 detectou diferença de definição no DDL achatado. A separação do cabeçalho e do corpo do trigger por lote preserva a definição nos três caminhos. Instalação SQLCMD, upgrade 3.69 e instalação achatada convergiram para o fingerprint `d3497e05d6126ddae03d3c60a9503b00e4e7067ab2115ea9cc2bb9ce862de08d`; DT-06 e reaplicação passaram nas duas instalações com ledger. Os aceites INCREMENTAL dependem de P3 em master protegida.

### Retirada do replay operacional em DEV

A candidata da #2004 retira a execução de REPLAY do Runner e do console DEV, a seleção histórica de observações e candidatos, a publicação de manifests e a captura e manutenção de snapshots nascidas para essa execução. O pedido de REPLAY ou de um run histórico como fonte é rejeitado antes de qualquer operação. O teste de CPF tardio da #540 conserva as três ondas, a assinatura semântica e o encadeamento do ledger. A primeira entrega inclui um benefício AA01 para conferir sua atribuição em Gold e Serving antes da terceira avaliação.

Continuam compartilhados o enum de leitura dos registros históricos, as migrações e pins já emitidos, a retenção e a verificação de integridade da Bronze, o ledger, o restore SQL + Bronze, a recuperação POISON, o instrumento de reprodutibilidade e os snapshots científicos de ReplayDev e ReplayTest. A reprodução histórica operacional passa a depender dos backups e da restauração. A #1972 concentra a autorização da recuperação em produção. A certificação do modelo e a campanha científica seguem as decisões próprias.

A instalação do controle histórico 1199 requer apenas a parte de ingestão da A7. A migração separada de captura e publicação depende do schema posterior, e consta no manifesto normativo da candidata. O controle histórico conserva sua procedure original. Em SQL descartável, a instalação limpa, a atualização desde 3.69 e a instalação por DDL achatado produziram o mesmo fingerprint `c43de3e7080d50a371852813cf1cf49e2b040de5838a9cc23225a59f0971dc16`. O DT-06 aprovou o conjunto exato das 84 migrações nas duas vias com reaplicação.

No gate Gold a fixture de pacotes gravava a observação e o item em Silver sem a confirmação A7. Com a confirmação proveniente da mesma admissão, o ensaio físico de 200 observações voltou a comprovar a publicação pelo Runner, TRX local `p2-5470631047b849b788839fbb4e3cb5ab`. A comparação do P3 reconhece a referência de origem publicada para uma observação pendente, inclusive conflito probabilístico sem destino. Os controles distinguem vínculo protegido, referência obsoleta, evento incompleto e run ainda em execução. A confirmação remota faz parte dos gates da candidata.

Os gates de 52606b261 identificaram expectativas que ainda exigiam o despacho REPLAY e seu custo de snapshot. As asserções atualizadas exigem que o Runner recuse esse modo antes do acesso a SQL, conservam os bloqueios produtivos V9 e exigem a execução física da #540. O gate DT-10 confere separadamente a captura `CONFIRMADA_A7` e a elegibilidade da observação vigente no run. O ensaio 1199 conserva o schema histórico de publicação.

O primeiro ensaio remoto de três ondas terminou antes da primeira decisão porque o modelo sintético v1 estava sem ruleset persistido. A preparação inicial de JornadaSyntheticDev agora anexa o mesmo ruleset da #540 enquanto a fixture está em rascunho. Os triggers de imutabilidade permanecem habilitados. A prova SQL local verificou a associação e a reaplicação do seed. O SHA-256 do catálogo derivado para o E2E permaneceu `1555e6bf4fbe81ab6da8177c195fe2a8eceab536cb7f6fe5eb618fcb8a46de98`. O modelo #38 conserva seu pin.

### P2 em DEV — vigência dos fatos em Gold e Serving

O teste discriminante de benefício AA01 no Processor reprovou na terceira chegada. Uma alteração de 15 de janeiro substituiu a de 20 de janeiro porque a consulta escolhia a maior versão interna. A candidata consulta a data própria do fato, o horário da admissão e seu ordinal durável. Para benefício, usa a data do evento de concessão ou, na sua ausência, a data de início. Para serviço, usa a data e a hora do serviço. O número da próxima versão continua sequencial no histórico Silver, inclusive para observações com conflito de retificação.

O teste físico percorreu oito chegadas, incluindo alteração tardia, retificação na mesma data, exclusão tardia, exclusão vigente, movimento anterior recebido depois da exclusão e reabertura. Conferiu o estado após cada chegada, a associação à observação cadastral original e as datas em Silver, Gold e Serving. O controle da RN-CT-12 continuou preservando a versão vigente quando a retificação conflita. TRX local `p2-0d3bf1b3ed59433fa7d5ea7fbba95a51`, dois testes aprovados. A seleção documental de atributos Gold tem critérios e provas próprios na decisão de 10/10.

### P2 em DEV — evidências documentais em Gold e recibo da paridade

A candidata integra as quatro migrações da #903 ao manifesto. A recomposição escalar e a publicação em lote consultam a referência documental de cada atributo do núcleo. Entre evidências validadas, com cobertura admitida no modelo publicado, prevalece a classe documental e, dentro dela, a data própria. Em empate contraditório ou na ausência de data na classe dominante, a seleção registra a abstenção. A composição cadastral da origem continua disponível. Em empate com o mesmo valor, a proveniência aponta a primeira ocorrência por base e código de ocorrência na ordenação binária. As observações e o conjunto de RGs conservam sua multiplicidade. O CPF protegido conserva precedência e a ingestão de um documento continua produzindo o estado NAO_VALIDADO.

O teste SQL passou pelos dois caminhos de instalação. Conferiu atendimentos em ordem inversa à emissão, documento antigo contra declaração recente, duas declarações, evidência inválida, atributo descoberto, CPF protegido, proveniência do vencedor, empate contraditório e ausência de data. TRX local `p2-97b40d0465d34527a55f29bb7731286d`. Instalação limpa, upgrade, reaplicação e DDL consolidado produziram o mesmo fingerprint `8317b10b2705d369f9e7b6e5436362ad38c6600d566fb4f0c3c0113ed26f0413`. DT-06 confirmou as 89 migrações. A prova remota da #540 passou em três ondas na run 47298499779/1, SHA `2001698ec`.

O instrumento associa o recibo de paridade v1/v2 aos oito SHA-256 efetivamente admitidos no 1k e em cada ordem do 10k. O recibo agregado contém os digests por pacote dos campos de pessoa após retirar o carimbo, dos fatos e dos demais campos do manifesto, além do digest de metadados, inventário do corpus e gabarito. O consolidado exige o mesmo recibo nas três ordens e 23.204 versões. A medição da seed 355 depende do P3 sob custódia.

A derivação factual do 1k acrescenta 16 fatos após a geração científica e muda os ZIPs de quatro entregas. Na seed independente 31710, o controle negativo recusou associar os SHA-256 das remessas factuais ao recibo anterior ao acréscimo. O novo recibo compara as duas derivações factuais, preparadas com o mesmo procedimento a partir do v1 e do v2, inclusive gabarito, pessoas, manifestos e fatos, e vincula o SHA-256 científico ao recibo final. A prova local cobriu 1.000 bases, 2.383 versões, oito entregas e 16 fatos. SHA-256 do recibo factual `ade2a4e9fe2a7fbbc7cbce95abeef337f8c0c038d9b9c0e02458e73638ddd1d4`. A coorte de 10k conserva o recibo científico sem fatos.

### P3 — instrumento para a comparação pré-registrada

Nos dois ensaios 1k e nos oito cortes de cada ordem 10k, o instrumento confronta o vínculo publicado com a projeção independente do ledger. Confere a confirmação de cada item com seu lote, entrega, hash, observação e carimbo, e verifica a vigência pela ordem de carimbo, admissão e ordinal. A prova SQL local do instrumento percorreu uma fila real em DEV descartável. Ao retirar um vínculo apenas da tabela temporária do oráculo, a divergência deixou de ser zero. O teste passou na fila sintética com duas entregas, TRX local `p2-514909ec828740f0a82e8fb001bb7357`.

A comparação usa o SHA-256 `352199400dcb54b4c6d74f54d4233bb17b71dadcf82643138fce7244b747b168` da linha de base individual do P1. O recibo expõe, por corte, os componentes divergentes, as diferenças de contagens nas unidades de fonte e par e o cumprimento do teto observado de FDR. Diferença de digest ou de pares mantém a análise causal em aberto. O recibo isolado de qualidade acompanha a prova das APIs, dos fatos e do Apoio para o aceite do sistema.

O P2 foi integrado em `6e19632e2b770adcb05c5277b5f326ea215d5bbb`. O pré-registro do P3 fixa a árvore de runtime `4dea8b8e09a83e3b3c3880d2fc5c4c89f8c4334e`. Na segunda repetição do 1k, o instrumento observa cada origem na sua primeira admissão, antes do linkage, e volta a consultar a população completa depois do oitavo corte. Na seed independente 31710, todas as origens da segunda onda já apareciam na primeira. Uma primeira leitura apenas no oitavo corte perderia os estados iniciais dessas origens. Confronta as projeções das APIs com o SQL e o gabarito factual, e os cinco runs apresentados pelo Monitor com os cinco últimos dos oito publicados. Confere a auditoria SQL das três negativas da busca desabilitada. Ao final da medição comparável, AA01 e CRA1 enviam dois ZIPs pelo Apoio, nos ordinais nove e dez. O recibo desses envios vincula SHA, run e tentativa ao resultado da comparação. O aceite físico depende dos recibos do despacho na master admitida.

Ao fim de cada ordem do 10k, a API resolve o CPF de uma referência e consulta a pessoa, seus registros e seus benefícios. O oráculo usa a versão-fonte admitida e o destino publicado no corte oito. O recibo traz o resultado agregado e o custo de Serving. O comparador exige a prova das três ordens.

**P3, primeira tentativa do 1k.** Na master `0aa239361`, a execução 47346446049/1 terminou após 76 segundos de runner na compilação da sonda incremental. Os 31 testes Python passaram. O compilador C# emitiu CS1501 ao encontrar na sonda o quarto argumento retirado da fábrica do Runner no P2. A compilação local com `IncrementalRankProbe=true` reproduziu a falha. A correção usa a fábrica de três argumentos do fluxo operacional. A pasta privada continua recebendo os testemunhos do instrumento. O gate rápido também compila essa variante. A tentativa ficou sem admissão de pacotes e sem artefato. Saldo científico de 18h55min39s antes da repetição.

**P3, segunda tentativa do 1k.** A execução 47355607995/1 em `8e91bde1e` consumiu 884 s e terminou com `FACT_ATTRIBUTION_CLASSES_MISSING`. Ambas as bases admitiram oito ZIPs e 2.349 versões. A amostra da API e o censo de pessoas passaram. A verificação de SQL precede essa asserção e cobriu 16 fatos. Oito deles têm CPF protegido. Deduz-se dessas condições que os 16 estavam atribuídos e nenhum ficou sem atribuição no corte final. O job terminou antes da comparação semântica e da prova do Apoio, sem artefato publicado. Saldo de 18h40min55s.

O FULL da candidata #2005, run 47307209293/1, observou nove atribuídos e sete sem atribuição. Cada run gera uma chave de pseudonimização, e o gerador de fatos usa a ordem do código opaco para escolher duas pessoas com CPF e duas sem CPF por pacote factual. Essas execuções não permitem atribuir a diferença de contagens a D4 ou ao modelo. A paridade v1/v2 continua exigida para cada par efetivamente gerado.

O instrumento registra por corte quantos fatos em Serving têm UUID, reconcilia as 16 cargas no corte final e preserva a reprovação quando falta uma das classes. Nessa condição específica, as demais provas físicas podem terminar e o comparador emite o recibo agregado com a reprovação explícita. Erros de conteúdo, de projeção, de escopo ou de isolamento continuam a interromper as respectivas etapas. A terceira tentativa é a última prevista, mantém o gerador, os 16 fatos segundo a seleção original e todos os critérios. O P3 requer sucesso físico e funcional.

### P3 — resultado final das tentativas autorizadas do 1k em 04/12

**MEDIDO em DEV.** Na master protegida `e603b4583eec5e3dd7908b92970a6fa6809a9bd5`, as duas bases limpas receberam os mesmos oito ZIPs, com 1.000 pessoas-base e 2.349 versões. Os oito cortes foram semanticamente equivalentes. O recibo de paridade factual v1/v2 teve o mesmo SHA-256 nas duas bases, `51daed6fe573ecc41c7b233cf91e7b9375a7d013a3025a3a01d22827393820b8`. O diagnóstico ficou completo, com `reproducible=true`, `divergentCuts=[]`, `functionalStatus=FAIL`, `acceptanceEvaluated=false` e `p3Passed=false`. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7416218280) · [Run 47367390473/1](https://github.com/lucianox777/Jornada/actions/runs/47367390473) · [Recibo agregado 15858837386](https://github.com/lucianox777/Jornada/actions/runs/47367390473/artifacts/15858837386)

O SHA-256 conferido do artefato ZIP foi `6baabeec0257b5e402254a3305f1d2f71cc998b110fd425ed82e8ebc9559f8e0`. Os totais de fatos atribuídos em Serving foram 4, 8, 8, 8, 12, 16, 16 e 16 nos cortes 1 a 8 de ambas as bases. A contagem sem atribuição foi zero em todos. Na segunda base, os oito benefícios e oito serviços foram reconciliados e os 16 fatos foram encontrados pelas APIs. A classe exigida de fato sem atribuição ficou sem testemunho físico. O comparador registrou `FACT_ATTRIBUTION_CLASSES_MISSING` após conferir o vínculo do recibo do Apoio a SHA/run/tentativa, os estados progressivos, o Monitor e as três negativas auditadas da busca desabilitada.

No censo da segunda base, as 1.957 origens incluíram 40 transições de provisória para indefinida. O censo por pares mediu 2.211 TP, zero FP e 194 FN, recall de 2.211/2.405 (91,93%) e FDR observado de 0/2.211. Houve 49 bases divididas e zero bases fundidas. Esses valores descrevem a coorte 1k. Os dados agregados comprovam a falta de cobertura factual nesta realização. Atribuir a diferença frente à execução FULL à mudança de política exigiria correspondência entre as observações factuais das duas amostras.

A tentativa consumiu 17min50s de runner. Consumo científico acumulado de 5h36min55s e saldo de 18h23min05s. Esgotadas a tentativa inicial e as duas repetições, a admissão das três ordens 10k permanece pendente. O E2E factual incremental continua reprovado. O integral incremental da seed 355 e a comparação com P1 permanecem por executar. P4 e P5 dependem dos aceites previstos no mandato.

**PROPOSTA AO PO.** Manter as duas classes factuais obrigatórias. Preservar os oito ZIPs e as duas repetições comparáveis e acrescentar, fora da medição desses cortes, uma entrega sintética pré-declarada com fato de origem construída sem referência atribuível. Verificar Silver, Gold, Serving e a ausência desse fato nas consultas por pessoa, com gabarito independente. A admissão dessa prova complementar para a classe ausente e uma nova tentativa requerem decisão do PO.

### Decisão complementar do PO em 04/12 — uma tentativa adicional do P3 1k

**DECIDIDO.** Em resposta ao checkpoint 7416805002, o PO autorizou uma tentativa adicional. Nos oito cortes da terceira tentativa, a amostra cumpriu a comparação estatística entre bases, mas todos os 16 fatos tinham destino. A prova complementar da classe ausente passa a ser admitida sob as condições abaixo. Os três resultados anteriores conservam seus campos e conclusões.

**Pré-registro da entrega funcional.** Após os oito cortes e os dois envios do Apoio, a segunda base recebe no ordinal 11 um ZIP determinístico de benefício AA01 da SEHAB, SHA-256 `61c07e702d7ee3f038eda36b3f6eae496bf3f65fec4d909e2c5aa95418f36b9a`. Uma pessoa tem apenas a chave interna da entrega, o carimbo e o motivo de CPF ausente. O vínculo do fato com essa observação é obrigatório. Os dados não oferecem identificador persistente nem atributos de comparação que permitam atribuição a uma pessoa. A segunda pessoa tem CPF e um benefício de controle. O gabarito independente está fora do ZIP e do processamento, em `incremental-directed-fact.sql`. A identidade esperada, a natureza, os valores, datas, origem e estados dos dois fatos foram fixados antes de observar as saídas.

**Condições de execução.** Pré-validar o mesmo ZIP e oráculo na candidata com API, Processor, Runner operacional, vencedor #38, fila e SQL reais em DEV descartável. Confirmar a integridade dos fatos em Silver, Gold e Serving, a ausência do pendente nas duas projeções por pessoa e a leitura HTTP do controle nas rotas genérica e específica. Comparar as observações, decisões e transições históricas antes e depois e verificar o replay idempotente. A execução de aceite exige o pré-registro no SHA protegido após os gates e Diagnostics. Manter a linha de base P1, modelos, critérios estatísticos, gabarito científico e ZIPs dos oito cortes. A entrega complementar tem recibo próprio, fica fora dos denominadores e não altera o resultado factual observado nos 16 registros científicos. O P3 prossegue para 10k A/B/C após o 1k integralmente aprovado, conforme o orçamento e a precedência de P4 e P5. Último saldo científico antes da tentativa adicional de 18h23min05s.

### P3 — aceite factual incremental 1k em DEV

**VALIDADO na master protegida `82cb7bc0b`.** O recibo global registrou `acceptanceEvaluated=true`, `p3Passed=true`, `functionalStatus=PASS` e `reproducible=true`. As duas bases limpas produziram oito cortes equivalentes, com 1.000 pessoas-base, 2.349 versões e paridade factual v1/v2 de SHA-256 `dab34ac6a32bde016ed72b4db5f40d51b56f230891e2d528a4d94a08733bdaff`. O SHA-256 conferido do ZIP agregado foi `706083d14ee0b5677b796923dc41a2961a186f492927c85d48ee6a84c1753260`. [Run 47383672753/1 e recibo 15868880866](https://github.com/lucianox777/Jornada/actions/runs/47383672753/artifacts/15868880866)

A amostra científica apresentou 2.211 TP, zero FP e 194 FN por pares. O recall foi 2.211/2.405 e o FDR observado foi 0/2.211. Houve 49 bases divididas e zero fundidas. Os 16 fatos da amostra terminaram atribuídos. O sub-recibo factual da amostra conserva seu FAIL pela ausência da outra classe. O censo, as cinco publicações consultadas pelo Monitor, as negativas auditadas da busca, as APIs e os envios do Apoio AA01/CRA1 foram conferidos no fluxo incremental. Na entrega complementar de ordinal 11, o recibo confirmou o fato sem atribuição e o controle atribuído em Silver, Gold e Serving, as duas projeções e rotas por pessoa, a integridade histórica e o replay. A avaliação estatística excluiu esses dois fatos. A pré-validação física independente na candidata havia aprovado o mesmo ZIP, em nova base com o vencedor #38. [Pré-validação 47375021354/1](https://github.com/lucianox777/Jornada/actions/runs/47375021354/artifacts/15860059618)

A tentativa adicional consumiu 14min17s de runner. Incluído integralmente o job de pré-validação de 7min50s, o saldo de custeio científico antes do 10k foi 18h00min58s. A previsão de 65 min por ordem considerou a maior duração dos oito cortes do 1k, a razão de versões e margem de 20%. Com mais 20 min para preparo e encerramento, a previsão do job foi de 215 min. [Registro do aceite e pré-registro do 10k](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7418919973)

### P3 — tentativa 10k de 04/12 e escopo do diagnóstico

O job 47386860240/1 em `82cb7bc0b` consumiu 20min01s. O agregado registrou `measured=false` e `costMeasurement=INCOMPLETE`. Os cortes 1 e 2 da ordem A coincidiram com P1 em todos os sete componentes individuais e nos pares. FDR por fonte de 0/4.176 e 0/7.883, respectivamente. B e C foram puladas após a falha da ordem A. O saldo conservador passou a 17h40min57s. SHA-256 do agregado `f5c019c2f6c7e6cd5a3e75a6cd55fc6d142d98fa0c55076cf91341382141345a`. [Recibo 15868874209](https://github.com/lucianox777/Jornada/actions/runs/47386860240/artifacts/15868874209)

O passo privado emitiu `INCREMENTAL_ORDER_PRIVATE_STEP_FAILED` antes de haver recibo do terceiro corte. A asserção final sobre o recibo incompleto encerrou o passo de descarte após a remoção da cópia privada. O sintoma admite falha de SQL, subprocesso ou comparação. Para discriminar as causas, o modo diagnóstico A deve percorrer as mesmas leituras privadas e provas individuais do P3, inclusive o oráculo SQL, o testemunho por fonte e a comparação dos digests. O diagnóstico continua restrito à ordem A, sob custódia, com `acceptanceEvaluated=false` e saída agregada de fase, classe e localização versionada do erro. A reprodução local da seed 355 segue vedada. [Checkpoint 7419597600](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7419597600)

### P3 — leitura da procedência das origens no terceiro corte da ordem A

**MEDIDO.** A execução diagnóstica 47398898260/1 na master `ef0561606` reproduziu a falha no terceiro corte. Os tempos de `read-secure-origins` foram 1.114 ms, 53.991 ms e 120.253 ms. No terceiro corte, a classe foi `sql_timeout` no drain do Runner. A ingestão HTTP e o Processor haviam terminado. O SHA-256 conferido do recibo é `32c80e75ebeb3a9ebd24119db19ba6f34fe2961ca5044cb2de9824a83e29f78d`. O diagnóstico consumiu 18min15s e o saldo científico passou a 17h22min42s. [Recibo 15877371431](https://github.com/lucianox777/Jornada/actions/runs/47398898260/artifacts/15877371431)

**Correção técnica classe A.** O leitor recebia a lista autenticada de UUIDs candidatos e repetia a leitura da view corrente dentro de expressões comuns reutilizadas. Materializar no mesmo SNAPSHOT as origens que podem ter um desses destinos, incluindo as referências canônicas e os destinos de vínculos e publicações históricas. Para essas origens, obter todas as observações e consultar a view operacional corrente antes de selecionar os destinos efetivos. A procedência de CPF, correção governada, retorno de UUID, conflito, associação anterior e fundação publicada continua derivada das mesmas evidências. A revisão conserva o timeout de 120 s, o modelo, o universo e a decisão D7.

**Perfil local sintético.** SQL Server na imagem da CI, base 3.70 com publicação incremental, rede interna descartável, dados fora da custódia. O comparador confrontou os digests das 16 colunas de cada linha na mesma ordem. Com 256 origens residentes e dois registros por origem, o universo completo retornou 512 linhas idênticas e as leituras lógicas passaram de 10.329 para 6.507. Com 1.024 origens residentes, o universo de 64 candidatos retornou as mesmas 128 linhas (14.103 para 6.726 leituras e 311 para 32 ms de execução SQL). Os 1.024 candidatos retornaram as mesmas 2.048 linhas (29.683 para 19.307 leituras e 4.816 para 72 ms). O controle negativo alterou a flag de retorno de UUID apenas na cópia de comparação e foi detectado por diferença de digest. Essas medidas caracterizam a consulta sintética. A confirmação de custo na seed 355 depende da série em custódia com o novo runtime.

A #2011 passou no jornada-ci da candidata 47404466998/1 (TRX de integração com 198/198 aprovados) e nos cenários físicos b1/RF1936. A master `aab292ad3` passou nos nove gates e no Diagnostics correspondente. A revalidação 1k 47411954279/1 terminou em FAIL após 38 s, antes da compilação e da primeira entrega. A guarda do workflow ainda exigia a árvore P2 anterior, embora o pré-registro tivesse fixado a árvore técnica aprovada na #2011. A correção do instrumento fixa a árvore `8a04a4ce6c0ba5943344101a5ab0810c401c792e` por igualdade exata. Zero artefatos. Saldo conservador de 17h22min04s. [Checkpoint da recusa de admissão](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7422429263)

### P3 — alcance da igualdade e confronto de classe A da #2011

**DECIDIDO pelo PO em 04/12/2026, após o [checkpoint 7425235186](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7425235186).** Na reprodutibilidade dentro de uma execução, as duas bases devem receber ZIPs idênticos byte a byte. Entre execuções independentes com chaves efêmeras diferentes, a equivalência exige comprovar os dados relevantes e os resultados individuais. A ordenação por código opaco na seleção factual pode escolher outras pessoas. Contagens agregadas iguais ou uma explicação genérica por pseudonimização são insuficientes.

**MEDIDO.** A run 47429158348/1 passou no funcional e na reprodutibilidade em oito cortes. A conferência física com a run 47383672753/1 encontrou zero hashes de ZIP coincidentes entre os oito. Os dois resultados permanecem no histórico. O esclarecimento superveniente prevalece sobre a expressão “mesmos ZIPs” entre runs no pré-registro 7424750896. Os recibos públicos não permitem alinhar todos os fatos e as flags SQL individuais entre essas runs.

**Prova autorizada.** Fixar antes das variantes, em um único job hospedado sob custódia, os oito ZIPs, origens, versões, fatos, ordem de admissão, gabarito independente e modelo #38. Uma única geração, sem seleção por resultado, e uma base descartável separada para cada runtime. Referência 82cb7bc0bbf46104029c07f31731c4451c7b9573, árvore 4dea8b8e09a83e3b3c3880d2fc5c4c89f8c4334e. Otimizado d5ac15e9c9be3f371246f65e2ea441448734d52d, árvore 8a04a4ce6c0ba5943344101a5ab0810c401c792e. A chave e os dados individuais permanecem privados ao job. Somente o recibo agregado pode sair da custódia.

**Critério e continuidade.** Comparar individualmente em cada corte as decisões, vínculos, partições, pendências, vigências, efeitos publicados, atribuição dos fatos e todas as evidências e flags de procedência da consulta alterada. Aplicar as normalizações vigentes de UUID e instantes técnicos. Manter conteúdo, atributos, datas funcionais e proteções. A equivalência de classe A exige zero divergência semântica. Ambos os runtimes já incorporam D4–D6. Uma divergência exige investigação conforme o mandato. Com equivalência comprovada, pré-registrar e despachar A/B/C, mantendo os 24 cortes contra P1 e D1–D7. Custo do 1k de 12min46s, saldo de 17h09min18s antes do pareado. O teto cumulativo continua em 24 horas. Antes do ensaio, registrar SHA protegido do instrumento, variantes, entradas, critérios e previsão. O confronto individual ainda aguarda medição.

**Instrumento do confronto.** O modo pareado usa a fixture factual 1k de seed 355 uma vez e sela os bytes da fixture e da seleção antes de iniciar a primeira base. Em cada base o harness lê os mesmos arquivos e verifica o hash de cada ZIP admitido. A compilação limpa usa as árvores completas fixadas, com a mesma sonda de teste e verificação do binário efetivamente carregado. A sonda relê a procedência com o leitor da variante para a união de candidatos observada, em SNAPSHOT antes da publicação e sem outra entrega concorrente. O recibo publica contagens de diferenças por campo. Nos 16 fatos de revisão única, o início técnico da materialização é comparável pelo ordinal somente se Gold e Serving gravaram o mesmo instante, dentro do intervalo físico da entrega, com fim aberto e valor original imutável nos cortes seguintes. As datas do fato e o carimbo de origem são comparados literalmente. O orçamento previsto para este único confronto é de 30 min, com limite de 120 min. A previsão considera os 12min46s da revalidação, uma compilação adicional e a releitura de procedência. A admissão do 10k depende do recibo pareado e do saldo real.

**MEDIDO — falha de preparação do confronto.** A run 47442258700/1 na master 1c8d305da terminou em 37 s na suíte do instrumento, antes de compilar as variantes, admitir pacotes ou publicar artefatos. A fixture unitária de aceite ordinário herdou a variável ambiental do confronto e procurou uma testemunha de procedência alheia ao cenário. A reprodução local com o ambiente do job produziu as mesmas cinco falhas e um erro. A fixture passa a declarar o modo ordinário que exercita. O teste separado do modo pareado percorre oito cortes e exige reprovação quando uma única flag muda no quarto corte. Preservados os controles de empate, vínculo, partição, ranking, classe factual e falha da segunda base. Saldo após a tentativa: 16h56min03s. O FAIL permanece no histórico e a equivalência física continua pendente.

### Continuação de 04/12 — ensaio prévio e sequência após o confronto

**DECIDIDO pelo PO após o checkpoint 7426811930.** Este aditivo é prospectivo. A repetição 47449812449/1 já estava pré-registrada e despachada quando a instrução chegou. Antes de cada despacho físico subsequente, ensaiar localmente o modo correspondente até o primeiro corte publicado com seed independente 31709, mesmas flags, pins e sonda. Conferir no commit as árvores admitidas para cada variante, a compilação e o isolamento dos modos. O ensaio local não recebe a coorte científica nem certifica o aceite remoto. Uma falha antes da admissão do primeiro pacote é de preparo: diagnosticar, registrar, corrigir e repetir. Debitar o custo real do orçamento; a falha de preparo não consome repetição científica.

A equivalência de classe A da #2011 precede o 10k A/B/C no mesmo SHA. Conferir os 24 cortes com P1 e os gates de 28/11. Justificar individualmente diferenças atribuídas a D4–D6. Após o aceite DEV integral, P4 retira o FULL V9 operacional, converte o gate automático de 1k para INCREMENTAL e reconcilia #1988, #1990 e #2001. Preservar V8, calibrador e ciência. Antes do 100k, P5 exige o custo de cada fase por corte do 10k contra o estoque. Se alguma fase crescer acima do linear, publicar a previsão e o plano. A execução continua sujeita a 330 minutos por job e ao saldo cumulativo. P6 depende do saldo e segue classe C, com D7 preservada. Checkpoints em despachos, resultados, merges e falhas. Consolidado matinal de aceites, PRs, custos, desvios e decisões.

**VALIDADO em 04/12/2026.** O confronto pareado da #2011 passou em classe A nos oito cortes na master `ed5a25c1414a19c63f72a5a694e625f693dd47c6`. As duas bases receberam o mesmo conjunto selado de entradas. No último corte foram comparadas 2.349 versões, 16 fatos e 1.910 linhas de vigência cadastral. Os candidatos e as evidências de procedência coincidiram em cada corte. As diferenças de ordenação entre candidatos com empate exato foram 0/1/6/7/6/7/7/7 por corte, com zero diferença semântica e zero ranking sem comprovação. O job consumiu 12min37s. O saldo passou a 16h43min26s. O checkpoint identifica variantes, selos, artefato e digest conferido por download. [Resultado do confronto 47449812449/1](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7427960094).

**MEDIDO, ensaio DEV 31709.** No commit do confronto, a ordem A da seed independente de 10.000 pessoas-base teve o primeiro ZIP aceito por HTTP, 4.883 observações persistidas em Silver e o primeiro corte publicado pelo Runner operacional. A consulta de recibo do instrumento confirmou o avanço do cursor, identidade do pacote, publicação, cobertura do índice e modelo #38 na mesma entrega. SQL, API e Processor usaram recursos descartáveis em rede interna sem porta publicada. O mesmo binário da sonda de ranking recusou a execução local com `INCREMENTAL_PROBE_ADMISSION`. Seu ponto de entrada exige GitHub Actions hospedado na master protegida. O contrato de admissão científico do 10k também fixa a seed 355. O ensaio operacional comprova a publicação, mas a exigência de publicar pela sonda do workflow continua pendente. A/B/C aguarda a conciliação dessa condição com a exigência do mesmo SHA. O orçamento remoto permanece em 16h43min26s.

**DECIDIDO pelo PO em 04/12/2026 após o [checkpoint 7428029202](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7428029202).** O PO autorizou novo SHA exclusivamente instrumental para ensaiar o primeiro corte da ordem A com a seed independente 31709. A decisão admite o despacho A/B/C no SHA protegido resultante, condicionado à identidade da árvore de runtime `8a04a4ce6c0ba5943344101a5ab0810c401c792e`, ao ensaio físico pela mesma sonda, aos gates e ao pré-registro. O PASS pareado da #2011 continua válido. Esta decisão prevalece sobre a exigência do mesmo SHA de Git entre o confronto e o 10k. A admissão científica conserva a seed 355 no runner hospedado e a comparação dos 24 cortes contra P1.

O ensaio usa a mesma compilação, o mesmo observador e o mesmo fluxo de publicação da sonda. SQL e aplicação compartilham um namespace com apenas loopback. A admissão local exige o fingerprint da seed 31709, o hash do primeiro ZIP da SEHAB, a entrega na primeira posição, o identificador da tentativa e o perfil DEV da base. O recibo local registra apenas agregados e `acceptanceEvaluated=false`. O modo pareado, os cortes seguintes e o cálculo de FDR ficam fora da admissão local. Para reproduzir, compilar a solução e a sonda como no workflow protegido e executar, a partir de Solution, `python3 scripts/incremental-local-first-cut.py --winner-archive <zip-operacional-38>`.

**Correção de preparo do ensaio.** O gate `source-sanity` da candidata `572622d65` reprovou a configuração TLS do harness e sinalizou a atribuição Python que gerava a credencial efêmera. A reprodução local confirmou os dois diagnósticos. O contêiner SQL passa a criar sua própria chave e certificado a cada tentativa. O cliente exige criptografia e confere o certificado apresentado contra o certificado daquela instância. A senha continua aleatória por tentativa e só é transportada no ambiente dos processos. O scanner e suas listas de exceção permanecem vigentes. O ensaio usa endereço de loopback numérico e limita os recursos de SQL. As tentativas locais de preparo não consomem horas de runner.

### P3 — primeira medição A/B/C após a equivalência da #2011

**MEDIDO.** No SHA protegido `12df472044ddfeeaa69589c8ae79589ba57ae575`, o ensaio independente da seed 31709 publicou 4.883 versões no primeiro corte pela sonda compartilhada. O digest do recibo local foi `f0eb32a2c80220c3b258c57e0dce845cfd9f0514757802b1e03a7fcda687496b`. O despacho 47465173037/1 começou com 16h43min26s de saldo. A ordem A completou quatro cortes, com igualdade de todos os sete componentes contra P1 e FDR observado por fonte de zero em cada um. No quarto, o recall por fonte foi 11.919/13.590, com 15.247 aceites, zero fusões e 458 bases divididas. Na quinta entrega o contador encontrou versão sem decisão individual no histórico acumulado e encerrou com `INCREMENTAL_ORDER_ELIGIBLE_WITHOUT_DECISION`. B e C foram puladas. O recibo global traz `measured=false` e quatro cortes concluídos. O código final de qualidade sobre o recibo incompleto foi emitido após o comando de descarte. Custo de 39min58s, saldo de 16h03min28s. O funcional 1k e o confronto da #2011 conservam seus resultados. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7429868274) · [Resultado e digest do artefato 15910961446](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7430521456).

**Diagnóstico.** O universo físico é apurado antes do scoring, quando o script enumera observações sem CPF ainda pendentes ou em conflito. O contador por fonte posterior enumera as versões sem CPF cujo método corrente está fora dos quatro métodos protegidos. D4 admite uma observação resolvida por `PROPAGACAO_NA_ORIGEM` sem resultado probabilístico próprio. O TRX 15906854749 na master confirmou fisicamente o caso de CPF tardio e o de propagação por referência publicada fora do run. A reprodução local do contador para essa forma de dado falhou com o mesmo código. O recibo público da tentativa não identifica a proveniência das observações do corte interrompido. A hipótese D4 continua aberta para aquele corte.

**Instrumentação proposta para a falha.** Diante de uma lacuna, manter a reprovação e exportar no recibo parcial apenas contagens. Alinhar observação e evento completo da mesma origem e destino, no mesmo snapshot. Distinguir evento com run publicado, evento sem run e casos sem explicação. Contar participação na elegibilidade e no scoring do corte, residência prévia, pureza do destino e ausência de atribuição. As contagens da quinta entrega ficam fora dos cortes concluídos. O material individual e o gabarito permanecem privados. A classificação de versões propagadas antes da primeira elegibilidade ao r1 na régua primária depende de interpretação expressa da unidade da Fase A. As duas alternativas são separar esse estrato e medir seus efeitos, ou incluí-lo na régua primária com denominadores explícitos. Ambas preservam o censo operacional e a contagem por par. A escolha permanece proposta.

### Elegibilidade ao r1 e efeitos da propagação na medição P3

**DECIDIDO pelo PO em 05/12/2026**, em resposta ao [checkpoint 7431317338 da #1851](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7431317338). Prevalece a alternativa A com avaliação operacional obrigatória. A unidade científica continua sendo a versão-fonte efetivamente elegível ao r1, incluindo perdas antes do blocking. A cada corte, o instrumento registra a elegibilidade antes de executar o scorer e reconcilia a população com as fontes da sonda e as decisões individuais. Uma versão já elegível conserva seu histórico mesmo após propagação ou proteção subsequente. A abstenção individual continua registrada como tal.

A vinculação D4 da mesma origem antes da primeira elegibilidade entra no estrato operacional de propagação sem decisão própria. Para explicar a ausência de decisão, exige-se coincidência da observação, origem e destino com evento completo de referência, publicado quando associado a um run, e vínculo propagado já observado antes do scoring. Ausência de decisão de versão elegível ou lacuna sem essa prova reprova o corte. A investigação da quinta entrega deve relatar o que a nova execução observar. A causa individual da tentativa histórica permanece indeterminada.

Cada corte relata a propagação anterior e posterior à elegibilidade e a população operacional ampliada, com uma contribuição por versão. A régua ampliada avalia o vínculo efetivamente publicado pelo gabarito independente e por toda a população do destino. Uma associação propagada a destino incorreto ou impuro conta como falsa. O denominador de FDR é o total de associações aceitas no estrato. Para recall, o denominador conta fontes com contraparte de outro Gestor presente no corte. Denominadores nulos são identificados. Os censos de pares, fusões, fragmentação, pendências e pessoas-base afetadas continuam abrangendo todo o estoque.

A versão histórica da régua P1 selecionava fontes pela situação posterior à publicação. A nova régua primária acumula a elegibilidade observada antes do blocking. Divulgar as diferenças de denominador separadamente dos desvios de comportamento. Preservar o P1 e os quatro cortes da run 47465173037/1. O confronto de artefatos individuais e a exigência de causa demonstrada para diferenças D4–D6 continuam obrigatórios.

**Limites e sequência.** Permanecem o modelo #38, Calibrador, scorer, limiar 0,95, margem 0,5, r1, b1, S4b, D1–D7, teto primário de FDR observado de 1%, estimador condicional, cap 8, alfa e multiplicidade registrados. A régua ampliada mede o impacto operacional. A decisão autoriza repetir A/B/C após integração protegida, Diagnostics, ensaio local 31709 e pré-registro. Saldo de referência de 16h03min28s no teto cumulativo de 24 horas-runner. O aceite do P3 precede P4, P5 e P6 conforme as condições vigentes.

### Confronto individual das ordens P3 com a referência P1

**MEDIDO em DEV.** Na run 47480324632/1, a ordem A concluiu os oito cortes. Em A5 o censo confirmou 806 propagações anteriores à primeira elegibilidade. Cada uma tinha evento completo da mesma origem e destino associado a run publicado. Em A7 houve uma fusão e sete falsos pares adicionais frente a P1. Em A8, os pares coincidiram, mas os componentes de decisões e efeitos publicados ainda divergiram. A classificação de uma associação pelo gabarito permanece independente da fidelidade da propagação ao evento. [Recibo A, decomposição e limites](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7433256234).

**Implementação do diagnóstico previsto em P3.** O confronto recupera o runtime, schema, catálogo e contratos da referência P1 no SHA `a3f2e8eca9578483bcf699ac943846e4881c6e44`, árvore de runtime `aa914bf746628d14b55f3a9c6b49e6245697761b`. A candidata usa `8a04a4ce6c0ba5943344101a5ab0810c401c792e`. O job protegido gera uma única vez o corpus com gabarito independente, sela os oito ZIPs v1 e v2 e verifica a igualdade dos campos lógicos salvo o carimbo cadastral. Cada ordem usa duas bases descartáveis. O observador e as normalizações semânticas são compartilhados. Os dois lados devem reproduzir seus próprios sete digests históricos em cada corte.

A comparação privada alinha versões, origens, decisões, grupos, candidatos e escores na precisão observada. Uma omissão de scoring só é atribuída diretamente a D4 se a versão já estava vinculada pela origem antes da primeira elegibilidade na candidata. O diagnóstico verifica também o destino corrente, as partições, pendências, fusões, fragmentação, datas e efeitos publicados. Mudanças em Gold ou no índice que incidam sobre uma identidade afetada são registradas para apuração. Coincidência de identidade afetada, isoladamente, não demonstra causalidade. Somente contagens agregadas saem da custódia.

O ensaio local usa exclusivamente a seed 31709 e o primeiro corte, com a mesma geração para os dois runtimes e SQL isolado por variante. A prova física na seed 355 depende dos gates, do Diagnostics, da previsão por ordem, do saldo e do pré-registro na #1851. Os resultados do confronto são diagnósticos; o aceite exige explicar todas as diferenças conforme D4–D6 e cumprir os demais critérios do mandato.

**MEDIDO, 05/12.** A/B/C completaram os 24 cortes da seed 355 na master protegida `de571d975db03c079e0514f207a1e9d3a5dace9d`. Em cada ordem o corte final contém 10.000 pessoas-base e 23.204 versões. O FDR observado primário permaneceu dentro do teto. Em A8 foram 5 falsos aceites em 15.311 aceites primários e 4 em 3.040 propagações anteriores à primeira elegibilidade. Na população ampliada foram 9 em 18.351. B8 teve zero em 18.480 e C8, zero em 18.403, na régua ampliada. Em C5 e C6 também divergiram partições, pendências e vigências frente a P1. A conferência causal individual permanece necessária para o aceite P3. Custo do job de 3h21min13s, saldo de 12h42min15s. O artefato global 15923039332 fixa os sete componentes da candidata por corte, preservados para a comparação com a referência P1. [Recibos, dados dos 24 cortes e reconciliação](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7434764396).

**Falha de preparo em 05/12.** O confronto 47503670606/1 terminou antes da admissão. O modo pareado chegou às duas fixtures que descreviam a consolidação ordinária. A reprodução com as flags do job apresentou as mesmas sete falhas e dois erros. A correção fixa os modos das fixtures e verifica também a consolidação diagnóstica completa e a rejeição de uma ordem trocada. A verificação local anterior ao próximo despacho inclui a suíte de preparo no modo efetivo e o primeiro corte físico da seed 31709. O descarte passou e nenhum artefato foi publicado. Débito de 30 s, saldo de 12h29min25s, com todas as repetições científicas preservadas para o confronto. [Checkpoint, causa e evidência](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7435710344).

### Desempenho primeiro e prova causal direcionada

**DECIDIDO pelo PO em 05/12/2026.** O confronto 47509356753/1 atingiu 98 minutos durante a referência P1. O recibo global confirmou zero cortes pareados. Esta emenda tem precedência sobre o desenho conjunto anterior, o teto cumulativo de 24 horas e a proposta de diagnóstico de 125 minutos. [Resultado e custódia](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7437720426).

1. Estado. Não despachar agora o confronto integral P1/P3 nem o diagnóstico de 125 min. Reconhecer como concluída a medição 10k A/B/C da run 47480324632/1, preservando recibos e o FAIL. O aceite integral do P3 fica pendente da prova causal e dos demais requisitos. A convergência final não prova, sozinha, a causa das diferenças intermediárias nem das diferenças de decisões e efeitos publicados. O desempenho pode ser tratado antes do aceite.

2. Desempenho (classe A, sem alterar D1–D7, proteções, modelo ou critérios).
- Começar pela janela do Processor (A: 5min50 no P1, 48min41 no P3). Separar espera até o Worker, execução, commit e atraso do polling (até 30 s). Medir leituras SQL, chamadas e esperas.
- Medir também o custo do instrumento (coleta, snapshots, comparação) nas duas variantes; a referência P1 instrumentada passou de 27 min sem concluir, contra 18min36 na rodada ordinária.
- Em massa sintética independente, separar novas origens, novas versões, confirmações A7, propagação D4 e recomposição Gold, controlando o perfil do pacote e variando o estoque.
- Otimizar somente o que a medição justificar. Se o custo for necessário ou estiver no instrumento, apresentar o plano viável com as evidências, sem forçar otimização.
- Validar por confronto pareado 1k e testes discriminantes dos caminhos alterados, com os gates ordinários.

3. Duas provas distintas, com SHAs fixados de P1, do P3 medido e do P3 otimizado.
a) P3 medido × P3 otimizado, equivalência de classe A no 10k:
- Reutilizar os 168 digests semânticos de incremental-p3-causal-baseline.json (run 47480324632/1, artefato e SHA-256 históricos). O runtime otimizado deve reproduzi-los com corpus, gabarito, sequência de entradas e contrato de normalização comparáveis.
- A coincidência dispensa reexecutar o P3 antigo para os sete componentes, mas não os testes funcionais, factuais e E2E que esses digests não representam.
- Em divergência: preservar o resultado e investigar, sem recalcular a referência com novas normalizações nem repetir automaticamente o runtime antigo.
b) P1 × P3: diferenças admitidas somente quando comprovadamente conformes a D4–D6.

4. Prova causal, combinada com a medição de desempenho 10k, sob custódia.
- O verificador confere cada diferença semântica e a classifica em:
  - conforme a D4–D6: propagação, vigência/confirmação A7, composição documental da Gold, temporalidade dos fatos e efeitos indiretos comprovados;
  - explicada, mas incompatível com as regras;
  - não explicada.
- Rótulo não basta: verificar origem, observação, confirmação, referência, vínculo e efeito publicado, com controles negativos contra classificação indevida.
- Cobrir todas as diferenças, com prioridade para A7, C5/C6 e C7, e reconciliar a cobertura com o total comparado. Cada corte parte do estado construído pelos anteriores.
- Gravar resultados parciais antes de qualquer timeout. Publicar somente agregados sanitizados.
- Limites: exceção específica de até 98 min por variante e por ordem, com 330 min por job. Se necessário, um job por ordem, com as duas variantes da ordem no mesmo job, entradas seladas idênticas e bases isoladas.
- Sequência de execução A, C, B, somente como prioridade: preservar a ordem interna dos oito pacotes, a identidade de cada ordem, a população, o gabarito e as referências. Adaptar e testar o mapeamento entre ordens, planos, recibos e consolidação, sem alterar o contrato dos digests. As três ordens são obrigatórias; A e C sozinhas são evidência parcial, não aceite.
- Jobs sequenciais. Após cada ordem, conferir recibos, custos e saldo antes de admitir a seguinte. Falha, resultado incompleto ou divergência seguem o tratamento do mandato, sem continuação automática.
- Adaptar e testar as guardas de custódia, proveniência e consolidação para esse desenho, sem exportar material privado.
- A exceção não autoriza despacho imediato: antes, concluir o diagnóstico de desempenho e pré-registrar a previsão total (preparo, compilação, coleta, comparação, publicação e limpeza) com margem de encerramento. Não amplia o número de repetições.

5. Orçamento. O teto cumulativo da campanha passa de 24 h para 36 h de runner, sem reiniciar a contagem: consumo registrado de 13h10min27s, saldo de referência de 22h49min33s, a reconciliar antes de cada despacho.
- Somente runners padrão; nada de runners pagos ou nova infraestrutura.
- Reservar para as validações remanescentes e o P4 o maior valor entre 1 h e a previsão fundamentada dessas atividades com margem. Atualizar a reserva após resultados materiais e não iniciar execução que a comprometa.
- Os limites por variante e por job ficam subordinados ao teto cumulativo. A ampliação não substitui o diagnóstico de desempenho nem autoriza repetir tentativa sem causa identificada.

6. Aceite autônomo do P3 quando houver, em conjunto:
- cobertura completa das diferenças nas três ordens;
- zero diferenças sem explicação comprovada;
- zero diferenças explicadas mas incompatíveis com as regras;
- zero erros de publicação, propagação, política ou precedência temporal;
- equivalência da otimização (item 3a);
- proteções preservadas;
- gates estatísticos, funcionais e E2E do mandato.
Falsos vínculos continuam contados como erros, mesmo com causa conhecida. Sem novo gate de zero fusões.

7. Depois: P4 (retirar o FULL V9, preservando calibrador, ciência e V8; reconciliar e encerrar #1988, #1990 e #2001). P5 depende do aceite, da previsão revisada de desempenho e do saldo após as validações; se não couber, registrar a previsão e a alternativa, sem reduzir cobertura.

8. Registrar conforme GOV-DOC-01, atualizar mandato, índice e saldo. Prosseguir autonomamente no escopo autorizado. Economizar créditos.

### Perfil do Processor em SQL descartável e leitura de aliases

**MEDIDO, 05/12.** Os recibos da ordem A somam 350,37 s no P1 e 2.920,97 s no P3 na janela do Processor. O cliente consulta o estado em intervalos de até 30 s. Na seed independente 31709, o primeiro pacote de 4.883 versões levou 68,71 s no P1 e 121,23 s no P3 nessa janela. O snapshot levou 2,84 e 4,74 s, a construção do traço levou 1,18 e 1,13 s e o confronto individual do corte levou 1,19 s. Foram conferidos sete componentes e 4.293 fontes comuns. Um corte local não estima sozinho o custo dos oito cortes do confronto sob custódia.

Em duas instalações SQL Server descartáveis, o método real de persistência recebeu pacotes de 32 pessoas. O estoque antes do primeiro pacote de cada sequência era de 10, 554 e 1.866 observações. A confirmação de conteúdo criou zero versões e as demais operações criaram 32 cada. A tabela usa o cronômetro de persistência do chamador.

| Operação de 32 pessoas | P1 em ms, por estoque crescente | P3 medido em ms, por estoque crescente |
|---|---|---|
| Nova origem sem CPF | 744 / 592 / 608 | 1.484 / 1.277 / 2.761 |
| Confirmação do conteúdo | 575 / 545 / 588 | 1.407 / 1.147 / 1.254 |
| Nova versão sem referência | 567 / 550 / 550 | 1.400 / 1.201 / 1.254 |
| CPF tardio | 1.311 / 1.214 / 1.446 | 3.091 / 2.583 / 2.951 |
| Nova versão após referência | 558 / 678 / 515 | 3.369 / 2.479 / 2.967 |
| Nova origem com CPF | 1.245 / 1.509 / 1.193 | 3.490 / 3.296 / 2.876 |

No P3, o CPF tardio produziu 32 vínculos determinísticos e 64 propagações observadas na origem em cada estoque. As três transações levaram 14,56 / 15,15 / 8,33 ms entre o último marcador do lote e o commit, conferido por ID de transação. Os pacotes dessa matriz não contêm todo o estoque de resultados probabilísticos de uma publicação real.

Em outro ensaio, o fluxo HTTP publicou fisicamente o primeiro pacote da SEHAB com o modelo #38 e processou as 958 versões da segunda onda da mesma Secretaria. Os demais gestores ficaram fora desse perfil. Na segunda entrega, os intervalos admissão → reserva foram 8,2 ms e 118,6 ms em P1 e P3. A validação consumiu 98,4 e 110,5 ms. Entre PROCESSANDO e o último marcador PROCESSADO transcorreram 26,11 s e 215,95 s. A janela HTTP observada foi 31,14 e 241,77 s. Nenhum desses resultados compõe a medição da seed 355.

**Diagnóstico.** O Query Store do P3 registrou 915 chamadas, 59.103.353 leituras lógicas e 176,66 s de duração acumulada da consulta de aliases individuais em `BlockingProjectionPersistence.LoadSqlServerSnapshotAsync`. O texto do statement foi confrontado com o SQL versionado. As duas principais consultas da recomposição Gold somaram 862.646 leituras e 11,92 s. Na segunda entrega, os workers SQL acumularam 2.768.437 ms de espera de paralelismo e 1.380.133 ms de latch no conjunto de consultas. Essas esperas podem se sobrepor. A comparação de valores, a ordenação por data de origem e ID de observação e a política de blocking permanecem as mesmas na candidata, que usa a função canônica de observações resolvidas por UUID para ler os aliases de uma pessoa.

**MEDIDO na candidata.** Um segundo par local usou os mesmos arquivos selados, o mesmo modelo e bases separadas. Cada variante executou a consulta 915 vezes. As leituras lógicas passaram de 59.143.678 para 70.359. Os tempos acumulados da consulta foram 263,98 s e 0,328 s. A leitura diagnóstica concorrente de eventos disputou CPU com a referência nesse ensaio. A execução anterior, sem essa leitura concorrente, medira 176,66 s. Em 5.598 associações observação–referência da candidata, o confronto bidirecional com a view original conferiu IDs, multiplicidade, nomes, nomes da mãe e datas de origem. O ensaio não estima diretamente a duração da ordem científica.

| Fase da segunda entrega | P3 medido | Candidata |
|---|---:|---:|
| Admissão à reserva | 122,7 ms | 106,5 ms |
| Reserva a PROCESSANDO | 110,9 ms | 188,8 ms |
| PROCESSANDO ao último marcador | 332,45 s | 38,05 s |
| Último marcador ao commit | 13,49 ms | 13,78 ms |
| Commit à observação HTTP final | 1,44 s | 23,08 s |

O primeiro commit foi vinculado ao marcador do lote pelo ID da transação no evento do SQL Server. Na candidata, o Change Tracking da tabela de instrumentação vinculou a linha à versão de commit. Os dois intervalos finais incluem a resolução dos relógios do SQL. A árvore candidata de runtime é `4f0be7fc4c836867921b1966f17ca766514d805e`. O novo modo `paired_processor` usa os mesmos oito ZIPs factuais em ambas as bases, exige os dois digests distintos da biblioteca que contém a consulta e os recibos individuais da sonda nos oito cortes. A ordem científica 10k e o aceite seguem pendentes.

**Ensaio da admissão 1k.** Na seed independente 31709, as duas árvores publicaram o primeiro corte de 489 versões e quatro fatos no mesmo conjunto selado. A sonda verificou a procedência dos candidatos nas duas bases. O corpus local contém 1.000 pessoas-base, 2.364 versões e 16 fatos nas oito entregas. Os quatro controles SQL da candidata passaram, assim como os 2.506 testes unitários. No primeiro preparo a aplicação local encerrou antes do recibo, sem diagnóstico conclusivo. A execução seguinte confirmou ambas as publicações com diagnósticos sanitizados. [Checkpoint do perfil](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7440890197).

A varredura suplementar de 247 testes Python com nomes E2E encontrou três falhas em utilitários offline de ZIP. Os mesmos três casos falharam na master `56da69f84` e na candidata no Python 3.12: uma expectativa distingue o erro para um caminho com diretório intermediário inexistente, e duas esperam um limite de leitura menor que o bloco de 64 KiB usado pelo verificador. Esses arquivos são idênticos nas duas árvores. O workflow do confronto não invoca esses utilitários. As asserções originais e os resultados foram preservados.

**Complemento medido no P1.** No mesmo perfil de 958 versões da seed independente 31709, a observação por Change Tracking separou 110,37 ms entre admissão e reserva, 99,31 ms de validação, 24,806 s entre PROCESSANDO e o último marcador, 11,51 ms até o commit e 6,116 s até o polling final. A janela HTTP foi de 31,128 s. Trata-se de uma repetição local de perfil com instrumentação adicional.

**Instrumento da prova por ordem.** O despacho direcionado escolhe A, C ou B e conserva os ordinais históricos 1, 3 e 2 das respectivas bases. Cada ordem sela os insumos antes da primeira admissão e preserva a leitura de cada variante conforme o contrato do corpus. Os dois passos físicos têm 98 minutos cada. O verificador grava a contagem de componentes reproduzidos assim que cada corte termina. Durante a segunda variante compara também os traços privados dos dois lados a cada corte completo. Um timeout conserva os agregados já materializados para o upload do job.

A cobertura usa a diferença de multiconjuntos dos sete componentes. Uma substituição produz uma remoção e uma adição. Cada lado entra uma vez no total. A atribuição exige vincular a observação à referência e ao efeito verificados. A conferência cadastral usa a confirmação e o representante daquele corte. Na Gold são conferidos o documento admissível e/ou as observações que alimentam a composição. Para o índice, o projetor congelado fornece as chaves para cada observação e cada pessoa publicada. O instrumento reconstrói as duas extremidades do intervalo a partir das datas do histórico e do relógio identificado da Gold. Uma mudança na mesma pessoa, sozinha, permanece sem explicação. Violação demonstrada de referência protegida é classificada como incompatível. Os escores, falsos vínculos e fusões seguem contabilizados.

O consolidado confere origem GitHub, tentativa, SHA, digest de arquivo, ordem de execução, oito cortes e sete componentes de cada lado. Para reutilizar os contrastes históricos de fusões e divisões entre ordens, exige os digests dos conjuntos individuais e a igualdade dos censos com o agregado original. Uma ordem isolada produz prova parcial. O aceite P3 depende também dos demais gates estatísticos, funcionais e E2E. O pré-registro de custo e o saldo antecedem cada despacho.

**Ensaio local da ordem A.** Na seed independente 31709 a primeira entrega publicou 4.883 versões por variante. O confronto individual reproduziu os sete componentes com 4.293 fontes comuns. A coleta do snapshot levou 8,721 s no P3 e 2,953 s no P1. A gravação do traço levou 2,949 s e 2,974 s, respectivamente. A comparação levou 3,719 s. Uma preparação anterior do instrumento encontrou o erro SQL 208 no P1. A instalação limpa da referência histórica permitiu confirmar a ausência da view de evidência documental e das duas tabelas correspondentes. A sonda verifica essa condição no P1 e consulta a evidência no P3. O ensaio usa o primeiro corte para validar o preparo e estimar custos. A comprovação científica dos oito cortes de cada ordem depende dos recibos sob custódia.

**Falha de preparo da ordem A e isolamento da fixture.** A execução 47550961530/1 da master `f1ca2d0c274e96da7660cc6ffa03c22850b14d42` parou em 30 s, durante a suíte unitária anterior à compilação. Nenhum pacote foi admitido, nenhum corte foi medido e nenhum artefato foi publicado. O teste de normalização de nomes técnicos e relógios herdou a ordem A do job. Seu cenário sintético não possui uma ordem física nem uma pasta sob custódia. O erro `INCREMENTAL_ORDER_CAUSAL_TARGET_ORDER` foi reproduzido com o mesmo comando de descoberta e as flags do despacho. A correção delimita o modo exclusivamente nessa fixture. O preparo deve executar a suíte com o glob e o ambiente reais de cada modo, além do primeiro corte pareado na seed independente. Preserva-se a falha como preparo e cobra-se seu tempo. Saldo após o despacho de 14h40min05s, com reserva provisória de 7h20min, antes da correção.

### Admissão do preparo causal e reserva após 47550961530/1

**DECIDIDO pelo PO em 05/12/2026.** Na combinação `incremental_10k_orders=true`, `p3_causal=true`, `causal_order=A`, o passo 15 da run 47550961530/1 deveria ter sido pulado. O preparo causal compila P3 e P1 antes de medir, com verificação dos pins e execução da suíte incremental sob as flags do despacho. Antes de cada despacho, conferir o plano dos passos do workflow e o primeiro corte local. Confirmar a tentativa e acompanhá-la a cada dez minutos até o recibo. A repetição corrige falha de preparo. A tentativa anterior consumiu 30 s de runner.

A rodada combinada cobre o 10k. Excluir a duplicação de 3h21min13s da previsão da reserva. Manter P4, validações remanescentes e margem. Como previsão atual, os gates da candidata e da integração #2024 consumiram juntos 4h11min19s, incluindo as regressões paralelas cobradas por job. Duas validações curtas de referência acrescentam 26 min. Com margem de 25% e arredondamento para cima, reservar 5h50min. O saldo após a falha era 14h40min05s, livre 8h50min05s antes dos custos da correção. Atualizar pelo consumo efetivo a cada despacho. A aprovação da ordem A e a previsão que couber no saldo livre autorizam as próximas ordens, na sequência C e B, com seus pré-registros e conferências individuais.

### Teto cumulativo de 48 horas da campanha

**DECIDIDO pelo PO em 05/12/2026, durante a ordem A 47555926376/1.** O teto cumulativo passa de 36 para 48 horas de runner. Os gates automáticos obrigatórios de PR e push, embora gratuitos, consomem cerca de três horas de runner por integração. O novo teto acrescenta 12 horas disponíveis. O perímetro de débitos, os custos já registrados e a contagem por job e tentativa continuam os mesmos. A decisão tem precedência sobre o teto de 36 horas da #2021. Preservar nos recibos e pré-registros anteriores o teto vigente ao tempo de cada execução.

Na abertura de A estavam debitadas 24h26min56s, incluindo os 30 s do preparo anterior. Aplicando o teto novo nesse mesmo ponto, o saldo era 23h33min04s, com reserva de 5h50min para P4, validações e margem; estavam disponíveis 17h43min04s antes do custo da ordem em andamento e dos débitos posteriores. Ao encerrar A, conciliar os tempos reais e conferir o recibo. Com A aprovada e previsão dentro do saldo livre, o executor pré-registra e admite C; após a conferência de C, procede da mesma forma para B. Continuam vigentes os limites de 98 min por variante e 330 min por job, a custódia, a prioridade A/C/B e os critérios causais, científicos, funcionais e E2E. [Pré-registro de A](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7443457574).

**MEDIDO em A, 47555926376/1.** Os oito cortes de cada variante reproduziram os sete digests históricos por corte. O job de 1h01min17s reprovou no confronto causal. Das 23.161 remoções e adições comparadas, 23.105 tiveram causa demonstrada conforme a D4–D6. Restaram 36 sem explicação em A7 e 20 em A8, zero classificadas como incompatíveis. Em A7 houve cinco decisões próprias com mudanças no conjunto de candidatos e na evidência Gold, uma mudança de vínculo, uma fusão adicional e sete falsos pares adicionais frente a P1. O vínculo diferente passou pelo scorer nas duas variantes. A8 convergiu em pares e partições; as diferenças residuais em A8 pertencem às decisões por origem. O FDR primário observado permaneceu no teto. O confronto não demonstrou a procedência de todas as mudanças de candidatos ou a cadeia individual até os efeitos publicados. C e B ficaram suspensas; o aceite do P3 segue pendente. [Recibo, digest, orçamento e decomposição por componente](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7444463034).

## Continuação após o perfil do Processor e precedência do CPF na mesma origem

**DECIDIDO pelo PO em 05/12/2026.** A #2022 prossegue com o confronto factual pareado 1k e a prova combinada 10k nas ordens A, C e B. A referência, a prova causal e os critérios de aceite do P3 continuam os da #2021. Após o aceite do P3, executar P4, a materialização do vínculo corrente (classe A), a reancoragem da origem pelo CPF vigente (classe D) e, em seguida, avaliar P5. As duas mudanças terão PRs e provas próprias. Aplicam-se o teto cumulativo de 36 horas-runner, a reserva e os limites da #2021.

**Classe A após P4.** Os incidentes de desempenho comunicados pelo PO afetaram a recomposição Gold (#1998), a leitura de origens no scorer (#2011) e os aliases do blocking (#2022). A view também participa da verificação de propagação do P2, de views Gold e Serving, de gatilhos e de procedures. O PO relata quatro incidentes e 34 referências em C#. O inventário de implementação deve conferir os consumidores e todos os pontos de escrita.

Manter em tabela o vínculo vigente por `pessoa_observacao_id`. Atualizar a tabela na mesma transação da publicação de linkage, do CPF determinístico, da retroalimentação, das correções e conflitos governados e da propagação D4. A view `identidade.v_vinculo_corrente` passa a ler a tabela com a mesma interface. Preservar o cálculo atual como oráculo nos testes e gates. Comprovar em cada corte igualdade entre a tabela e o cálculo, além dos digests da referência vigente.

**Classe D após a classe A.** O PO considera que as Secretarias aprimoram os dados cadastrais ao longo do tempo. Um CPF válido da versão vigente passa a determinar a pessoa à qual pertence a origem inteira (mesmo código na mesma base), independentemente dos demais campos do núcleo. Prevalece o maior carimbo cadastral de D4 e, em empate, a última admissão na ordem durável. Uma correção posterior pode mover a origem outra vez. Uma versão atrasada com o CPF anterior preserva a atribuição vigente.

Mover as observações anteriores e os respectivos fatos para o destino do CPF. Marcar o vínculo anterior como substituído no histórico interno, sem aviso ao gestor. Manter a correspondência de um CPF por UUID ancorado e um UUID por CPF. Um CPF novo exige destino compatível com essa unicidade. Para CPF já ancorado, usar a pessoa da âncora existente. O linkage deve preservar a nova atribuição das versões da origem. Recompor a Gold de ambas as pessoas e atualizar índice e Serving.

Após cada reancoragem, reavaliar apenas as origens sem CPF vinculadas à pessoa que perdeu ou à pessoa que recebeu a origem. Aplicar o mesmo modelo, limiar e margem. Uma origem muda de destino apenas com decisão que satisfaça confiança e margem; nos demais casos conserva seu vínculo. Esta é a exceção à preservação de referências estabelecidas. A decisão substitui a vedação de 29/09 à reancoragem automática exclusivamente nesse escopo. O histórico e os recibos das regras anteriores mantêm sua vigência para as execuções em que foram produzidos.

**Aceite da classe D.** Demonstrar que a reancoragem desfaz fusão anterior; cobrir CPF novo, CPF já ancorado em outra pessoa, mesmo CPF de outra Secretaria, dois CPFs na mesma origem com correção posterior, chegada atrasada do CPF antigo, fatos acompanhando a origem e reenvio idempotente. Comprovar que uma origem sem CPF pode mudar para a pessoa correta, conservar o vínculo por margem insuficiente e que pessoas externas às duas afetadas conservam seus vínculos. Executar regressões 1k e 10k contra a referência vigente, pelos critérios de classe D do mandato. A implementação, a medição, a validação e a ativação desta política permanecem futuras.

**Preparação da classe D em 06/12.** A candidata usa a confirmação cadastral durável de D4 e a reserva permanente de CPF. Na transação do Processor, o evento registra a confirmação que elegeu a versão, a admissão que motivou a mudança e os UUIDs anterior e atual. As observações e os fatos conservam suas identidades de origem. As consultas por pessoa passam a seguir a referência vigente. O histórico identifica a associação substituída. Uma confirmação idêntica em outra entrega não duplica a mudança de destino.

A reancoragem identifica na própria transação as origens sem CPF das duas pessoas afetadas. A fila associa sua reavaliação à entrega responsável. O Runner confere a versão progressiva e o representante A7 antes da decisão e da publicação. A verificação das âncoras protegidas continua obrigatória. As regressões em 1k e 10k e a prova funcional dirigida precedem o aceite desta candidata. O pré-registro de P5 depende do runtime final validado e dos marcos da #2036.

**Provas locais em DEV, 06/12.** A segunda chegada com CPF diferente reprovou na referência anterior com SQL 51121. Na candidata, os dois testes físicos do Processor passaram em SQL descartável. Cobriram a movimentação dos fatos, os dois destinos, a chegada atrasada, o empate cadastral, a retransmissão e o rollback. A publicação SQL recebeu duas decisões controladas para verificar a mudança com margem, a conservação do vínculo com margem insuficiente, a repetição idempotente e a preservação de uma terceira pessoa. A prova ponta a ponta com o vencedor #38 e as regressões científicas 1k e 10k seguem pendentes. A suíte unitária executou 2.507 testes com zero falhas e zero omissões. O DT-06 verificou as 92 entradas, a reaplicação e a restauração do estado histórico.

As dez regressões físicas adicionais no SQL descartável passaram, incluindo CPF tardio com fatos, concorrência, proteção de referências e rollback de publicação. O digest estrutural em CANDIDATE_INFO vem da instalação canônica 3.70. Na primeira candidata, os três caminhos de instalação da CI concordaram entre si e a instalação limpa local reproduziu esse digest. O DT-06 parte de um clone 3.57 e atesta reentrada e restauração sobre essa base. A origem de cada digest deve acompanhar seu uso.

Uma prova física adicional partiu de um resultado probabilístico publicado para a pessoa de um CPF já ancorado. A entrada de outro CPF, até então sem âncora, transferiu as duas versões da origem. O resultado bruto, o UUID publicado anteriormente e o escore histórico permaneceram consultáveis e a âncora original permaneceu com seu titular. A fixture usa uma associação inicial controlada e verifica o estado publicado antes da correção. O caso passou em SQL descartável junto à regressão preexistente de associação a destino estabelecido.

### Terceiro destino na reavaliação da classe D (#2039)

**DECIDIDO pelo PO em 06/12/2026, em resposta ao checkpoint 7467733516.** A limitação a duas pessoas da #2023 seleciona as origens sem CPF a reavaliar. Cada origem selecionada concorre no universo de candidatos vigente. Se a decisão completa do #38 apontar uma terceira pessoa, transferir para ela somente a origem persistente (base e código), com observações e fatos. As demais origens mantêm seus vínculos, inclusive no terceiro destino. Preservar âncoras, histórico, procedência e idempotência e recompor os UUIDs que perderam ou receberam a origem, com Gold, índice e Serving coerentes na publicação. O evento original delimita a reavaliação. A transferência não abre outra rodada.

Na abstenção, a origem conserva o vínculo anterior e o resultado bruto registra o motivo. A conservação não é confirmação probabilística. Falha de execução ou de guarda interrompe a publicação. A decisão é automática e mantém a fila técnica, as guardas e a auditoria, sem revisão humana por par nem aviso específico ao gestor.

**Provas e limites.** Exigir prova dirigida com gabarito independente, seleção real de origens e candidatos, modelo #38 e publicação física, além dos controles transacionais e das regressões 1k e 10k da classe D. Reportar por massa os vencedores externos, as transferências, as conservações e as abstenções, com denominadores. Quando ausente, registrar “cenário não exercitado nessa massa”. A prova dirigida não estima o risco populacional. O FDR agregado não certifica cada decisão. A decisão mantém os limiares, margem, proteções, modelo e orçamento.

O início da tentativa dirigida foi registrado às 22h18min46s BRT de 06/12 e o prazo termina às 00h18min46s de 07/12. O prazo corre continuamente. Registrar os estados e as limitações e encerrar o ensaio ao atingir o limite. A dispensa de prova depende do PO. Esta decisão autoriza implementação e validação em DEV. A fronteira da #2023 para as origens continua vigente. [Checkpoint de início](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7468754641)

**MEDIDO em DEV às 22h26min43s BRT de 06/12.** Na primeira execução do cenário dirigido, a fila publicou os três pacotes. O #38 reavaliou uma origem e escolheu o terceiro destino (posterior persistido 1,00000000 e margem 28,81643759). Houve uma transferência, zero conservações e zero abstenções. As seis origens corresponderam ao gabarito, as três âncoras foram preservadas e o fato histórico passou ao CPF esperado em Gold e Serving. O recibo da fila incluiu o índice e o oráculo de vínculo vigente passou. O descarte do SQL e o encerramento da janela foram registrados às 22h27min26s. A referência anterior recusou o terceiro destino com SQL 52994. TRX da contraprova `5daaeb70386b8bdc9b8c5c0bae27d81928e4418a24e5962f54cc6bd505bd7412`; TRX do modelo real `9f0c6da5270d958444971d8a81ea993ace7f899bfe3a68f8a3f4dd5b29cb805c`. As contagens descrevem exclusivamente o cenário dirigido. [Recibo da prova](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7468889433)

A publicação controlada em SQL descartável recusou a decisão ausente (52994). Duas conexões publicaram o mesmo run durante rollback e retomada. A verificação após rollback confirmou o vínculo original e a ausência de transição. A repetição com commit deixou um único evento de transferência ao terceiro destino, conservou a origem com margem insuficiente e preservou a origem externa. No caminho ordinário de publicação, o caso de margem insuficiente manteve o resultado bruto CONFLITO e o motivo, com zero entradas na fila humana para esse run. O TRX do teste controlado é `a04113f1e5a47c4c9d217c2abff06046c9ed9e85f22e55f7bfb1c702f7600c4f`. DT-06 aprovou as 92 migrações, a reaplicação e a restauração.

Para reproduzir a prova funcional, verificar o pacote oficial com `scripts/v9-e2e-1k-winner-pin.py`, em diretório privado, e fornecer o caminho de `selection.json` em `JORNADA_CPF_THIRD_SELECTION`. Compilar a suíte de integração em Release com `-p:IncrementalRankProbe=true` e executar via `dotnet vstest` o caso `Frozen_winner_moves_only_the_selected_origin_to_a_third_person` em SQL descartável isolado. O teste fixa o estado inicial e o gabarito antes da correção cadastral. O caso ordinário `Cpf_already_anchored_in_another_manager_moves_only_the_corrected_origin` cobre publicação com resultados controlados.

**Regressões.** O modo `cpf-vigente` registra por entrega e corte o número de reancoragens, as origens distintas congeladas, os terceiros vencedores e três desfechos mutuamente exclusivos. Transferências mudam o destino, conservações têm decisão confiante pelo destino anterior, e abstenções preservam o vínculo anterior com o motivo bruto. As transições reais devem fechar com as transferências. No 1k repetido, as duas bases devem concordar em cada corte e o total conta a massa uma vez. No 10k, cada ordem tem seus próprios oito cortes e conserva os marcos internos de tempo. Uma diferença com a referência exige atribuição individual à regra autorizada. A presença de uma reancoragem, isoladamente, não explica a diferença.

### Integração e regressões DEV do terceiro destino na classe D

**INTEGRADO.** O squash da #2039 é `e03b7b36160584b1ac39d1941cbb7393b1124619`. A árvore é idêntica à candidata `7b025e2eccb7b62497b089bc93f47c6485e258f6` e o runtime é `cd15cda528ed329f150d79d92cc6aac750ebc265`. A CI completa da candidata e o pós-merge executaram 201 testes SQL cada, com zero falhas ou omissões, inclusive desfusão, movimentação dos fatos e concorrência na publicação para terceiro destino. O Diagnostics da master, 47734193890/1, confirma a CI 47732509159/1; a regressão ampla 47732509140/1 passou. O checkpoint do squash preserva os digests e a contabilização. [Integração](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7469454152) · [TRX pós-merge](https://github.com/lucianox777/Jornada/actions/runs/47732509159/artifacts/16022997208).

**MEDIDO no gate físico de candidata.** A seed 355 teve oito cortes, 1.000 bases e 2.349 versões, das quais 2.305 resolvidas. Houve 2.211 TP, zero FP e 194 FN em 2.405 pares verdadeiros; recall de 91,93%, FDR observado de 0/2.211, zero fusões e 49 bases divididas. A progressão e o censo agregado coincidiram com o recibo de referência 15972257584. Os 16 fatos da coorte estavam atribuídos. A entrega dirigida complementar comprovou um fato atribuível e um sem atribuição em Silver, Gold e Serving, com histórico e replay preservados. Para reavaliação com terceiro vencedor, cenário não exercitado nessa massa. A transferência observada no teste dirigido da #2039 mantém seu denominador próprio. [Artefato 16021837842](https://github.com/lucianox777/Jornada/actions/runs/47730788875/artifacts/16021837842).

**Falha de preparo da primeira regressão 1k.** O job dedicado 47736768380/1 em `e03b7b361` consumiu 41 s. A etapa 14 parou nos testes Python antes de admitir o primeiro pacote. O ambiente `JORNADA_P3_TARGET_ORDER=cpf-vigente` alcançou duas fixtures que representam modos históricos. O comparador exigiu `cpfReview` nos seus recibos, reproduzindo oito erros locais. As fixtures do pareamento histórico e do ranking passam a fixar o modo que representam. No modo da classe D o campo segue obrigatório. Os controles novos exigem a rejeição de um corte sem recibo e de uma transferência deslocada entre cortes, mesmo com totais finais iguais. O controle positivo contabiliza a mesma transferência nas duas bases apenas uma vez. Os 76 testes passaram nos ambientes de 1k e 10k da classe D e no modo ordinário. O FAIL permanece no histórico. O preparo consumiu orçamento científico, com A em 19h41min33s, saldo de 28h18min27s e livre de 11h18min27s após reserva de 17h. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7469985287) · [Execução interrompida](https://github.com/lucianox777/Jornada/actions/runs/47736768380).

**VALIDADO no 1k factual em 07/12.** O squash da #2040, `cc8e73851941b2fbd961b4b379dd40dbaf7d6868`, preservou o runtime `cd15cda528ed329f150d79d92cc6aac750ebc265`. Os testes SQL da master passaram em 201/201 casos. O Diagnostics vinculou a tentativa 1 ao SHA e à CI 47738104346. Na seed independente 31709, os ensaios 1k e 10k publicaram o primeiro corte (489 e 4.883 versões) com as flags de cada modo. [Correção instrumental](https://github.com/lucianox777/Jornada/pull/2040) · [TRX](https://github.com/lucianox777/Jornada/actions/runs/47738104346/artifacts/16025605874) · [Diagnostics](https://github.com/lucianox777/Jornada/actions/runs/47739508228).

A execução dedicada 47741352584/1 levou 7min54s. O recibo 16025679102, SHA-256 `7b38e9a19cc4ae29fa90502281c550953dd588095b47f192d2800312ca93dea8`, confirmou os mesmos ZIPs e resultados individuais nos oito cortes das duas bases. O censo coincidiu com o recibo 15972257584 em todos os campos. Foram resolvidas 2.305 das 2.349 versões das 1.000 pessoas-base, com 2.211 pares verdadeiros aceitos, zero falsos aceites e 194 falsos negativos. O recall por pares foi 2.211/2.405 (91,93%) e o FDR observado foi 0/2.211. Houve 49 bases divididas e zero fusões. Os 16 fatos estavam atribuídos. As duas entregas complementares do Apoio e a prova dirigida de um fato atribuível e um sem atribuição passaram com histórico, replay e consultas por pessoa. A contagem da massa usa uma das duas bases equivalentes. Nos oito cortes houve zero reancoragens, origens selecionadas, terceiros vencedores, transferências, conservações e abstenções. Para o terceiro destino, **cenário não exercitado nessa massa**. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7470640750) · [Recibo 1k](https://github.com/lucianox777/Jornada/actions/runs/47741352584/artifacts/16025679102).

#### Aceite da classe D em DEV em 07/12/2026

**VALIDADO em DEV.** No runtime `cd15cda528ed329f150d79d92cc6aac750ebc265`, o 1k factual, as provas dirigidas da #2039 e o 10k A/C/B cumpriram os critérios da classe D. No cenário dirigido, o #38 escolheu um terceiro destino e a publicação transferiu uma origem com seus fatos. Os testes controlados cobriram conservação por margem, concorrência, idempotência e rollback. No 10k cadastral, as três ordens processaram, cada uma, as mesmas 10.000 bases completas e 23.204 versões da seed 355. Foram conferidos a procedência, o SHA-256 dos quatro pacotes de evidência, a igualdade entre os recibos das ordens e o agregado, 24 oráculos do vínculo vigente, 168 digests da referência de classe A, os controles de publicação, propagação, vínculos protegidos e as consultas de Serving. Os componentes e contadores individuais coincidiram nos 24 cortes com a referência. O confronto com P1 mantém o resíduo histórico sob a dispensa do P3. Esta validação não amplia a dispensa. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7470816141) · [Referência de classe A](https://github.com/lucianox777/Jornada/actions/runs/47696287705/artifacts/16010950101).

Em A, C e B, **cenário não exercitado nessa massa** para terceiro destino. Em cada um dos oito cortes de cada ordem houve zero reancoragens, zero origens selecionadas e zero terceiros vencedores, transferências, conservações por decisão e abstenções. A ausência de denominador impede estimar o risco individual. O cenário dirigido tem denominador próprio de uma origem. A autorização de produção permanece reservada ao PO.

| Ordem | Recall por pares no corte 8 | FDR por pares | FDR por fonte | Limite superior condicional por fonte | Fusões Gold / bases divididas |
|---|---:|---:|---:|---:|---:|
| A | 20.228/23.232 (87,07%) | 8/20.236 | 5/15.311 | 0,6465% | 1 / 458 |
| C | 20.413/23.232 (87,87%) | 0/20.413 | 0/15.353 | 0,3959% | 0 / 430 |
| B | 20.556/23.232 (88,48%) | 0/20.556 | 0/15.402 | 0,3945% | 0 / 425 |

O contraste de fusões e as populações afetadas coincidiram com a classe A. O teto observado de FDR por fonte foi atendido em todos os cortes. Os limites condicionais mantêm cap 8, alfa 0,05 e multiplicidade 24. A hipótese de independência dos grupos permanece sem validação independente. O aceite se restringe a DEV.

A run 47742618603/1 consumiu 1h16min07s, dos quais 87 s fora das três etapas de ordem. O agregado 16029997945 tem SHA-256 `b662d189e009f1097d3fe74cece0e4caa337af7463f9a881439a726765becf26`. [Agregado](https://github.com/lucianox777/Jornada/actions/runs/47742618603/artifacts/16029997945) · [A](https://github.com/lucianox777/Jornada/actions/runs/47742618603/artifacts/16027997325) · [C](https://github.com/lucianox777/Jornada/actions/runs/47742618603/artifacts/16029415077) · [B](https://github.com/lucianox777/Jornada/actions/runs/47742618603/artifacts/16030098989).

| Ordem | Etapa medida, classe D / classe A / #2022 | Processor observado, D / A (s) | Linkage, D / A (s) | Publicação ao retorno, D / A (s) |
|---|---|---:|---:|---:|
| A | 24min53s / 24min11s / 24min11s | 488,458 / 579,010 | 829,592 / 722,320 | 416,520 / 408,309 |
| C | 23min54s / 22min27s / 32min11s | 488,491 / 519,183 | 804,836 / 711,142 | 418,547 / 398,244 |
| B | 25min53s / 23min32s / 31min59s | 488,495 / 489,433 | 923,652 / 805,049 | 413,753 / 394,478 |

A publicação está incluída no linkage. A janela observada do Processor inclui a espera do cliente. O intervalo interno da #2036 vai da reserva à última escrita e termina antes da confirmação do commit. Os cortes tiveram um lote cada. O acréscimo no linkage e a redução da janela observada do Processor descrevem esta execução. A atribuição histórica dos 90,678 s de A2/A4/A8 continua inconclusiva.

| Corte | Versões novas | TP / FP / FN por pares | Falsos / aceitos por fonte | Fusões / bases divididas | Pendências anteriores reavaliadas / saldo | Processor observado / reserva à última escrita (s) | Linkage / publicação ao retorno (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| A1 | 4915 | 0 / 0 / 0 | 0 / 4176 | 0 / 0 | 0 / 171 | 91,10 / 69,53 | 96,34 / 71,75 |
| A2 | 4770 | 2015 / 0 / 207 | 0 / 7883 | 0 / 140 | 171 / 669 | 91,07 / 66,04 | 110,63 / 63,24 |
| A3 | 4798 | 5935 / 0 / 773 | 0 / 11553 | 0 / 304 | 669 / 1226 | 91,06 / 62,12 | 141,89 / 64,95 |
| A4 | 4888 | 11720 / 0 / 1761 | 0 / 15247 | 0 / 458 | 1226 / 1845 | 91,06 / 66,16 | 135,44 / 69,48 |
| A5 | 936 | 13712 / 0 / 1942 | 0 / 15267 | 0 / 458 | 1845 / 1850 | 31,04 / 21,52 | 82,60 / 36,49 |
| A6 | 944 | 15798 / 0 / 2223 | 0 / 15275 | 0 / 458 | 1850 / 1926 | 31,05 / 21,44 | 86,41 / 36,62 |
| A7 | 949 | 18001 / 7 / 2558 | 5 / 15295 | 1 / 458 | 1926 / 2007 | 31,04 / 21,35 | 85,75 / 36,72 |
| A8 | 1004 | 20228 / 8 / 3004 | 5 / 15311 | 1 / 458 | 2007 / 2142 | 31,05 / 22,76 | 90,52 / 37,26 |
| C1 | 4770 | 0 / 0 / 0 | 0 / 4049 | 0 / 0 | 0 / 156 | 91,10 / 69,10 | 92,82 / 68,90 |
| C2 | 4888 | 2001 / 0 / 208 | 0 / 7865 | 0 / 137 | 156 / 653 | 91,07 / 64,74 | 114,44 / 64,47 |
| C3 | 4915 | 5974 / 0 / 739 | 0 / 11625 | 0 / 280 | 653 / 1240 | 91,06 / 66,18 | 137,69 / 68,18 |
| C4 | 4798 | 11807 / 0 / 1674 | 0 / 15269 | 0 / 430 | 1240 / 1823 | 91,06 / 64,07 | 121,49 / 68,73 |
| C5 | 949 | 13857 / 0 / 1964 | 0 / 15299 | 0 / 430 | 1823 / 1907 | 31,05 / 22,72 | 86,27 / 36,34 |
| C6 | 936 | 15824 / 0 / 2263 | 0 / 15318 | 0 / 430 | 1907 / 1996 | 31,04 / 21,64 | 82,50 / 35,77 |
| C7 | 1004 | 18071 / 0 / 2591 | 0 / 15340 | 0 / 430 | 1996 / 2072 | 31,04 / 22,69 | 85,06 / 38,01 |
| C8 | 944 | 20413 / 0 / 2819 | 0 / 15353 | 0 / 430 | 2072 / 2090 | 31,07 / 21,78 | 84,56 / 38,15 |
| B1 | 4888 | 0 / 0 / 0 | 0 / 4171 | 0 / 0 | 0 / 142 | 91,11 / 68,69 | 94,53 / 70,04 |
| B2 | 4798 | 2063 / 0 / 219 | 0 / 7923 | 0 / 139 | 142 / 617 | 91,06 / 63,76 | 112,07 / 63,19 |
| B3 | 4770 | 5943 / 0 / 738 | 0 / 11578 | 0 / 291 | 617 / 1167 | 91,08 / 61,99 | 131,96 / 64,66 |
| B4 | 4915 | 11879 / 0 / 1602 | 0 / 15331 | 0 / 425 | 1167 / 1761 | 91,06 / 63,46 | 154,71 / 69,69 |
| B5 | 1004 | 14137 / 0 / 1753 | 0 / 15363 | 0 / 425 | 1761 / 1756 | 31,06 / 23,27 | 103,49 / 36,15 |
| B6 | 949 | 16253 / 0 / 2061 | 0 / 15380 | 0 / 425 | 1756 / 1828 | 31,05 / 21,99 | 104,95 / 35,59 |
| B7 | 944 | 18449 / 0 / 2352 | 0 / 15392 | 0 / 425 | 1828 / 1917 | 31,05 / 21,97 | 107,92 / 37,49 |
| B8 | 936 | 20556 / 0 / 2676 | 0 / 15402 | 0 / 425 | 1917 / 2013 | 31,03 / 22,47 | 114,02 / 36,95 |

#### P5 diagnóstico — previsão e plano antes do 100k

**PLANEJADO, despacho suspenso por capacidade.** A trajetória escolhida para a única sondagem P5 é B, fixada antes de qualquer resultado 100k no runtime acima. Entre as três ordens do 10k final, B teve a etapa mais longa (25min53s), maior linkage (923,652 s) e maior leitura do scorer (411,9 s, contra 313,6 s em A e 286,9 s em C). B8 reavaliou 1.917 pendências anteriores, consultou 5.130 linhas de evidência Gold para elas e encerrou com 2.013 pendências. C encerrou com um estoque maior, 2.090, e A com 2.142. O estoque isolado não explica a diferença de custo. A ordem permanece B inclusive se o perfil se revelar desfavorável.

A estimativa de dimensionamento considera dez blocos sequenciais de porte equivalente à coorte 10k, preservando tamanho e composição dos pacotes por gestor e onda. O cenário de custo constante dá 258min50s para as etapas medidas. Para representar o trabalho adicional de reavaliar pendências, o cenário de estresse mantém o acréscimo líquido de 2.013 pendências por bloco e a densidade de B8 de 5.130/1.917 linhas Gold por pendência. Isso acrescentaria cerca de 1.939.285 leituras de linhas de evidência na trajetória (oito cortes por bloco, estoques anteriores de zero até nove blocos). É uma hipótese de carga, não uma medição de leituras físicas SQL.

Nos oito cortes B, o ajuste descritivo da duração de leitura do scorer, em segundos, foi 15,953 + 6,327 × milhares de linhas Gold novas + 8,763 × milhares de linhas Gold de pendências. Ao retirar B8, o coeficiente do estoque foi 8,647 s/mil. O ajuste serve exclusivamente ao dimensionamento: a associação observada não identifica causalidade nem mede custo em 100k. Aplicando apenas o incremento de leitura (283,2 min) ao tempo base, acrescentando 20 min por job para preparo, selagem, conferência e encerramento e margem de 20%, a previsão de job único chega a **674,5 min**, acima de 330 min. O cálculo não soma outra vez leitura, publicação ou linkage já contidos no tempo base.

A alternativa mantém uma única população sintética independente, o modelo, o gabarito e a ordem durável B. Formar estoque por admissões reais, em blocos contíguos até 40k, 70k e 100k, medindo separadamente formação e pacotes de prova comparáveis nos marcos 10k, 40k, 70k e 100k. Estimativas individuais de 193,6 / 230,5 / 298,5 min, com os mesmos 20 min por job e margem. Total estimado 722,5 min (12h02min). São hipóteses para validar antes de qualquer despacho. A passagem entre jobs exige transferência sob custódia com digest e autenticação de SQL e Bronze, identificação do último ordinal e SHA admitidos, paridade do cursor, recibos, vínculos, índice e fatos, guarda contra admissão duplicada e teste de retomada com estado íntegro, incompleto e adulterado. O drill SQL/Bronze fornece a base para esse teste. A passagem integral desse estado entre jobs de P5 ainda carece de prova. Nenhum registro individual deve sair em artefato público.

No ensaio admitido, registrar por pacote e marco os tempos e marcos da #2036, leituras SQL, memória e disco, volumes e perfis de origens novas, versões, confirmações, propagações e pendências. Encerrar com recibo e limpeza diante de falta de custódia, divergência de estado, orçamento ou tempo insuficiente para completar o próximo bloco. O diagnóstico permanece limitado à trajetória sintética medida.

**Orçamento no encerramento do 10k.** A = 21h05min34s de medições, B = 55h09min19s de engenharia, total = 76h14min53s. Saldo A = 26h54min26s. Com a reserva vigente de 17h, o saldo livre registrado é 9h54min26s. O plano em três jobs excede esse saldo em cerca de 2h08min. A próxima condição para admissão é demonstrar a retomada sob custódia e reconciliar uma previsão por bloco que caiba no saldo disponível com margem, ou obter decisão específica sobre a reserva. P5 permanece sem despacho. P6 permanece reservado. Nenhuma evidência deste aceite autoriza HML, produção ou ativação.

### P5 diagnóstico B, piloto sequencial de zero a 40 mil pessoas-base

**DECIDIDO pelo PO em 07/12/2026.** O checkpoint 7472205093 encerrou a classe D em DEV e registrou uma previsão para 100k que excedia 330 minutos. O PO autoriza agora **uma execução em um job hospedado**, até 40.000 bases completas na trajetória B, sobre a árvore de runtime da classe D `cd15cda528ed329f150d79d92cc6aac750ebc265`. O piloto dispensa passagem de estado entre jobs. A decisão substitui a suspensão anterior apenas para este bloco. Mantêm-se os aceites das classes A/D, o modelo #38, as proteções e os limites. Os marcos 70k e 100k dependem de nova decisão sobre o plano revisado. P6, HML, produção e ativação continuam reservados. [Checkpoint de origem](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7472205093).

**Orçamento por finalidade.** O ponto de partida mantém A = 21h05min34s e saldo A = 26h54min26s de 48h. A reserva histórica de 17h abrangia 6h para regressões D e 11h para P5. As regressões D encerraram sua obrigação futura e seus custos reais continuam debitados. O saldo compreende 11h alocadas a P5 e 15h54min26s sem compromisso dessa reserva. A estimativa do piloto consome a alocação P5. As 6h liberadas não constituem crédito adicional. B no checkpoint era 55h11min31s e o total era 76h17min05s. Reconciliar trabalhos posteriores pelo custo efetivo de cada job/tentativa antes e depois do piloto.

**Previsão anterior ao despacho.** O primeiro bloco da #2041 partia de 103,53 min para quatro blocos de porte 10k na etapa B, mais 37,76 min de leitura incremental em função do estoque. Os 193,6 min publicados incluíam 20 min de preparo/encerramento e margem de 20%. Para o piloto, o tempo dos 32 pacotes já inclui as quatro provas. Reservar adicionalmente 15 min para medição e verificações novas e 20 min para preparo, recibos e limpeza. (103,53 + 37,76 + 15 + 20) × 1,25 = 220,36 min. O compromisso arredondado para cima é **225 min**, incluindo 25% de margem. A reserva P5 projetada após esse compromisso fica em 7h15 e o saldo A projetado em 23h09min26s. O teto de 330 min cabe na alocação P5 mesmo que a estimativa seja superada. Debitar somente o custo efetivo e atualizar a previsão conforme o ensaio local e os resultados. A margem de 25% prevalece sobre os 20% usados na #2041.

**Desenho fixado antes de qualquer observação 40k.** Gerador oficial demographic-primary/clean, pista independente da seed 41709, quatro gestores, duas ondas, revisão cadastral v2 e modelo #38 `6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee`. A seed 31709 serve exclusivamente ao ensaio local até o primeiro corte. Dividir a população única, em ordem de identificador sintético de base, em quatro grupos disjuntos de 10.000 bases completas. Cada grupo entrega onda 1 e onda 2 em B (SMS, SMDET, SMADS, SEHAB). Preservar todas as observações, códigos persistentes, datas, ordem das linhas no pacote e registros do perfil cadastral. Os 32 pacotes se vinculam por digest antes da primeira admissão. Validar cada integrante contra o CSV de observações e o gabarito independente do gerador. A chave efêmera, as identidades individuais e o gabarito ficam sob custódia. O processo de decisão recebe os ZIPs e o modelo.

As provas são os cortes 8/16/24/32, sempre SEHAB na segunda onda. Cada prova completa a trajetória do grupo até o marco 10k/20k/30k/40k. Os outros 28 cortes formam estoque. O relatório deve distinguir bases já presentes antes do pacote de prova, bases integralmente recebidas após ele, versões recebidas, observações em Silver e confirmações. Conservar os tamanhos efetivos e o perfil de atualização de cada pacote. Diferenças materiais de carga, ruído ou confundimento exigem explicitar o limite da comparação. Não substituir pacotes em função dos resultados.

**Medição, parada e custódia.** Registrar por corte a janela do cliente, marcos internos #2036 por lote e tentativa, leituras físicas (operações e bytes de arquivos SQL da base descartável) e buscas de página da instância isolada, RSS, disco, linkage, publicação e índice. A manutenção do índice está contida na publicação e esta no linkage. Os contadores físicos não substituem as buscas de páginas. Registrar origens novas, versões, confirmações, propagação e pendências reavaliadas, o recibo e digest de cada pacote, vigência, Gold/Serving, fila e oráculo do vínculo vigente. Conservar o último corte verificado em recibo progressivo e publicar somente agregados. Reservar 15 minutos para encerrar e limpar, com previsão atualizada antes de admitir o próximo pacote. Em interrupção informar estoque e ordinal realmente verificados, pacote eventualmente em curso e limitação da evidência. O recibo distingue bases já observadas das que já receberam todas as versões esperadas no gabarito. Entre marcos, o estoque completo pode ser menor que o número de bases presentes. A conclusão de 40k exige 32 cortes verificados e gabarito completo. O estado SQL e Bronze será descartado ao fim do job. Uma continuação poderá exigir reconstruir e cobrar todo o prefixo, ou validar previamente a transferência sob custódia. Reestimar 70k e 100k e submeter o plano ao PO.

**MEDIDO em 07/12/2026.** A run 47852208561/1 concluiu os 32 cortes, com 40.000 bases completas e 93.402 versões em 1h56min47s. As quatro provas SEHAB consumiram 76,067, 134,723, 217,312 e 359,453 s. A tendência e a carga reavaliada fundamentam a revisão de capacidade. A autorização do piloto foi consumida e o estado foi descartado. A decisão sobre continuidade requer dimensionar a reconstrução ou a custódia e os limites por job. [Relatório, custos por corte e previsão de 70k/100k](Relatorio_P5_DEV_Trajetoria_B_40k_20261207.md).

### Diagnóstico posterior ao piloto e condições da reavaliação dirigida

**DECIDIDO em 07/12/2026.** O PO autoriza o inventário, a captura validada e o diagnóstico de qualidade e custo, inclusive o contraste científico no prefixo de 10k sob as condições fixadas. A implementação dirigida exige evidência prévia de trabalho evitável, equivalência individual com a referência incremental integral nos 10k e 40k e redução de custo líquido. A correção de defeito demonstrado segue separadamente em classe B. O aditivo prevalece sobre interpretações conflitantes da equivalência e preserva o encerramento anterior. Saldo de entrada de medições 24h57min39s e reserva P5 de 9h03min13s. Nenhum aumento do teto. [Aditivo integral, evidências e limites](Aditivo_P5_Diagnostico_Reavaliacao_Dirigida_20261207.md).

### Auditoria F1 da reconciliação dos recibos

**DECIDIDO em 05/12/2026.** A segunda verificação dos recibos deve recalcular a cobertura dos sete componentes por corte, separando remoções e adições, conferir o balanço de cada lado e confrontar os totais com os três resumos. Contadores devem ser inteiros não negativos. O produtor emite uma representação compacta para componentes inalterados. Uma contradição no recibo deve ser detectada mesmo quando outro corte já comprova cobertura incompleta.

**Achado na revisão 39d1631a3.** A verificação secundária conferia o total de linhas, mas confiava na distribuição resumida por classificação. O achado não demonstra falso aceite na execução real. O ZIP original da ordem A permanece íntegro. A7 conserva 36 linhas sem explicação e A8 conserva 20. A correção instrumental não explica as mudanças de candidatos, evidências Gold, decisões e vínculos. O aceite depende da prova individual prevista para P3. Nenhum despacho físico é necessário para testar F1.

**Evidência local.** A suíte exercita os contadores detalhados de A7/A8 do artefato 15950331169 e distingue resumos contraditórios de uma reprovação íntegra. O pacote de auditoria informado pelo PO tem SHA-256 `251bbf008fdba4f4bb1978425ecb27997801afc8d6223b65fed25e759729f673`; a reprodução independente de sua suíte deve ser registrada separadamente.

### Decisão subsequente à ordem A e à auditoria F1

**DECIDIDO pelo PO em 05/12/2026.** A #2027 foi integrada com os 59 testes incrementais, controles de A7/A8 e dos resumos contraditórios e cinco gates aprovados. A reprodução externa não foi obtida. O ambiente de geração do pacote estava inacessível.

O confronto 47555926376/1 custou 1h01min17s no total, com 31min07s para o P3 e 27min57s para o P1. Antes da #2022 o P3 da ordem A consumia cerca de 67 min. A redução observada para o P3 foi de aproximadamente 36 minutos.

Capturar sob custódia antes da decisão os passes e chaves de blocking, as observações da evidência Gold e os eventos D4–D6 responsáveis pela diferença. Relacioná-los aos escores, margem, decisão e vínculo publicado, priorizando as cinco decisões de A7 e o histórico de A8. Uma cascata requer demonstração da causa inicial e de cada efeito atribuído. Reexecutar A com o instrumento validado e seguir para C e B em sequência conforme a admissão vigente.

O aceite ordinário exige zero incompatíveis e zero diferenças sem explicação. O PO autoriza dispensa explícita, exclusivamente após a prova estendida, com zero incompatíveis, gates estatísticos e funcionais cumpridos e igualdade individual de partições e pares com P1 no corte final de cada ordem. Registrar quantidade, cortes e categorias de todas as diferenças residuais e seguir para P4. O recibo histórico de A conserva seu FAIL. Custódia, limites de custo e gates de integridade permanecem aplicáveis.

**Implementação instrumental proposta.** Durante a pausa síncrona anterior ao agrupamento, já concluída a manutenção do índice, a sonda lê em SNAPSHOT os passes calculados com o vencedor fixado, as chaves físicas, os contribuintes e as revisões das origens. O confronto reconstrói cada interseção de cláusulas e a união dos passes e exige igualdade com os candidatos efetivamente observados. Os dados individuais ficam no diretório privado da tentativa. O progresso público distingue mudanças de candidatos, decisões próprias examinadas e linhas históricas mantidas, novas ou superadas no corte seguinte. A atribuição de uma cascata exige prova do passe alterado e compatibilidade com as evidências concorrentes, margem e vínculo. Os recibos V1 conservam o verificador de cobertura ordinária. Nos recibos V2, pendências ficam discriminadas por corte, componente, remoção e adição; a condição para análise de dispensa mantém os totais de não explicadas. A concessão da dispensa e o avanço ao P4 dependem da conferência da série e dos demais gates.

### Aceite excepcional do P3 em DEV em 06/12/2026

**VALIDADO em DEV com dispensa expressa da exigência de zero diferenças sem explicação**, conforme a decisão subsequente à ordem A. O SHA protegido medido foi `0ddbd40dcbc45ced38e6e36ec68cd52376e0ae1f`. Foram conferidos os recibos estendidos dos 24 cortes da seed 355 na sequência A, C e B. As três ordens atingiram 10.000 pessoas-base e 23.204 versões. Em cada ordem, o digest individual da partição final e as contagens de pares finais coincidiram com o P1 daquela ordem. O P3 otimizado reproduziu os 168 digests históricos. O verificador conferiu a procedência dos artefatos e reconciliou a cobertura a partir dos componentes detalhados.

| Ordem | Run/tentativa | Comparadas | Conformes | Incompatíveis | Sem prova individual | Job |
|---|---|---:|---:|---:|---:|---|
| A | 47581515262/1 | 23161 | 23105 | 0 | 56 | 48min41s |
| C | 47595134509/1 | 22429 | 22293 | 0 | 136 | 1h04min59s |
| B | 47601098627/1 | 23733 | 23719 | 0 | 14 | 1h03min04s |

**Risco residual aceito.** Das 69.323 remoções e adições comparadas, 69.117 ficaram explicadas e 206 permaneceram sem prova causal individual. São contagens por lado e por corte, com possível persistência da mesma diferença entre cortes. Cada célula abaixo soma remoções e adições.

| Ordem e corte | Decisões por origem | Partição | Pendência | Vigência/índice | Efeitos publicados | Bases fundidas | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| A7 | 16 | 2 | 1 | 12 | 3 | 2 | 36 |
| A8 | 20 | 0 | 0 | 0 | 0 | 0 | 20 |
| C5 | 4 | 2 | 1 | 14 | 5 | 0 | 26 |
| C6 | 15 | 4 | 2 | 27 | 7 | 0 | 55 |
| C7 | 19 | 0 | 0 | 6 | 0 | 0 | 25 |
| C8 | 30 | 0 | 0 | 0 | 0 | 0 | 30 |
| B7 | 4 | 0 | 0 | 0 | 0 | 0 | 4 |
| B8 | 10 | 0 | 0 | 0 | 0 | 0 | 10 |

**Qualidade observada no corte final.** O recall abaixo usa versões-fonte vinculadas ao verdadeiro contraparte sobre elegíveis ao r1. O FDR usa aceites falsos sobre aceites da régua primária. Os efeitos das propagações e dos falsos vínculos permanecem nos recibos operacionais e nos pares.

| Ordem | Recall por fonte | FDR por fonte | TP por pares | FP por pares | FN por pares | Bases fundidas | Bases divididas |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 11994/13836 | 5/15311 | 20228 | 8 | 3004 | 2 | 458 |
| C | 12085/13833 | 0/15353 | 20413 | 0 | 2819 | 0 | 430 |
| B | 12171/13801 | 0/15402 | 20556 | 0 | 2676 | 0 | 425 |

O FDR primário observado permaneceu abaixo de 1% em todos os cortes calculáveis. A maior fração observada foi aproximadamente 0,033%. Os gates preservaram o estimador condicional, o cap 8, as 24 configurações e os controles de publicação e precedência. Os erros de identidade continuam contabilizados, inclusive oito falsos pares no corte final de A. O aceite excepcional tem alcance DEV; a certificação científica continua no TEST lacrado do Calibrador.

**Aceite factual.** A prova pareada 47543857379/1 registrou equivalência nos oito cortes e 16 fatos no corte final. O recibo funcional 47429158348/1 cobriu AA01 e CRA1 do Apoio até Serving, replay, escopos, Monitor, busca desabilitada e o fato sem atribuição preservado em Silver, Gold e Serving. A rodada estendida conservou o runtime validado e os gates do Serving nas três ordens. Os FAILs e as diferenças de empacotamento entre execuções permanecem nos registros históricos. [Evidência funcional e seus limites](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7441858064).

**Orçamento ao concluir B.** Os três jobs somaram 2h56min44s. Consumo cumulativo de 34h56min19s, saldo de 13h03min41s, reserva de 5h50min e saldo livre de 7h13min41s antes dos custos posteriores. O P4 passa a ser a próxima etapa. [Recibos, digests e multiplicidades por lado](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7451289784).

### P4 — reconciliação e conversão do gate físico 1k

Após o aceite excepcional do P3, foram encerradas as propostas #1988, #1990 e #2001. A fila adotou o avanço terminal e o reingresso ao fim previstos em D5. A migração A7 consta do manifesto e o Runner usa V9DevQueueTerminal. O pré-registro e os recibos do mandato de 04/12 sucederam ao plano noturno. O encerramento conserva os históricos. [Checkpoint de reconciliação](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7451490350).

**Em implementação.** O gate automático admite os oito ZIPs de duas ondas em sequência e verifica, antes da entrega seguinte, o recibo do pacote, a publicação pelo vencedor e a cobertura do índice. O censo compara as versões com o gabarito independente e as projeções do Serving com o Gold. Outra base descartável exercita a recuperação após POISON, com recibo terminal, nova admissão ao fim da fila, publicação do pacote e replay idempotente. Os ensaios científicos e seus recibos históricos conservam a atribuição original. A materialização do vínculo corrente e a reancoragem por CPF têm provas próprias, após a conclusão do P4.

**Candidata P4.** A entrada operacional do Runner exige INCREMENTAL em DEV. Os testes SQL de caracterização e os contrastes científicos da fase 4 usam uma entrada interna específica de FULL descartável. O catálogo de preparo, MODEL_VALIDATION, V8 e a verificação dos arquivos históricos continuam disponíveis. O despacho operacional de 10k usa `incremental_10k_orders`; a antiga entrada `http_cohort_10k=true` reprova na admissão. O despacho padrão de 1k mantém a cadeia HTTP e seus controles de isolamento, autoria, contratos e auditoria, seguida de duas execuções pela fila e conferência do recibo funcional. O recibo identifica seu escopo de 1k.

**Medido localmente.** O ensaio isolado com seed 31709 no commit `82dde2122` publicou o primeiro corte, com 489 versões, pela operação ordinária de drenagem. O controle verificou o SHA do ZIP, a publicação e o índice. As chamadas antigas de FULL 1k, repetição e FULL da coorte HTTP 10k reprovaram na admissão. A compilação Release passou sem avisos e a suíte unitária oficial passou em 2.506 casos. A prova da candidata em runner hospedado precede o squash. A materialização do vínculo vigente segue em PR própria após o P4.

### Materialização transacional do vínculo vigente por observação

**Implementação da classe A decidida na #2023.** A migração canônica de 06/12 mantém uma linha por observação em `identidade.vinculo_vigente`, com índice de leitura por pessoa. A view pública conserva as dez colunas do vínculo vigente. A carga inicial e a conferência por corte usam o cálculo integral anterior, preservado em `identidade.v_calculo_vinculo_corrente`. A transação instala os gatilhos, popula a tabela, verifica a igualdade e altera a view. Qualquer divergência interrompe a transação.

| Escrita que pode mudar o vínculo | Observações conferidas na própria transação |
|---|---|
| CPF determinístico, retorno de UUID, correção, conflito e histórico ativo em `vinculo_fonte` | Observações de ambos os lados da alteração |
| Resultado probabilístico e publicação ou alteração da precedência de uma run | Observações do resultado, incluindo as alcançadas por um evento de referência dessa run |
| Mudança da origem de uma observação | A própria observação. A nova observação só pode receber vínculo após o INSERT, por chave estrangeira |
| Transição da origem progressiva ou inclusão de evento de referência | Todas as observações da origem, inclusive históricas. A atualização da tabela precede a projeção dos fatos no gatilho de UPDATE da origem |

**Conferência.** O gate físico 1k compara a tabela com o oráculo em cada um dos oito cortes. A conferência testa unicidade e diferença de conjuntos nos dois sentidos. No 10k, o modo de classe A (`incremental_10k_orders=true`, `causal_order=vinculo-vigente`) exige também os sete digests de cada um dos oito cortes A/B/C. A referência imutável é `incremental-p3-causal-baseline.json`, cujos 168 valores coincidiram com os recibos P3 aceitos das runs 47581515262, 47595134509 e 47601098627. A dispensa causal do P3 contra P1 continua limitada ao seu confronto original. A adoção da regra do CPF na mesma origem requer a PR de classe D posterior.

**Medido localmente.** Instalação limpa em SQL Server descartável, carga DEV, reaplicação sobre dados e igualdade com o cálculo anterior no cenário com publicações concorrentes em precedência, retorno de UUID, conflitos e correções governadas. O cenário também verifica recomposição Gold em replay e rollback. A validação hospedada e os confrontos por corte permanecem pendentes.

**Previsão preliminar para P5.** A etapa P3 dos recibos 10k de A/C/B levou 24min11s, 32min11s e 31min59s, respectivamente. Em cada ordem foram processadas 23.204 versões. O Processor somou 8,14/12,15/12,14 min e o linkage 12,87/15,47/15,33 min. Os subtotais do scorer integram o linkage. Ao fim das ordens foram reavaliadas 2.007/2.072/1.917 pendências anteriores. Os cortes têm pacotes de tamanhos diferentes. Essas observações não estabelecem proporcionalidade da cadeia até 100k.

A extrapolação linear do tempo de etapa para dez vezes a população dá 241min50s/321min50s/319min50s. No cenário C, restariam 8min10s dos 330 min para preparo, encerramento e desvios. Esse cenário não cobre o custo da nova manutenção transacional nem o efeito da classe D. Antes de admitir P5, atualizar a estimativa com a referência final, incluir o preparo, a verificação e a limpeza e confrontar com o saldo líquido. Se não couber, planejar jobs por blocos contíguos de entregas, com a mesma ordem durável, estado e modelo. A passagem de estado requer custódia autorizada, verificação por digest, teste de retomada e conferência dos vínculos e do índice no limite do bloco. O particionamento reduz tempo por job e mantém o consumo agregado no orçamento. Este registro não admite execução.

No ensaio local de primeiro corte com seed 31709, a API, o Processor e o Runner admitiram, processaram e publicaram 489 versões. A conferência comparou o vínculo materializado com o cálculo integral após a publicação e preservou os quatro fatos em Silver. As duas primeiras preparações locais pararam na prontidão da API porque o manifesto de arquivos estáticos do binário copiado apontava a outra worktree. A recompilação Release no caminho da candidata resolveu a falha. Esses preparos não consumiram horas de runner.

Os dois testes físicos oficiais de Gold (`GoldUuidRecompositionTests`) passaram na candidata local, inclusive as contraprovas de linha materializada ausente, contenção entre duas conexões e rollback seguido de nova conferência. A comparação em Python admite as três ordens com os 168 digests esperados e rejeita ordem ausente, corte sem prova física e alterações individuais de vigência, efeitos publicados e partição.

**Correções da candidata #2031.** O primeiro HEAD `9d4239a85` passou a prova 1k nos oito cortes, com 2.349 versões e 16 fatos (run 47612833768/1, artefato 15972257584, SHA-256 `cdfaf41ce2d470ab03daac72e4c2d50a41ae3580ee43cc633731716e757e6f17`). A CI 47612866926/1 revelou a contagem histórica fixa de 89 migrações e dois fixtures de publicação com OUTPUT sem INTO em tabela que passou a ter gatilho. O LocalDB 47612833759 extrai o último predicado do DT-06 para testar o gatilho de auditoria DT-15 e incluiu indevidamente uma exigência exclusiva da instalação completa. Atualizamos a contagem para 90, preservamos a posição e o conteúdo do predicado de auditoria e retornamos o identificador da linha inserida por SCOPE_IDENTITY na mesma instrução em lote. O ensaio DT-06 local passou no upgrade, na reaplicação e na restauração. Passaram os quatro testes físicos locais de publicação em ondas, conflito governado, equivalência da view e concorrência.

A primeira implementação atingiu o limite de espera local antes da publicação do primeiro pacote de 4.883 versões da seed independente 31709. Com 1.116 chamadas de criação/confirmação de origem, a procedure acumulou 48,45 s de CPU; os gatilhos da origem e do evento acumularam, respectivamente, 27,27 e 26,40 s. Esses tempos se sobrepõem. O plano corrigido reutiliza a compilação e limita a atualização a estados e eventos capazes de produzir ou retirar referência segundo o oráculo. Na mesma seed, em base limpa, o primeiro corte publicou as 4.883 versões e confirmou a igualdade com o oráculo. Em amostra de 4.589 chamadas, a mesma procedure acumulou 1,95 s de CPU e os gatilhos, respectivamente, 0,50 e 0,24 s. Os tempos descrevem o perfil local. A prova 10k de 24 cortes da classe A continua pendente.

### Desempenho do vínculo materializado no 10k da classe A

**DECIDIDO pelo PO em 06/12/2026, complemento ao item 3.** O aceite inclui a comparação de desempenho por fase, ordem e corte com o P3 no runtime otimizado da #2022. Uma piora material exige diagnóstico e correção de classe A antes da conclusão. A referência, o oráculo e os 168 digests continuam vigentes. O despacho executa A, C e B sob a mesma custódia, publica o recibo de cada ordem antes da seguinte e limita o job completo a 330 minutos. As pastas históricas identificam A=1, B=2 e C=3, independentemente da ordem de execução.

**Referência medida.** As etapas P3 das três runs duraram, respectivamente, 24min11s, 32min11s e 31min59s. A tabela transcreve os contadores originais em milissegundos. Cada célula apresenta Processor / linkage inclusivo. O primeiro cronômetro cobre a espera física pelo processamento; o segundo cobre o drain, incluindo publicação. Os recibos históricos não individualizam o intervalo da publicação. Uma diferença entre o tempo total e os dois subtotais também inclui HTTP, conferências e outros custos.

| Corte | A (ms) | C (ms) | B (ms) |
|---|---:|---:|---:|
| 1 | 91074 / 68168 | 121215 / 99456 | 121214 / 101547 |
| 2 | 91043 / 88873 | 121069 / 126963 | 121054 / 124448 |
| 3 | 91048 / 113883 | 121114 / 134003 | 121061 / 132313 |
| 4 | 91044 / 135332 | 121075 / 151497 | 121068 / 150703 |
| 5 | 31039 / 89231 | 61081 / 105244 | 61064 / 100912 |
| 6 | 31035 / 90442 | 61213 / 100420 | 61085 / 101052 |
| 7 | 31026 / 91266 | 61039 / 104829 | 61044 / 103113 |
| 8 | 31023 / 94824 | 61047 / 105612 | 61072 / 105775 |

Fontes do P3 em `0ddbd40dc`, tentativa 1, com digests vinculados no [recibo das três ordens](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7451289784). [Ordem A](https://github.com/lucianox777/Jornada/actions/runs/47581515262), [ordem C](https://github.com/lucianox777/Jornada/actions/runs/47595134509), [ordem B](https://github.com/lucianox777/Jornada/actions/runs/47601098627).

**Conferência da candidata.** Manter as mesmas medições inclusivas para calcular diferenças absolutas e relativas em cada um dos 24 cortes. A sonda também separa, com relógio monotônico, a entrada no Runner até o início de `full-publication` e desse ponto até o retorno do Runner após o commit. A segunda parcela inclui recomposição, índice e commit. Ambas particionam o tempo interno do Runner. Reportar a publicação separadamente e indicar a indisponibilidade do valor histórico isolado. Comparar os tamanhos dos pacotes, as pendências e o trabalho por ordem e corte ao investigar regressões. O recibo e a análise antecedem o aceite.

### Recálculo do vínculo após a primeira série da classe A

**MEDIDO na ordem A.** No SHA integrado `5556d9b7b`, o recibo A da tentativa 47674195850/1 reproduziu os 56 digests esperados e confirmou o oráculo nos oito cortes. O tempo acumulado de espera pelo Processor aumentou de 488,332 s para 968,607 s. Nos quatro últimos cortes passou de aproximadamente 31 s para 121 s por pacote. A consulta de status usa espera crescente limitada a 30 s. O drain acumulou 757,024 s, frente a 772,019 s na referência. A publicação até o retorno do Runner ocupou 436,590 s dentro do drain. Na série histórica o drain também executava a captura causal de P3. O comparativo do drain inclui essa diferença de instrumentação; o tempo do Processor termina antes dele. A piora material mantém a classe A em validação. [Run e evidência](https://github.com/lucianox777/Jornada/actions/runs/47674195850/artifacts/15998924051).

**Diagnóstico e correção de classe A.** Na seed independente 31709, o plano do INSERT de `sp_atualizar_vinculo_vigente` pôde percorrer o histórico de resultados depois da publicação. A chamada deveria consultar as observações recebidas. Em estado com 4.883 versões, medimos 128 chamadas unitárias sob rollback. Com o plano de lote já em cache, a consulta original consumiu 4.044.360 leituras lógicas e 5.033 ms de CPU nas 128 chamadas. A primeira proposta, apenas correlacionar a leitura pelo id, ainda consumiu 2.533.273 leituras depois de um lote grande em outra repetição. A migração distingue conjuntos de até oito observações das publicações maiores. O primeiro caminho limita a estimativa do conjunto de entrada a oito e correlaciona cada id ao oráculo; o segundo preserva a leitura em lote. O limite técnico seleciona o plano para o mesmo conjunto de observações, independentemente de seus atributos. A PK segue rejeitando duplicidades.

Depois de uma publicação de 4.883 versões, a consulta escolhida consumiu 6.942 leituras e 16 ms de CPU nas 128 chamadas unitárias. Dezesseis chamadas com duas observações consumiram 1.628 leituras, e com oito, 6.217; na consulta anterior foram 505.865 e 507.570. A atualização do lote de 4.883 linhas levou 157 ms na variante e 152 ms na original. Os tempos são do SQL local em base descartável, com comparação integral antes do rollback. Os testes verificam a inclusão das chaves nas duas fronteiras (oito e nove entradas), a preservação de uma ausência fora do conjunto e a recuperação por chamada própria. A prova do 10k no SHA corretivo continua necessária.

### Série 10k antes da correção do recálculo

**MEDIDO em DEV.** Na master `5556d9b7b`, a ordem A levou 31min13s, C levou 28min32s e B levou 30min20s. Na etapa correspondente da #2022, foram 24min11s, 32min11s e 31min59s, respectivamente. Os três recibos individuais concordaram com o agregado 16001806785, SHA-256 `5765599c338af3a31cf342568c84d6b303bd1db72bcefca7eef6466a9e742f30`. Os 24 cortes reproduziram o oráculo e os 168 digests. O job consumiu 1h31min39s de medição dedicada. [Recibos, comparações e contabilização](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7462305917).

Tempos em segundos. As colunas com dois valores mostram primeiro a #2022 e depois a #2031. O Processor inclui a espera até a confirmação de conclusão. O drain mede toda a chamada do linkage. As duas últimas colunas particionam o tempo medido dentro do Runner da #2031. A publicação está incluída no drain e na série histórica a sua duração isolada é desconhecida.

| Corte | Processor | Drain do linkage | Runner antes da publicação | Publicação até retorno |
|---|---:|---:|---:|---:|
| A1 | 91,074 / 91,089 | 68,168 / 85,684 | 18,704 | 63,829 |
| A2 | 91,043 / 91,050 | 88,873 / 108,000 | 42,920 | 61,932 |
| A3 | 91,048 / 121,058 | 113,883 / 110,148 | 38,023 | 68,984 |
| A4 | 91,044 / 181,081 | 135,332 / 125,871 | 42,749 | 79,976 |
| A5 | 31,039 / 121,050 | 89,231 / 79,982 | 37,585 | 39,240 |
| A6 | 31,035 / 121,118 | 90,442 / 81,352 | 37,636 | 40,541 |
| A7 | 31,026 / 121,120 | 91,266 / 80,990 | 37,476 | 40,352 |
| A8 | 31,023 / 121,041 | 94,824 / 84,997 | 39,952 | 41,736 |
| C1 | 121,215 / 91,092 | 99,456 / 83,530 | 18,686 | 61,704 |
| C2 | 121,069 / 91,049 | 126,963 / 107,641 | 42,591 | 61,986 |
| C3 | 121,114 / 121,058 | 134,003 / 142,313 | 67,037 | 72,119 |
| C4 | 121,075 / 91,045 | 151,497 / 137,358 | 52,954 | 81,187 |
| C5 | 61,081 / 121,063 | 105,244 / 85,892 | 43,310 | 39,600 |
| C6 | 61,213 / 91,044 | 100,420 / 81,925 | 40,241 | 38,499 |
| C7 | 61,039 / 121,041 | 104,829 / 84,886 | 40,814 | 40,905 |
| C8 | 61,047 / 61,080 | 105,612 / 83,328 | 39,522 | 40,757 |
| B1 | 121,214 / 91,144 | 101,547 / 85,695 | 18,942 | 63,562 |
| B2 | 121,054 / 91,049 | 124,448 / 109,683 | 45,474 | 61,082 |
| B3 | 121,061 / 121,120 | 132,313 / 131,996 | 60,447 | 68,433 |
| B4 | 121,068 / 121,055 | 150,703 / 131,743 | 46,066 | 82,567 |
| B5 | 61,064 / 121,051 | 100,912 / 83,654 | 40,495 | 40,013 |
| B6 | 61,085 / 121,123 | 101,052 / 82,240 | 40,456 | 38,545 |
| B7 | 61,044 / 121,050 | 103,113 / 83,739 | 40,359 | 40,263 |
| B8 | 61,072 / 121,038 | 105,775 / 86,249 | 42,949 | 40,174 |

A piora do Processor foi mais intensa na ordem A, com acréscimo de 480,275 s. Em B o acréscimo foi de 179,968 s e em C foi de 59,619 s. A #2033 integrou o recálculo dirigido em `17096861a`. Na comprovação do DDL corrigido, a única linha de metadados alterada identificou a procedure de recálculo. A instalação limpa, o upgrade e o bundle coincidiram no SHA-256 estrutural `80c88cf5fe82d6d632e9c4f1b5e15c8f71b55927517bc06a55fe6d6c9ea6c55d`. A CI da candidata aprovou 198 testes SQL, incluindo os quatro testes discriminantes. [Procedência da candidata](https://github.com/lucianox777/Jornada/pull/2033#issuecomment-7461951392). [CI e TRX](https://github.com/lucianox777/Jornada/actions/runs/47681554270/artifacts/16001891281).

### Precedência da medição interna do Processor

**DECIDIDO pelo PO em 06/12.** Após o [retry seletivo](Decisao_GOV_OPS_Correcao_Erros_Squash_CI_Master_20261111.md#exceção-seletiva-de-06122026-para-a-run-47683995981), conferir recibos, Diagnostics e gates das integrações #2034 e #2035. Fixar a master final, ensaiar no primeiro corte da seed 31709 e atualizar saldo, reserva e previsão antes do despacho único A/C/B. Conferir oráculo e 168 digests nos 24 cortes e comparar os cronômetros de escopo histórico comum. A aprovação da CI e o ganho de leituras SQL locais não medem o desempenho do 10k.

Preservar integralmente a janela HTTP/polling. A medição adicional distingue, conforme observabilidade, espera até reserva, execução interna, confirmação de commit e demora até o cliente observar PROCESSADA. Identificar entrega, lote e tentativa sob custódia e definir marcos, relógio e resolução. Validar os cálculos, a minimização e a ausência de interferência. Um instante gravado dentro da transação não comprova a conclusão do commit. Não reconstruir intervalos históricos por desconto fixo. O complemento do PO permite despachar a rodada corretiva com a janela histórica se a medição interna exigir ciclo próprio. Nesse caso, concluir a nova instrumentação antes do pré-registro do P5. As dependências da classe D e do P5 permanecem vigentes.

### Marcos internos do Processor no instrumento DEV

O modo de vínculo vigente mantém o cronômetro monotônico da janela HTTP e a política de polling. A medição adicional reutiliza o registro de lote no SQL e o evento de sucesso que o Worker já emite depois de `PersistValidatedAsync` retornar. A chave privada de correlação é entrega, lote e número de tentativa. O diretório privado é exclusivo da ordem e da tentativa do job. A saída agregada contém intervalos por ordinal de lote, quantidades e tempos. IDs e conteúdo dos registros ficam sob custódia. O modo seleciona a formatação JSON do log do Worker apenas no ensaio correspondente.

| Medida | Marcos e interpretação |
|---|---|
| Espera | O SQL calcula a diferença entre a criação do lote e a última reserva registrada. Quando houve tentativas anteriores, inclui esse histórico. |
| Execução até a última escrita | Diferença SQL entre a marca da reserva e a atualização final do lote dentro da transação. Inclui leitura da Bronze, validação e persistência. |
| Última escrita até a confirmação observável | O evento do Worker ocorre após o retorno do commit. O instrumento amostra o relógio do banco na leitura posterior e delimita a amostra entre o envio e o retorno dessa consulta no cliente. Publica os limites inferior e superior do intervalo entre escrita final e evento. Esse intervalo inclui o trabalho final da transação e o retorno ao Worker. A duração isolada da chamada de commit permanece desconhecida. |
| Commit visível até PROCESSADA observada pelo cliente | O limite superior usa o início da última consulta de status ainda pendente, ou o início do envio na ausência dessa consulta. O limite inferior usa o evento de sucesso mais tardio dos lotes, limitado a zero quando o cliente já viu o commit antes desse evento. A diferença assinada entre a leitura do cliente e o evento também consta do recibo. |

Durações em microssegundos. O SQL usa `DATEDIFF_BIG(MICROSECOND)` em timestamps `datetimeoffset(7)`; a resolução do campo não determina a acurácia física do relógio. Cliente e Worker no mesmo host usam UTC para correlacionar eventos. O cliente usa relógio monotônico para o teto da observação. A largura da janela de amostragem e o arredondamento são preservados nos limites. Distinções históricas permanecem no cronômetro HTTP/polling. Nenhuma duração interna é imputada às séries anteriores.

No ensaio local da seed independente 31709, o primeiro corte publicou 4.883 versões e passou no oráculo com a medição habilitada. Um lote na primeira tentativa levou 95.119 µs até a reserva e 82.189.401 µs da reserva à última escrita. O intervalo da última escrita ao evento posterior ao commit ficou entre 140.093 e 461.108 µs; o intervalo do commit visível à observação do cliente ficou entre 398.276 e 2.034.871 µs. Esses valores caracterizam o ensaio local. Os testes verificam múltiplos lotes, tentativas, limites, observação anterior ao registro do evento e rejeição de dados duplicados, faltantes ou contraditórios.


### Rodada corretiva do vínculo vigente em 06/12

**MEDIDO em DEV.** A execução 47696287705/1 na master `827adc8279ddad04397c7fb1363f97ce84d17317` completou A, C e B com o modelo #38. Em cada ordem foram admitidas 10.000 pessoas-base e 23.204 versões. Nos 24 cortes a tabela materializada coincidiu com o oráculo integral e os 168 digests coincidiram com a referência. Cada recibo individual concordou com o agregado. A conferência incluiu o SHA-256 do ZIP no GitHub, a origem, a tentativa, a ordem e o conteúdo. A prova factual 1k segue vinculada ao seu próprio recibo. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7464097623). [Agregado 16010950101](https://github.com/lucianox777/Jornada/actions/runs/47696287705/artifacts/16010950101).

| Recibo | SHA-256 |
|---|---|
| Agregado 16010950101 | `237ff4270e94334a7890357055447e382a308c8f7d0d70fd8bbd772bae1a765e` |
| A 16008655503 | `77967f3795a6a88c5488720962c4783c70a7eca88ce65b4f584f4b9c2023d383` |
| C 16008817879 | `3a099a208bf47269cc88e39f869d5b001c1e60f119a8e0d6fcb65e6917706f32` |
| B 16010222483 | `3c61c18db52356c9d5db7472e52df01a1a0671d679768decf03a71a80dbe31d4` |

A etapa medida de A levou 24min11s, a de C 22min27s e a de B 23min32s. Na #2022 foram 24min11s, 32min11s e 31min59s. O job completo consumiu 1h11min35s. Para interpretar as diferenças, conferimos também a carga de cada corte. Coincidiram versões novas, identidades Gold, linhas do índice, referências consultadas, incidências de candidatos e linhas de evidência Gold e Silver, incluindo a separação entre população nova e anterior.

Os valores abaixo são segundos. Em cada célula, a sequência acompanha a referência #2022, a primeira medição da classe A (#2031) e o recálculo dirigido (#2033). Para publicação há dois valores, pois a #2022 só dispõe do drain inclusivo. A captura causal da #2022 integra o drain. O trecho entre início da publicação e retorno após o commit já está incluído no tempo de linkage. A janela do Processor termina na resposta HTTP que confirma PROCESSADA.

| Corte | Processor #2022 / #2031 / #2033 (s) | Linkage inclusivo #2022 / #2031 / #2033 (s) | Publicação #2031 / #2033 (s) |
|---|---:|---:|---:|
| A1 | 91,074 / 91,089 / 91,129 | 68,168 / 85,684 / 83,058 | 63,829 / 62,488 |
| A2 | 91,043 / 91,050 / 121,144 | 88,873 / 108,000 / 99,899 | 61,932 / 57,645 |
| A3 | 91,048 / 121,058 / 91,063 | 113,883 / 110,148 / 107,672 | 68,984 / 64,629 |
| A4 | 91,044 / 181,081 / 121,054 | 135,332 / 125,871 / 125,914 | 79,976 / 76,323 |
| A5 | 31,039 / 121,050 / 31,192 | 89,231 / 79,982 / 74,534 | 39,240 / 36,284 |
| A6 | 31,035 / 121,118 / 31,276 | 90,442 / 81,352 / 74,794 | 40,541 / 35,619 |
| A7 | 31,026 / 121,120 / 31,100 | 91,266 / 80,990 / 76,193 | 40,352 / 36,947 |
| A8 | 31,023 / 121,041 / 61,052 | 94,824 / 84,997 / 80,256 | 41,736 / 38,372 |
| C1 | 121,215 / 91,092 / 91,131 | 99,456 / 83,530 / 84,156 | 61,704 / 63,123 |
| C2 | 121,069 / 91,049 / 121,331 | 126,963 / 107,641 / 98,756 | 61,986 / 57,163 |
| C3 | 121,114 / 121,058 / 91,425 | 134,003 / 142,313 / 108,164 | 72,119 / 64,585 |
| C4 | 121,075 / 91,045 / 91,136 | 151,497 / 137,358 / 118,238 | 81,187 / 70,910 |
| C5 | 61,081 / 121,063 / 31,038 | 105,244 / 85,892 / 78,351 | 39,600 / 35,100 |
| C6 | 61,213 / 91,044 / 31,047 | 100,420 / 81,925 / 74,141 | 38,499 / 35,301 |
| C7 | 61,039 / 121,041 / 31,040 | 104,829 / 84,886 / 75,494 | 40,905 / 36,187 |
| C8 | 61,047 / 61,080 / 31,035 | 105,612 / 83,328 / 73,842 | 40,757 / 35,874 |
| B1 | 121,214 / 91,144 / 91,247 | 101,547 / 85,695 / 82,610 | 63,562 / 62,444 |
| B2 | 121,054 / 91,049 / 91,060 | 124,448 / 109,683 / 102,957 | 61,082 / 60,644 |
| B3 | 121,061 / 121,120 / 91,074 | 132,313 / 131,996 / 117,181 | 68,433 / 62,797 |
| B4 | 121,068 / 121,055 / 91,369 | 150,703 / 131,743 / 138,813 | 82,567 / 69,691 |
| B5 | 61,064 / 121,051 / 31,446 | 100,912 / 83,654 / 86,657 | 40,013 / 33,675 |
| B6 | 61,085 / 121,123 / 31,041 | 101,052 / 82,240 / 88,917 | 38,545 / 33,569 |
| B7 | 61,044 / 121,050 / 31,165 | 103,113 / 83,739 / 92,983 | 40,263 / 35,798 |
| B8 | 61,072 / 121,038 / 31,031 | 105,775 / 86,249 / 94,931 | 40,174 / 35,861 |

| Ordem | Processor nas três séries (s) | Linkage nas três séries (s) | Publicação nas duas séries (s) |
|---|---:|---:|---:|
| A | 488,332 / 968,607 / 579,010 | 772,019 / 757,024 / 722,320 | 436,591 / 408,309 |
| C | 728,853 / 788,472 / 519,183 | 928,024 / 806,873 / 711,142 | 436,756 / 398,244 |
| B | 728,662 / 908,630 / 489,433 | 919,863 / 794,999 / 805,049 | 434,638 / 394,478 |

**Desempenho observado.** A varredura corrigida na #2033 deixou de produzir quatro esperas consecutivas de cerca de 121 s em A5–A8. As quatro observações foram 31,192 / 31,276 / 31,100 / 61,052 s. A soma das três ordens no Processor caiu de 1.945,847 s na #2022 para 1.587,626 s. Na ordem A, individualmente, a espera acumulada ainda excedeu a referência em 90,678 s (18,6%). A2, A4 e A8 foram observados uma consulta de status mais tarde. Isso mede o que o cliente esperou. A duração interna dessas três entregas na #2022 é desconhecida. Os relógios internos da #2036 se aplicam prospectivamente. Preservar esse limite em qualquer previsão de escala.

**Orçamento no fechamento da medição.** O job dedicado 146229908199 consumiu 4.295 s, com 85 s fora das três etapas por ordem. A chegou a 19h40min52s e o saldo dedicado a 28h19min08s. Antes do pós-merge da #2036, B somava 41h25min16s e C somava 61h06min08s. O pós-merge da #2036 pertence a B e será somado quando seus jobs terminarem. [Checkpoint com os recibos por ordem](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7465363312).

### Fechamento delimitado da classe A em DEV

**DECIDIDO pelo PO em 06/12/2026.** A decisão abrange o SHA `827adc8279ddad04397c7fb1363f97ce84d17317` e a tentativa 47696287705/1. Preservar os 24 oráculos, os 168 digests e os controles funcionais e de qualidade. A queda agregada da janela HTTP do Processor coexistiu com acréscimo de 90,678 s em A, concentrado em A2, A4 e A8. A observação uma consulta mais tarde deixa em aberto o custo interno. O linkage histórico inclui outra instrumentação e os recibos não separam sua contribuição. Preservar medições originais e resultados desfavoráveis.

**Prazo e método.** Aproveitar o comparativo já iniciado na seed local independente 31709 e fixar, em cada variante, os mesmos ZIPs e a sequência das entregas precedentes. Foco nos caminhos de A2, A4 e A8, com os marcos e limites de observação da #2036. A janela adicional é única e corrida, de 06/12 às **19h09min01s até 21h09min01s BRT**, inclusive em trocas de sessão e de branch. Ao expirar, recolher os resultados, encerrar com segurança e publicar a conclusão ou a limitação. A decisão exclui outro 10k dedicado exclusivamente a investigar esse resíduo. Regressões por impacto de alterações posteriores continuam obrigatórias. [Checkpoint de início](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7465879818).

**Critérios e precedência.** Ausência demonstrada de piora material remanescente e demais gates aprovados permitem o aceite ordinário. Piora interna material demonstrada exige correção e validação. Se a atribuição continuar inconclusiva, o PO autoriza o fechamento exclusivamente em DEV com ressalva de desempenho, desde que a pendência se restrinja a esses 90,678 s, a equivalência se mantenha, inexista outra incompatibilidade, todos os demais gates tenham passado e estejam preservadas a segurança, a custódia e a correção funcional. Esta decisão prevalece sobre a exigência anterior de concluir a atribuição antes da classe D somente nesse caso. Registrar o desfecho efetivo e a limitação. Modelo, limiares, política de identidade, qualidade, orçamento e autorizações de produção seguem suas decisões próprias.

**Sequência.** Preparar a classe D em branch isolada durante o diagnóstico. Integrar e validar conforme a #2023 após o fechamento autorizado da classe A. O P5 usará os marcos internos da #2036 no runtime final validado, respeitando o pré-registro, a comparabilidade da carga, custódia, margem e saldo. A medição prospectiva do P5 identifica seus próprios gargalos. A ressalva histórica depende de prova específica para ser resolvida.

### Resultado do diagnóstico local do Processor na classe A

**MEDIDO em DEV em 06/12/2026.** No ensaio dirigido de A2, a seed independente 31709 gerou um único conjunto de oito ZIPs. Os hashes físicos foram conferidos nas duas variantes. Cada base descartável recebeu A1 (4.883 versões), publicou pelo modelo #38, confirmou o recibo e o índice, e recebeu A2 (4.834 versões). Ao medir A2, ambas tinham duas entregas admitidas e exatamente uma concluída na fila. A referência usou a árvore de runtime `4f0be7fc4c836867921b1966f17ca766514d805e` da #2022 e a variante usou `2767e4ce2da2fd00c163ed7c2682ce79e67b1be2`. O SQL e o runtime da variante coincidem com os da rodada corretiva. A sonda da #2036, a ordem dos pacotes e o método foram os mesmos nos dois lados. Uma tentativa por lote em ambas as bases.

| Marco em A2 (segundos) | Referência | Variante |
|---|---:|---:|
| Criação à reserva | 0,094343 | 0,051076 |
| Reserva à última escrita antes do commit | 105,311237 | 91,427660 |
| Última escrita ao evento posterior ao commit, intervalo | 0,191823–0,279576 | 0,213020–0,299265 |
| Commit à observação pelo cliente, intervalo | 15,439180–22,163368 | 1,104542–2,033898 |

O trecho da reserva à última escrita foi 13,883577 s menor na variante em A2 neste par. O horário exato do commit não é observável. Os intervalos limitam a sua posição entre as marcas da aplicação e do SQL. A comparação local usa outro corpus e outro ambiente. As diferenças entre limites de observação não permitem corrigir as janelas históricas por subtração.

As tentativas locais anteriores ficaram incompletas. Na coleta por corte, a referência alcançou A3 e a variante alcançou A1 antes da interrupção do drain. Os intervalos da reserva à última escrita na referência foram 104,478265 / 114,331461 / 109,544232 s e na variante 89,970990 s em A1. A primeira coleta sem marcos recuperáveis também terminou antecipadamente.

Para alcançar A4 e A8, o ensaio local seguinte reconstituiu a ordem desde A1, com outro conjunto fixo da seed 31709 compartilhado entre as variantes. Na referência, conferimos separadamente os sete recibos duráveis contra os ZIPs, o run publicado, a versão do modelo e as contagens de avaliação. Com A8 admitida e sete cortes concluídos, o digest do índice corrente coincidiu com o do sétimo recibo. A última entrega foi medida até a observação de PROCESSADA.

A conferência retrospectiva do instrumento local tentou comparar cada recibo antigo com a posição final do cursor e reprovou após recolher os oito marcos da referência. A consulta independente usou o ordinal de cada recibo histórico e conferiu o índice corrente no ordinal da cabeça. Os sete recibos reconciliaram. A preparação do segundo lado encontrou os diretórios de entrega já selados. O ensaio leu o pré-registro existente e verificou o tamanho e o SHA-256 de cada um dos oito ZIPs antes de abrir a base da variante.

No par de oito cortes, o digest dos oito SHA-256 de transporte, em ordem de onda e gestor (hexadecimal minúsculo, um por linha, LF final), foi `3bd9ad8676e4a90f32456ba4084658b2e4c60e785dad05088f777cde7f8e54b5`. Cada entrega teve um lote e uma reserva. Nas duas bases, os sete cortes precedentes chegaram à publicação pelo vencedor e deixaram recibo com digest do índice. A tabela inclui os resultados desfavoráveis de reserva e de observação pelo cliente.

| Corte | Versões | Reserva (referência / variante), s | Reserva à última escrita, s | Diferença interna, s | Última escrita ao evento posterior ao commit, s | Commit à observação HTTP, s |
|---|---:|---:|---:|---:|---|---|
| A1 | 4883 | 0,078844 / 0,054544 | 91,570455 / 73,836994 | -17,733461 | 0,150798–0,257706 / 0,153035–0,256039 | 1,146921–2,034261 / 0,723808–2,034682 |
| A2 | 4834 | 0,078838 / 0,085137 | 104,265573 / 98,862439 | -5,403134 | 0,194746–0,287727 / 0,224241–0,314535 | 16,499843–22,155876 / 21,854866–22,175901 |
| A3 | 4829 | 0,047483 / 0,096260 | 93,091118 / 80,840277 | -12,250841 | 0,196341–0,287564 / 0,265700–0,354188 | 1,540603–2,031432 / 1,495427–2,034693 |
| A4 | 4881 | 0,129016 / 0,210781 | 101,973337 / 90,148085 | -11,825252 | 0,319106–0,405723 / 0,211359–0,297891 | 18,582245–22,156443 / 0,391902–2,032198 |
| A5 | 958 | 0,033317 / 0,069076 | 37,202326 / 32,593928 | -4,608398 | 0,047526–0,133637 / 0,032067–0,121870 | 1,098648–2,033685 / 1,637543–2,032514 |
| A6 | 999 | 0,135326 / 0,112781 | 38,670116 / 33,666057 | -5,004059 | 0,069610–0,155893 / 0,040200–0,129610 | 21,648430–22,167396 / 0,510522–2,032393 |
| A7 | 1012 | 0,062503 / 0,065280 | 40,451119 / 35,752772 | -4,698347 | 0,049189–0,136142 / 0,046448–0,133679 | 19,941770–22,150674 / 0,494488–2,032339 |
| A8 | 971 | 0,058890 / 0,072013 | 39,144772 / 34,878936 | -4,265836 | 0,068126–0,154959 / 0,049018–0,135482 | 21,248162–22,170428 / 1,350675–2,031970 |

**VALIDADO exclusivamente em DEV, com ressalva de desempenho (item 4.c).** Na seed 31709, o intervalo da reserva à última escrita caiu em A2, A4 e A8 em 5,403134 / 11,825252 / 4,265836 s no par de oito cortes. Em A2, o cliente observou o evento posterior ao commit 16,499844 s depois na referência e 21,854867 s depois na variante. Os limites desde o commit se sobrepõem. A espera de reserva também aumentou em alguns cortes. Esses marcos locais não explicam o acréscimo histórico de **90,678 s** da ordem A. A atribuição permanece **inconclusiva**. A redução de **358,221 s** no conjunto A/C/B corresponde à janela observada do Processor. A diferença de instrumentação no linkage histórico impede isolar a contribuição do SQL.

O fechamento abrange `827adc8279ddad04397c7fb1363f97ce84d17317`, run **47696287705/1**. Os 24 oráculos, 168 digests, gates funcionais e de qualidade e a prova factual 1k já registrados sustentam a equivalência. Os controles de pós-merge e Diagnostics passaram. No diagnóstico, a execução usou apenas a seed sintética independente, servidores descartáveis sem rede externa e ZIPs fixos. Os resultados não revelaram nova incompatibilidade funcional, de segurança ou de custódia. A ressalva abrange somente o resíduo histórico de A2/A4/A8. O item 4.c dispensa concluir sua causa antes da classe D. Não houve despacho científico adicional. A coleta local terminou às **20h32min44s BRT**, dentro da janela única iniciada às 19h09min01s. Os contêineres foram encerrados e a cópia de trabalho temporária foi removida após a conferência dos digests.

A classe D segue em branch e PR próprias, com regressões proporcionais à mudança de identidade e seus aceites 1k e 10k. P5 depende do runtime final validado, da previsão por corte, do pré-registro, da custódia e do saldo. Os marcos da #2036 medirão os gargalos desse runtime. A limitação histórica permanece registrada. [Resultado e artefatos](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7465363312). [Instrumentação #2036](https://github.com/lucianox777/Jornada/pull/2036). [Decisão e precedência #2037](https://github.com/lucianox777/Jornada/pull/2037).

Em 07/12 o PO admitiu o prefixo prospectivo selado da seed 41709 para o contraste P5 e incluiu o diagnóstico causal de empates de ordem. Vigem a hipótese, a entrada, os limites de comparação e o custo do [pré-registro metodológico](Aditivo_P5_Diagnostico_Reavaliacao_Dirigida_20261207.md).

Em 08/12 o PO priorizou o [diagnóstico da entrada de grupos](Diagnostico_P5_Entrada_Grupos_20261208.md) e condicionou o ensaio prospectivo B até 20k à comprovação da lacuna e validação da captura.

A prova pequena 48075551647/1 confirmou a não interferência nos 16 cortes. O diagnóstico 48077805253/1 concluiu os dois grupos autorizados. Em B9 a oferta de candidatos de G1 e a indisponibilidade de referência verdadeira coexistiram em 1.251 das 1.292 novas INDEFINIDA. O [relatório do P5](Diagnostico_P5_Entrada_Grupos_20261208.md) reconcilia as duas réguas, os mecanismos, as limitações e o saldo. O mandato conserva a reavaliação integral.
