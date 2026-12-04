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

## Instrumentação da repetição incremental 1k

O despacho incremental do job DEV usa a seleção de custódia já verificada e fixa a árvore de runtime da #1986. Uma preparação da seed 355 sela os oito ZIPs e o gabarito privado das duas ondas. Antes do primeiro POST de cada sequência, o instrumento confere o estado vazio e registra os digests de entrada. As bases e os processos são descartados entre as sequências. A ordem é SEHAB, SMADS, SMDET e SMS em cada onda. Cada POST com replay precede a drenagem da fila e a conferência do recibo SQL do pacote. O comparador mantém datas de negócio e normaliza UUIDs por suas relações com as origens. O recibo específico relata diferenças por corte e tempos acumulados, sem conceder aceite integral nem despachar a escala seguinte.

### Autonomia temporária da série incremental 1k/10k

**DECIDIDO pelo PO em 02/12/2026.** Durante esta série, a espera por uma medição longa prossegue após o despacho. Avançar primeiro nas frentes independentes. Depois usar espera bloqueante no terminal ou consultas compactas separadas por pelo menos dez minutos. Esta exceção prevalece sobre o encerramento por espera da #1977 até o término ou suspensão da série. Continua vigente a espera de até cinco minutos pelos checks rápidos.

O teto cumulativo é de 24 horas de runner da série, incluindo falhas e reinícios. Antes de despachar, contabilizar o consumo e verificar se a execução cabe no saldo. São permitidas até três tentativas 1k no total, incluindo 46926273986/1. Cada repetição exige diagnóstico. Falha do instrumento se corrige apenas nele. Um defeito técnico comprovado de runtime fora das matérias reservadas permite correção autônoma e exige reinício integral com o novo runtime admitido e preservação dos resultados históricos. Durante a série, outras integrações devem preservar a árvore de runtime e todos os scripts e workflows da medição. A #1990 aguarda o fim da série.

Após o 1k, conferir os oito cortes das duas bases, analisar e registrar o resultado. O despacho das três ordens 10k requer PASS e previsão atualizada dentro do teto. Consolidar as três ordens no checkpoint. Medir magnitude e evolução de bases divididas no Gold e de pendências. Esses indicadores isolados não suspendem a série. Suspender por matéria reservada ou mudança de política, orçamento atingido ou insuficiente, divergência relevante de qualidade entre ordens, inviabilidade operacional, violação das proteções de identidade, causa desconhecida, tentativas esgotadas ou parada do mandato, inclusive isolamento, segurança e custódia.

**MEDIDO no instrumento.** A tentativa 46926273986/1 consumiu 127 s de job e publicou zero artefatos. O drain retornou zero no primeiro pacote da base 1. A consulta original reproduziu localmente a mensagem SQL 468, nível 16, estado 9. O recibo do corte e o algoritmo continuam sem resultado nessa tentativa. Em duas bases limpas SQL Server, sob a collation padrão SQL_Latin1_General_CP1_CI_AS, a comparação binária aceitou o digest igual e rejeitou tanto a mudança de caixa quanto a de um dígito. A fixture sintética populou entregas, versões, origens, decisões, Gold/Serving, índice e fatos. A comparação dos snapshots passou com relógios Gold diferentes e reprovou a mudança da condição de vigência de um alias.

**Proveniência e revisão posterior.** No runtime aa914bf, a manutenção V9 lê o relógio da referência Gold e o histórico Silver resolvido por pessoa. A chave estável parte do relógio Gold. O início do alias atual é o mínimo entre os instantes das observações que projetam a chave e o relógio Gold. Seu fim é nulo. Ambos os limites de um alias fechado vêm do histórico. A comparação guarda as datas de negócio literais e mapeia somente inícios técnicos comprovados ao corte observado da alteração do relógio da pessoa, conservando a ordem em relação às datas do corpus no corte. Após a série, revisar a mistura de relógios técnicos e datas de negócio no mesmo intervalo, incluindo os efeitos na consulta de candidatos e no histórico. A revisão fica pendente de análise própria.

### Diagnóstico de reprodutibilidade após a segunda tentativa 1k

**DECIDIDO pelo PO em 02/12/2026.** A tentativa 47003710582/1 conserva o FAIL. O diagnóstico compara as duas sequências com o mesmo conjunto de ZIPs em bases limpas, partindo do runtime aa914bf. Priorizar reprodução privada local. Se inviável, usar uma tentativa diagnóstica no job integral de custódia verificada. Manter as linhas e as identidades privadas e publicar só agregados por corte e campo. Distinguir vínculos e partições, estados, motivos e margens, conjuntos de candidatos e ranking. Comparar LogOdds na precisão decimal usada pela decisão. Verificar se os candidatos observados explicam primeiro e segundo lugares persistidos. A rotulagem canônica das identidades independe dos papéis de ranking.

Esta emenda autoriza até duas tentativas adicionais além das três originais, apenas mediante diagnóstico fundamentado e dentro do mesmo teto de 24 horas-runner, contando as falhas e a tentativa diagnóstica. O consumo anterior é de 810 segundos, ou 15 minutos com arredondamento por job. Nenhuma nova tentativa de aceite antes de classificar a divergência e nenhum 10k enquanto a repetição 1k estiver pendente.

Com decisões, vínculos e partições iguais e diferença exclusivamente na ordem entre candidatos realmente empatados, aplicar a normalização de identificador técnico ao comparador, provar as negativas e repetir o aceite. Mudança efetiva de decisão, vínculo ou partição por desempate dependente de UUID é bloqueante. Quantificar por corte e submeter proposta de desempate estável ao PO antes de mudar runtime ou política. Outras causas seguem a classificação e autonomia anteriores.

**Instrumento diagnóstico.** O observador existente do scorer coleta candidatos Gold, evidências e escores direcionais Silver durante a publicação de cada cabeça da fila. O modo diagnóstico é opt-in. Grava material linha a linha na raiz privada descartável. O recibo usa esquema próprio e declara `acceptanceEvaluated=false`. A seleção, o mecanismo de decisão e os artefatos históricos permanecem sob a custódia vigente.

**MEDIDO em DEV, tentativa 47016313914/1.** O recibo diagnóstico 15677824866, SHA-256 d8f14f0f2b72ff9ff2750d2c2e79201c624629def3685ceb14329bfd96fe27c6, registrou 0, 1, 6, 7, 11, 11, 8 e 12 inversões entre empatados exatos nos oito cortes. Todos os rankings puderam ser verificados. Coincidiram vínculos, partições, decisões e demais campos. A divergência histórica decorreu da incorporação do papel de ranking no rótulo da identidade. O resultado diagnóstico conserva acceptanceEvaluated=false. [Checkpoint com consumo acumulado](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7365434205).

**Instrumento de aceite 1k V2.** Cada repetição compara, nos oito cortes, as partições rotuladas por origem, todos os campos semânticos e os grupos de candidatos na precisão da decisão. A ordem interna de um grupo empatado admite permutação após verificar os escores observados e o primeiro e segundo candidatos persistidos em cada base. O recibo mantém separadamente as diferenças do comparador V1. Apenas o despacho de aceite com comparação completa pode declarar reproducible=true. A série conserva o runtime aa914bf e os FAILs históricos.

**VALIDADO em DEV, reprodutibilidade 1k.** Na master 241dfd19c20037d282d2b309ed6cdaedc48425a2, a tentativa 47027921648/1 aprovou os oito cortes em duas bases limpas. O recibo V2 15683610619 tem SHA-256 333b7ead47c8b16f3e647394cba0b81f81bca471872a8384cacda476e054d014, acceptanceEvaluated=true, reproducible=true e zero cortes divergentes. Foram 2.349 versões nas duas bases e 18 inversões verificadas entre empatados exatos. O job consumiu 890 segundos. A série consumiu 2.654 segundos físicos, ou 46 minutos arredondados por job. [Conferência direta e previsão após a medição](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7366893096).

### Instrumento das três ordens incrementais

**DECIDIDO pelo PO em 03/12/2026.** Durante a série permanecem congelados Solution/src (aa914bf), o modelo #38, o corpus, o gabarito e os critérios. Adaptações necessárias do instrumento ou workflow exigem justificativa, gates ordinários e GOV-DOC-01. Esta precedência abrange a #1994. As ordens A, B e C compartilham o job de custódia em ubuntu-latest e o mesmo corpus físico. A cada ordem concluída, publicar imediatamente seu próprio recibo agregado antes de admitir a seguinte. Ao atingir o prazo de uma ordem, interromper a sequência e informar ao PO medição incompleta de custo, com proporcionalidade pendente. Mantém-se o teto cumulativo de 24 horas-runner.

A medição de sensibilidade à ordem usa o job de custódia do workflow integral e depende do aceite físico da repetição 1k. Um despacho conserva em diretório privado o mesmo conjunto de oito ZIPs da seed 355 e o mesmo gabarito independente durante os três percursos. A ponte ordena linhas por identificador pseudonimizado. Gerar os ZIPs só uma vez preserva também a ordem das linhas dentro de cada pacote. Os três percursos recebem uma base, um processo e um armazenamento de Bronze novos por ordem. O job comporta até seis horas para as três ordens, com 98 minutos por ordem, 24 para preparo, seis para publicar os três recibos, quatro para consolidar e publicar o resultado e dois para limpeza. A soma é de 330 minutos e a margem do job é de 30 minutos. Os demais despachos mantêm seu prazo de 120 minutos.

Em cada corte, conferir o cursor, o recibo associado ao ZIP, a publicação pelo vencedor #38, o digest do índice, o conjunto de observações elegíveis e os vínculos protegidos. Os pares têm como unidade a versão de origem. O denominador do recall é o total de pares de versões da mesma pessoa-base já recebidos. O denominador do FDR é o total de pares publicados no mesmo destino resolvido. Denominador zero é não calculável. Registrar também referências Gold que reúnem mais de uma base e bases com versões resolvidas em destinos distintos. Cada onda completa permite comparar o mesmo estoque nas ordens A, B e C. O relatório informa as pessoas afetadas em uma só ordem ou em ambas por contagens agregadas. Um corte parcial conserva seus resultados medidos.

A instrumentação distingue versões novas e anteriores, grupos mistos entre gestores, reavaliações, entradas, saídas e idade das pendências, referências consultadas e linhas efetivamente pontuadas. Mede HTTP, Processor e publicação incremental e os tempos internos das fases do scorer. As fases compartilhadas entre novos e pendentes conservam a duração observada em conjunto. A apropriação isolada de tempo e leituras compartilhados por classe continua pendente para o aceite de custo. Este ensaio mede a sensibilidade à ordem. O aceite incremental definitivo, os marcos E2E incrementais, a avaliação de recall e a escala residente têm comprovações próprias.

### Censo SQL da cabeça da fila e do snapshot das ordens

**MEDIDO em 03/12/2026.** O recibo 15758106688 da ordem A diagnóstica 47163783584/1 registra timeout de 120,10 s em `queue/head` no corte 3, após o Processor e antes do drain. Os cortes 1 e 2 terminaram. O recibo não individualiza qual SELECT excedeu o prazo. A tentativa ficou sem aceite. O acumulado da série até essa tentativa é 9.001 s. O [checkpoint da tentativa](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7387832671) preserva os tempos e as limitações.

**Correção do instrumento DEV.** Materializar uma vez a publicação mais recente por observação e a precedência dos vínculos ativos no mesmo snapshot SQL para os censos de elegíveis, protegidos e versões. Preservar multiplicidade, isolamento e timeout. Em SQL Server descartável, com 16.394 observações sintéticas independentes, a consulta anterior de elegíveis excedeu 275 s e consumiu mais de 158 milhões de leituras. O censo conjunto corrigido levou 3,032 s. A comparação física do multiconjunto com a view histórica em 384 observações encontrou zero diferenças em ambas as direções. O snapshot completo das ordens levou 2,405 s para 35 entregas, 16.394 versões, 14.410 origens, 49.184 decisões, 14.405 pessoas Gold e oito fatos. Aplicam-se a decisão de autonomia da série e seus critérios vigentes. O ensaio local é diagnóstico.

### Diagnóstico exclusivo da ordem A após três cortes

**DECIDIDO pelo PO em 03/12/2026.** O despacho 47114159797/1 conserva três cortes favoráveis como evidência parcial. A comparação com o FULL e o aceite dependem das três ordens completas. Autoriza-se um diagnóstico exclusivo de A, com acceptanceEvaluated=false, em master protegida e sob a custódia vigente. O contrato físico admite apenas GitHub Actions hospedado. A inspeção e os controles do instrumento podem ocorrer localmente. O diagnóstico mantém o runtime aa914bf, #38, entradas, gabarito, admissão e critérios.

**MEDIDO nos recibos.** Na repetição 1k (15683610619), elapsedSeconds é cumulativo e o terceiro corte registrou 127,420 e 127,858 s. No 10k (15732611003), os pacotes SEHAB, SMADS e SMDET continham 4.915, 4.770 e 4.798 versões. Processor registrou 61,095, 481,347 e 571,119 s (80,45, 9,91 e 8,40 versões/s). Linkage registrou 85,850, 193,395 e 436,307 s. No terceiro corte, readMs equivale a 123,427 s e scoringMs a 0,266 s. Snapshot está contido na leitura. HTTP, Processor e Linkage somaram 1.829,291 s. Dos 3.939 s da etapa, 2.109,709 s ficam fora dessas três janelas. O recibo antigo não localiza esses intervalos no relógio nem os atribui exclusivamente ao quarto corte.

**Instrumento.** O diagnóstico separa preparo, envio e replay HTTP, espera de Processor, fila, linkage, publicação, índice, leitura de recibos e comparação. A duração exclusiva de cada operação compõe o tempo do corte. As subfases observadas no Runner, o tempo de snapshot dentro da leitura e os contadores SQL durante o Processor são medidas internas ou compartilhadas. Somá-las à janela externa duplicaria tempo. Os deltas de cache SQL da base descartável abrangem execuções, leituras lógicas, escritas lógicas, CPU e duração acumulada em microssegundos (os dois últimos campos). Concorrência, recompilação e evicção limitam a atribuição. RSS soma processos do host e disco representa ocupação do volume. Ausência de uma contagem em corte interrompido significa que a etapa não chegou à sua medição. Publicam-se apenas agregados e códigos fechados. O material privado segue a limpeza da tentativa.

**Precedência e retomada.** O consumo anterior é de 6.663 s. Dentro do teto cumulativo de 24 horas, corrigir causa comprovada de instrumento ou infraestrutura. Defeito técnico de runtime requer admissão do novo runtime e reinício da série. Alterações de modelo, limiar, universo ou decisão voltam ao PO. Antes de novo A/B/C, atualizar a previsão com dados medidos e ajustar os limites aos 330 min, incluindo preparo, recibos e limpeza. Se a previsão não couber, submeter ao PO antes do despacho. Resultados históricos conservam o critério original.

**Complemento do PO.** A reprodução física local do 10k custodiado permanece vedada. Em paralelo ao diagnóstico de A, perfilar a persistência real do Processor em SQL descartável com seed sintética independente, exclusivamente para investigação. O ZIP 15683610619 contém um JSON e um único campo temporal por corte (elapsedSeconds). Por diferença, os intervalos conjuntos dos oito cortes foram 33,128 / 36,672 / 57,620 / 66,073 / 45,763 / 38,500 / 40,198 / 42,632 s na primeira base e 33,204 / 36,685 / 57,969 / 63,970 / 45,815 / 37,493 / 40,641 / 46,911 s na segunda. Ambos crescem até o quarto corte da primeira onda. O recibo não preserva tempos separados de Processor e Linkage.

### Recomposição escalar Gold e diagnóstico da cabeça da fila

**DECIDIDO pelo PO em 03/12/2026.** Preparar separadamente a correção de desempenho de identidade.sp_recompor_gold_pessoa e condicionar sua integração ao recibo diagnóstico A. Manter a composição e a decisão vigentes, inclusive resultados substituídos, conflitos e vínculos protegidos. Um defeito técnico confirmado que afete o custo autoriza a correção e exige reiniciar a série com o runtime operacional admitido, começando no 1k. O congelamento inclui o DDL efetivo e os binários. Estimar o custo antes do novo despacho A/B/C, com 330 minutos no job e teto cumulativo de 24 horas. Divergência de política ou previsão acima do limite volta ao PO.

**MEDIDO.** A tentativa 47163783584/1, SHA 0aec5d09a, recibo 15758106688, encerrou no pré-censo SQL da cabeça do corte 3, depois de PROCESSADA e antes do drain. O helper atingiu seu limite de 120 s. Dois cortes completos, sem aceite. Custo acumulado de 9.001 s. A tentativa anterior, 47114159797/1, conserva sua causa indeterminada. Na janela de Processor do novo diagnóstico, o grupo de instruções Gold atingiu 132.828, 2.533.736 e 5.201.559 leituras nos cortes 1–3. Dentro do drain dos dois cortes completos, a recomposição em publicação registrou 18,895 e 48,698 s. O timeout de leitura de evidência e o custo do runtime têm correções distintas.

**IMPLEMENTAÇÃO DEV proposta.** O catálogo físico da 3.70 já tem uma UNIQUE com initial_uuid como primeira coluna. A migração reaproveita essa chave e acrescenta acessos por canonical_uuid em REFERENCIA, por pessoa_uuid_publicado e por pessoa_uuid no mapa de CPF vigente. A função tabular localiza observações candidatas, considera todas as publicações qualificadas de cada observação e aplica a precedência da view canônica. A procedure usa o conjunto tanto no censo de fontes quanto na determinação do estado Gold. O verificador DT-06 exige a migração, a função, a dependência e os índices.

**Prova local independente.** SQL Server CU26, DDL 3.70, sem coorte de custódia. A prova física compara a seleção com a view e todas as colunas Gold de negócio com o procedimento anterior. Exercita sete runs, empate de chaves temporais, abstenção, conflito, substituição de referência, precedências protegidas, replay, rollback e concorrência no mesmo UUID. Para uma pessoa fixa, com 10 e 16.394 observações residentes, o controle passou de 371 para 1.920 leituras por recomposição; a candidata registrou 555 e 499. Há custo no estoque mínimo. Em cinco transações por caso, cada uma com 128 operações e rollback, as medianas de bytes adicionais no log foram 17.408 para destinos publicados, 22.528 para mapas de CPF e 4.836 para publicações progressivas determinísticas. São medidas do laboratório independente; a certificação depende da série física admitida.

No Processor real, em duas bases sintéticas com os mesmos 32 pacotes de 512 versões, as leituras do grupo escalar de fontes Gold por execução foram 309,35 e 1.778,32 no controle (cortes 2–5 e 29–32), e 130,73 e 217,38 na candidata. O denominador é o número de execuções do grupo no bloco de quatro cortes. O ensaio de pessoa fixa acima isola o crescimento do estoque.

### Perfil local do corte inteiro antes das ordens A/B/C

**DECIDIDO pelo PO em 03/12/2026.** Após as integrações #1998 e #1999 e antes do despacho das três ordens 10k, perfilar localmente o corte inteiro em base sintética crescente, com seed independente da custódia. Medir a persistência do Processor, o congelamento do universo, o linkage, a publicação e a manutenção do índice. Reportar a evolução do custo de pacotes de tamanho constante, o estoque e o trabalho de cada corte. A verificação abrange os consumidores remanescentes de identidade.v_vinculo_corrente. O diagnóstico A mediu 0,62 s e 108,99 s no congelamento dos dois cortes concluídos.

Usar o perfil na previsão de custo do despacho. Fase superlinear exige diagnóstico e, tratando-se de defeito técnico, correção com equivalência física e reinício da série no runtime admitido. Alterar política, universo, modelo, limiares ou comportamento de decisão requer decisão do PO. A prova física em custódia e os limites de 330 minutos no job e 24 horas cumulativas permanecem vigentes.

**Checkpoint de desligamento solicitado pelo PO em 03/12/2026.** Na master eda6b8941, o controle de seed independente 31709 concluiu oito cortes de 128 versões. No corte 9 a consulta de publicação progressiva da vigência ultrapassou 488.695.272 leituras lógicas em 293,073 s e foi encerrada localmente. A candidata experimental que manteve a função original, ajustou o plano dessa consulta e aplicou a extensão administrativa de publicação completou 12 cortes na mesma seed. No corte 9, congelamento, linkage, publicação e índice levaram respectivamente 0,338, 2,902, 1,468 e 1,543 s. A segunda seed, 31710, concluiu sete cortes. O oitavo terminou com timeout, com a última marca na manutenção do índice durante pressão de memória do host. A causa precisa e a equivalência física completa permanecem em apuração. O segundo ensaio não permite estimar com confiança a duração em runner hospedado.

**Estado na pausa.** Build de integração aprovado, 2.520 testes unitários e 20 testes Python incrementais aprovados localmente. A candidata permanece em rascunho. Antes de qualquer admissão, concluir as provas SQL de equivalência, apurar o segundo perfil e atualizar a previsão. O consumo da série em custódia continua em 9.001 s. [Checkpoint do controle](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7389802766).

**MEDIDO na retomada da #2000.** O backup do perfil disperso preservou oito entregas processadas, sete publicações com recibo e o oitavo run em execução. O erro registrado no cliente SQL ocorreu ao abrir a conexão para gravar o estado terminal. A exceção original ficou sem registro. Em base limpa, com o instalador versionado, a mesma seed 31710 completou os 16 cortes, sem compilação concorrente. Esse resultado limita o diagnóstico do timeout anterior à falha de conexão observada.

O Query Store identificou uma varredura evitável na leitura do histórico de nomes por UUID. Para 32 chamadas por corte, a primeira candidata consumiu 86.084, 324.141, 631.954 e 1.079.400 leituras lógicas nos cortes 4, 8, 12 e 16. A revisão da view consumiu respectivamente 565, 256, 257 e 256. A busca pelo destino usa a chave de cada resultado candidato. Para decidir se ele é corrente, o SQL verifica a última publicação da observação considerando todos os destinos, abstenções e conflitos. A chave única de run e observação identifica a linha. A precedência dos vínculos protegidos continua vigente.

Perfil completo da revisão em DEV descartável, com 128 versões por pacote. A tabela mostra as medianas em segundos das fases exclusivas de cada corte. O total inclui ingresso, preparo e recibo.

| Cortes | Processor | Congelamento | Linkage | Publicação | Índice | Total |
|---|---:|---:|---:|---:|---:|---:|
| 2–4 | 2,307 | 0,076 | 1,271 | 0,789 | 2,079 | 8,817 |
| 13–16 | 2,563 | 0,336 | 2,379 | 1,704 | 5,705 | 15,791 |

O Processor variou 11% entre os blocos. As demais fases cresceram com o trabalho por corte. Entre os cortes 4 e 16, as versões avaliadas passaram de 160 para 544, as anteriores reavaliadas de 64 para 448 e as linhas do índice de 11.232 para 42.336. A autenticação integral do índice por digest executou nove vezes em ambos os cortes. A comparação bidirecional de dez colunas e suas multiplicidades, no mesmo histórico de 2.048 versões, encontrou zero diferenças em relação à view canônica. A trajetória tem nomes sintéticos, pacotes menores que os de custódia e duas Secretarias. As durações constituem diagnóstico local. A previsão das três ordens requer ainda o novo recibo 1k e verificação do teto por ordem.

A CI da primeira candidata, 47216185774/1, preserva 184 aprovações e duas falhas na preparação do oráculo histórico. O teste passou a reconhecer a declaração da view após os comentários preservados pelo SQL Server, exigindo uma única declaração. A conferência das linhas, da multiplicidade e das transações permanece integral.

**VALIDADO localmente na revisão.** Os dois casos físicos do TRX corrigido passaram, incluindo replay, rollback e concorrência. O teste de deriva e recomposição dos nomes passou para as 2.048 pessoas Gold. A regressão versionada de publicação verificou os seis códigos de guarda, o multiconjunto de vínculos, o nome canônico e a recomposição V8 e V9 em base específica com uma publicação FULL sintética. Na base incremental, a tentativa da fixture histórica de inserir um run fora da cabeça foi recusada pela guarda 52964. O ensaio FULL usou uma base separada com o modelo em rascunho. Os recibos de custódia continuam necessários para a série.

### Plano da noite da série incremental

**DECIDIDO pelo PO em 03/12/2026.** O plano da noite tem precedência sobre a exigência de consolidar a migração e rever o hint antes do merge da #2000. A série DEV segue no SHA protegido após CI e Diagnostics aprovados. Primeiro repetir o 1k em duas bases e conferir o recibo. Depois atualizar a previsão e, se couber, pré-registrar e executar as três ordens com a mesma custódia. Os limites permanecem em 330 minutos planejados por job A/B/C e 24 horas de runner acumuladas, incluindo falhas e reinícios. Uma falha técnica admite até duas novas tentativas por etapa após diagnóstico e prova de equivalência. Mudanças de política, modelo, limiares ou universo, teto de orçamento, divergência relevante de qualidade, duas falhas consecutivas sem causa identificada e condições de segurança ou custódia exigem parada. Não há autorização para reduzir cobertura.

**Pré-requisitos de produção.** Consolidar a migração 20261203_V9_Incremental_Corte_SQL.sql no manifesto, com DT-06, proveniência, instalação limpa, upgrade, reaplicação e equivalência. A instalação da #2000 exige o marcador de PublicationScale V3. A cadeia administrativa V1–V3 tem aplicação e reversão próprias, e V2 redefine o trigger de nome Gold. A consolidação precisa verificar a coexistência dessas rotas e manter independente o oráculo histórico. Rever também o hint OPTION (HASH JOIN, RECOMPILE) ou adotar correção estrutural equivalente, com perfis em base crescente. Esses itens ficam abertos para produção.

**MEDIDO em dados sintéticos independentes.** Nos backups das trajetórias físicas de 128 versões por pacote, a consulta de consenso foi repetida com as origens de cada run concluído, com o hint, somente com RECOMPILE e sem hint. Houve igualdade do SHA-256 de todas as linhas ordenadas nos cortes 2, 4, 8, 9 e 12 da seed 31709 e nos mesmos cortes mais o 16 da seed 31710. No corte 12 da primeira seed foram 5.769 leituras lógicas com o hint contra 3.248 sem hint. No corte 16 da segunda foram 2.919 com o hint, 1.496.014 somente com RECOMPILE e 1.812 sem hint. São leituras de runs já publicados em estoque final. O controle físico anterior da seed 31709 havia acumulado 488.695.272 leituras durante o corte 9. As diferenças entre os ensaios impedem concluir que um único plano é superior em todos os cortes. A revisão de produção continua pendente.

**Planejamento após a série.** Na seed 31710, com 128 versões novas por corte, as anteriores reavaliadas passaram de 64 para 448 entre os cortes 4 e 16. Mesmo com custo por item estável, o volume de trabalho cresce com o acervo. Após A/B/C, construir um comparador em DEV que identifique pendências cujo conjunto de candidatos possa ter mudado por chaves de blocking compartilhadas com o pacote novo ou por alteração de pessoas Gold, incluindo o efeito das chaves anteriores e atuais. Confrontar com a reavaliação integral nas mesmas entradas, políticas, estados e ordens, por corte. Conferir decisões, vínculos e partições; uma divergência exige submissão dos agregados ao PO antes de implementar. A equivalência demonstrada permite tratar a otimização pela autonomia técnica. A série atual mantém a reavaliação integral.

**Checkpoint consolidado.** Registrar por ordem e corte o recall, FDR, fusões erradas, pessoas divididas, pendências e custo por fase, com unidades, denominadores e tempos compartilhados identificados; contabilizar todos os jobs da medição. Reportar os cortes sem recibo como não medidos. Manter visíveis a reavaliação dirigida, a vigência dos registros factuais, a situação da QUARENTENA na #1990 e os pré-requisitos de produção. Para QUARENTENA permanece a decisão da #1988 de avanço com recibo e ausência de efeitos parciais, também para a mesma fonte, com reprocessamento no fim como nova chegada.

**VALIDADO em DEV, 1k após o squash da #2000.** Master 8ae71c789805de99fc48b1d36ced8f5ffbfa78cb, mesmos doze workflows de push aprovados, jornada-ci 47221657460/1 e Diagnostics 47223562923/1 vinculados pelo artefato 15781309816. Na run 47226196740/1, recibo 15785536620, SHA-256 a0134dfdf0747c5624cbcd67a5965c6c4e5c297a0b9cc149477cfb2ecebb3800, as duas bases completaram os oito cortes em 235,220 e 235,366 s. Reprodutibilidade V2 aprovada com 2.349 versões, rankings verificáveis e 47 inversões de empatados exatos sem divergências de decisão, vínculo ou partição. O job consumiu 638 s e levou a série a 9.639 s cumulativos. [Pré-registro 1k](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7395391566).

**Admissão de A/B/C.** A previsão de 62,76 min por ordem usa a sequência de 235,366 s, a razão de versões 23.204/2.349, a reserva de 1,6 e 45,78 s de preparo por ordem. Somados os 36 min comuns, a estimativa é de 224,29 min. Os limites continuam em 98 min por ordem e 330 min planejados por job. [Pré-registro de A/B/C no mesmo SHA](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7395666796).

**MEDIDO em DEV sob custódia.** As três ordens concluíram em 4.668 s, com 24 cortes conferidos e 14.307 s de runner cumulativos. A ordem A teve uma fusão entre duas pessoas-base e oito falsos pares. B e C tiveram zero falsos pares. Apenas 148 bases ficaram divididas tanto em A quanto em B, com 310 exclusivas de A e 277 de B. A divergência observada retorna ao PO antes da próxima frente científica. [Relatório dos 24 cortes e decisões pendentes](Relatorio_V9_Serie_Incremental_1k_10k_20261203.md).
