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
