# M1 — pertencimento conectado a status e replay de Entrega

**Data:** 28/11/2026. **Autoridade de continuidade:** PO, “Continue a frente M1a, M1b e M1c, era a frente do caminho crítico”. Incremento técnico da #1194 na mesma PR #1948, sem nova política ou aceite dos marcos. Preserva o recorte AA01 v1/CRA1 v1 e o registro decisório/índices da #1946. Base master `250aedc5f71aec2fd54f7af80b404450d800ce08`, base de implementação `406aa4380b637f49172836797c790d1014009e52`. GOV-DOC-01.

## Evidência anterior conferida

A run [46167139583/1](https://github.com/lucianox777/Jornada/actions/runs/46167139583), no SHA 406aa4380, concluiu SUCCESS. O artefato [15272037926](https://github.com/lucianox777/Jornada/actions/runs/46167139583/artifacts/15272037926) teve SHA-256 dos bytes `4c08d048c3208c8dd2f4528339b694ed593c82e82dad92e915c11d174bd9f040` e CRC conferidos. Summary, contadores TRX e 2.461 resultados concordam: 2.461 Passed, zero falhas e zero skips. Foram identificados os 30 resultados de `IngestionDeliveryOwnershipTests`, todos Passed. Isso valida o componente isolado naquele SHA, não os call sites deste incremento.

As divergências date_only/missing_offset CRA1 medidas no incremento anterior permanecem explícitas em [Confronto runtime](M1_Confronto_Runtime_AA01_CRA1_20261128.md). Não foram corrigidas nem ocultadas por esta alteração.

## Alteração funcional delimitada

`SqlApiServices.cs` foi recuperado integralmente e conferido pelo blob Git `64feee826e8fd92aba8149abfae29c4a5493ef24` (47.247 bytes). `IngestionApi.cs` foi conferido pelo blob `5c9d24c0092a2b71b2ca0a418826d0a576557e10`. Não se aplicou a mudança sobre trechos incompletos.

O serviço passa a aplicar `IngestionDeliveryOwnership` à Entrega persistida antes de devolver status, ler o erro de Lote ou retornar o recibo de idempotência. As projeções SQL acrescentam Gestor, natureza e Tipo; o LEFT JOIN de Tipo também exige coerência com Gestor e natureza armazenados. O domínio Gestor/idempotency_key, locks UPDLOCK/HOLDLOCK, transação Serializable, coordenação Shared/Exclusive Bronze/GC, validação de catálogo e leitura separada Entrega→Lote foram preservados. Não alterados os demais serviços do mesmo arquivo.

No status, a falta de pertencimento retorna null e a borda existente conserva a resposta NotFound sem metadados. No replay, a verificação precede também a comparação de hash/bytes; a exceção específica é mapeada a Forbid sem recibo ou detalhes da Entrega alheia. O ramo GESTOR conserva a fronteira SQL existente. Nenhuma permissão Tipo foi aberta.

A Bronze continua armazenada antes da resolução SQL, como no fluxo anterior. Não declarar ausência de objetos órfãos em toda negativa: este incremento protege divulgação e estado SQL, não redesenha a coordenação de armazenamento ou o recebimento inteiro.

## Testes acrescentados e alcance

Seis testes `IngestionDeliveryDisclosureHttpTests` utilizam a rota e as políticas reais em TestServer, com verificador de credencial e serviço de negócio sintéticos, sem SQL. Para AA01 e CRA1 há controle GESTOR aceito, negativa produzida pelo serviço e recusa de credencial Tipo pelas permissões ainda fechadas. Conferem número de chamadas, limpeza do staging e ausência de recibo/Location na negativa. O uso de `UseEnvironment("Production")` reproduz a configuração do harness HTTP já existente; não é implantação nem acesso à Produção.

Dois casos `IngestionDeliveryOwnershipSqlTests`, no projeto de integração existente, exercitam diretamente o serviço SQL com os dois fixtures atuais: criação controlada, status próprio, replay de mesmo ID, negativa por natureza/código/conjunto autorizado, conflito de payload para o proprietário, prioridade da negativa para não proprietário e cardinalidade das referências SQL. Contextos sintéticos de serviço não demonstram autenticação real. Não criam novos contratos factuais nem iniciam Processor/Runner. A guarda recusa JornadaLocal e exige a conexão de integração em banco Test/E2E/codex descartável; ausência de conexão é NÃO EXECUTADO, não PASS. Reutilizam schema/seed canônicos somente nesse ambiente e limpam a Entrega nova identificada por chave exclusiva do teste.

A regressão física de concorrência `IngestionStatusConcurrencyTests` permanece existente e obrigatória para o aceite SQL; não foi reexecutada no chat. CI unitária não executa automaticamente os dois casos SQL só porque a solução compilou.

## Estado e pendências

Código e testes preparados para validação no SHA deste incremento; nenhuma execução nova .NET/HTTP/SQL comprovada por este registro. A evidência dos 2.461 testes pertence exclusivamente ao SHA anterior. Inventário dirigido da base de implementação: required-fast e smoke concluídos SUCCESS, sem run ativa nesse SHA; não constitui inventário global.

Continuam pendentes a medição dos novos testes, a regressão SQL/concorrência, autorização completa do recebimento e catálogo por credencial, Resultado.Api (#1853), cliente Apoio/ZIP (#1855), provas até Gold de fatos/Serving, integração protegida e pós-merge. `AllowType=false`, `enviar=false`, GESTOR, schemas, V9, modelo congelado, dependências e workflows preservados. Não alterar #1940, não executar suíte geral que calibre/ative/publique no ambiente do PO. Nenhum API_INTEGRACAO_DEV_PASS, E2E PASS, HML/PROD ou ativação.

A #1946 preserva os índices decisórios, sem mudança de vigência. Este relatório registra execução da decisão existente, não cria nova decisão. PR #1948 e #1194 devem apontar este documento; documentação em branch não equivale a integração na master.

## Primeira execução dos hooks e correção causal do harness HTTP

**Histórico preservado.** A run [46169719254/1](https://github.com/lucianox777/Jornada/actions/runs/46169719254), vinculada ao HEAD `f2aaefe7c7549fca76ee20263f01e44d4df0e17e`, compilou a solução inteira com zero erros/avisos, incluindo o projeto de integração. O checkout da CI foi o merge sintético `b70ada39c5cd03b66d9551d1571f1a3f8881fcba`, com a master-base acima. A suíte terminou com **2.467 casos: 2.463 Passed, quatro Failed e zero skips**. O artefato [15273705423](https://github.com/lucianox777/Jornada/actions/runs/46169719254/artifacts/15273705423) foi baixado; SHA-256 `d2efb7d68933b882cdb0ea7cda038810c0f079cc3f02ef2c6f3027380483a523`, CRC e resultados individuais TRX conferidos. A ausência de summary terminal nessa tentativa decorre da parada no comando dotnet test; não há PASS inferido.

**Causa demonstrada da falha HTTP:** os quatro casos GESTOR receberam 400 com mensagem de Content-Disposition obrigatório e zero chamadas ao serviço. O teste tentava inserir esse cabeçalho de conteúdo em `request.Headers.TryAddWithoutValidation`, sem conferir o retorno. A correção usa `request.Content.Headers.ContentDisposition`, com asserção explícita do filename. A API continua rejeitando cabeçalho ausente; preservados os seis cenários, status esperados, contagem de chamadas, proteção de recibo e limpeza do staging. Os dois negativos Tipo que passaram na borda não provam os quatro caminhos que falharam.

**Isolamento do teste:** os logs também registraram tentativa do heartbeat de `IngestionStagingCleanupWorker` de abrir LocalDB no Linux, inadequada para este TestServer sem SQL. Somente a inscrição desse hosted service é retirada em ConfigureTestServices, exigindo exatamente uma inscrição do tipo esperado. Nenhuma alteração de Program, worker produtivo, configuração de exceção do host ou política de autorização. A limpeza por requisição continua real e verificada. Não foi demonstrado acesso a banco operacional.

A correção modifica apenas o harness e este relato. Os hooks de produto, os dois testes SQL e a configuração `AllowType=false` não mudam. A nova CI deve comprovar o resultado no novo SHA; o build anterior não substitui essa prova. Os testes SQL e concorrenciais continuam sem execução comprovada. O smoke da mesma tentativa concluiu SUCCESS antes do novo push; nenhum workflow foi cancelado ou reexecutado às cegas.

## Retomada autorizada em 30/11/2026

**DECIDIDO PELO EXECUTOR POR DELEGAÇÃO.** Retomar a mesma #1948, conforme o item 2.3 do [mandato §4.2](Decisao_GOV_V9_Mandato_4_2_Autonomia_20261130.md) e a ordem do [inventário DEV](Relatorio_V9_Ensaio_10k_20261125.md#inventário-de-execução-42-após-a-1951). A restrição temporária de 28/11 foi superada pelo item 8.1 após o encerramento da Fase A. Integrar o incremento de pertencimento, status, replay e validação anterior à Bronze. A #1194 continua responsável pelo recebimento completo por Tipo, pelo cliente de Apoio e pelas provas de ponta a ponta.

**IMPLEMENTADO e MEDIDO na candidata.** A CI do HEAD `8679e3290` registrou CS0618 na compilação. A execução local confirmou a falha. A adoção de `Func<Task>` no teste do NUnit preservou as asserções. No HEAD `0491579696c3597f7ba84476446bf19ef60b8fc5`, passaram 115 testes locais dirigidos. Duas verificações de pertencimento e três de concorrência passaram em SQL Server descartável com rede interna, recursos próprios e dados sintéticos. Os dez checks visíveis nesse HEAD passaram. As execuções incluem required-fast 46437132119, smoke 46437132699, cluster 46437119138 e Apoio 46437118546.

A atualização da base para `91b132ffd` incorpora a leitura autorizada por nome da #1953. O atendimento pelo Apoio permanece desabilitado. O aceite deste incremento requer checks do novo HEAD e validação pós-squash. Os casos CRA1 com data sem deslocamento mantêm seu resultado histórico.
