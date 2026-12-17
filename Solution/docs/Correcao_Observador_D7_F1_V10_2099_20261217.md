# Integração do observador D7 no F1/V10 — 17/12/2026

## Autoridade e precedência

DECIDIDO pelo PO, continuidade17/12: a causa50057629311 está demonstrada; corrigir o observador existente na sonda F1/V10,com recibos por origem,cobertura completa,ausência de duplicidade e contraprova da recusa sem observador. PR,gates,squash protegido,pós-merge e novo pré-registro antecedem uma tentativaF1 nas condições17/12(previsão60min,reserva máxima7200sA,job120min). PASS completo vale como aceiteF1. ComPASS,seguirV10no mesmoSHA,com previsão/pré-registro próprios,sem consulta redundante; P1 permanece contraste histórico diagnóstico,todos os demais gates preservados.

Falha técnica demonstrada permite correção/testes/gates/novo pré-registro,até no máximo duas novas tentativas. Guarda reservada,divergência de equivalência ou falha sem causa demonstrada:parar e relatar. Supera somente a proposta de nova autorização genérica no fechamento anterior. Sem ampliar timeout,parâmetro,política ou escala. TESTlacrado,#38/filhoD3/configuração e ambientes protegidos preservados.

## Causa e implementação instrumental

Run50057629311: primeiro frame scorer170 corresponde à guardaSTOCK2097_D7_DIAGNOSTIC_REQUIRED; a sonda não instalava OriginEvidenceDiagnosticObserver. O runtime manteve corretamente sua recusa. A causa histórica50010430830 não é reclassificada.

IMPLEMENTADO na sonda compartilhada IncrementalRankProbe: instalar o observador somente comGrant.Stock2097=true; receber os recibos produzidos pelo diagnóstico canônico,por observação de origem,sem refazer scoring. Coletor recusa duplicidade,run divergente e IDs inválidos. No callback do universo congelado,conferir igualdade exata do conjunto de IDs e conservar recibos privados,ordenados,comrun/entrega/corte. Arquivo exclusivo impede sobrescrita. Antes de certificar o pacote,o adaptador confere entrega,corte,contagem,unicidade e o run SQL efetivamentePUBLICADO com a mesma contagemavaliados. Relatório público contém somente cobertura confirmada e quantidade,nunca IDs ou dados individuais.

F1 eV10 passam explicitamente a pasta privada de cada cadeia; controles adicionaisAA01/CRA1/fato dirigido usam a mesma pasta do drain. Caminho desabilitado retorna antes da leitura adicional. Nenhuma alteração emSolution/src,SQL,grant,consumo de autorização,decisão,modelo,parâmetros ou publicação. O callback não cria nem altera vínculos. Falta de observador continua recusada pelo scorer real.

## Validação e limites

MEDIDO localmente,sem#38/SQL/campanha: três controles C# aprovados(cobertura/escrita exclusiva,duplicidade/ausência/extra/run divergente,guarda real sem observador),15controles Python do perfil e130incrementais offline aprovados. Sonda compilada no modoIncrementalRankProbe. Preparações locais tiveram erros de overloadsNUnit e namespace que iniciava fixtureSQL; corrigidos sem remover assert/controle/guarda,provas finais separadas de suas falhas. Sem custoA/P5; engenhariaB contabilizada pelos jobs efetivos.

Gates/campanhas ainda pendentes,não declarar novo aceite. Antes de despachar: verificar master protegida,Source d6c384d6382f0642d87475c54ef0380cb689f25a,guardaBash integral/flags e passos noSHAintegrado,ausência de duplicidade e previsão/saldo atualizados. A conhecido143434s,B356265s antes deste ciclo; não reiniciar contadores. V10somente apósF1aprovado no mesmoSHA e admissão própria. Registrar resultados/artefatos autenticados e débitos na#2099/#1851.

### Correção de classificação da fixture

CI candidata6cbe1ca95: deterministic-build reproduziu a regra canônica de que toda fixture do projetoIntegration declara Integration ou ExternalRealData. A fixture nova estavaUnit. Corrigida paraIntegration,pois testa a fronteira real scorer/sonda; nenhuma asserção ou teste excluído. Permanece sem dependênciaSQL e fora do namespace que iniciaSQL. Reexecutar gate local e CI no novoHEAD antes do merge. Falha não é campanha nem consumoA/P5.

Validação da correção de classificação: filtro canônico exato `TestCategory!=Integration&TestCategory!=SQLSmoke`,2595/2595 aprovados,zero skips,21s,local sem rebuild/SQL. O filtro Unit anterior(2079pass/1skip)era mais estreito e não substitui essa prova. Assertivas e critério de fronteira preservados; novoHEAD exigirá gates próprios.
