# Evidência DEV — Resultado.Api e autorização delegada (22/11/2026)

## Contexto e justificativa
Frente C da decisão `Decisao_GOV_DEV_E2E_Integral_V9_Plano_Aprovado_20261122.md`, issue #1853. Resultado.Api deve manter a autoridade de acesso na Jornada.Api e restringir o detalhe à Entrega já autorizada.

## Implementação e impacto
Testes estáticos adicionais em `test_resultado_api_boundary_contract.py` fixam a exigência de HTTP 200 do verificador delegado antes da aceitação, o encaminhamento da credencial e gestor, e o uso do `EntregaId` autorizado para obter o detalhe. Não altera comportamento produtivo.

## Limites de evidência
Não há prova HTTP/SQL física nesta PR. Não se afirma cobertura OpenAPI bidirecional, que permanece pendente, nem autorização para HML/PROD. Verificar execução de testes e CI antes do merge.

## Precedência e rastreabilidade
GOV-DOC-01, plano E2E integral V9 DEV aprovado, issue #1853. Esta evidência não cria decisão nova e não substitui o índice de decisões vigentes.

## Aceite da leitura por nome em DEV em 30/11/2026

**DECIDIDO pelo PO às 11h25 BRT.** A operação de consulta por nome usa a autorização vigente do gestor e preserva a leitura por identificador. A alteração dispensa ação das Secretarias. As condições para futuras adições estão no [mandato e na emenda da #1853](Decisao_GOV_V9_Mandato_4_2_Autonomia_20261130.md#decisão-do-po-de-3011-às-11h25-brt--contrato-aditivo-da-1853).

**IMPLEMENTADO.** O squash protegido da [PR #1953](https://github.com/lucianox777/Jornada/pull/1953) integrou a árvore `e28680369312cd78b20f59b743d1e2dc6236d33b` na master `91b132ffd4a24a525f3daf4ce65827632c4da005`. A versão anterior consultava o armazenamento pelo nome antes de receber a decisão da autoridade. A Jornada.Api passou a selecionar e contar apenas as entregas do gestor da credencial autenticada. Ela verifica o acesso à entrega selecionada antes de devolver seu identificador e quantidade. A Resultado.Api delega essa consulta, propaga a correlação e só então lê o detalhe daquele identificador. Permanecem as políticas e os contratos das operações anteriores.

**MEDIDO e VALIDADO em DEV.** Quatro casos com armazenamento simulado reprovaram antes da correção. Na candidata `70bc2df2b463396a6d6c8a8cab5a89e1f7069203`, com a mesma árvore do squash, passaram 91 testes .NET dirigidos, 21 testes Python e um teste de escopo em SQL Server. Os seis checks da PR passaram. Em rede descartável interna, sem porta publicada nem montagem do host, dois processos HTTP usaram o mesmo catálogo SQL sintético. Os identificadores de credencial vieram da seed DEV e as chaves foram geradas para o ensaio.

| Verificação física | Resultado |
| --- | --- |
| Entrega própria por nome em cada API | 2 respostas 200, ambas com o identificador esperado e contagem 1 |
| Entrega de outro gestor e nome ausente em cada API | 4 respostas 404 com corpo vazio |
| Operação existente de leitura por identificador | 1 resposta 200 para o gestor legítimo |
| Auditoria SQL da autoridade nas seis consultas por nome | 6 eventos conferidos por correlação, gestor e status |

As tentativas preliminares da prova física identificaram o manifesto de assets da compilação local, a criação automática de um segundo catálogo pela fixture e identificadores de credencial sem correspondência na tabela de auditoria. O ensaio final usou o pacote publicado, a opção de catálogo já provisionado na rede descartável e os identificadores cadastrados. O recibo final registrou sete verificações HTTP e seis de auditoria. O laboratório do PO ficou fora do ensaio. Permanecem abertos na #1853 os estados por entrega, a idempotência D8 e a reconciliação com o harness integral.

**DECIDIDO PELO EXECUTOR POR DELEGAÇÃO.** Na revisão das demais fronteiras solicitada em 30/11, preservar as duas verificações de permissão das leituras de Serving e a rastreabilidade das consultas. A regressão local avaliou seis operações. Os seis casos reprovaram na verificação de ordem anterior. A candidata passou no mesmo teste e em 40 testes .NET dirigidos, inclusive permissão geral negada, permissão individual negada e consulta autorizada nas seis operações. Na busca semicega, a revisão de código confirmou a verificação geral antes da busca e a política por candidato antes da projeção. No Apoio, confirmou a validação de credencial e destino antes da montagem para envio. O aceite físico da #1854 e o envio M1 da #1194 seguem com seus próprios gates. Esta revisão não ativa serviços.

## Verificação das integrações de 30/11/2026

O Diagnostics 46442234822/1 confirmou no artefato `incident.json` o SHA 91b132ffd, a tentativa 1 e os resultados da jornada-ci 46440635762. Os 21 jobs originais corresponderam aos 16 aprovados e cinco dispensados. O instalador Windows 46440635387 e o gate físico de três jobs 46440635333 passaram no mesmo SHA. [Checkpoint de aceite](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7281973810)

A revisão complementar integrou-se na #1954, SHA a511fd993. Nas execuções 46443297759 e 46443298021 desse SHA, a guarda comparou a master viva com o checkout depois da integração da #1948 e encerrou com falha. As evidências do SHA intermediário permanecem parciais. A master acumulada 9b620ff85 tem execuções próprias. A recuperação mantém a guarda e exige aguardar os gates aplicáveis no SHA corrente antes de novo squash. [Incidente operacional](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7282249797)
