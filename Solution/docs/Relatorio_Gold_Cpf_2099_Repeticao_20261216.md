# Resultado da repetição #2099 — ganhos e custos no primeiro grupo 10k; confronto 20k incompleto

**MEDIDO PARCIAL / SEM ACEITE DA HIPÓTESE / SEM MERGE OU ATIVAÇÃO.** PO16/12, [estudo e autorização](Estudo_Gold_Cpf_2099_20261215.md), [fonte#2099](https://github.com/lucianox777/Jornada/issues/2099), PR#2100aberta. Esta é a repetição única autorizada nesta sessão; nenhuma outra foi despachada. O resultado não reabre o aceiteD1–D8 nem os fechamentos da#2098. Preservados os FAILs anteriores, sem atribuir ao antigoB2a causa de outro caso.

## Origem, integridade e cobertura efetiva

[Run49739036523/1](https://github.com/lucianox777/Jornada/actions/runs/49739036523), [pré-registro7762065933](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7762065933), [despacho7762082746](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7762082746). SHA `99bf5a1768043e37a5851615517ffd2b2b49b41f`, runtime `4570993eb719a395ef869fc61728b38be821e297`, masterprotegida2d5e6e8c89f2101e698dd62efbde40cdfa670cd4. CI49735207575/1 e gates pertinentesSUCCESS; Diagnostics49736828544 autenticado contraCI/SHA/attempt, integraçãoSQL234/234,zero skips. Não há novo aceite da masteratual por este estudo.

Artefato **16978666385**, nome `stock2099-99bf5a1768043e37a5851615517ffd2b2b49b41f-49739036523-1`, origem/run/attempt/SHA/expiração conferidos. SHA-256 do ZIP `8c17f42d1ab04ec246e463c432bceb01add681a87f76b80e94567bdb7d223195`. Único membrothreshold-contrast.json; SHA-256 `98d0637f24a42f99d715e47b70975fbe6d5ab737145214fe447171f959833c7f`. [Cópia exata somente agregada](Evidencia_Recibo_Gold_Cpf_2099_Repeticao_20261216.txt), [reconciliação independente dos detalhes](evidence/V9_Gold_Cpf_2099/scientific-reconciliation-repeat.json). ZIPoriginal e metadados preservados noGitHub/cache; nenhum pacote privado/modelo/chave foi baixado ou publicado localmente.

Pai#38 `6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee`; filhoD3 `9757ce36949211b087999b6a2ab7828cf53c78b72fdbfeb6a818cd7b3581f3de`; configuração `9cca4e2ffd5a252e9b11b5577c651aa0c420ef79aba6c0ddfe244bba0907b033`, verificados. Derivação somenteUnpublishedTermPolicy,semrefit/ativação/TEST. O digest legado configuration091f4809… é procedência de parâmetros do pai, não certificação do filho. Seed41709,ordemB,dois grupos de10k, uma materialização prospectiva selada **e053f1a2c9eee4d868233651d013185f18166fce30009ccc020c10a22740dd83** antes dos braços. Mesmos ZIPs/ordem no pareamento; não se afirma equivalência individual com outra chave/materialização histórica. Corpus sem fatos; a nova hipótese não recebe certificação factual por provas históricas; provas factuais históricas preservadas.

Aconcluiu **16/16,20.000bases completas,46.659versões,38.619origens**. Bconcluiu **B1–B8,primeiro grupo de10.000bases completas,23.464versões,19.357origens**. B9,primeiro pacote do grupo2,teve submissãoHTTPaceita,mas não tem recibo de conclusão. Seus novos dados não entram como processados/completos. Não somar20kA+10kBcomo30kpessoas distintas do experimento, nem montar um20k com tentativas diferentes.

## Falha, fase, linha e classificação

NativeFAIL do passo48, **ENGINEERING_CHILD_FAILED / THRESHOLD_CONTRAST_INCOMPLETE**. EmB9,o observador doProcessor atingiu o limite existente **1.200s**,medidos1.200,075831s. Código: [engineering_trajectory.py,linha183](https://github.com/lucianox777/Jornada/blob/99bf5a1768043e37a5851615517ffd2b2b49b41f/Solution/tests/lower38/engineering_trajectory.py#L183), capturaTimeoutExpired184–188; laçoHTTP em[incremental_p5_client.py75–91](https://github.com/lucianox777/Jornada/blob/99bf5a1768043e37a5851615517ffd2b2b49b41f/Solution/scripts/incremental_p5_client.py#L75). EtapaProcessor08:25:37,5113616UTC; diagnóstico de timeout08:45:37,5963708; erro externo08:45:38,5907194. Não houve chamada doRunner paraB9.

`processTimedOut=true`; `childExitCode=-1` é **marcador do wrapper após timeout**, não exitcode nativo/SIGKILL nem númeroSQL. O snapshotinFlight8,359591s é o último marco anterior à espera, não o tempo completoB9. Captura sanitizadaOBSERVED:0eventos classificáveis de erro, nenhum códigoCPF/guarda/númeroSQL recebido, estado de publicação/transação **INDETERMINADO**. Ausência de log não comprova ausência de erro ou que oWorkercontinuava vivo. Não houve diagnóstico de REJEITADA/QUARENTENA/HTTPnão200 nesta interrupção.

**Classificação:** interrupção pelo limite técnico do observador, com cobertura incompleta. A causa operacional/infraestrutura/desempenho por trás da indisponibilidade dePROCESSADA **permanece indeterminada**. Não demonstrados deadlock,OOM,SQLtimeout,lease perdido,bug do modelo,conflito de âncora ou falha específica de integridade. Não é prova de que o limite seja inadequado e não autoriza ampliá-lo. O estado/rollback/efeitos parciaisB9não puderam ser conferidos; recursos privados já foram descartados. Isolamento externo por construção e passo50de descarteSUCCESS conferidos; não há indício de intervenção emJornadaLocal/NAS/IBGE.

Os24diários dos cortes concluídos sãoOBSERVED/OK/COMMIT_CONFIRMADO,16A+8B, com braço comparativo separado do modoRunner4. Todos os24consumos de concessão e120digests canônicos foram reconciliados; primeiro corteA1=B1. É evidência dos cortes concluídos, não dispensa de guarda noB9ou aprovação global. Não reaparece nos recibos completos o desacordo de diário da primeira tentativa. Não se prova retrospectivamente sua causa específicaB2.

## Primeiro grupo10k — comparação válida até B8

Mesmo universo individual entre os braços:10.000bases completas/23.464versões/19.357origens. Diferenças porCPF são autorizadas; não atribuir o efeito líquido só ao hint ou só a um caminho de propagação. Não extrapolar para o grupo2/20k,70k/100k ou produção.

| Indicador/unidade | A atéB8 | B atéB8 | Diferença B−A | Relativa |
|---|---:|---:|---:|---:|
| Bases completas | 10000 | 10000 | +0 | +0.000% |
| Versões | 23464 | 23464 | +0 | +0.000% |
| Origens | 19357 | 19357 | +0 | +0.000% |
| INDEFINIDA | 64 | 15 | -49 | -76.562% |
| Versões resolvidas | 23390 | 23449 | +59 | +0.252% |
| TP por pares | 22204 | 23295 | +1091 | +4.914% |
| FP por pares | 7 | 7 | +0 | +0.000% |
| FN por pares | 1769 | 678 | -1091 | -61.673% |
| Pares verdadeiros | 23973 | 23973 | +0 | +0.000% |
| Pares publicados | 22211 | 23302 | +1091 | +4.912% |
| Bases divididas | 537 | 141 | -396 | -73.743% |
| CPF × sem CPF | 413 | 17 | -396 | -95.884% |
| Divididas sem CPF | 124 | 124 | +0 | +0.000% |
| Divididas envolvendoD1 | 65 | 26 | -39 | -60.000% |
| Divididas envolvendoD2 | 1 | 1 | +0 | +0.000% |
| Destinos misturados | 2 | 2 | +0 | +0.000% |
| Bases afetadas por mistura | 4 | 4 | +0 | +0.000% |
| Recall por pares | 92.620865% | 97.171818% | +4.550953p.p. | +4.914% |
| FDR observado por pares | 0.031516% | 0.030040% | -0.001476p.p. | -4.682% |

INDEFINIDA:64/19.357(0.330630%)→15/19.357(0.077491%). Divididas5,37%→1,41%,redução3,96p.p.; CPF×semCPF4,13%→0,17%. As398constituições aprovadas não são a mesma unidade das396bases divididas a menos; não presumir correspondência individual entre esses agregados. As contagens de misturas e FP por pares permanecem iguais no corteB8: a ligeira redução deFDRvem do denominador maior, **não de menos FP**. Igualdade de contagens não demonstra igualdade das pessoas/pares afetados nem ausência de fusões novas individuais. Resultados desfavoráveis/custos permanecem abaixo.

Fonte elegível aoR1:17.076→17.066,aceitas17.002→17.051,FP6→6; FDRobservado6/17.002(0.035290%)→6/17.051(0.035189%). Recall primário12.956/13.525→13.321/13.515; os denominadores diferem, portanto não é contraste estatístico no mesmo conjunto elegível. Propagações3.574→3.584separadas, sem apagar histórico elegível nem contá-las como decisões probabilísticas próprias. O contraste porpares acima usa o mesmo universo de todas as versões.

A16final conserva seus agregados:INDEFINIDA159/38.619,TP43.696,FP21,FN3.475,recall92,633186%,FDRobservado0,048036%,1.069bases divididas(840CPF×semCPF),4destinos misturados/8bases. Não comparar esse20k com o10kB8para inferir ganho. Coincidência com agregados históricos não substitui paridade individual entre chaves.

## Segurança e precisão estatística

FDRporpares observado≤1% em todos os cortes concluídos com denominadorpositivo; A1/B1não têm pares, portantoFDR/recallnão calculáveis. Os24diários confirmados não registram guarda de resolução; a publicação positiva da hipótese com#38real aparece em398constituições corretas/puras,0erradas/mistas observadas, com gabarito independente e verificações físicas deledger/índice/Gold/Serving do fluxo. A pureza do destino é conferida pela composição registrada no instante da decisão, não como garantia permanente após os cortes futuros. Igualdade de contagens globais não permite reconstruir os erros individuais novos. Não declarar zero risco:0/398 é observação dependente, sem limite de confiança certificado. O ramo CPFnão fabrica decisãoR1individual paraCPFdeterminístico; motivo bruto/auditoria separados e concessão consumida peloRunner.

O próprio recibo mantém barreira estatística de versão-fonte **STATISTICALLY_INDETERMINATE / DYNAMIC_DEPENDENT_TRAJECTORY**; a certificação do calibrador/pai#38não se transfere. Não há inferênciaIIDválida porpresunção paraCPFs/pares da trajetória dinâmica, nem novo limite superior/certificação criado nesta análise. Guardas/integridade no trechoB9e cortesB10–B16não foram comprovadas. O campo global de segurança não foi concluído. **Nenhum PASS integral,aceite excepcional,adoção ou ativação é declarado.** Não há alteração de critério para acomodar o resultado.

## Custo no prefixo comparável

Segundos de parede. Processor é a janela observada do cliente, nãoCPUexclusiva; Runner inclui publicação/índice. Linhas aninhadas não são somadas novamente.

| Medida | A:B1–B8 | B:B1–B8 | Diferença B−A(s) | Relativa |
|---|---:|---:|---:|---:|
| Processor observado | 338.234 | 2499.510 | +2161.277 | +638.990% |
| Runner total | 379.624 | 343.628 | -35.996 | -9.482% |
| Conferência pós-publicação | 16.077 | 15.400 | -0.677 | -4.212% |
| Snapshot do avaliador | 32.266 | 30.338 | -1.928 | -5.975% |
| Qualidade do avaliador | 10.343 | 9.583 | -0.760 | -7.347% |
| Total parental dos cortes | 855.119 | 2972.874 | +2117.755 | +247.656% |
| AberturaGold noRunner, aninhada | 37.543 | 26.435 | -11.108 | -29.587% |
| Publicação callback noRunner, aninhada | 28.373 | 26.457 | -1.916 | -6.753% |

Total parental14min15,119→49min32,874, **+35min17,755**; benefício de consolidação acompanhado de custo líquido expressivo. ORunnernormal cai cerca9,48%; aberturaGoldnormal37,543→26,435s, mas estoques/candidatos mudaram peloCPF, então não isolar a contribuiçãoSQLcom esses números. A referênciaAcontinuou com a otimizaçãoOFF; diferenças frente a outrasruns não são provas de ganho do hint.

No passoCPFdos8cortes:1.585avaliações,398aprovações,1.187recusasREGRA_LINKAGE_NAO_APROVADA,0anexações erradas observadas.952incidências de pessoas candidatas,980comparaçõesb1 e792comparações de representantes vigentes; não são pessoas únicas nem somar como um denominador estatístico. JanelaCPF2.241,159s, aninhada noProcessor: carga15,592s; leitura2.150,754s; classificação0,312s; revalidação74,501s. Leitura=95.966% dessa janela. Campo legadosnapshotReadMsinclui auditoriaSNAPSHOT do índice e leitura autoritativaSERIALIZABLE; **não separa qual consulta domina**, não éCPUou tempo deGoldexclusivo, não inclui auditoriaINSERT/reservaCPF/parte da autenticação.

B2/B3/B4:leitura poravaliação1.519/2.261/2.904s, com443/303/272avaliações e grupos/estado diferentes. O volume cai, mas a duração total doProcessorvai752,400/752,533/872,490s. Isso prioriza decompor a leitura/verificaçãoCPFsob estoque crescente; não demonstra uma lei de complexidade nem a causa exata doB9. Nenhum tempo internoCPF B9foi confirmado.

| CorteB | Avaliações | Aprovadas | Recusadas | Incidências candidatas | Comparaçõesb1 | Comparações vigentes | Carga(s) | Leitura(s) | Classificação(s) | Revalidação(s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 | 567 | 0 | 567 | 0 | 0 | 0 | 5.648 | 2.999 | 0.027 | 0.630 |
| B2 | 443 | 132 | 311 | 276 | 279 | 157 | 3.948 | 672.837 | 0.073 | 27.464 |
| B3 | 303 | 116 | 187 | 304 | 314 | 222 | 3.094 | 684.977 | 0.081 | 21.722 |
| B4 | 272 | 150 | 122 | 372 | 387 | 413 | 2.903 | 789.940 | 0.130 | 24.685 |
| B5 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 |
| B6 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 |
| B7 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 |
| B8 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 |

## Todos os cortes concluídos — qualidade e custo

Bases nos prefixos são representadas, completas somente nos marcos finais de grupo. B9não recebe linha sintética com zeros. Taxas porpares de versões; denominadores detalhados no recibo e reconciliação.

| Braço/corte | Bases | Versões | Origens | INDEFINIDA | TP | FP | FN | Recall | FDRobservado | Divididas | CPF×semCPF | EnvolvendoD1 | EnvolvendoD2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A:B1 | 4864 | 4864 | 4864 | 2 | 0 | 0 | 0 | não calculável | não calculável | 0 | 0 | 0 | 0 |
| A:B2 | 7380 | 9587 | 9587 | 10 | 2021 | 0 | 186 | 91.572270% | 0.000000% | 182 | 135 | 11 | 0 |
| A:B3 | 8965 | 14432 | 14432 | 41 | 6182 | 0 | 512 | 92.351359% | 0.000000% | 340 | 257 | 37 | 0 |
| A:B4 | 10000 | 19357 | 19357 | 93 | 12489 | 4 | 1062 | 92.162940% | 0.032018% | 537 | 413 | 65 | 1 |
| A:B5 | 10000 | 20398 | 19357 | 81 | 14833 | 4 | 1216 | 92.423204% | 0.026960% | 537 | 413 | 65 | 1 |
| A:B6 | 10000 | 21377 | 19357 | 77 | 17126 | 4 | 1405 | 92.418110% | 0.023351% | 537 | 413 | 65 | 1 |
| A:B7 | 10000 | 22394 | 19357 | 70 | 19550 | 4 | 1584 | 92.504968% | 0.020456% | 537 | 413 | 65 | 1 |
| A:B8 | 10000 | 23464 | 19357 | 64 | 22204 | 7 | 1769 | 92.620865% | 0.031516% | 537 | 413 | 65 | 1 |
| A:B9 | 14821 | 28285 | 24178 | 92 | 22204 | 10 | 1769 | 92.620865% | 0.045017% | 537 | 413 | 65 | 1 |
| A:B10 | 17387 | 33072 | 28965 | 110 | 24263 | 12 | 1931 | 92.628083% | 0.049434% | 687 | 534 | 109 | 1 |
| A:B11 | 18993 | 37917 | 33810 | 159 | 28361 | 13 | 2294 | 92.516718% | 0.045817% | 874 | 685 | 167 | 1 |
| A:B12 | 20000 | 42726 | 38619 | 218 | 34506 | 13 | 2857 | 92.353398% | 0.037660% | 1069 | 840 | 240 | 2 |
| A:B13 | 20000 | 43723 | 38619 | 195 | 36717 | 17 | 2984 | 92.483817% | 0.046279% | 1069 | 840 | 240 | 2 |
| A:B14 | 20000 | 44676 | 38619 | 179 | 38912 | 21 | 3111 | 92.596911% | 0.053939% | 1069 | 840 | 240 | 2 |
| A:B15 | 20000 | 45676 | 38619 | 169 | 41287 | 21 | 3281 | 92.638216% | 0.050838% | 1069 | 840 | 240 | 2 |
| A:B16 | 20000 | 46659 | 38619 | 159 | 43696 | 21 | 3475 | 92.633186% | 0.048036% | 1069 | 840 | 240 | 2 |
| B:B1 | 4864 | 4864 | 4864 | 2 | 0 | 0 | 0 | não calculável | não calculável | 0 | 0 | 0 | 0 |
| B:B2 | 7380 | 9587 | 9587 | 10 | 2153 | 0 | 54 | 97.553240% | 0.000000% | 50 | 3 | 8 | 0 |
| B:B3 | 8965 | 14432 | 14432 | 26 | 6540 | 0 | 154 | 97.699432% | 0.000000% | 93 | 10 | 21 | 0 |
| B:B4 | 10000 | 19357 | 19357 | 43 | 13243 | 4 | 308 | 97.727105% | 0.030196% | 141 | 17 | 26 | 1 |
| B:B5 | 10000 | 20398 | 19357 | 32 | 15660 | 4 | 389 | 97.576173% | 0.025536% | 141 | 17 | 26 | 1 |
| B:B6 | 10000 | 21377 | 19357 | 28 | 18037 | 4 | 494 | 97.334197% | 0.022172% | 141 | 17 | 26 | 1 |
| B:B7 | 10000 | 22394 | 19357 | 21 | 20545 | 4 | 589 | 97.213022% | 0.019466% | 141 | 17 | 26 | 1 |
| B:B8 | 10000 | 23464 | 19357 | 15 | 23295 | 7 | 678 | 97.171818% | 0.030040% | 141 | 17 | 26 | 1 |

| Braço/corte | Processorobservado(s) | Runner(s) | Publicaçãocallback aninhada(s) | Conferênciapós(s) | AberturaGold aninhada(s) | Totalparental(s) | AvaliaçõesCPF | AprovaçõesCPF | JanelaCPF aninhada(s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A:B1 | 61.329 | 32.578 | 4.621 | 0.844 | 2.084 | 102.261 | 0 | 0 | 0.000 |
| A:B2 | 61.298 | 48.494 | 4.668 | 1.284 | 6.887 | 122.395 | 0 | 0 | 0.000 |
| A:B3 | 61.283 | 60.438 | 6.789 | 1.710 | 11.009 | 137.463 | 0 | 0 | 0.000 |
| A:B4 | 61.285 | 71.042 | 9.703 | 2.336 | 15.343 | 151.012 | 0 | 0 | 0.000 |
| A:B5 | 15.243 | 41.577 | 0.755 | 2.336 | 0.570 | 76.800 | 0 | 0 | 0.000 |
| A:B6 | 31.254 | 41.826 | 0.573 | 2.354 | 0.505 | 93.154 | 0 | 0 | 0.000 |
| A:B7 | 15.257 | 41.799 | 0.649 | 2.564 | 0.594 | 77.903 | 0 | 0 | 0.000 |
| A:B8 | 31.284 | 41.871 | 0.615 | 2.648 | 0.551 | 94.131 | 0 | 0 | 0.000 |
| A:B9 | 61.305 | 85.326 | 4.541 | 3.442 | 17.761 | 171.830 | 0 | 0 | 0.000 |
| A:B10 | 61.252 | 128.580 | 27.082 | 4.065 | 32.121 | 218.335 | 0 | 0 | 0.000 |
| A:B11 | 61.241 | 130.450 | 12.806 | 4.735 | 44.603 | 223.309 | 0 | 0 | 0.000 |
| A:B12 | 61.296 | 167.814 | 25.135 | 5.373 | 56.720 | 265.022 | 0 | 0 | 0.000 |
| A:B13 | 15.179 | 77.385 | 1.083 | 5.482 | 4.449 | 129.886 | 0 | 0 | 0.000 |
| A:B14 | 15.195 | 78.062 | 0.754 | 5.524 | 3.933 | 131.460 | 0 | 0 | 0.000 |
| A:B15 | 31.252 | 80.338 | 0.784 | 5.709 | 3.809 | 151.473 | 0 | 0 | 0.000 |
| A:B16 | 31.361 | 81.639 | 0.739 | 5.666 | 4.177 | 152.155 | 0 | 0 | 0.000 |
| B:B1 | 61.311 | 31.125 | 4.423 | 0.795 | 2.015 | 100.844 | 567 | 0 | 9.304 |
| B:B2 | 752.400 | 48.064 | 4.701 | 1.208 | 6.923 | 812.859 | 443 | 132 | 704.322 |
| B:B3 | 752.533 | 57.614 | 6.646 | 1.744 | 10.702 | 825.370 | 303 | 116 | 709.874 |
| B:B4 | 872.490 | 56.382 | 8.558 | 2.311 | 5.796 | 946.899 | 272 | 150 | 817.658 |
| B:B5 | 15.215 | 36.621 | 0.616 | 2.101 | 0.262 | 69.926 | 0 | 0 | 0.000 |
| B:B6 | 15.183 | 37.449 | 0.480 | 2.191 | 0.244 | 71.134 | 0 | 0 | 0.000 |
| B:B7 | 15.187 | 37.667 | 0.525 | 2.477 | 0.265 | 72.030 | 0 | 0 | 0.000 |
| B:B8 | 15.191 | 38.706 | 0.508 | 2.572 | 0.228 | 73.811 | 0 | 0 | 0.000 |

RecursosA:RSSagregado11.707.133.952bytes,disco usado71.414.726.656bytes. Búltimo recibo progressivo:RSS8.543.625.216/disco69.979.160.576bytes, **até a entradaB9**,sem cobrir os20min posteriores. São somaRSS dos processos dohost/uso total do volume, nãoRSSSQLexclusivo, gravações novas ou diagnósticoOOM/IO. Não se pode excluir queda doWorker,falta de recurso ou esperaSQLsem captura própria do trecho.

## Consumo e decisões pendentes

Job06:55:13→08:45:42UTC16/12, **6.629s=1h50min29s A**, incluindo preparo,Acompleto,Bprefixo,timeout,upload e limpeza. Instrumento6.627,058s tem escopo próximo, não é parcela adicional. Espera posterior doCLI não consome runner. Frente#2099:35+3.536+6.629=**10.200s=2h50min A**, sem apagar tentativas. ConhecidoA**136.801s=38h00min01s**; Bconhecido**238.071s** antes dos gates documentais finais. Inventário52runs da branch paginadas+6Diagnostics autenticados,globalparcial; sem novos testes científicos após esta tentativa. Reserva14.040s: liberar somente **7.411s** não consumidos. Referência histórica48h:35.999s restantes; **D6não fixa tetoA/B desta frente** nem amplia outra frente/reserva.

Previsão211,535min anterior preservada; terminar em110,483min porfalha noB9não prova que o20kcabe nela. Não há previsão fundamentada de conclusão20k/70k/100k ou capacidade de produção com o trecho não medido. Não elevar1200s,timeoutdojob,modelo,piso,margem,blocking,dados ou cobertura para obterPASS.

**Recomendação:** manter a hipótese e otimizaçãoOFFporpadrão,PR#2100semmerge; preservar os ganhos de consolidação observados em10k e os custos sem declará-los efeito20k. Levar aoPO em lote:(1) diagnóstico de engenharia dirigido à janelaCPFdominante, separando auditoria do índice,consulta/censo/hidrataçãoGold,origens/vigências e waits;(2) captura sanitizada, antes do descarte, de PID/liveness doWorker,númeroSQL/esperas e progresso/transação no timeout — contêiner sleepvivo não provaWorkerativo;(3) somente após causa/correção/equivalência demonstradas, decidir eventual nova autorização de prova. Não iniciar esse trabalho ou outra tentativa por inferência nesta entrega. A repetição única já foi consumida.

#1931permanece aberta pelo escopo residual de leitor/agrupamento/memória/tempdb/SNAPSHOT/escala;#409recebe o relatório e fica aberta. Nenhum fechamento§6ou merge sem decisãoPO. Registrar#2099/#1851e **parar**, conforme o mandato. TESTlacrado,pai#38/filhoD3/configuração eJornadaLocal/NAS/IBGE preservados; nenhumaHML/PROD,ativação,70k/100k ou campanha adicional.
