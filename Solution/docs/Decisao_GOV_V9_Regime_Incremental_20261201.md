# GOV-V9-REGIME-INCREMENTAL-20261201

Decisão do PO de 01/12/2026. Registro e pré-registro de medição em 02/12, frente #1851.

## Vigência e precedência

**DECIDIDO.** O regime produtivo é exclusivamente INCREMENTAL em fila estrita, pacote a pacote, inclusive na formação do estoque inicial. A certificação operacional futura abrangerá somente esse regime. C07 mantém o V9 restrito a DEV. O FULL permanece temporariamente para dependências técnicas demonstradas e diagnósticos justificados. Após validar o INCREMENTAL e refazer nele os dois aceites E2E, submeter ao PO a retirada do FULL V9 de código, workflows e gates. A retirada do FULL V8 depende do desligamento do V8 por decisão separada.

Esta decisão substitui a paridade do §2.5.a do mandato §4.2 pelos critérios abaixo, mantendo todos os cenários. Revoga o FULL operacional até 100k do §3.1 e retira o FULL de referência do §3.4. Conserva o pré-registro vinculante do §3.3. O ensaio do §3.5 mede pacotes equivalentes sobre bases residentes crescentes, formadas por pacotes sequenciais até 100k. O §8.4 passa a exigir validação DEV pelos critérios incrementais. Continuam vigentes as reservas sobre modelo, limiares, publicação, 100k científico, coorte 85229684, HML, produção e dados reais. Busca semicega habilitada continua em marco próprio.

**SUSPENSO.** O pré-registro de recall FULL da #1973, revisão 8be7f4588, pressupõe estoque simultâneo de várias Secretarias. Preservar desenho e artefatos como histórico. Nenhuma célula está autorizada até nova ordem do PO. Esta decisão substitui a sequência anterior que priorizava recall após o aceite FULL.

## Aceite da cadeia FULL em DEV

**VALIDADO.** O executor baixou diretamente o ZIP 15565581203 da execução 46792179933/1 e conferiu o SHA-256 físico e a origem na master protegida 2c9ae77140b0c7369b03af8ded07233869c39ee0. Digest 8e90f055822c5a64eec1648262029d085943e43f6f1dd85a059f3b1ca6f154c0. O recibo V9_INTEGRAL_BUSCA_DESABILITADA_V2 aprovou dez etapas e os dezesseis requisitos aplicáveis, com failedOrMissing vazio e ambos os campos E2E_NUCLEO_PASS e E2E_INTEGRAL_PASS verdadeiros. As duas linhas de busca habilitada pertencem ao marco separado. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7332424076) e [execução](https://github.com/lucianox777/Jornada/actions/runs/46792179933).

- Despacho, ref protegida, SHA local e remoto.
- Custódia 15076996165: origem, envelope, ZIP e JSON operacional verificados.
- Isolamento e limpeza da tentativa.
- HTTP 1k, Bronze, Processor, Silver, Gold de pessoas e Serving; replay HTTP.
- Gerador IBGE C# (1k) → ponte ZIP por gestor → HTTP/Bronze/Silver; sem Runner.
- Resultado.Api por entrega, releitura e negativas.
- Busca semicega desabilitada: negativas HTTP e auditoria SQL.
- OpenAPI versionado e igualdade de operações mapeadas nos dois hosts.
- Duas ondas HTTP, FULL V9, publicação, oráculos e APIs na mesma base DEV de 1k.
- ZIP sintético determinístico do Apoio sem envio.
- Estados por origem em Gold, Serving e consulta de Pessoa antes e depois do FULL.
- Segundo FULL físico e estabilidade de origens, vínculos e pessoas na mesma base.
- 10.000 pessoas-base completas, 23.204 versões, duas ondas HTTP e métricas por entrega e etapa.
- APIs de pessoa, identidade, registros, benefícios, serviços e monitor no FULL V9 (GESTOR).
- ZIP do Apoio até Gold/Serving com replay, status e resultado por recurso.
- Contratos por tipo de fato e superfícies restritas na cadeia FULL V9.

A coorte clean seed 355 sem fatos processou 10.000 bases completas e 23.204 versões, em quatro gestores, duas ondas e oito entregas. O recibo contém métricas por etapa e entrega, fingerprint 5ef4212d3618373775ddb54263a0685b3f46a579ed3ed7e85ba46c07857fdcb8 e digest das versões 8b2b5ec25634c068fe2a7c9ee8f86869c72f160e53ea2592d7838119df74bf14. Na prova factual 1k, as APIs cobriram 1.769 pessoas, dez fatos atribuídos, seis sem atribuição, oito entregas no Monitor e 1.957 origens. Dois FULLs, 2.034 elegíveis e zero diferenças. AA01 e CRA1 chegaram do Apoio até Serving, com dois replays, dois status, dois resultados autorizados e quatro negativas. O aceite definitivo será refeito no INCREMENTAL.

## Unicidade dentro do pacote

**DECIDIDO.** Cada pessoa aparece uma vez por pacote. A Secretaria responde por uma pessoa representada por códigos distintos. **MEDIDO.** O caso Duplicate_source_code_rejects_whole_package_before_silver submeteu um ZIP novo com dois IDs de entrega distintos e o mesmo codigoPessoaOrigem. SQL Server e Processor descartáveis registraram entrega REJEITADA, lote REJEITADO na primeira tentativa, código PACOTE_OU_CONTRATO_INVALIDO e zero observações de pessoa, registro ou itens processados no lote. O log correlacionou entrega e lote à etapa PESSOAS. O TRX local passou sem skip, digest 211cbf81efae50a471b1c7e897140ff1a316026b137d320534a978f4d06692a4. O seed contém linhas Silver anteriores; por isso a prova usa entrega nova. As cinco fixtures pessoas.jsonl versionadas têm uma linha cada. A coorte HTTP materializada foi aceita pelo Processor em cada um dos oito pacotes. A verificação vale para os códigos declarados dentro de cada pacote.

## Inventário e desenho do INCREMENTAL DEV

ProbabilisticLinkageBatchRunner usa observações sem CPF até o high-watermark, novas sem vínculo corrente mais NAO_RESOLVIDO, CONFLITO ou PENDENTE_PROBABILISTICO. O filtro opcional de gestor restringe o universo. FULL e MODEL_VALIDATION percorrem o mesmo universo amplo; MODEL_VALIDATION proíbe publicação. O caminho controlado de publicação do modelo 9 recusa INCREMENTAL com RUNNER_V9_DEV_INCREMENTAL_R1_PENDING. Preservar C07 e o contrato de seleção. V9GoldHarnessCommand insere ondas diretamente e chama INCREMENTAL versão 1 por gestor, seguido de reavaliação geral. É precedente de medição, sem comprovar entrada HTTP, fila produtiva ou publicação V9 #38. A #1936 tem prova parcial do índice de blocking após publicação em dois FULLs (#1937). A atualização automática após cada pacote incremental segue pendente. Proibir rematerialização manual para obter aceite.

ProcessorWorker solicita o próximo lote após cada ciclo. SqlProcessorRepository.Reservation ordena lotes elegíveis para reserva. SqlPipelineCoordinator coordena acesso ao corpus e intenção exclusiva. O catálogo scheduler-jobs.json descreve LINKAGE_INCREMENTAL como RUN_ONCE, sem dependências ou cadência. Não foi identificado componente que persista a obrigação de concluir linkage de uma entrega antes da reserva da seguinte.

**PROPOSTA de implementação DEV.** Manter ordem durável de admissão por entrega e cursor único da fila. Reutilizar Processor com TargetEntregaId, os leases de lote e o Runner existente. No dono da fila, registrar transacionalmente a conclusão de todos os lotes e o trabalho de linkage devido; antes de liberar a entrega seguinte, exigir publicação confirmada, índice atualizado e recibo associado ao pacote, modelo e corte. Retomar após crash consultando a fase e o run persistidos; testar perda de conexão antes e depois do commit e concorrência de dois executores. Usar o universo incremental geral para alcançar pendências de outros gestores. Não usar filtro por gestor no reprocessamento global. Acordos de tratamento de pacote terminal inválido devem preservar quarentena, histórico e regras de recuperação. Não criar segundo Processor, Runner ou scheduler paralelo.

Manter vencedor #38, limiares, margem, R1, b1 e S4b(i). Medir pessoas que permaneçam divididas no Gold apesar da sequência. Se a R1 não as revisita, apresentar ao PO o tamanho, a trajetória e proposta de estudo separado; não reabrir referências estabelecidas automaticamente. Para pendências crescentes, fornecer série de entradas, saídas, idade e custo por pacote ao PO antes de propor limite ou expiração.

## Pré-registro vinculante da medição DEV

Executar somente com guarda e fila demonstradas, seleção congelada e custódia sintética isolada. Fixar no despacho o SHA admitido, digests de modelo, corpus, oráculo independente e estado inicial. Gravar ordinal, conteúdo lógico e físico, gestor, onda, resultado e efeitos por pacote. Repetir a mesma sequência 1k em duas bases limpas equivalentes. Comparar decisões, vínculos, partições, estados e efeitos persistidos após mapear IDs técnicos por chaves de origem e normalizar timestamps de execução; conservar datas de referência e relações temporais do negócio. Diferenças semânticas nessa repetição reprovam reprodutibilidade.

Na seed 355 usar três ordens pré-fixadas dos oito pacotes. Em cada ordem completar a onda 1 antes da onda 2. A usa SEHAB, SMADS, SMDET, SMS nas duas ondas. B usa SMS, SMDET, SMADS, SEHAB nas duas. C usa SMADS, SMS, SEHAB, SMDET na primeira e SMDET, SEHAB, SMS, SMADS na segunda. Contra o gabarito externo, calcular TP, FP e FN de pares, recall TP/(TP+FN), FDR FP/(TP+FP), fusões entre bases e bases divididas no Gold. Reportar denominador zero como não calculável. Registrar por pacote grupos novos e mistos entre pacote e pendências, inclusive entre gestores; anteriores pendentes, entradas novas, reavaliadas, resolvidas e saldo. Submeter divergências de qualidade entre ordens ao PO com contagens e pessoas afetadas. O FULL não é oráculo.

Cobrir cargas sucessivas, correção cadastral, CPF tardio, chegada fora de ordem, reavaliação, referência protegida, replay/retry e rollback. Verificar transação, segurança e zero propagação indevida em cada estado. Instrumentar separadamente linhas, leituras, tempo e identidades afetadas para novos, pendentes, referências consultadas e atualização de identidades. Na fase de escala (§3.5), manter o tamanho do pacote de prova e variar somente a base residente formada em sequência até 100k; analisar custo por lote e identidades afetadas, destacando qualquer varredura global. O despacho de escala requer o pré-registro específico do §3.3.

**Estimativa para a validação incremental, sem escala 100k.** O job FULL observado durou 50 min, incluindo 40,5 min da coorte HTTP; a aplicação incremental em oito cortes ainda não foi medida. Reservar 2 × 1,5 h para reprodutibilidade 1k, 3 × 4 h para as ordens 10k e 3 h para falhas, concorrência e telemetria: 18 horas-runner. Sem tentativas extras orçadas. Preservar watchdog e seis horas por job. Atualizar previsão após 1k e antes do primeiro 10k. Se a estimativa exceder 24 horas-runner, aguardar o PO. Depois da validação, pré-registrar separadamente o novo E2E núcleo e integral no SHA admitido. Nenhum despacho de medição incremental nesta revisão.

## Inventário estático por consumidor na master 2c9ae7714

O inventário localiza seletores de modo, aliases CLI, comandos de FULL inicial/repetido, MODEL_VALIDATION e consumidores do recibo em Runner, projetos clientes, catálogo, workflows, ações compostas, scripts e gates. Os números apontam ocorrências no SHA examinado. Dependência direta do aceite vigente significa que remover o caminho hoje impediria produzir ou verificar seu recibo. Referências em testes e instrumentos históricos não justificam manter FULL em produção. O contrato genérico de modo e os usuários V8 aguardam decisão própria.

**Dependência direta do aceite FULL V2 ou da sua guarda. Preservar até o aceite substituto.**

- `.github/actions/v9-dev-full-1k/action.yml` — 94.
- `.github/workflows/jornada-e2e-integral-v9-dev.yml` — 172, 174, 181 e demais ocorrências.
- `Solution/scripts/e2e-http-10k-admission.json` — 19, 25.
- `Solution/scripts/e2e-integral-dev-evidence.py` — 208, 322, 364 e demais ocorrências.
- `Solution/src/Jornada.Linkage.Runner/ProbabilisticLinkageBatchRunner.cs` — 186, 191, 252 e demais ocorrências.
- `Solution/src/Jornada.Linkage.Runner/V9DevE2EFullCommand.cs` — 20, 21, 41 e demais ocorrências.
- `Solution/src/Jornada.Linkage.Runner/V9DevRepeatedFullCommand.cs` — 31, 40, 79 e demais ocorrências.

**Consumidor de contrato, teste, evidência ou automação. Há referência estática; indispensabilidade do FULL à operação incremental não demonstrada.**

- `.github/workflows/ci.yml` — 2039.
- `.github/workflows/jornada-v9-dev-1k-physical.yml` — 8, 19, 37 e demais ocorrências.
- `.github/workflows/v9-operational-model-sql-smoke.yml` — 44, 181, 217 e demais ocorrências.
- `.github/workflows/v9-real-schema-preflight.yml` — 31.
- `.github/workflows/v9-test-fullschema-runasync-smoke.yml` — 43, 83, 84 e demais ocorrências.
- `Solution/scripts/ci-sql-credential-gate.py` — 108.
- `Solution/scripts/e2e-v9-bridge-staging-reconcile.py` — 80, 110.
- `Solution/scripts/e2e-v9-grouping-oracle.py` — 113, 130, 228.
- `Solution/scripts/local-scale.ps1` — 282.
- `Solution/scripts/local-scale.sh` — 221.
- `Solution/scripts/performance-evidence-gate.py` — 52, 53, 273.
- `Solution/scripts/scheduler-contract-gate.py` — 20, 21, 165.
- `Solution/scripts/technical-closure-gate-v405.py` — 1027.
- `Solution/scripts/v9-e2e-1k-acceptance.py` — 53, 63, 69.
- `Solution/scripts/v9-e2e-1k-factual.py` — 386.
- `Solution/scripts/v9-e2e-1k-http.py` — 105, 127, 285.
- `Solution/scripts/v9-e2e-1k-person-census.py` — 144.
- `Solution/scripts/v9-e2e-1k-progressive-states.py` — 34.
- `Solution/scripts/v9-e2e-1k-system-api.py` — 187.
- `Solution/scripts/v9-e2e-dev-composite-reconcile.py` — 59, 77, 137.
- `Solution/scripts/v9-e2e-ibge-http-lineage.py` — 103, 175.
- `Solution/scripts/v9-e2e-run-http-receipt-compare.py` — 36, 47, 88 e demais ocorrências.
- `Solution/scripts/v9-publication-scale-curve.py` — 42, 73, 105 e demais ocorrências.
- `Solution/scripts/v9-six-arm-comparison.py` — 83.
- `Solution/scripts/v9-verify-campaign38-saved-artifacts.py` — 109.
- `Solution/tests/scripts/test_ci_required_gates.py` — 404, 405, 406 e demais ocorrências.
- `Solution/tests/scripts/test_d8_delivery_replay.py` — 118.
- `Solution/tests/scripts/test_e2e_v9_bridge_staging_reconcile.py` — 144, 174.
- `Solution/tests/scripts/test_e2e_v9_grouping_oracle.py` — 70, 174, 198 e demais ocorrências.
- `Solution/tests/scripts/test_runner_startup_model_gate.py` — 65.
- `Solution/tests/scripts/test_v9_e2e_dev_composite_reconcile.py` — 67.
- `Solution/tests/scripts/test_v9_e2e_ibge_http_lineage.py` — 89.
- `Solution/tests/scripts/test_v9_e2e_run_http_receipt_compare.py` — 83, 105, 148.
- `Solution/tests/scripts/test_v9_fullschema_runasync_smoke.py` — 22, 29, 42 e demais ocorrências.
- `Solution/tests/scripts/test_v9_physical_runasync_graph_guards.py` — 51, 156.
- `Solution/tests/scripts/test_v9_productive_dispatch_boundary_20261122.py` — 74.
- `Solution/tests/scripts/test_v9_publication_scale_curve.py` — 19, 33, 57 e demais ocorrências.
- `Solution/tests/scripts/test_v9_real_runasync_nonpublication_contract.py` — 24.
- `Solution/tests/scripts/test_v9_reference4k_admission.py` — 26, 70, 71.
- `Solution/tests/scripts/test_v9_testonly_failclosed_contract.py` — 42.
- `Solution/tests/scripts/test_v9_verify_campaign38_saved_artifacts.py` — 56.

**Campanha ou diagnóstico histórico. A presença do fluxo não autoriza novo despacho.**

- `.github/workflows/jornada-v9-phase4-s4b-1k.yml` — 31, 144.
- `.github/workflows/jornada-v9-phase4-scale.yml` — 55, 59, 74 e demais ocorrências.
- `Solution/scripts/v9-51835-causal-collect.sh` — 25.
- `Solution/scripts/v9-51835-diagnostic.py` — 39.
- `Solution/scripts/v9-comparar-referencia-4k-85229684.py` — 49.
- `Solution/scripts/v9-phase4-1k-gate.py` — 37.
- `Solution/scripts/v9-phase4-1k-plan.py` — 63.
- `Solution/scripts/v9-phase4-s4b-1k.py` — 161.
- `Solution/scripts/v9-phase4-scale-execute.sh` — 6, 148, 150 e demais ocorrências.
- `Solution/scripts/v9-phase4-scale.py` — 28, 671, 1097.
- `Solution/tests/scripts/test_v9_51835_diagnostic.py` — 21.
- `Solution/tests/scripts/test_v9_phase4_1k_gate.py` — 20.
- `Solution/tests/scripts/test_v9_phase4_scale.py` — 949, 994, 1027 e demais ocorrências.
- `Solution/tests/scripts/test_v9_referencia_4k_85229684.py` — 25, 41.

**Superfície de seleção, catálogo ou evidência. Referência estática sem dependência operacional demonstrada.**

- `Solution/config/operations/scheduler-jobs.json` — 10, 11, 140 e demais ocorrências.
- `Solution/src/Jornada.Contracts/ProbabilisticLinkageContracts.cs` — 27.
- `Solution/src/Jornada.Linkage.Core/V9BlindIncrementalIdentityGrouping.cs` — 82.
- `Solution/src/Jornada.Linkage.Evaluation/SyntheticEvaluationEvidenceWriter.cs` — 251.
- `Solution/src/Jornada.Linkage.Evaluation/SyntheticTemporalRunEvidenceVerifier.cs` — 36, 58.
- `Solution/src/Jornada.Linkage.Evaluation/SyntheticTemporalTruthEvaluator.cs` — 157.
- `Solution/src/Jornada.Linkage.Parameters.Worker/V9PhysicalAdaptiveExecution.cs` — 19.
- `Solution/src/Jornada.Linkage.Runner/V9ControlledDevOperationalCandidateSource.cs` — 212, 255.
- `Solution/src/Jornada.Linkage.Runner/V9DevE2ERetryPreview.cs` — 27.
- `Solution/src/Jornada.Linkage.Runner/V9DevFullDiagnostics.cs` — 79, 87, 114.
- `Solution/src/Jornada.Linkage.Runner/V9Phase4Matrix.cs` — 180.
- `Solution/src/Jornada.Linkage.Runner/V9PinnedSyntheticGraphCohortRunScorer.cs` — 503, 640.
- `Solution/src/Jornada.Linkage.Runner/V9SixArmPhysicalRounds.cs` — 51, 89.

**Dependência de validação ou diagnóstico do modelo. O modo não publicante usa universo amplo. Preservar a procedência científica.**

- `Solution/src/Jornada.Ensaio/EnsaioPlan.cs` — 24.
- `Solution/src/Jornada.Ensaio/HmlScaleEvidenceRunner.cs` — 14, 126, 133 e demais ocorrências.
- `Solution/src/Jornada.Ensaio/LinkageProcessRunner.cs` — 112, 120, 128 e demais ocorrências.
- `Solution/src/Jornada.Ensaio/SyntheticCalibrationDevRunner.WaveSnapshots.cs` — 73, 106.
- `Solution/src/Jornada.Ensaio/SyntheticCalibrationDevRunner.Waves.cs` — 178.
- `Solution/src/Jornada.Ensaio/SyntheticCalibrationDevRunner.cs` — 936, 966, 985 e demais ocorrências.
- `Solution/src/Jornada.Linkage.Parameters.Worker/V9SqlRecordedRunEvidenceReader.cs` — 10, 36, 65 e demais ocorrências.
- `Solution/src/Jornada.Linkage.Runner/LinkageRunOptions.cs` — 42, 44, 47 e demais ocorrências.
- `Solution/src/Jornada.Linkage.Runner/SqlProbabilisticIdentityLinkage.cs` — 207, 209.

## Fila durável em DEV

**DECIDIDO pelo PO em 02/12.** Implementar a proposta DEV reutilizando Processor, Runner e SqlPipelineCoordinator. A liberação de cada pacote exige publicação, atualização do índice #1936 e recibo durável. A CI da candidata é obrigatória para mudanças de runtime ou teste de integração. [Protocolo de CI](Mandato_IA_Ciclo_Desenvolvimento_Continuo.md#economia-de-créditos-e-eficiência-operacional).

**IMPLEMENTADO na candidata.** A instalação é opt-in em banco descartável identificado por C07. A admissão da entrega e a atribuição de ordinal confirmam na mesma transação. Uma única linha de cursor identifica a cabeça. O Processor só reserva lotes dessa entrega. O Runner aceita o universo incremental completo do modelo #38 para a cabeça processada, sob o lock exclusivo de corpus, com manutenção #1936 habilitada. A publicação, a atualização e verificação da cobertura do índice, o recibo (entrega, SHA do ZIP, run, digest do índice e instante de publicação) e o avanço do cursor confirmam ou revertem juntos. A recuperação marca a tentativa interrompida da própria cabeça como falha, preserva o ledger e retoma. A entrega seguinte permanece bloqueada diante de rejeição ou quarentena.

**Entrada DEV.** Usar tentativa vazia com catálogo sintético, identidade residente, schema de blocking e seleção #38 de custódia verificada. Configurar o Runner e o Processor no mesmo banco. Exigir Development, JORNADA_RUNTIME_MODE=DEV, GUID da tentativa, Linkage:SelectedModelVersion=9, arquivo de seleção, manutenção de blocking vinculada à tentativa, raiz privada e Linkage:V9DevDeliveryQueue=true. No Runner, executar `--v9-dev-incremental-queue install` antes da admissão dos pacotes. Iniciar o Processor e o Runner com `--v9-dev-incremental-queue serve` para chegadas contínuas. Para um conjunto já admitido, `drain` retorna quando a fila esvazia. A configuração versionada mantém a opção desligada. O pré-registro de medição e a certificação operacional permanecem etapas distintas.

**VALIDADO localmente, 02/12.** SQL Server e cliente em rede interna descartável, sem dados reais. O ensaio conferiu a origem e o digest do envelope 15076996165, o ZIP original e o SHA do vencedor. Dois pacotes sintéticos, cada um com uma pessoa com CPF e outra sem CPF, exercitaram reserva concorrente, recusa do pacote seguinte, falha transacional ao avançar o cursor, reabertura da instalação, recuperação de run abandonada e dois Runners concorrentes. Houve duas publicações e dois recibos na ordem da fila, com digests de índice distintos. A falha anterior preservou zero publicações. A negativa de unicidade confirmou a regra CODIGO_PESSOA_ORIGEM_DUPLICADO, etapa PESSOAS, entrega e lote no log estruturado. O SQL preservou PACOTE_OU_CONTRATO_INVALIDO e zero linhas parciais. TRX físico SHA-256 daf25834ac0a12f78e8068cfa2695d706d69b17550e8a5c62a5950619f734371, dois casos aprovados e zero skips. Suíte unitária local com 2.520 aprovações e zero skips.

O teste SQL ordinário cobre a reserva e a persistência da cabeça entre executores. O trecho de publicação e retomada com o modelo fixado requer a seleção privada verificada e emite V9_DEV_QUEUE_PINNED_PUBLICATION_RESTART_PASS somente após as asserções. A prova com dois pacotes antecede a medição pré-registrada de 1k/10k.

**Revisão da candidata.** O gate 46891998193 detectou escrita SQL no arquivo dedicado à seleção somente leitura. O caso reprovou localmente antes da correção. O arquivo de seleção foi restaurado e a composição do Runner e a preparação do modelo DEV ficaram em V9DevRunnerSetup. Os 86 testes direcionados de contratos passaram. A suíte unitária voltou a passar (2.520/0/0) e os dois testes físicos passaram com o #38, incluindo rollback, recuperação, concorrência e digests de índice distintos. SHA-256 do novo TRX físico: 96ed2d72d6886e18ebe9d921f142e94a4cf68c612006013065978c553aa58bb5.

## Entregas terminais, ordem e governança da série

**DECIDIDO pelo PO em 02/12/2026, frente #1851.** Na cabeça da fila, uma entrega REJEITADA ou em QUARENTENA permite avançar o cursor somente depois de comprovar a ausência de efeitos parciais em Silver, Gold e índice. O avanço e o recibo terminal próprio, auditável e sem linkage devem sobreviver juntos a falha ou retomada. A verificação abrange todos os lotes da entrega. Enquanto faltar prova, a próxima entrega permanece bloqueada.

Em REJEITADA, o replay idêntico devolve o recibo original e conserva o ordinal. O pacote corrigido exige novo conteúdo, novo SHA-256 e chave de idempotência conforme D8. Sua posição é o fim da fila. Em QUARENTENA, o PO escolheu avançar e tratar o reprocessamento elegível como nova chegada. O recibo e a causa originais permanecem auditáveis. O reprocessamento recebe novo ordinal e encontra o estado residente produzido pelas entregas intervenientes. Um replay HTTP idêntico continua sujeito à D8. O avanço por si só não autoriza liberar um objeto em quarentena. Continuam vigentes as regras de elegibilidade, autorização e conferência física da Bronze para recuperação de POISON.

**PENDENTE DE IMPLEMENTAÇÃO E PROVA** para ambos os estados terminais antes do aceite incremental. Integrar as mudanças de runtime apenas após a série de medições. Durante a série 1k/10k, uma integração exige igualdade da árvore Solution/src e dos scripts e workflows usados pela medição contra o SHA admitido, registrada no checkpoint. Após o 1k em duas bases limpas, atualizar o orçamento e consultar o PO se ultrapassar 24 horas-runner, antes do primeiro 10k.

**PRÉ-REQUISITO DE PRODUÇÃO.** A criação de tabelas e triggers de fila em tempo de execução vale exclusivamente em base DEV descartável. A passagem para produção exige migração versionada sob a governança vigente de DDL.

**Evidência da #1986.** Na candidata 1523fcd, o TRX de integration-sql registrou 184 aprovações em 184 casos, sem skips. A fila comprovou reserva concorrente e persistência. A prova física de publicação com o vencedor #38, rollback e retomada foi local. O teste de unicidade verificou CODIGO_PESSOA_ORIGEM_DUPLICADO no log estruturado e PACOTE_OU_CONTRATO_INVALIDO no SQL. O drill restaurou fisicamente e a inspeção anterior ao upload falhou. A exceção foi específica do squash da #1986. [Checkpoint de admissão](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7350114860).

### Precedência de D5 e A7 após QUARENTENA

**DECIDIDO pelo PO em 02/12/2026, complemento à #1988.** O avanço após QUARENTENA inclui entregas posteriores da mesma Secretaria e do mesmo sistema de origem, sob as condições de segurança e prova por entrega acima. A fila conserva uma ordem global. A posição de reprocessamento determina quando o Processor recebe o pacote. A vigência cadastral segue a maior dataReferencia válida que confirmou o conteúdo da origem, inclusive por retransmissão. A chegada tardia de um pacote anterior preserva o histórico e o cadastro vigente. Na máxima empatada, contradição identitária ou evidência incompleta produz pendência e preserva referências estabelecidas. [D5 e A7, Frente 2](Decisao_GOV_V9_Vigencia_Cadastral_51835_20261129.md#a6-e-a7--frente-2-para-reconciliação-42).

A implementação de A7 no Processor foi autorizada. O aceite incremental definitivo requer prova de recuperação após QUARENTENA, reenvio após REJEITADA, retransmissão, empate contraditório e preservação das referências. A série de medições pode preceder A7 porque na coorte 10k as ondas respeitam a ordem de dataReferencia. A integração de A7 ocorre após a série. Retenção e expurgo de item_processado continuam sujeitos à autorização específica vigente.

**Inventário estático em 003b416aa.** No Processor, GetLatestPersonVersionAsync escolhe a maior versao_interna para comparar conteúdo. O A7 substitui essa seleção cadastral. Nos registros factuais, GetLatestRecordVersionAsync também ordena por versao_interna e a persistência conserva source_as_of, datas de concessão ou de serviço. As materializações de benefícios e serviços gravam status_analitico e intervalos de versão em Gold e Serving. A consulta de pessoa do Processor usa source_as_of e o ID de observação como desempate. O índice V9 armazena semantica_temporal, vigencia_inicio e vigencia_fim por chave e identidade e mantém recibo de cobertura da projeção. Este inventário é de código. Qualquer alteração a essas regras além de A7 exige decisão do PO. [Processor](../src/Jornada.Processor.Worker/SqlProcessorRepository.Persistence.cs) · [Gold e Serving](../src/Jornada.Processor.Worker/SqlProcessorRepository.Materialization.cs) · [Índice de blocking](../database/migrations/20261124_V9_Blocking_Chave_Isolada.sql).

## Instrumentação da repetição incremental 1k

O despacho incremental do job DEV usa a seleção de custódia já verificada e fixa a árvore de runtime da #1986. Uma preparação da seed 355 sela os oito ZIPs e o gabarito privado das duas ondas. Antes do primeiro POST de cada sequência, o instrumento confere o estado vazio e registra os digests de entrada. As bases e os processos são descartados entre as sequências. A ordem é SEHAB, SMADS, SMDET e SMS em cada onda. Cada POST com replay precede a drenagem da fila e a conferência do recibo SQL do pacote. O comparador mantém datas de negócio e normaliza UUIDs por suas relações com as origens. O recibo específico relata diferenças por corte e tempos acumulados, sem conceder aceite integral nem despachar a escala seguinte.

A #1989 integrou o instrumento em f09fda4d8d12e5590454af2bd1214000f653d0c1, com árvore de runtime aa914bf746628d14b55f3a9c6b49e6245697761b, idêntica à da #1986. Essa integração fornece o instrumento para a série anterior a A7. O marco de reprodutibilidade depende do recibo da medição física. [PR do instrumento](https://github.com/lucianox777/Jornada/pull/1989).
