> **Estado vigente — 14/12/2026, E05 concluído no código:** #2091 integrada por squash em `f3591fb4c30859897d1b93ec3ff7a4ff906b136a` e validada pelos gates aplicáveis desse SHA. [Resultado e limites](Decisao_E05_Conclusao_2091_20261214.md#resultado-integrado-e-validado) · [recibos agregados autenticados](Evidencia_Conclusao_Origem_20261214.txt). CI 49317522437, SQL 224/224 sem falhas/skips, Chromium, regressão ampla 49317522442 e Diagnostics 49320414008 aprovados. E02/E03/E04/E05 e CPO encerrados no alcance DEV; desvio histórico de custódia, FAILs e bloqueios anteriores permanecem abaixo como histórico, sem dispensa retroativa. Nenhum novo E2E_INTEGRAL_PASS ou ativação. A/P5 adicional zero; TEST lacrado e frentes suspensas preservados.

> **PO,14/12/2026 — [E04 resolvido por suspensão expressa do S4b](Aditivo_Conclusao_Contrato_Origem_20261214.md).** Workflow430369192 desabilitado oficialmente; arquivo/histórico preservados, sem execução experimental nem reativação. Retomar a própria#2091 com fixtureV2, custódia funcional e todos os gates necessários. TetoB21600s continua desde13/12 22:26BRT, incluindo752s anteriores; nenhuma nova dotaçãoB ouA/P5. Provas locais reutilizadas; validação física/merge ainda pendentes. Não confundir E02preparado, E03autorizado, E04suspenso e implementação integrada.

# Conclusão do contrato obrigatório de origem — autorização e admissão

**ID:** GOV-ORIGEM-CONCLUSAO-2091-20261213. **Autoridade:** PO, mandato recebido em13/12/2026. **Estado:** DECIDIDO; implementação candidata local, integração técnica ainda não admitida. Base protegida `444a308f590d584fd3f5b38185b03a6e14564458` (#2093). [Regra de origem](Decisao_Codigo_Pessoa_Origem_Obrigatorio_20261213.md), [DC-ID-01](Decisoes_Canonicas_Identidade_Linkage_20260929.md), [registro histórico de E03](Reconciliacao_1946_AA01_CRA1_20261213.md). O registro anterior e o desvio de previsão não são apagados.

## Decisão integral do PO e precedência

O texto seguinte é o mandato recebido, preservado integralmente. Substitui prospectivamente a suspensão de E02 e a proibição de acesso#38 somente no alcance explicitamente autorizado; não reabre ciência, modelo ou política.

# MANDATO DO PO — CONCLUSÃO DO CONTRATO DE ORIGEM OBRIGATÓRIO

## 1. Objetivo

Concluir, integrar e validar a PR #2091, resolvendo os impedimentos E02 e E03.

Base protegida: `444a308f590d584fd3f5b38185b03a6e14564458` (#2093), ou sucessora documental devidamente validada.

Antes de iniciar, concluir o checkpoint e a contabilidade do mandato anterior.

A decisão sobre a obrigatoriedade de `codigoPessoaOrigem` permanece definitiva. O sistema está exclusivamente em DEV, sem HML, PROD ou entregas reais admitidas.

Não implementar retrocompatibilidade nem reabrir essa decisão.

## 2. Resolução de E02 — fixture funcional incompatível

Autorizo substituir prospectivamente a fixture funcional P3 incompatível com o novo contrato de Pessoa.

Preservar integralmente a fixture histórica `P3_fato_sem_atribuicao`, seu digest original, recibos e resultados já aprovados.

Criar uma nova versão da fixture funcional, com código persistente de origem sintética definido na própria construção da massa.

Não utilizar CPF, UUID Jornada ou número de linha como substituto.

Preservar os objetivos e controles da prova anterior, incluindo:

- Fato corretamente atribuído.
- Fato sem atribuição.
- Continuidade da origem.
- Histórico e vigência.
- Reenvio idempotente.
- Recuperação de POISON.
- Ausência de efeitos indevidos.

Atualizar os instrumentos e referências de integridade necessários à nova prova, sem modificar retroativamente a evidência histórica.

Não alterar corpora científicos, modelo, scorer, parâmetros ou política de identidade.

## 3. Resolução de E03 — autorização restrita dos gates com o #38

Autorizo expressamente o acesso ao pacote privado #38 exclusivamente pelos gates funcionais obrigatórios para concluir a integração da #2091.

Esta autorização é prospectiva e não legitima retroativamente o acesso indevido da run `49186291899/1`.

Utilizar somente os mecanismos oficiais de custódia, em runners hospedados descartáveis autorizados.

Antes de qualquer push ou despacho:

- Inventariar todos os workflows que serão acionados.
- Identificar aqueles que acessam o #38.
- Conferir finalidade, SHA, parâmetros, custo e condições de encerramento.
- Consolidar as correções relacionadas para evitar execuções redundantes.

Autorizar somente os gates necessários da candidata e da master, com uma eventual repetição adicional tecnicamente justificada por falha corrigida.

Não despachar ensaios independentes ou campanhas científicas.

Não alterar gatilhos, guardas, permissões ou critérios para contornar os gates.

Não transferir o pacote #38 para a máquina local, NAS ou destino persistente.

Manter TEST lacrado.

## 4. Corrigir a falha do gate físico

Investigar o código `E2E_CHAIN_LISTENER_PROOF_FAILED` registrado na execução anterior.

Utilizar inicialmente os logs, o código e as evidências existentes.

Não presumir que a falha tenha sido causada pela obrigatoriedade do código de origem ou pela fixture E02.

Corrigir somente a causa efetivamente demonstrada, preservando os controles de isolamento, autenticação, integridade e publicação.

Não aumentar timeouts nem remover verificações apenas para obter aprovação.

Se duas tentativas consecutivas falharem sem causa identificada, suspender a etapa e registrar o impedimento.

## 5. Concluir a implementação

Reconciliar a branch técnica da #2091 com a master vigente, preservando as decisões e documentos integrados pelas PRs #2092 e #2093.

Validar:

- Obrigatoriedade de `codigoPessoaOrigem` nos quatro contratos de Pessoa.
- Rejeição de ausência, nulidade, vazio e espaços.
- Preservação de `CODIGO_PESSOA_ORIGEM_DUPLICADO`.
- Ausência de efeitos parciais em entregas inválidas, inclusive com vários lotes.
- Solução de Apoio, OpenAPI, Processor, geradores e fixtures.
- Preservação da chave persistente canônica e dos UUIDs.
- Autenticação, autorização, idempotência, vigência e confirmações A7.

Não criar testes de retrocompatibilidade.

Reutilizar as evidências locais válidas quando o código correspondente permanecer inalterado. Executar os gates ordinários aplicáveis e os controles SQL físicos ainda pendentes.

## 6. Orçamento e limites

Nova janela local de até três horas, com início imutável registrado na #1851.

Engenharia B: teto acumulado de seis horas-runner nesta rodada, incluindo:

- Gates da candidata.
- CI completa obrigatória.
- Eventual repetição justificada.
- Pós-merge.
- Regressões.
- Diagnostics.
- Custódia e encerramento.

Antes de cada push ou despacho, contabilizar custos incorridos, jobs simultâneos e previsão conservadora de todas as etapas restantes.

Não admitir execução cuja previsão total ultrapasse o teto.

A classificação em B aplica-se exclusivamente à finalidade funcional e aos gates obrigatórios de engenharia.

Novo consumo A/P5 igual a zero.

Preservar:

- P5: 3.681 segundos.
- Global A: 57.488 segundos.

Não realizar realocação ou nova medição científica.

## 7. Frentes que permanecem suspensas

Não implementar a criação por grupo coeso.

Não retomar:

- Limiar inferior experimental 0,05.
- Alteração de completude.
- Confrontos de 20k.
- Escalas de 70k e 100k.
- P6.
- HML ou PROD.

Preservar JornadaLocal, NAS, IBGE, corpora científicos, modelo #38 e política operacional vigente.

Manter desabilitados os dois observadores suspensos e preservar o CI watchdog.

## 8. Integração e fechamento

Concluir a #2091 pelo fluxo protegido, com todos os gates aplicáveis aprovados.

Após o merge, conferir o SHA da master, os resultados pós-merge, Diagnostics e os recibos funcionais pertinentes.

Declarar a implementação concluída somente após essas verificações.

Não declarar novo E2E_INTEGRAL_PASS global por inferência.

Cumprir GOV-DOC-01, atualizando:

- Decisão de obrigatoriedade do código de origem.
- DC-ID-01 e documentos contratuais pertinentes.
- Índice de Decisões Vigentes.
- Registro Consolidado de Pendências.
- Registro dos impedimentos E02 e E03.
- Issue #1851.

Entregar checkpoint final com resultados, PRs, evidências, contabilidade A/B/C/P5, desvios e eventuais impedimentos remanescentes.

Preservar o registro do incidente anterior de custódia e do desvio de previsão, sem dispensa retroativa.

Trabalhar autonomamente até concluir a integração ou encontrar impedimento efetivo fora da autorização.

Nenhuma nova investigação deverá ser iniciada nesta rodada.

## Reconciliação e reprodução local

Checkpoint anterior7684455838 conferido e contabilizado: B2636s da rodada encerrada, inclusive93s da run49186291899/1; B acumulado conhecido parcial136350s, A115312s, C conhecido parcial251662s. P53681s/globalA57488s inalterados. Início conservador desta rodada13/12/2026 22:26:00BRT, inclui leitura/preparo; prazo imutável14/12 01:26:00BRT. TetoB21600s, sem consumoA/P5. O horário é do executor, não horário atribuído ao envio do PO.

**E02, substituição autorizada, implementação local:** original `P3_fato_sem_atribuicao` e ZIP SHA256 `61c07e702d7ee3f038eda36b3f6eae496bf3f65fec4d909e2c5aa95418f36b9a` intactos. Nova `P3_fato_sem_atribuicao_v2`: código sintético persistente `FONTE-ENG-P3-PENDENTE`, declarado na construção da massa, sem CPF/UUID/linha/fallback. Todos os outros campos lógicos, relações, manifest e fatos são iguais; não é nova geração científica. ZIP prospectivo SHA256 **`b5abb397adb710fca6029079e69b7ccff518b64e6942f4093bdc6a079db24da3`**; recibo `P3_DIRECTED_FACT_V2`, separado das estatísticas. OráculoV2 exige origem persistida, sem referência indevida para o fato pendente; mantém controles de atribuição positiva, Silver/Gold/Serving, histórico, vigência, idempotência e POISON. Oráculo histórico conservado. Sem prova física nova por mera validação de fixture.

**E03, autorização prospectiva restrita:** custódia oficial#38 somente nos gates funcionais obrigatórios da candidata/master em runner hospedado descartável, não na máquina local; uma repetição adicional somente por falha corrigida fundamentada e orçamento. Não é dispensa de guardas/permissões/gatilhos/timeouts. A run49186291899/1 permanece acesso indevido histórico, FAIL93s, limpezaSUCCESS/zeroartefatos; autorização nova não a legitima.

**Diagnóstico superveniente do FAIL:** as duas mensagens `E2E_CHAIN_LISTENER_PROOF_FAILED` do log aparecem dentro do autoteste negativo `test_e2e_chain_isolation`; o mesmo trecho conclui1teste/OK. Portanto não comprovam falha real do listener dos hosts. O comando de catálogo ocorre antes de iniciar/conferir esses listeners. O SQL derivado pelo instrumento atualizado tem SHA256 `3baf6aaf30079d56c0a8fc2b0681c6612f3fe01544b708507641d2b0497c4c44`, enquanto `V9DevE2EFullCommand.cs` ainda exigia `1555e6bf4fbe81ab6da8177c195fe2a8eceab536cb7f6fe5eb618fcb8a46de98`. Contraprova de integração entre produtor e consumidor:3testes,1FAIL/2PASS; após atualizar somente esse pin:3/3PASS. Deriva de SQL diferente continua rejeitada. Nenhuma mudança do modelo/algoritmo, namespace ou guarda de isolamento.

É um defeito instrumental determinístico demonstrado na candidata. O arquivo privado `catalog.log` da tentativa histórica foi descartado e não publicado; não foi recuperado agora. Assim, a correspondência entre esse defeito e a exceção histórica específica continua limitada pela falta daquele log: não declarar reconstituída a causa privada, nem que o listener foi corrigido por hipótese. Diagnóstico prospectivo exporta somente fase/código previamente sanitizados por lista fechada, sem conteúdo livre do log ou credenciais; negativos verificam a não exposição. Nenhuma mudança de timeout ou remoção de verificações.

## Inventário de admissão: impedimento E04, DEV

Antes de qualquer push da candidata, inventariados YAMLs, filtros, modos, condições de job e estados vivos paginados. Alterar `Solution/src/Jornada.Linkage.Runner/V9DevE2EFullCommand.cs` é necessário ao pin reproduzido e aciona automaticamente **`jornada-v9-phase4-s4b-1k.yml`**, ativo, `pull_request`, job `s4b-1k-nonpublish`,ubuntu24.04/90min. O fluxo recupera#38 e executa o contraste científico histórico FULL/matrix S4b. Não é o gate funcional incremental autorizado. O mandato veda campanhas/ensaios independentes e alterar gatilhos/guardas para contornar gates; por isso **não fazer push dessa mudança na branch aberta da#2091** até resolver a admissão. Não disparado nem cancelado esse contraste nesta rodada.

O filtro amplo do Runner também alcança `v9-gold-independent-holdout-physical.yml`, mas a condição real dos seis ensaios só admite despacho manual ou branch `feat/v9-gold-independent-holdout-contract-20261025`: na branch técnica atual seriam **SKIPPED**, restando compilação. Não apresentar seis ensaios como disparo efetivo. O bloqueio concreto é o S4b, não essa matriz condicional. Não reinterpretar os SKIPs como prova científica.

**Classificação E04:** bloqueanteDEV de admissão operacional da#2091; não falha funcional, não incidente comprovado, não pendênciaHML. Origem: pin necessário × filtro científico obrigatório ativo; evidências: YAML/código/estados conferidos, sem tentativa física. ResponsávelCodex pela preparação; PO pela delimitação de autorização específica. PrioridadeP1/caminho do contrato. Próxima ação: decisão específica sobre o contraste automático S4b antes de sincronizar a candidata; sem mudar filtro/permissões, selecionar política ou criar outra PR de código como contorno. Autorização funcional#38 vigente não é inferida como ciência. Nenhum novo E2E_INTEGRAL_PASS.

A implementação e seus testes podem ser preservados em referência Git sem PR aberta para aquela referência; isso não integra código, não substitui#2091 nem concede aceite/gate. Antes desse push de preservação, conferir apenas os gatilhos de branch efetivamente selecionados (Apoio, topologia e preflight de contrato v1), sem eventoPR e sem custódia privada. O registro documental independente pode integrar com classificação documental comprovada. Custos desses gates entram integralmente emB. Não despachar a CI completa da candidata enquanto E04 existir: seria custo sem admissão de integração.

## Provas, riscos e fechamento

Reutilizadas as provas locais válidas2564unidades/41Apoio da rodada anterior para trechos inalterados. Nesta rodada: pin3/3; fixture/digest/diagnóstico sanitizado2/2; controles factuais4/4; blocos Python exatos do required-fast novamente aprovados após a mudança instrumental. Regressão C# focal **59/59,zero skips**, TRX `origin-prospective-local.trx`; SHA de preservação, gates documentais, contagem final e custos efetivos constarão do checkpoint da#1851, sem fabricar resultado pendente. As quatro negativas SQL multilote continuam apenas compiladas, aguardandoCI física admitida. Compilação e teste offline não certificam consumo de credencial, publicação ou isolamento físico.

Permanecem intactos: regra obrigatória definitiva/DC-ID-01 e chave/UUIDs; autenticação/autorização/A7/D8; científico/TEST/#38/política; JornadaLocal/NAS/IBGE. Dois observadores suspensos continuam desabilitados, CIwatchdog ativo. Inferior0,05/completude/grupo/20k/70k/100k/P6/HML/PROD continuam suspensos. Somente custos de finalidade funcional e gates de engenharia emB; ciência não é reclassificada para caber emB. Orçamento conservador e jobs simultâneos conferidos antes de cada push/despacho; esta documentação não constitui reserva ou autorização de campanha adicional.

**Preservação técnica:** commit `1cf9664f3a8e4b9f5a669ede256944eb82eb3aad`, referência `preservacao/2091-origem-20261213`, sem PR substituta. A#2091 remota permanece emrascunho no HEAD anterior; nenhuma prova hospedada dessa nova correção por cópia documental.
