# F1 #2099 — isolamento do modo nos autotestes offline,17/12/2026

**Autoridade:** [mandato do PO de16/12](Decisao_Adocao_DEV_Cpf_2099_E2E_20261216.md), correção/repetição técnica após diagnóstico. **Classe:** instrumento de preparo, sem mudança de runtime, política ou critério. **Estado:** correção local comprovada, integração e nova admissão pendentes.

## Resultado preservado

Run49999407786/1, SHA5765ce10936cb17d8b2b6fca7c128c694e47e005, job154121785241,07:17:51–07:23:13UTC17/12,322s,FAIL. Artefato17090771700 conferido diretamente por API/run/attempt/SHA e ZIPsha25610c15ef184cd60bc905c36b1217050fd701e483182da0180c6afa5227667efb2. [Recibo original](evidence/V9_Gold_Cpf_2099/f1-49999407786-failed.json): HTTP, contratos, Apoio, rotas nos dois hosts, isolamento, custódia e ambas limpezasSUCCESS; functional1kPassed=false, integralAcceptanceEvaluated=false, repetição não iniciada. O agregado cadastral confirma1000bases/1957versões e paridade integral da ponte auxiliar. Essa fase inicial usa o modelo original e não certifica o perfil adotado nas bases incrementais ainda não executadas.

Falha na etapa denominada “Compilar o runtime”, mas **antes da compilação**, no comando de autotestes Python.121testes,1falha/10erros. JORNADA_E2E_ACCEPTED_2099=true da campanha foi herdado por fixtures históricas: consolidação passou a exigir o pin filhoD3 e comparadores procuraram recibos accepted-profile inexistentes nesses testes. As recusas SCIENTIFIC_PINS/PROFILE_REQUIRED permaneceram corretas para o modo indevidamente herdado. Não há evidência de falha científica, SQL, identidade ou compilador.

## Contraprova e correção mínima

[Evidência sanitizada](evidence/V9_Gold_Cpf_2099/f1-offline-scope-reproduction.json). Localmente, sem SQL/#38, ativar o flag reproduziu11resultados adversos em121testes (6falhas/5erros; distribuição diferente do job por contexto ambiental, sem alegar igualdade de mensagens). Nova regressão executa o script de build real com dublês de comandos em diretório temporário:3casos,2falhas antes da correção. Confirma a fuga do modo ao processo unitário e mantém uma contraprova de falha da guarda antes dos testes/builds.

Correção só na invocação dos autotestes: env -u remove JORNADA_E2E_ACCEPTED_2099 e JORNADA_ACCEPTED_2099_CHAIN_ACTIVE **apenas do subprocesso unittest**. A shell da campanha, verificação de runtime anterior e ambos os builds seguintes conservam seus valores originais. A descoberta usa o mesmo padrão e todos os testes; as fixtures passam a declarar seu próprio modo. Os novos testes que exercitam explicitamente o perfil selecionado continuam podendo ativá-lo no próprio contexto.

Depois:124/124, sem erro/falha. Regressão comprova modo selecionado preservado na admissão/builds, flags ausentes somente no processo offline, caminho histórico preservado, e falha37 da guarda interrompendo antes de qualquer teste/build. Dublês são exclusivos da fixture temporária de testes, sem leitura de modelo/custódia e sem novo bypass ou opção no instrumento operacional. Guarda/pins, compilação, execução física, corpus, limiares, parâmetros e verificadores não foram alterados. Solution/src/sondasC#/modelo#38/filhoD3/configuração permanecem iguais.

## Governança, custo e continuidade

Débito integral322sA; A conhecido142818s(39h40m18), incluindo808s das três tentativasF1. Liberar somente6878s não consumidos da provisão7200. B hospedado conhecido316781s antes dos próximos gates; reprodução local e regressões em engenhariaB, sem nova campanha. Nenhum contador reiniciado; inventário parcial/deduplicado conforme D6. Sem recursosSQL locais criados nesta correção.

As evidências válidas anteriores são reutilizadas: correção da origem auxiliar e ponteIBGE comprovadas; cadeiaHTTP/SQL inicial do próprio job aprovada. O aceite final ainda exige os dois bancos do perfil adotado, extras factuais, reprodutibilidade e V10 noSHAadmitido. A repetição do workflow completo, após testes, squash protegido, pós-merge/Diagnostics/gates e novo pré-registro, preserva essa atribuição porSHA e não substitui provas por status de execuções distintas. Não há repetição apenas para obter logs.

V10 não despachado; gabarito/regras adotadas e P1 diagnóstico, demaisgates preservados. #2099/#1851 abertas até F1+V10; #1931 e escalas70k/100k suspensas. TEST lacrado, chavesOFF, sem20k/ativação; JornadaLocal/NAS/IBGE intocados. Paradas de resolução/FDR/âncora/Best/equivalência ou regra não autorizada permanecem.
