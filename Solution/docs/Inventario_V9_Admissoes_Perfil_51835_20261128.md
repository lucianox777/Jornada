# Inventário V9 — admissões do perfil `diagnostic51835-10k`

Data: 28/11/2026. Status: **INVENTARIADO, TESTADO E EXERCITADO; tentativa física consumida na run 46197027514**. Este documento registra a busca exigida pelo PO depois da censura da run 46186440240. Não autoriza outro perfil, seed, volume, rerun, disparo manual ou execução 100k.

## Escopo da busca

Foram pesquisados `.github/workflows`, `Solution/scripts`, `Solution/src`, `Solution/database` e `Solution/tests` por `optimized10k`, `diagnostic51835-10k`, equivalentes de perfil/volume, `full_sql_probe`, `JORNADA_V9_PHASE4_SCALE` e `10000`. Ocorrências de documentação, dados numéricos não relacionados e workflows científicos/100k alheios à Fase A foram excluídos do conjunto de admissões. Os dois SQL do probe foram lidos integralmente: não admitem perfil; recebem apenas `ProbeFile` depois da validação fechada no shell.

## Admissões efetivas e fronteira

| Ordem | Arquivo/ponto | Condição efetiva para o diagnóstico | Classe e verificação |
|---:|---|---|---|
| 1 | `.github/workflows/jornada-v9-phase4-scale.yml`, job `diagnostic-51835-once` | PR #1940, evento `synchronize`, `before` exato, `run_attempt=1`, gates anteriores concluídos; env fixa `diagnostic51835-10k`, 10.000, seed 85229684, clean | Pré-Runner. Assertiva versionada confere evento, `before`, tentativa, perfil e seed. |
| 2 | mesmo workflow, âncora `six_admission` e checkout/bind | repositório, ator, autor e SHA da PR controlados pelo owner; checkout no SHA exato e raiz privada nova | Pré-Runner, comum ao FULL 10k e ao diagnóstico; não foi ampliada. |
| 3 | `Solution/scripts/v9-phase4-scale.py`, `PROFILES`/`profile()` | tuple exata `diagnostic51835-10k → (10000, 85229684, clean)` mais Actions, repositório, PR, DEV, diagnóstico e volume exato | Pré-Runner. Positivo executado; perfis e volumes divergentes continuam negativos. |
| 4 | `Solution/scripts/v9-e2e-1k-http.py`, `ingest()` | para 10.000, somente `optimized10k` ou `diagnostic51835-10k`, com Actions/repo/PR/DEV/diagnóstico/volume | Pré-Runner. Correção `259dd7bef`; positivo para no primeiro acesso ao fixture, antes de HTTP/SQL, e negativos não acessam fixture. |
| 5 | `Solution/scripts/v9-phase4-scale-execute.sh`, `run_full()` + `full_sql_probe Start` | família `diagnostic*`/`optimized*`, seguida da allowlist fechada `Start:diagnostic51835-10k` | Pré-Runner. Correção `89b4e59e1`; teste integrado usa a função real com SQL simulado, chega à chamada `run_cli full` e encerra com sentinela antes de iniciar `dotnet`. |
| 6 | `Solution/src/Jornada.Linkage.Runner/V9DevE2EFullCommand.cs`, `DiagnosticPopulation`/`ScaleAdmitted`/`RunAsync` | tuple exata perfil/10.000 e Actions/repo/PR/matriz/diagnóstico, além das guardas DEV, tentativa, configuração e banco descartável já existentes | Fronteira/entrada do Runner. Dez testes unitários exercitam o positivo sem `RunAsync` e nove alterações negativas. O marcador sanitizado `V9_E2E_RUNNER_FULL_ENTRY` é emitido somente após a admissão inicial de `RunAsync`; não é gate nem altera resultado. |
| 7 | `Solution/scripts/v9-phase4-scale-execute.sh`, `full_sql_probe Finish` | allowlist fechada `Finish:diagnostic51835-10k` | Pós-Runner. Teste dirigido exercita `Start` e `Finish` reais com executor SQL simulado e rejeita `diagnostic10k`, `comparable`, `challenge`, `diagnostic51835-4k` e operação desconhecida. |
| 8 | `Solution/scripts/v9-phase4-scale.py`, `diagnostic_receipt()` | o perfil exato participa de FDR, rastreio de qualidade e classificação das fusões somente depois de recibos físicos completos | Pós-Runner; validação/medição, não entrada no Runner. Mantida sem mudança. |
| 9 | `Solution/scripts/v9-51835-diagnostic.py` | recibo existente ou FULL completo precisa declarar perfil, população e seed exatos; falha incompleta permanece `NOT_PROVEN` | Pós-Runner/finalização. Negativos novos rejeitam perfil, população ou seed divergentes. |
| 10 | `Solution/src/Jornada.Linkage.Runner/V9DevE2EFullCommand.cs`, captura de falha | decisão diagnóstica, perfil/volume/seed, Actions/repo/PR e raiz privada | Pós-entrada do Runner. Preserva timeout SQL de 120 s e saída agregada sanitizada; nenhuma alteração de allowlist. |

Não foi encontrada admissão adicional em SQL. `20261126_V9_Full_Sql_Probe_Start.sql` e `..._Finish.sql` são agnósticos a perfil; o único seletor é a allowlist de `full_sql_probe`. Ocorrências de `optimized10k` no confirmador de contadores, no artefato de recursos e nos seis braços pertencem a consumidores/jobs distintos e não admitem `diagnostic51835-10k`.

## Resultado e alteração delimitada

As duas falhas demonstradas na sequência histórica foram allowlists incompletas: HTTP na run 46181061241, corrigida por `259dd7bef`, e probe SQL Start/Finish na run 46186440240, corrigida por `89b4e59e1`. O inventário não encontrou terceira allowlist faltante. Nenhum teto, critério, modelo, política, seed, timeout, comparador, procedimento SQL ou proteção foi alterado.

Validação local antes da publicação autorizada: 65 testes Python relevantes PASS; 10 testes .NET da admissão interna PASS; `bash -n` PASS; `git diff --check` PASS. O teste integrado não gera fixture, não chama HTTP/SQL real e não inicia FULL 10k.

## Autorização consumível

A tentativa ficou vinculada a um único evento `synchronize` da PR #1940 cujo `github.event.before` era `89b4e59e1ab022cf05b8c310085bdcd753534a95`, SHA remoto imediatamente anterior ao push autorizado, e `run_attempt=1`. Rerun, disparo manual ou push posterior não renovam a autorização. A ocorrência pública do marcador `V9_E2E_RUNNER_FULL_ENTRY` prova que o Runner entrou; sua ausência, combinada com um ponto de parada anterior positivo, poderia provar censura pré-Runner. Como a entrada ocorreu, a autorização está consumida. A readmissão adicional condicionada a censura não se aplica e não há terceira por este mandato.

## Consumo e resultado

A run 46197027514, HEAD `44380b6f03f49eb075844adcc8193afc677e2c1a`, satisfez o único evento autorizado e `run_attempt=1`. O marcador `V9_E2E_RUNNER_FULL_ENTRY` foi emitido; o Runner executou até a procedure de publicação e reproduziu SQL 51835. Portanto a autorização foi consumida e a hipótese de censura pré-Runner foi excluída. A readmissão adicional não se aplica. O recibo e o diagnóstico estão no documento [GOV-V9-FASE-A-CRITERIOS-51835-20261128](Decisao_GOV_V9_Fase_A_Criterios_51835_20261128.md#resultado-físico--run-46197027514-sha-44380b6f0).
