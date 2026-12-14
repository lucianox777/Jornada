> **Estado vigente — 14/12/2026, E05 concluído no código:** #2091 integrada por squash em `f3591fb4c30859897d1b93ec3ff7a4ff906b136a` e validada pelos gates aplicáveis desse SHA. [Resultado e limites](Decisao_E05_Conclusao_2091_20261214.md#resultado-integrado-e-validado) · [recibos agregados autenticados](Evidencia_Conclusao_Origem_20261214.txt). CI 49317522437, SQL 224/224 sem falhas/skips, Chromium, regressão ampla 49317522442 e Diagnostics 49320414008 aprovados. E02/E03/E04/E05 e CPO encerrados no alcance DEV; desvio histórico de custódia, FAILs e bloqueios anteriores permanecem abaixo como histórico, sem dispensa retroativa. Nenhum novo E2E_INTEGRAL_PASS ou ativação. A/P5 adicional zero; TEST lacrado e frentes suspensas preservados.

> **PO,14/12/2026 — [E05: teto B elevado para9h sem reinício; concluir#2091](Decisao_E05_Conclusao_2091_20261214.md).** Acumulado desde13/12 22:26BRT, incluindo5651s já incorridos; saldo inicial26749s a conferir antes de cada despacho. Ciclo corretivo consolidado e uma repetição somente após falha diagnosticada, sem reduzirasserts/guardas, modificarruntime ou consumirA/P5. Chromium exclusivamenteCI; modelo de perdaBronze preserva Pessoa/A7. E04suspensãoS4b mantida; integração e validação ainda pendentes. O bloqueio sob6h abaixo permanece histórico, superado somente no alcance desta decisão.

# Aditivo de conclusão do contrato de origem — suspensão explícita do S4b

**ID:** GOV-ORIGEM-2091-E04-SUSPENSAO-S4B-20261214. **Autoridade:** PO,14/12/2026. **Estado:** DECIDIDO; suspensão oficial IMPLEMENTADA e conferida, validação física/integração da#2091 ainda pendentes. Base protegida `a8c1b19a493c620db780feafaa01463a4dc50797`. [Mandato anterior e limites históricos](Mandato_Conclusao_Contrato_Origem_20261213.md), [contrato](Decisao_Codigo_Pessoa_Origem_Obrigatorio_20261213.md), [registro](Registro_Consolidado_Pendencias.md).

## Decisão integral e precedência

ADITIVO DO PO — RESOLVER E04 E CONCLUIR A PR #2091

OBJETIVO

Concluir a obrigatoriedade de codigoPessoaOrigem, sem abrir nova
investigação e sem executar o contraste experimental S4b.

Partir da master protegida vigente, referência:
a8c1b19a493c620db780feafaa01463a4dc50797 (#2094).

Reutilizar a preparação preservada em:
1cf9664f3a8e4b9f5a669ede256944eb82eb3aad
branch preservacao/2091-origem-20261213.

Retomar a própria PR #2091. Não criar uma PR substituta para contornar
checks nem repetir o trabalho já comprovado.

1. DECISÃO EXPRESSA SOBRE E04

Autorizo desabilitar exclusivamente o workflow:

.github/workflows/jornada-v9-phase4-s4b-1k.yml
Nome: Jornada V9 phase 4 S4b 1k contrast
ID observado: 430369192

Efetuar a desativação pela API, CLI ou interface oficial do GitHub,
preservando o arquivo, os históricos e os artefatos existentes.

A suspensão é uma decisão de escopo: o contraste experimental S4b
não integra as provas exigidas para concluir esta alteração contratual.
Não é aprovação de teste não executado nem autorização para reduzir
a cobertura funcional.

Esta decisão prevalece especificamente sobre a proibição anterior
de alterar a admissão desse workflow para resolver E04.
As demais restrições permanecem.

Não alterar agora o YAML para adicionar despacho manual ou redesenhar
o experimento. Não reativá-lo após o merge. Sua retomada depende de
nova autorização expressa do PO.

Antes de qualquer push na #2091:
- conferir o workflow pelo ID e caminho;
- confirmar estado disabled_manually;
- conferir ausência de execução S4b ativa ou aguardando;
- registrar a suspensão, justificativa e precedência na #1851.

Não usar skip-ci, não remover checks obrigatórios, não alterar rulesets,
permissões, guardas de custódia ou critérios de aprovação.

Preservar o gate Jornada V9 DEV 1k physical INCREMENTAL,
a integração SQL, a CI obrigatória e as regressões aplicáveis.

2. PRESERVAR E02 E E03 JÁ AUTORIZADOS

Não solicitar novamente autorização para a fixture V2 nem para a
custódia funcional restrita já aprovada.

Reutilizar P3_fato_sem_atribuicao_v2 e seus controles prospectivos,
preservando a fixture original, seu digest e os recibos históricos.

Acesso ao #38 exclusivamente nos gates funcionais necessários da
candidata e da master, pelo procedimento oficial de custódia,
em runners hospedados descartáveis autorizados.

Sem acesso local ao modelo, cópia persistente, novo destino de
custódia, ciência A/P5 ou execução S4b.

O acesso indevido anterior permanece registrado como ocorrido fora
do mandato então vigente. Esta autorização não o legitima retroativamente.

3. RETOMAR A CANDIDATA SEM RETRABALHO

Reconciliar a preparação preservada com a master vigente e resolver
os conflitos da #2091 sem perder a documentação das #2092–#2094.

Reutilizar:
- a implementação do código de origem obrigatório;
- a fixture funcional V2;
- a correção comprovada do pin do catálogo;
- o diagnóstico sanitizado;
- os testes válidos dos trechos que permanecerem inalterados.

Não investigar novamente os listeners por causa das mensagens dos
autotestes negativos. Preservar a retificação: essas mensagens não
demonstram falha real dos hosts.

Não declarar reconstituída a exceção privada histórica cujo log
foi descartado.

Antes do push, revisar o diff completo e a matriz de workflows
efetivamente acionados, incluindo condições de jobs e acessos ao #38.
Não tratar um filtro de paths, sozinho, como prova de execução.

4. VALIDAR E INTEGRAR

Executar as provas funcionais ainda pendentes, especialmente:
- os quatro controles SQL multilote;
- rejeição de ausência, null, vazio e espaços;
- CODIGO_PESSOA_ORIGEM_DUPLICADO;
- ausência de efeitos parciais;
- fixture factual V2, atribuição e não atribuição;
- idempotência, recuperação POISON, A7 e vigências;
- autenticação e autorização.

Preservar a chave:
(base_pessoa_origem_id, codigo_pessoa_origem).

Não modificar UUIDs, linkage, scorer, modelo, limiares, agrupador
ou política de identidade. Não implementar retrocompatibilidade.

Consolidar as correções antes dos gates caros.
Não duplicar manualmente uma execução automática já válida.

Preservar a autorização anterior de uma repetição adicional somente
quando houver falha diagnosticada e correção fundamentada, dentro
do orçamento. Não repetir para tentar obter PASS.

Integrar a #2091 pelo fluxo protegido somente após os gates aplicáveis.
Conferir pós-merge, Diagnostics, SHA e evidências físicas pertinentes.

A suspensão do S4b não dispensa nenhuma prova funcional necessária
à alteração do contrato. Se houver cobertura funcional exclusiva
naquele workflow, identificar o requisito e demonstrá-lo no caminho
funcional autorizado, sem executar a matriz experimental nem reativar
o FULL operacional retirado.

5. LIMITES E ORÇAMENTO

Autorizo uma janela local de até três horas para este aditivo,
com início registrado e imutável. Preservar o registro da janela anterior.

NÃO concedo outras seis horas-runner.

Manter o teto B acumulado de seis horas da continuidade da #2091
iniciada em 13/12 às 22h26 BRT, incluindo os 752 segundos já registrados
e quaisquer custos posteriores ainda não reconciliados.

No último checkpoint, o saldo desse teto era 20.848 segundos
(5h47min28s). Conferir o saldo efetivo antes de cada despacho.

Contabilizar custos concluídos, jobs simultâneos, candidata,
pós-merge, regressões, custódia, eventual repetição e encerramento.
Não despachar se a previsão conservadora ultrapassar o saldo.

A/P5 adicional = zero.
Preservar P5 3.681s e saldo global A 57.488s.
Não reclassificar campanha científica como engenharia.

6. GOVERNANÇA E ENCERRAMENTO

Registrar a decisão de suspensão do S4b e a resolução de E04 conforme
GOV-DOC-01, nos documentos pertinentes, Índice de Decisões Vigentes,
Registro Consolidado de Pendências e #1851.

Separar:
- E02 preparado e posteriormente validado fisicamente;
- E03 autorização de custódia funcional;
- E04 suspensão explícita do contraste automático;
- implementação integrada e validada.

Não produzir apenas outro encerramento documental quando a integração
estiver admitida e os gates couberem no orçamento.

Ao concluir, apresentar:
SHA integrado, estado da #2091, testes físicos e gates,
artefatos e procedência, contabilidade final e limitações remanescentes.

Não declarar novo E2E_INTEGRAL_PASS global por inferência.

Manter desabilitados os observadores de 100k e de continuidade.
Preservar o CI watchdog e os demais gates não abrangidos por este aditivo.

TEST lacrado, JornadaLocal, NAS, IBGE e corpora científicos preservados.
Inferior 0,05, completude experimental, grupo coeso, 20k, 70k, 100k,
P6, HML e PROD permanecem fora do escopo.

Não iniciar outra frente. Encerrar com a #2091 integrada e validada
ou com um impedimento específico comprovado, preservando o trabalho
e sem ultrapassar os limites.

## Execução e estado comprovado

Workflow430369192 foi conferido por ID, nome e caminho exatos; suspensão aplicada pela API oficial `PUT /actions/workflows/430369192/disable`, seguida de GET confirmando `disabled_manually`. Consultas paginadas por estados in_progress/queued/waiting/requested/pending não encontraram execuções S4b. A suspensão prevalece especificamente sobre a restrição anterior de admissãoE04; não é autorização científica, PASS omitido, dispensa funcional ou legitimação da run49186291899/1. ArquivoYAML e conteúdo/históricos/artefatos preservados; não reativar. Decisão e constatação registradas antes de push na#2091 no checkpoint https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7700486426.

Preparação1cf9664f3 reutilizada, sem nova geração científica. Reconciliação da própria branch técnica com master#2094 conserva os documentos#2092–#2094; nenhum PR substituto. E02: fixtureV2 e digest próprios já testados, original61c07e… intacto; ainda exige validação física prospectiva. E03: autorização funcional de custódia oficial#38 exclusivamente em runner hospedado descartável permanece, sem acesso local/copiar paraNAS/novo cofre ou consumoA/P5. E04: suspenso por decisão expressa de escopo; não é validação de S4b. Implementação integrada/validada dependerá de squash protegido, SQL físico, gateincremental, pós-merge e Diagnostics no SHA correto.

## Cobertura funcional preservada

| Requisito ou prova do fluxo | Caminho necessário nesta alteração | Alcance e estado antes do despacho |
|---|---|---|
|Catálogo revisado, chave obrigatória quatro gestores, rejeições ausente/null/vazio/brancos|schemas, parser/persistência/Apoio e testes do contrato; integraçãoSQLmultilote|locais válidos reutilizados; quatro negativas SQL ainda dependem do TRX físico |
|HTTP→Bronze→Processor→Silver→Runner→Gold/Serving, oito cortes, origem/UUID e índice|`Jornada V9 DEV 1k physical INCREMENTAL`, fila incremental e verificações independentes|gate mantido, custódia oficial funcional; sem FULL operacional |
|Fato atribuído/sem atribuição, origem persistente, histórico/vigência, replay ePOISON|segunda base descartável do mesmo gate, fixtureP3V2 e oráculoV2, mais SQLcanônico/A7|precisa recibo físico prospectivo; não é nova ciência nem alteração do histórico |
|Autenticação/autorização, catálogo/revogação/concorrência, atomicidade e duplicidade|CI completa candidata/integraçãoSQL e regressões aplicáveis|obrigatórias, nenhuma permissão ou critério reduzido |
|Contraste de políticas e variantes de criação agrupada/individual S4b, matriz científica FULL|workflow S4b suspenso expressamente peloPO|fora da aceitação do contrato; nenhum resultado declarado ou substituição por agregado |

Não foi identificada cobertura funcional exclusiva do campo obrigatório no S4b: a mudança contratual não altera scorer, modelo, agrupador, limiares ou decisões alternativas daquela matriz. A prova atual mantém ingestão/publicação/SQL/índice/histórico pelo regime incremental retirado de qualquer FULL operacional. Se a execução revelar lacuna funcional efetiva, ela permanece bloqueante até prova no caminho autorizado, sem executar a matriz ou dispensar requisito por suspensão.

## Janela, inventário e contabilidade

Janela local conservadora imutável deste aditivo **14/12 10:26:00→13:26:00BRT**, inclui leitura/preparo. Preservada a janela anterior. **Bcontinua acumulado desde13/12 22:26BRT, teto21600s**, sem novas6h;752s registrados anteriormente não são devolvidos ou reiniciados. Custos posteriores, inclusive CIwatchdog programado depois do corte quando computável, são reconciliados conservadoramente e deduplicados. Antes de push/despacho: incorridos + jobs simultâneos + previsão conservadora de candidata/CI completa, eventual repetição tecnicamente justificada, pós-merge/regressões/custódia/encerramento devem caber no saldo. O checkpoint discrimina o perímetro e nunca soma os752s outra vez se já estão na janela paginada.

A/P5adicional0; P53681s/globalA57488s preservados. Não reclassificar ciência comoB. Inventário examina filtros, estados vivos, condições de jobs e acessos transitivos à custódia. O gate privado necessário é o físico incremental; S4b fica desabilitado, holdout científico de seis braços continua pulado nesta branch por condição específica, sem afirmar sua execução. Windows/validação independente conservam condições master-only e os classificadores ordinários; nenhum manual duplicado de automático já válido. Eventual repetição adicional exige falha diagnosticada/correção fundamentada e saldo; duas falhas sem causa suspendem, não repetir para obterPASS.

GOV-DOC-01 e índices/registro recebem a precedência vigente. Os relatórios locais59/59C#,3/3pin,2/2fixture/diagnóstico e4/4factuais continuam válidos para código inalterado. A retificação histórica de listener e a limitação do catalog.log descartado permanecem; não reinvestigar por mensagens dos autotestes negativos. Novo E2E_INTEGRAL_PASS global, ativação e ciência não são inferidos do gate funcional.

### Ajuste do oráculo V2 antes do primeiro push admitido

A revisão do caminho real `PersonIdentifierParsing.Parse` → `PersistPersonIdentifiersAsync` demonstrou que o código explícito materializa um identificador `CODIGO_BASE_ORIGEM`. O oráculoV2 preparado ainda exigia ausência de qualquer identificador para o fato pendente; isso rejeitaria indevidamente a entrada prospectiva já válida. Correção somente instrumental: exigir **exatamente um** identificador, desse tipo, namespace/base resolvidos pela origem e valor original/normalizado exatos; nenhum CPF/UUID/outro identificador é tolerado no caso pendente. O vínculo e o fato continuam sem atribuição. A fixture, todos os dados/digests, parser/algoritmo e o oráculo histórico não foram modificados. Regressão focal usa o parser real para provar a única materialização esperada; a confirmação SQL física permanece obrigatória no gate.

### Previsão conservadora antes do push

Recontagem paginada desde o início contábil:763sBincorridos, incluindo752s anteriores e11s posteriores do CIwatchdog; zero simultâneos nesse corte. Previsão restante20700s: automáticos públicos candidata1800; incremental privado candidata900; CI completa candidata3600; CI master3600; regressão ampla5600; outros gates master (Windows/independente/topologia/auxiliares)1500; incremental privado master900; Diagnostics/fechamento100; reserva condicional de uma repetição instrumental corrigida2700. Total projetado21463s≤21600s. Referências de jobs observados: CI3094/3267/3364s; ampla4480/4946/5395s; incremental418s, Windows162s, independente465s. Arredondamentos são previsão, não duração garantida. Revalidar incorridos/simultâneos/restante antes de cada despacho; repetição que exija CI completa adicional ou runtime novo só pode ser admitida após nova projeção caber no saldo real. Não ampliar o teto nem autorizar retry automático por essa reserva.


## Resultado da primeira candidata e bloqueio orçamentário de repetição

Candidata **402ed8c1325500da3a159c74c2445b2aeaff13ad** na própria#2091, sem S4b. Fast49298755153SUCCESS. Gate funcional hospedado49298755000/1SUCCESS, artefato público agregado16759715281 de1301bytes, envelopeSHA256 `81b351eb19defae2dfc603c236d4c67502c46ce1588c4db7ae728dadeb0e60b1`: oito cortes,1000bases/2349versões,16fatos da coorte; na segunda base, fixtureV2 com2fatos Silver/Gold/Serving,1atribuído/1sematribuição, consultas sem associação indevida, replay idêntico/histórico preservado ePOISON com2tentativas/recibo terminal ordinal1/readmissão ordinal2. Corpo dos recibos vinculado a SHA/run/attempt/digestV2 e modelo congelado. Não é campanha científica nem novoE2E_INTEGRAL_PASS. Reancoragem/terceiro destino não foram exercitados nessa massa, conforme o recibo; nenhuma certificação adicional.

A revisão automática inicialmente rejeitou recuperar o artefato por possível confusão com o#38. Antes de nova tentativa foi demonstrado pelo código e metadados que o uploader publica somente os dois JSONs agregados físicos/direcionados, sem modelo, chaves, pessoas ou candidatos. A conferência aprovada validou o envelope em memória, exigiu exatamente esses membros e guardou somente relatório agregado, sem ZIP ou extração; nenhum artefato privado#38 foi baixado localmente. Não houve contorno indireto da rejeição.

CIcompleta **49299377835/1 FAIL**, custo3556s. IntegrationSQL: **224executados,219PASS/5FAIL,zero skips**. Artefato16757473033, envelopeSHA256 `18c023205c51f36d479d34ae3efca80e4d706d0e834ba7099ef24ab507a0f146`, TRXSHA256 `b8a4c68463c7d529347938fb3d54d51dbb9c265d7d50c527b8a3357455f60304`. Conferidos individualmente **os4controlesmultilote ausente/null/vazio/brancos e o de duplicidade, todosPASS**, sem efeitos parciais. Isso não torna aprovado o job com5falhas. O motivo brutoCODIGO_PESSOA_ORIGEM_DUPLICADO permanece. Outros gates válidos e controlesA7/concorrência/autorização conservam seu alcance próprio.

Falhas diagnosticadas e correções de teste preparadas, sem mudança de runtime:

- Browser: o mock tinha código no formulário e o omitia no JSON. Ao reabrir o editor, o JSON apagava o obrigatório e a guarda recusava a serialização antes do cenário semCPF. Contraprova local3casos/1FAIL antes,3/3PASS após declarar a mesma chave persistente nos dois formatos; ZIP resultante também passa a conferir a chave. Não mudar guarda, HTML ou política para aceitar ausência. EnsaioChromium local não executado: Playwright1.56não suporta Ubuntu26.04 detectado; não foi alterado o sistema operacional nem usada versão alternativa para alegar paridade. Nenhuma aprovação física por mera contraprova de fixture.
- Quatro positivos SQL antigosV4 sem código passaram a infringir o contrato definitivo. PreparaçãoV7 declara chaves sintéticas próprias e mantém os objetivos positivos: ausência de identificadores externos, pessoas distintas, vínculo factual pela entrega e retroalimentaçãoUUID sem mapa externo indevido. Assertivas de origem foram alinhadas à presença obrigatória; não criar compatibilidade, Ignore ou retirar cobertura. Não são testes científicos congelados. Código anterior/FAILs preservados no Git/artefato.
- Bronze/A7: o preparo do teste apagava todos os itens processados, embora mantivesse a PessoaSilver e sua confirmação durável. O replay tentava recriar confirmação e a restrição `uq_confirmacao_pessoa_no_lote` recusava, comA7_CONFIRMACAO_SEM_VERSAO. O cenário simula perda de projeção factual; a preparação corrigida apaga somente o marcadorREGISTRO removido, preserva o ledgerPESSOA/A7 e acrescenta igualdade dos IDs originais de confirmação/item após replay. Não apagar confirmações ou enfraquecer UNIQUE/trigger para obterPASS. Isso corrige o modelo de falha do teste, não implementa recuperação irrestrita de estado arbitrariamente mutilado. Runtime/A7/UUIDs intactos. As adaptações SQL compilaram sem erros/avisos, **ainda não executadas fisicamente**.

**E05, P1DEV — admissão orçamentária, corte pós-CI antes da preservação final:** incorridoB5651s desde13/12 22:26BRT, incluindo752s anteriores e custos posteriores, saldo15949s(4h25min49s) do mesmo teto21600s. Nova previsão restante **18400s(5h06min40s)**: automáticos públicos candidata1800 + físico candidata900 + CI completa corrigida3800 + CI master3800 + ampla5600 + outros master1500 + físico master900 + Diagnostics/encerramento100. Total projetado24051s(6h40min51s), **2451s acima do teto**, sem outra reserva de retry. Usar3800 para a CI corrigida considera os3556s da execução reprovada mais os passos unitários/cobertura que não rodaram após o browser falhar. Não reduzir guardas, escala de regressão ou reclassificar ciência para caber. Mesmo um cenário mais econômico de17400s restantes supera o saldo; não é autorização de execução.

ResponsávelCodex pela preparação/contabilidade; decisãoPO necessária apenas sobre orçamento/perímetro admissível dos gates, sem ampliar por inferência. Próxima ação: retomar a mesma#2091 com as correções preservadas quando uma projeção integral for admitida; repetir somente após diagnóstico já registrado. **Não foi feito novo push na#2091 nem despachada a repetição corrigida; PRcontinua rascunho402ed8c13, sem merge.** Provas físicas#38 eSQL válidas preservadas, porém CIreprovada continua impeditiva. Preservar o trabalho em referência Git sem PR substituta não integra código nem transforma provas antigas em checks do HEADnovo. A/P5novo0; P53681s/globalA57488s intactos. Não reativarS4b/observadores ou abrir outra frente para preencher a insuficiência.
