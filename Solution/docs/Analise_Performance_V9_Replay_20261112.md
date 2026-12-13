# Análise de performance V9 — preparação do replay (12/11/2026)

## Contexto
O PO solicitou prosseguir na investigação de otimizações do calibrador TF4/324, sem mudar o algoritmo científico. A campanha física vigente utiliza `V9NestedCalibrationCoordinator.EvaluateAsync` e `V9PhysicalSqlAdaptiveCalibrationProbe.RunAsync`.

## Evidência no código
Antes desta proposta, cada hipótese elegível executava `frame.Where(x => x.Partition == "VALIDATION").ToArray()` e criava `c.Execution with { TotalComparedConfigurations = 1 }` dentro do laço. Os objetos são equivalentes entre hipóteses do mesmo grupo físico. A criação de assinaturas, a carga SQL, a materialização de pares e o ajuste FS são realizados por grupo; `EndToEndRepetitions=0` já desativa as repetições completas de benchmark na busca.

## Alteração proposta
Materializar uma vez por grupo `validationFrame` e `replayExecution`, reutilizando os dois valores nas chamadas a `EvaluateFrozenHoldoutAsync`. Nenhum replay é eliminado. Preservam-se a seleção de TRAIN/VALIDATION, todas as métricas, snapshots, checks de divergência, 324 hipóteses, TF4, AUTO_0, FDR, limites e tratamento de erro.

## Impactos, riscos e validação
A alteração reduz alocações e varreduras de memória, mas **não há evidência de ganho significativo no tempo total**: o custo dominante pode estar em SQL/FS/Rank-Resolve. É necessário CI, testes de equivalência e benchmark físico antes de atribuir ganho. A avaliação de compartilhamento de tabelas SQL entre conexões independentes permanece investigação separada, não autorizada nem implementada.

## Precedência, governança e rastreabilidade
Proposta de engenharia decorrente do pedido de investigação do PO, **não constitui aprovação de nova política científica ou arquitetural**. A precedência das decisões vigentes, inclusive GOV-DOC-01, GOV-V9-MARGIN-REUSE-20261111 e GOV-V9-RESTAURAR-PROGRESSO-BASELINE-20261112, permanece intacta. Branch `perf/v9-hoist-validation-replay-input-20261112`, arquivo `Solution/src/Jornada.Linkage.Parameters.Worker/V9NestedCalibrationCoordinator.cs`. Não integrar na master antes dos gates e aprovação aplicáveis.

## Continuação — indexação dos resultados físicos (12/11/2026)
Após a PR #1462, a primeira amostra pós-SQL caiu de 107,8 s para 72,5 s, mas essa observação não estabelece causalidade. Uma otimização adicional, isolada na branch `perf/v9-index-physical-results-20261112`, substitui buscas `Single(predicate)` repetidas nas coleções de métricas, snapshots e opções por índices `ToLookup` construídos uma vez por grupo físico. Cada consulta mantém `Single()`, preservando falha para chaves ausentes ou duplicadas. Os replays congelados, o SQL, os dados científicos e as políticas permanecem inalterados. Impacto esperado: menos varreduras CPU por hipótese; ganho de tempo global desconhecido e possivelmente pequeno. Validar build e testes antes de integrar. Esta proposta não aprova reutilização de tabelas SQL entre conexões, nem modifica decisões vigentes ou o índice de decisões.


## Instrumentação opt-in de tempo dos índices e replays (12/11/2026)

**Contexto:** a diferença observada entre as dez hipóteses coincidentes dos runs #43292437608 (#1462) e #43295710416 (#1462 + #1463) requer separar custos por fase, sem concluir causalidade.

**Alteração técnica proposta:** no coordenador `V9NestedCalibrationCoordinator`, quando `V9_REPLAY_TIMING_DIAGNOSTICS=1`, emitir exclusivamente ao console linhas `[V9 PERF DIAG]`, com `phase=index_build` (construção cumulativa dos três `ToLookup`, por grupo, contagens das coleções e milissegundos) e `phase=frozen_replay` (uma chamada `EvaluateFrozenHoldoutAsync`, por hipótese elegível, milissegundos e SHA da hipótese). A medição usa `Stopwatch` ao redor das operações existentes. Flag ausente/desligada mantém os logs anteriores sem novos registros. Não são expostos nomes ou dados pessoais.

**Limitações:** `index_build` inclui a criação dos três índices mas não o tempo das consultas às estruturas indexadas; `frozen_replay` mede duração de chamada, não o P95 científico produzido por ela. Os tempos de console e contagem de entradas têm custo operacional apenas com flag ligada. A instrumentação não altera o algoritmo, SQL, partições, políticas, grupos, critérios científicos nem o número de replays. Os dados observados não constituem benchmark A/B; é necessário comparar execuções pareadas em ambiente controlado e múltiplas repetições para inferir regressão.

**Validação exigida antes de adoção:** compilar, executar testes e conferir que com a flag ausente não há linhas novas; com flag ativa conferir uma medição de índice por grupo e uma de replay por hipótese elegível, sem alterar métricas nem contabilidade das 324 hipóteses. Revisão/CI pendentes na PR de instrumentação. Não reverter #1463 com base nesta evidência isolada.

**Governança:** instrumentação diagnóstica submetida para revisão, não é decisão funcional/científica aprovada pelo PO; preserva GOV-DOC-01 e as decisões vigentes, sem mudança no índice de decisões.

**Registro de validação da PR #1469:** a primeira CI `jornada-pr-required-fast` (run #43307543496) aprovou `security-guards` e `unit-runtime`, mas `deterministic-build` falhou com seis diagnósticos CA1829/CA1826 porque três coleções indexáveis foram contadas com `Count()` no log opt-in. Correção de manutenção aplicada no commit `76c1af153caf5566f35be5e868c1bb875dca4b83`, trocando somente essas chamadas por propriedades `Count`. Nova CI e validação da medição física permanecem pendentes; nenhum resultado científico foi produzido nesta correção.


## Ativação manual das medições na campanha 100k (12/11/2026)

O workflow manual `.github/workflows/v9-v3-four-name-100k.yml` passa a aceitar `replay_timing_diagnostics` (booleano, `false` por padrão). Quando habilitado, exporta `V9_REPLAY_TIMING_DIAGNOSTICS=1` para o calibrador, emitindo `[V9 PERF DIAG]` no console. Desabilitado, exporta `0` e não gera esses novos logs. A campanha mantém as 324 hipóteses declaradas (81 TF4 x 2 misturas x 2 margens), a ordem e os replays, sem mudar resultado científico, recursos, timeout ou dados.

**Segurança e operação:** continuam obrigatórios `workflow_dispatch` pelo proprietário, `refs/heads/master`, `expected_sha` idêntico ao `GITHUB_SHA`, `security_preflight_approved=true`, dados sintéticos e demais gates existentes. A instrumentação não habilita automaticamente a campanha nem o TEST; a escolha de marcar o checkbox no dispatch é operacional, após verificação de segurança e aprovação aplicável.

**Rastreabilidade:** PR #1469 integrou a instrumentação após CI aprovada. Esta alteração oferece o canal para executar a mesma instrumentação na campanha manual. A avaliação pareada com a versão sem #1463 continua experimento futuro; não há inferência causal autorizada nem mudança no índice de decisões vigentes.


## Medição real e conclusão operacional do run #43309643251 (13/11/2026)

- **Execução:** SHA `ccb3ffe052b3923eb093c921ff8c642505c1f01d`, 324/324 hipóteses concluídas (100%), envelope com três finalistas, `worker_exit=0`, seguida de **timeout da etapa física aos 305 min**; resultado do workflow `FAILURE`. Auditoria técnica posterior e VALIDATION independente **não executadas**. Evidência agregada [#14005260596](https://github.com/lucianox777/Jornada/actions/runs/43309643251/artifacts/14005260596).
- **Indexação #1463:** quatro medições `index_build` de 3,874; 0,029; 0,222; 0,269 ms, total 4,394 ms para grupos de 64, 4, 128 e 128 solicitações, respectivamente.
- **Replay:** 324 medições `frozen_replay`, média de 92,286 s por chamada, sem equivalência com duração de parede (concorrência). A etapa concluiu as hipóteses em 303,7 min e encerrou perto do limite de 305 min.
- **Interpretação:** a construção dos índices é desprezível ante os replays e não sustenta atribuir vários segundos extras por hipótese à construção `ToLookup`. A diferença observada entre #1462 e #1463 segue sem causalidade demonstrada; o diagnóstico não substitui A/B.
- **Tratamento operacional:** [registro GOV-V9-324-TIMEOUT-FISICO-315-20261113](Decisao_GOV_V9_324_Timeout_Fisico_315_20261113.md) propõe elevar o limite da etapa física e o rótulo ETA a 315 min sem mudar o job 360 min, os critérios científicos, as 324 hipóteses ou a obrigação de VALIDATION.


## Revisão operacional aprovada pelo PO — log único por hipótese (13/11/2026)

A medição histórica acima descreve o comportamento da PR #1469 e das execuções anteriores, em que `phase=frozen_replay` saía numa linha `[V9 PERF DIAG]` além da linha `[V9 PROGRESS]`. Por decisão expressa do PO em 13/11/2026, a versão seguinte deverá **fundir** os campos de replay com o progresso num só `Console.WriteLine` por hipótese quando ambas as opções estiverem ativas, sem alterar o cálculo científico ou a contabilidade. Quando o progresso estiver desligado e apenas a flag PERF estiver ligada, a linha de diagnóstico original permanece disponível; `phase=index_build` continua por grupo. O registro canônico da decisão é [GOV-V9-LOG-UNICO-PROGRESSO-REPLAY-20261113](Decisao_GOV_V9_Log_Unico_Progresso_Replay_20261113.md).

**Não inferir causalidade:** reduzir `lock (Console.Out)` e escritas é otimização de instrumentação com benefício potencial, **não demonstra** que o console causou o timeout do run #43309643251. Validar o custo físico por comparação A/B pareada; a execução #43499315560 foi iniciada com versão anterior e não muda retroativamente. O ETA linear e o limite de 315 minutos permanecem inalterados.

**Integração confirmada (13/11/2026):** PR [#1493](https://github.com/lucianox777/Jornada/pull/1493), squash SHA `4b95d73b8c691894a41468e97f9d3578a39b0e06`, CI [#43511538731](https://github.com/lucianox777/Jornada/actions/runs/43511538731) com três gates verdes. O efeito físico do log único sobre duração total permanece **não medido**; a prova 100k de SHA anterior não é validação dessa mudança.

## Retificação de comparação histórica — primeiro TRAIN 324 sem console (13/11/2026)

**A comparação 303,1 versus 303,7 min acima era incompleta:** a campanha manual [#43105369099](https://github.com/lucianox777/Jornada/actions/runs/43105369099), ainda antes da implementação do progresso físico por hipótese, concluiu **324/324** em **14.039.465 ms = 234,0 min** do recibo `V9_CALIBRATION_MEMORY_PER_BATCH_V1`, e o job **terminou SUCCESS**. Ela tinha zero mensagens `[V9 PROGRESS]` e `[V9 PERF DIAG]`. Depois, a [#43159426682](https://github.com/lucianox777/Jornada/actions/runs/43159426682) executou 324/324 em **18.186.467 ms = 303,1 min** com progresso, `Stopwatch` individual e gravação `hypothesis-progress.jsonl` por hipótese. A [#43309643251](https://github.com/lucianox777/Jornada/actions/runs/43309643251) levou **18.224.732 ms = 303,7 min** com dois logs/hipótese e sem o arquivo individual.

O intervalo de **69,1 min (+29,5%) entre a campanha sem logs e a primeira com progresso** constitui forte sinal para investigação do custo da instrumentação, mas não prova que `Stopwatch` ou `lock` isoladamente causaram a diferença, pois commits, runners/regiões e operações concomitantes variaram. O `Stopwatch` global do lote já existia na versão mais rápida, enquanto as novas medições por hipótese foram introduzidas junto com escrita síncrona no console e em arquivo; estes fatores não foram isolados por A/B. **Não declarar as otimizações de #1462/#1463/#1465 como ganho líquido de parede medido**: os dois runs completos posteriores ficaram em ~303 min. A unificação da PR #1493 carece de prova física. A [retrospectiva numérica e de código completa está no baseline](Baseline_Tempo_Decorrido_V9_100k_20261112.md#retrospectiva-ampliada--localizar-o-primeiro-train-324-pass-sem-log-por-hipótese-13112026).

**Governança:** apuração documental, não é nova decisão de benchmark, mudança de código ou autorização para executar 100k. Sem nova decisão vigente, o índice não é alterado nesta PR. GOV-DOC-01.

> **Absorção histórica da #1468 em13/12/2026:** identidades/SHA/estados CANCELLED das duas runs conferidos via GitHub. Tempos e número de hipóteses abaixo são os relatados na PR histórica, sem nova autenticação dos logs nesta rodada; não constituem benchmark novo. A recomendação de experimento é proposta histórica, suspensa neste mandato.



## Comparativo observacional das execuções #43292437608 e #43295710416 (12/11/2026)

**Escopo:** primeira execução corresponde ao merge da PR #1462 (SHA `0f685b9855b4ce8072d7e04209484df33d2ab52c`), e a segunda ao merge da PR #1463, cumulativa à #1462 (SHA `ebd5ce8b4b1bfef4f0ec4945fa433414e354a476`). As duas campanhas foram canceladas, após respectivamente 10 e 18 hipóteses. A comparação pareada se limita às dez primeiras hipóteses, cujos identificadores e ordem coincidem.

| Hipótese | #1462 pós-SQL (s) | #1462 + #1463 pós-SQL (s) |
|---:|---:|---:|
| 1 | 72,5 | 79,7 |
| 2 | 70,7 | 80,8 |
| 3 | 71,8 | 77,8 |
| 4 | 69,8 | 78,8 |
| 5 | 73,8 | 80,6 |
| 6 | 76,3 | 81,5 |
| 7 | 75,7 | 77,7 |
| 8 | 77,2 | 77,8 |
| 9 | 73,2 | 80,6 |
| 10 | 73,7 | 78,3 |

**Reconciliação aritmética em13/12:** os dez valores da tabela somam734,7s e793,6s: médias73,47s e79,36s, diferença+5,89s (+8,02%). A prosa original da #1468 informava73,6/79,1s e+5,5s/+7,5%; fica preservada aqui como divergência histórica, não como estatística recalculada correta. Tempo decorrido até a décima hipótese: 14,7 min versus 16,1 min. Na segunda campanha, o ETA caiu de 506,8 min na décima hipótese para 451,9 min na décima oitava; isso não demonstra aceleração comparativa perante a primeira campanha, cancelada na décima.

**Interpretação:** as dez diferenças são positivas, indício observacional consistente de maior tempo na segunda execução, porém **não comprovam causalidade atribuível à #1463**. O diff da PR #1463 constrói três `ToLookup` uma vez por grupo e substitui buscas lineares `Single(predicate)` por buscas indexadas com `Single()`; mantém SQL, replay, seleção e validações científicas. O custo de construir os índices pode importar se coleções forem pequenas, mas essa hipótese ainda não foi medida. Entre os fatores confundidores estão diferenças de CPU, cache, ambiente e custo dos replays, além de variação temporal entre campanhas.

**Próximo experimento recomendado (não executado):** comparar A/B pareado com mesma entrada, ordem, SHA de corpus e condições SQL controladas; executar múltiplas repetições alternadas; registrar separadamente tempos de montagem dos três índices, consultas de resultados, preparo de validação e cada replay, além dos tempos de SQL e do ambiente runner. Conferir equivalência de identificadores, métricas, snapshots, falhas e decisões científicas. Não extrapolar a média das primeiras dez hipóteses para as 324 nem reverter a #1463 sem experimento controlado.

**Referências oficiais:** [PR #1462](https://github.com/lucianox777/Jornada/pull/1462), [PR #1463](https://github.com/lucianox777/Jornada/pull/1463), [run #43292437608](https://github.com/lucianox777/Jornada/actions/runs/43292437608), [run #43295710416](https://github.com/lucianox777/Jornada/actions/runs/43295710416). Esta seção registra evidência e plano de medição; **não constitui nova decisão aprovada do PO**, não altera a precedência das decisões vigentes nem exige alteração do índice de decisões.
