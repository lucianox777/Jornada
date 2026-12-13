> **Reconciliação de13/12/2026:** [matriz incremental completa](Matriz_Aceite_E2E_Incremental_20261213.md) preserva as negativas401/403/503/corpo vazio/auditoria, os aceites históricos e a regra de procedência. F1 funcional e10k foram reconfirmados no mesmoSHAhistórico e runsdistintas; não emitir novoPASSglobal cruzandoexecuções/runtime sem resolverE01. Busca habilitada não foi autorizada.

# Aceite integral com busca semicega desabilitada

> **Precedência de 01/12.** [Regime incremental, aceite FULL histórico e pré-registro DEV](Decisao_GOV_V9_Regime_Incremental_20261201.md). O aceite da cadeia FULL é histórico. A certificação operacional exige fila incremental e gabarito independente.

**DECIDIDO pelo PO em 01/12/2026.** O contrato `V9_INTEGRAL_BUSCA_DESABILITADA_V2` aplica-se prospectivamente às tentativas que o executarem. Prevalece sobre a inclusão da busca habilitada nas §§4.3 e 4.5 do mandato e nos pré-registros anteriores. Cada tentativa histórica conserva seu contrato, recibo e resultado.

O integral exige configuração versionada desabilitada, desabilitação no processo que serve o ensaio e negativas físicas 401, 403 e 503, cada uma com corpo vazio e um evento SQL correlacionado. A falta de qualquer prova impede o aceite. Continuam obrigatórios os demais gates, inclusive o ZIP gerado pelo Apoio recebido e processado sob autorização por tipo de fato (#1855/#1194), e as APIs de pessoa, identidade, registros, benefícios, serviços e monitor na cadeia integral com estados V9 e os contratos de acesso respectivos.

**BUSCA_SEMICEGA_PASS** requer busca habilitada, Top 5, Nenhum destes, seletividade, completude e motivos de incompletude, desempenho, fan-out, limites e visibilidade institucional por órgão e atributo, com projeção restrita e auditoria (#1854/#612/#539/#378). A prova requer ensaio expressamente autorizado, dados sintéticos e DEV descartável com isolamento comprovado. A configuração versionada continua desabilitada. Habilitação operacional requer o marco, atendimento de #539 e #378 e autorização expressa aplicável. Esta decisão preserva o histórico e a situação de cada issue.

Após o integral, a ordem de trabalho é avaliação de recall, INCREMENTAL V9 e viabilidade operacional em escala. A busca habilitada segue em frente própria. Permanecem os requisitos de paridade, segurança, capacidade, custódia e autorizações científicas.

## Evidência histórica do núcleo

**VALIDADO — E2E_NUCLEO_PASS=true** no recibo global da [tentativa 46706592540/1](https://github.com/lucianox777/Jornada/actions/runs/46706592540/attempts/1), pré-registro 7319765434, master `75c18f0a25496d20b9a273ed14d370a6b15dfa67`. O [artefato 15522633317](https://github.com/lucianox777/Jornada/actions/runs/46706592540/artifacts/15522633317) confere com o SHA-256 publicado `ed651b7e206ddee51aea0efff8c43698f9ed68ac296b0be8c656100bb290a3f3`. E2E_INTEGRAL_PASS=false no contrato dessa tentativa, com exit 1 esperado na avaliação.

HTTP 10k, seed 355, quatro gestores, duas ondas, oito entregas, 10.000 pessoas-base e 23.204 versões. O corpus 10k cobre pessoas sem fatos. A prova de benefícios e serviços pertence à cadeia física 1k.

Comparação diagnóstica com a Fase A (runs 46345330260 e 46166333738): publicação normalizada idêntica, 4.081 bases integralmente resolvidas, puras e coesas, TP 4.753, FP 14, FN 18.479, recall 4.753/23.232, FDR 14/4.767, FPR 14/269.177.974, duas fusões, zero desdobramentos e zero erros de publicação/propagação. Nenhum novo ensaio 10k requerido por esse resultado.

## Cobertura física das APIs e limite de autorização

**MEDIDO.** A leitura do artefato 15519486478, run 46706520594/1 no mesmo SHA do núcleo, reconciliou a cadeia 1k independente para credenciais de gestor. Foram quatro gestores, 1.957 origens, 1.769 pessoas Gold/Serving, nove fatos atribuídos consultados pela API e sete sem atribuição, além de oito entregas no monitor. SHA-256 do ZIP conferido com o GitHub: `c03fdc7d82c1e29e82802b49c15ec82fb4f46d65b8606428a0855db81238742e`. O agregador V2 exige os recibos locais do FULL e dos estados da própria tentativa. A conferência histórica é diagnóstica.

**Questão reservada ao PO na #1194.** O contexto autenticado identifica credencial, recurso e Gestor. O catálogo verifica que o sistema de origem declarado está ativo e pertence ao Gestor, que pode ter vários sistemas. Para uma credencial AA01 ou CRA1 de um Gestor com dois sistemas ativos, o cadastro de ambos sob o Gestor concede ingestão nos dois ou é exigida uma concessão explícita por sistema de origem? A escolha muda a fronteira de autorização. O aceite do envio e da leitura por recurso fica pendente dessa definição e das provas físicas correspondentes.

## Decisão do PO em 01/12 sobre #1194 e #1855

**DECIDIDO.** BENEFICIO/SERVICO pode enviar fatos do próprio recurso por qualquer sistema ativo do seu Gestor. Permissão específica por sistema é evolução futura condicionada a demanda institucional. Esta decisão resolve a questão acima.

O receptor confere natureza, código, credencial, Gestor, sistema ativo, tipo e contrato, schema/versão, escopo e revogação antes de efeitos persistentes, com revalidação transacional quando necessária. Preservar ATIVA/ENCERRADA, replay, namespace de idempotência, concorrência, DC-ID-01, D4, linkage, política D e rotas GESTOR. Status, replay e resultado devem restringir metadados ao próprio recurso, com resposta indistinguível de inexistência para entrega alheia.

**Aceite pendente.** Demonstrar AA01 e CRA1 do ZIP do Apoio a Bronze, Processor, Silver e Gold/Serving, incluindo replay, status, resultado e isolamento. Exercitar cruzamentos entre recursos, naturezas e Gestores, sistema inativo ou alheio, escopo ausente, tipo ou contrato desativado e credencial revogada. Conferir ausência de efeitos indevidos e preservar testes de concorrência. Somente o ensaio sintético DEV isolado pode enviar. Manter enviar=false na configuração versionada, HML e PROD, sem credencial master no Apoio nem chave no navegador.

## Procedência dos testes de isolamento da #1981

**DECIDIDO pelo PO em 01/12/2026.** Para exercitar Jornada.Api e Resultado.Api com credenciais distintas da SMADS, a matriz arquitetural admite a referência direta de `Jornada.Integration.Tests` a `Jornada.Resultado.Api`, seguindo o precedente de inventário do host real nos testes da #1920. A alteração do lockfile acrescenta uma entrada de tipo `Project`; os pacotes externos e as referências de produção mantêm o grafo anterior.

**Verificação local.** O bootstrap do SDK fixado verificou os 24 locks e executou o restore bloqueado. O SHA-256 candidato de `tests/Jornada.Integration.Tests/packages.lock.json` é `f0f8006f583732582ddd8f97ef9abc69e3def86ea6fe2c5219744f80853d00aa`, e o digest combinado é `53a2ca4f17a11efd6de9b92088e952657fb3057430681890ae7b38c60e3e73e0`. O atestado histórico v4.05 conserva seus digests originais. O gate arquitetural conferiu os 25 projetos. A comprovação física dos casos AR01, CRA1 e SB02 exige o recibo dos testes HTTP/SQL em banco descartável.

## Recuperação da master após a #1981 e admissão da tentativa integral

**MEDIDO em 01/12.** Na master `6bcbbee7b`, o recibo 15553006042 da execução 46770914795/1 registrou dez etapas obrigatórias aprovadas e 15 dos 16 requisitos atendidos. O HTTP/SQL 1k e o FULL V9 comprovaram 1.769 pessoas em Gold/Serving, 11 fatos atribuídos e cinco sem atribuição, oito entregas no Monitor e 1.957 origens. Os dois FULLs tiveram 2.034 elegíveis e zero diferenças. O Apoio entregou AA01 e CRA1 até Serving, com dois replays idênticos, dois status, dois resultados autorizados e quatro negativas por escopo. A coorte HTTP 10k faltou nessa tentativa. Os dois campos de PASS do recibo são falsos. O marco histórico do núcleo conserva sua evidência original.

**DECIDIDO pelo PO em 01/12.** A master teve 179 aprovações, três falhas e zero skips no integration-sql. A recuperação tem prioridade. Antes do squash corretivo, conferir o TRX completo da candidata no SHA exato, inclusive os três resultados da classe de propriedade, e os demais gates aplicáveis. O despacho na branch usa `scale_profile=smoke` e `rc_evidence_preflight=false`. Após o pós-merge aprovado e o TRX verificado, pré-registrar e despachar o integral com `http_cohort_10k=true`. O agregador exige as provas no mesmo SHA, execução e tentativa. Permanecem fixos o corpus da seed 355, as três árvores da coorte e os critérios estatísticos. Após o aceite integral, a ordem é recall conforme pré-registro, INCREMENTAL V9 com paridade e viabilidade operacional em escala.

A regressão cobre as seis direções entre AR01, CRA1 e SB02 da SMADS, os efeitos no SQL e na Bronze e a auditoria por correlação. O catálogo do teste utiliza códigos alfanuméricos. Em SQL descartável, a expressão da constraint aceitou `M1A9` e rejeitou `M1_A9` e `M1-A9`; a divergência com a API segue na #1982. Para HML e produção, aplicam-se os requisitos de instalação, configuração e integridade dos contratos em [API.md](API.md).

**VALIDADO localmente.** Os três casos passaram em SQL Server 2022 CU26 descartável com o SDK 10.0.113, sem skips. O cliente recebeu os binários Release e os arquivos de contrato distribuídos junto aos testes, em checkout limpo de `obj`. Os SHA-256 de Pessoa e Registro conferiram com o seed. Os três pacotes da SMADS usaram Pessoa SMADS, sistema ASSISTENCIA e registros com códigos de origem distintos. Nas seis direções, os ZIPs recusados tinham hashes físicos inéditos. As contagens de entregas, lotes, aliases e referências Bronze e o inventário de arquivos permaneceram iguais. As negativas persistiram em `controle.api_evento` com correlação, credencial, método e status esperados. O TRX local tem SHA-256 `a18132913b598be859d1b95fb4798c69f955f7c72c525b6a4225b12cad5badfd`. A aprovação da candidata e a da master exigem os respectivos TRX da CI.
