# F1 #2099 — drain sem causa individual preservada,17/12/2026

**Autoridade:** [mandato do PO de16/12](Decisao_Adocao_DEV_Cpf_2099_E2E_20261216.md), que exige diagnóstico/correção técnica antes de repetição e preserva as paradas de identidade. **Estado:** F1/V10 bloqueados para novo despacho; preparação diagnóstica de engenharia, sem alteração de runtime ou nova campanha. Não conceder aceite nem presumir classificação instrumental.

## Evidência autenticada

Run50010430830/1, SHAaa3fbec9f83c6cedfa36539d4c10bcc1235de63d, job154158453076,08:28:45–08:33:30UTC17/12,285s,FAIL. Artefato17096281143 conferido pela API/origem/run/attempt/SHA; ZIPsha25659d691a5ffa8e09b8256fd47205ad225ca7297d900158e90f16417217100de7b. [Recibo original](evidence/V9_Gold_Cpf_2099/f1-50010430830-failed.json), [reconciliação](evidence/V9_Gold_Cpf_2099/f1-drain-failure-reconciliation.json).

Custódia, cadeiaHTTP/SQL inicial, Apoio, rotas, isolamento e compilação passaram. As correções anteriores continuam no próprio escopo comprovado. A primeira base chegou ao callback de publicação do primeiro pacote e o processo de drenagem retornou não zero; exportado somente INCREMENTAL_DRAIN_FAILED. Não há recibo de corte aprovado ou base completa, e a segunda base não iniciou. functional1kPassed=false; integralAcceptanceEvaluated=false; V10 não despachado. SQL/volumes da tentativa e cópia privada foram descartados pelos cleanups aprovados.

O processo redirecionou stdout/stderr a round-1/drain-1.log na área privada. O assert Python conservou a reprovação, mas o conteúdo foi eliminado sem diagnóstico agregado do Runner. A API publicou somente o recibo global; não há outro artefato desse corte. Não foram preservados retorno nativo, tipo, guarda, númeroSQL ou linha da causa. Não é possível distinguir agora instrumento, infraestrutura, divergência funcional, guarda de resolução ou integridade. Não inferir rollback, ausência de efeitos parciais ou ausência de acionamento de guarda a partir do descarte da base. Isolamento externo/limpezas aprovados não explicam o erro interno.

## Preparação diagnóstica autorizada em engenharia

Defeito instrumental comprovado: a informação necessária à classificação se perdeu na fronteira de erro. Contraprova executa isoladamente o bloco do commit histórico aa3fbec9f com processo simulado não zero: mesma recusa, nenhum agregado. A correção lê o log privado **antes do descarte**, exclusivamente após erro, mantém a recusa original e exporta somente metadados ligados a SHA/run/attempt/perfil/base/ordem/corte, retorno nativo, tipos de exceção fixos, cabeçalhosSQL numéricos e frames por nome público de fonte/linha. Códigos só são aceitos se forem literais dos arquivos C# versionados; nomes, atributos, UUIDs, grants, mensagens, comandos, conexões e caminhos privados não são publicados.

Os agregados F1/V10 podem incorporar esse diagnóstico validado. A falha continua falha, inclusive se o diagnóstico não puder ser escrito; o parser não determina sozinho a causa nem converte números51835/51957 em erro instrumental. Nenhuma guarda, critério, dado, parâmetro, autorização ou retorno do Runner foi alterado. Source, sondasC#, #38/filhoD3/configuração e política permanecem iguais. Nenhum novo acesso ao #38, SQL ou campanha foi necessário para desenvolver os controles.

Seis testes específicos e130incrementais offline passaram. Exercitam o bloco real do caller com processo não zero e demonstram agregado antes da mesma recusa, censura de dados privados, vínculo/tipos/campos fechados, códigos de identidade preservados sem interpretação, caminho desabilitado intacto e recusa de sobrescrita. Os números/guardas das fixtures são **sintéticos**, não evidência da causa desta run. Reutilizar as demais provas válidas, sem novo ensaio físico local.

## Custo, impedimento e proposta ao PO

Débito integral285sA; A conhecido143103s(39h45m03),1093s das quatro tentativasF1 já incluídos. Liberar somente6915s não consumidos da provisão7200. B hospedado conhecido330336s antes dos gates desta preparação; atualizar pelo inventário parcial/deduplicado antes do relatório final, sem reiniciar contadores. Escalas e outras frentes permanecem suspensas.

**Condição de avanço vigente:** repetição somente por falha técnica diagnosticada e corrigida. A captura corrigida não demonstra a causa do drain histórico nem corrige uma eventual guarda de identidade. Portanto nenhum novo F1 ou V10 será despachado automaticamente apenas para obter logs.

**Proposta concreta, dependente de decisão específica:** após testes, integração protegida e pós-gates da instrumentação, autorizar uma única tentativa F1 com finalidade diagnóstica explícita e mesmos parâmetros/corpus/modelo/perfil/guardas. Previsão anterior60min com25% e reserva máxima7200sA/job120min, sem elevar timeout; atualizar o saldo noSHAprotegido antes de qualquer despacho. Se ocorrer guarda reservada, parar; se houver defeito técnico, apresentar causa e contraprova antes de propor repetição. Se o PO permitir aproveitamento de eventual PASS completo, aplicam-se todos os critérios originais; isso não é concedido por esta proposta. V10 continua condicionado ao F1 e à previsão/admissão vigentes. Não criar modo de contorno, reduzir cobertura ou alegar que a causa foi resolvida.

TEST lacrado, chavesOFF, nenhuma ativação/HML/PROD/20k/escala; JornadaLocal/NAS/IBGE preservados. #2099/#1851 permanecem abertas; #1931 continua com escala suspensa e limitações históricas. Registrar a decisão do PO antes de qualquer execução que exceda a condição atual de repetição.

## Decisão superveniente do PO — 17/12: tentativa F1 autorizada

**DECIDIDO, antes do despacho:** o PO autoriza uma tentativa F1 no SHA protegido `f10cd90e9b1d2c8a7b879a50695c5e1020bbe326`, com os mesmos corpus, perfil, modelo e guardas. Previsão60min, reserva máxima7200sA, job120min, sem elevar timeout. Supera exclusivamente a necessidade de decisão específica acima; não afirma causa histórica resolvida.

Se todos os critérios F1 forem satisfeitos, o resultado vale como aceite F1 do perfil adotado; a finalidade diagnóstica não o desqualifica. Se falhar, preservar diagnóstico sanitizado e não repetir até causa demonstrada/corrigida, gates e novo pré-registro. Guarda reservada exige parada e relatório. V10 somente após F1 aprovado e admissão própria. TEST permanece lacrado; nenhuma nova escala ou alteração de modelo/política autorizada.

Admissão: A conhecido143103s, B345040s; reserva7200sA sem débito antecipado. Contexto aritmético histórico48h:29697s antes da reserva,22497s após provisão; não reiniciar contadores. O custo real será debitado integralmente e somente o saldo não consumido será liberado. Documentação em branch própria não altera o SHA da campanha expressamente fixado pelo PO.


### Resultado da tentativa autorizada — 50057629311/1

**MEDIDO:** FAIL, SHA f10cd90e9b1d2c8a7b879a50695c5e1020bbe326, job154319867037,12:54:42–13:00:13UTC,331sA. Artefato17119530235,origem/run/attempt/SHA conferidos,ZIPsha256 fa1b727f88cc6d1785b42eab24c341f56643fafd23e371a637dea0f911be0bd8. [Recibo original](evidence/V9_Gold_Cpf_2099/f1-50057629311-failed.json): functional1kPassed=false,integralAcceptanceEvaluated=false. HTTP/Apoio/compilação/custódia/isolamento/limpezaSUCCESS; nenhuma base ou corte completo aceito; V10 não iniciado.

Diagnóstico sanitizado: primeiro drain,base1/corte1,InvalidOperationException,nativeExit=-6,timedOut=false,sem númeroSQL. Primeiro frame V9ControlledDevCohortScorer.cs:170 no código exato admitido; essa linha lança STOCK2097_D7_DIAGNOSTIC_REQUIRED quando Grant.Stock2097=true e OriginEvidenceDiagnosticObserver=null. O código é identificado pela linha versionada: publicGuardCodes veio vazio,portanto não alegar captura literal da mensagem. Inspeção do IncrementalRankProbe confirma ausência de instalação desse observador; ThresholdEngineeringCut já o instala no caminho Stock2097. Classificação: lacuna instrumental de integração do perfil,detectada por guarda obrigatória D7,não evidência de defeito no modelo. O diagnóstico não demonstra a causa da run histórica anterior,que permanece indeterminada.

Proposta técnica delimitada: instalar na sonda o observador D7 existente,conservar recibos por origem e verificar cobertura/duplicidade antes de admitir nova tentativa; cobrir presença/ausência e guarda preservada,sem callback vazio ou eliminação do controle. Não implementado nesta rodada,não concedido aceite e nenhum retry. Não há prova de rollback/ausência de efeitos parciais apenas pelo descarte. Guardas/modelo/TEST preservados.

Débito331sA; A conhecido143434s(39h50min34),liberar6869s não consumidos da reserva7200. B documental/CI a reconciliar no checkpoint. Próximo despacho somente após correção demonstrada,gates e novo pré-registro; V10 continua condicionado a F1 aprovado e admissão própria.
