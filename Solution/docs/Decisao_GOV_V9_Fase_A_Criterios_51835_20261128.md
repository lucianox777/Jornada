# Decisão GOV-V9-FASE-A-CRITERIOS-51835-20261128

Status em 28/11/2026: **DECIDIDO pelo PO; complemento implementado; FULL 10k seed 355 validado no alcance dos critérios; tentativa diagnóstica seed 85229684 censurada por defeito de admissão do harness**. Este registro foi preparado antes da tentativa autorizada e recebeu depois o resultado físico abaixo. A revisão dos critérios ocorreu depois de conhecidos os resultados anteriores da seed 355 e não constitui validação independente. Nenhum recibo anterior é sobrescrito. O FULL 10k, isoladamente, não encerra a Fase A enquanto o SQL 51835 continuar sem classificação válida.

## Escopo e precedência

O PO autorizou uma única tentativa diagnóstica vinculada ao mandato, e não uma tentativa por push: FULL 10k da seed 85229684, com chave de pseudonimização nova e declaração explícita de que o corpus não é reprodução byte a byte. Antes dela devem existir captura de falha 51835, pré-registro do censo e pré-registro da aritmética de `candidatePeople`. Os seis braços, veto direto, veto por origem e abstenção pós-r1 ficam congelados fora da Fase A. Não há autorização 100k, TRAIN, TEST, recalibração, mudança do vencedor #38, guarda, produto, limiar, timeout, watchdog ou limites de recursos.

A Fase A permanece aberta até a classificação do 51835 e a avaliação válida da coorte 85229684 na versão final. Se houver defeito, sua correção e regressão são delimitadas, mas qualquer novo FULL 10k requer decisão expressa do PO.

## Tentativa diagnóstica única do SQL 51835

No commit `f3bca2889`, o job `diagnostic-51835-once` era elegível somente no primeiro `synchronize` da PR #1940 cujo `before` fosse `a69ed677068b256a3a2a5338fdf7f2376d608ff1`, `run_attempt=1`, após os gates precedentes. Ele executaria um único FULL, seed 85229684, perfil clean e pseudonimização fresca; a admissão não se renovaria em push posterior.

**Substituição autorizada em 28/11.** O push `f3bca2889828fa2b3377681b429740a7e56d1a32` iniciou a run 46179697700, interrompida pelo PO antes da conclusão da tentativa. O PO autorizou expressamente “rode novamente”. A admissão consumível foi transferida, uma única vez, para o próximo `synchronize` cujo `before` seja exatamente `f3bca2889828fa2b3377681b429740a7e56d1a32`, mantendo `run_attempt=1`. A condição anterior não readmite. Essa substituição não autoriza terceira tentativa nem repetição seletiva.

A captura sanitizada deve existir também na falha e conter procedure, linha, número e estado SQL; estágio global e subestágio da publicação; condição do rollback SERIALIZABLE; contagens de run/resultados; e agregados de candidato, resolução e ausência de candidato para a líder e as demais versões de cada origem. Deve informar origens cuja líder ficou sem candidato enquanto outra versão teve candidato, além das contagens de eventos e resultados publicados depois do rollback. É proibido exportar UUID, observação, origem, atributo ou texto SQL privado. O timeout de consulta continua em 120 segundos.

Se o FULL concluir, o observador introduzido no SHA `7dc33e6453775d0daf750406c6c000dd4bb46f22` reconcilia os agregados por passe. Sem recibo físico completo, o terminal registra `NOT_PROVEN`; se o erro não ocorrer, registra `NOT_REPRODUCED_THIS_ATTEMPT`. Nenhuma guarda ou saída é alterada antes da classificação.

## Censo: cadeia histórica e novo critério

O critério `fused == 0` entrou no censo DEV no commit `d657ededf9aafe4d01e153960d98d7ced966d3e6`, como condição do status do oráculo 1k. Foi depois consumido como `identityCensusStatus == PASS` pelo gate da curva e tratado como bloqueante nos commits `920b5d4601280cbdfd4cdd8d3d505ce50381d100`, `02d5e464e7253b3b26f30c52b0fe26185daaa9a8`, `1511f2b898b95970a00fcd4b7d8f1facfa05c679`, `5e541151bca6279d440ef8e570604739acb6f565`, `2bab2c081274dbc2a58d5f30933b7689d07138ea`, `7bac5f7eeff26a13e3be6d9753d8f3a4ceb7d957` e `a69ed677068b256a3a2a5338fdf7f2376d608ff1`. Não foi localizada uma decisão do PO que o instituísse como orçamento de risco. O histórico e o FAIL da seed 355 sob esse critério ficam preservados: duas identidades Gold fundidas, quatro versões e 14 pares falsos.

O PO o substitui, apenas para o aceite da Fase A, pelo limite superior condicional produzido por `V9IdentityClusterFdr.UpperBoundForPopulationMeanRatioByAnyErrorCp`: alfa global 0,05, limite 0,01, grupos por identidade-base e duas coortes comparadas, avaliadas separadamente sem compensação. A multiplicidade é 2 e o método divide a família bilateral em quatro componentes (`alpha/4`). Incluem-se as 10.000 identidades-base elegíveis, inclusive grupos sem decisão aceita.

A unidade reconciliada com o #38 é cada versão-fonte elegível não protegida que terminou `RESOLVIDO` depois do r1, agrupada pela identidade-base da fonte. É aceite verdadeiro somente quando o destino publicado contém uma única base verdadeira e ela é a base da fonte; todo outro aceite é falso. Âncoras CPF/protegidas e abstenções contam zero aceite. Uma propagação fiel de decisão probabilística errada continua falsa; violação do contrato de publicação ou propagação bloqueia o aceite.

### Cap pré-declarado e viabilidade

O contrato do gerador admite no máximo quatro observações por pessoa-base. As quatro são distribuídas sem reposição entre quatro gestores; por isso não há mais de uma origem dessa pessoa por gestor na mesma realização. O planejador cria no máximo uma versão de cada par `(base, gestor)` por onda e há duas ondas. Assim, qualquer base pode produzir no máximo `4 × 2 = 8` versões elegíveis aceitas, corretas ou incorretas. O cap 8 deriva do contrato, não da seed 355 nem do máximo observado. A verificação privada rejeita qualquer grupo que o exceda.

Com 10.000 grupos, cap 8, multiplicidade 2 e alfa global 0,05, o raio de Hoeffding do denominador é `0,11841657498406387`. Para os 4.265 aceites já medidos na seed 355, mesmo impondo artificialmente zero erro, o limite condicional seria `0,011376312547294903`, acima de 1%. Os quatro aceites falsos pertencem a duas identidades-base fonte — uma por padrão de fusão — e produzem limite `0,021084611126203637` (CP de grupo com erro `0,0008119774013612022`; limite inferior da média de aceites `0,3080834250159361`). Portanto a seed 355 não obtém PASS sob o novo critério por **precisão estatística insuficiente**, separada da qualidade observada. Com zero erro, seriam necessários pelo menos 4.690 aceites; com 1, 2, 3 e 4 grupos errados, respectivamente 6.288, 7.680, 8.973 e 10.205.

Esse foi o julgamento do pré-registro inicial. **Complemento posterior do PO, também anterior à nova tentativa válida:** demonstrada a inviabilidade de certificar ε=1% em 10k, o aceite da Fase A não usa o limite condicional como certificação. Exige conjuntamente: zero erro de contrato atribuído à publicação/propagação, todas as identidades Gold fundidas classificadas e FDR observado na unidade pré-registrada ≤1%. O limite condicional, cap 8 e multiplicidade 2 continuam calculados e publicados; insuficiência estatística é registrada, sem certificar FDR. A certificação estatística permanece no TEST lacrado do calibrador. Cap excedido, reconciliação impossível, fusão não classificada, erro de publicação/propagação ou FDR observado acima de 1% não produzem PASS.

Sob o complemento, a seed 355 tem FDR observado `4/4265 = 0,0009378663540445487`, as duas fusões classificadas nos dois padrões documentados e zero divergência do contrato estrito de publicação/propagação; portanto obtém PASS no novo julgamento da Fase A, embora conserve o FAIL histórico `fused==0` e a insuficiência do limite condicional. O número condicional não é garantia de risco operacional. A decomposição nominal dos dois padrões de fusão — nascimento coincidente e evidência conjunta de mãe, inclusive o estado calibrado de mãe ausente — permanece insumo do próximo ciclo do calibrador. O teste de retirar a pessoa verdadeira da Gold e medir `RESOLVIDO` tem estado **execução não comprovada** e é apenas proposta para o próximo ciclo.

## `candidatePeople`: referências, fórmula e julgamento histórico

A referência 4k é o recibo `Solution/docs/evidence/V9_CandidatePeople_46166333738/4k-diagnostic-receipt.json`: run 46166333738, SHA `7dc33e6453775d0daf750406c6c000dd4bb46f22`, artefato 15272537943, SHA-256 do ZIP `b3f9da1b4faeef91f0c9a94fb4d61648052182a51ce620812db1dd3a9391b360` e SHA-256 do recibo `17e8704ebc270562e06b60bd8293ecadf08aa3441ea88083baaeeca2266e9707`. Não há nova execução 4k.

O antigo gate linear rejeitou a seed 355: 3.568 > 3.515. Esse FAIL fica preservado. O novo gate usa a união deduplicada entre bases `U10 × S4 × G4 ≤ U4 × S10 × G10`, com `S` elegíveis globais e `G` referências globais; própria base continua `observado × 10 ≤ referência × 34`. Totais por passe são inclusivos e usam o mesmo denominador. Classes mistas ou desconhecidas precisam reconciliar com o total.

Nos recibos preservados, `S4=8294`, `G4=648`, `U4=465`, `S10=20493`, `G10=1563` e `U10=2356`. Logo `12.662.350.272 ≤ 14.894.209.935`: a união passa. Própria base passa (`1.212×10=12.120 ≤ 569×34=19.346`). O passe A passa. B cresce de 13 para 92 e C de 0 para 14; o PO aceitou a exceção exclusiva da seed 355/Fase A, total 106 de 2.356 incidências entre bases. Na seed 85229684 qualquer passe com densidade crescente é reportado e escalado. Densidade não é FPR, FDR ou custo.

Arestas Silver, comparações direcionais, escores Gold e lotes SQL conservam as referências 4k vigentes e a fórmula linear `observado×10 ≤ referência×34`. O produto `S×G` não se aplica a eles.

## Pré-registro 100k, sem autorização de execução

| Contador | Universo/unidade e sobreposição | Referência e fórmula |
|---|---|---|
| `candidatePeople` união | Versões-fonte elegíveis × destinos Gold candidatos distintos; uma versão pode ter vários destinos, união deduplicada por versão/destino; separar própria base, entre bases, mistos e não classificados | recibo 4k acima; `U100×S4×G4 ≤ U4×S100×G100` |
| `candidatePeople` própria base | Mesma unidade; subconjunto cuja referência pertence à base da fonte | 569 no 4k; `O10×10 ≤ O4×34` na Fase A; teto linear 100k `O100×4 ≤ O4×100` (máximo 14.225), sem converter o pré-registro em autorização |
| Passes A/B/C | Totais inclusivos: uma incidência pode aparecer em mais de um passe; mesmo `S×G` da união; nunca somar passes para obter a união | referência por passe do recibo 4k; densidade comparável, B/C seed355 apenas exceção histórica |
| Arestas Silver | Pares não direcionais distintos efetivamente consumidos; sem sobreposição duplicada | pontos 1k–10k `1.702/3.748/8.524/26.984`; expoente protegido abaixo; máximo 100k 547.949, sem `S×G` |
| Direções Silver | Comparações orientadas consumidas, exatamente duas por aresta no contrato atual | `3.404/7.496/17.048/53.968`; mesmo expoente das arestas e máximo 1.095.898, com `D=2E`, sem `S×G` |
| Escores Gold | Escores registro→Gold efetivamente produzidos e consumidos | `297/722/1.820/5.951`; expoente protegido abaixo; máximo 100k 144.031, sem `S×G` |
| Lotes SQL | `instanceBatchRequests` da instância descartável, incluindo observadores na janela FULL | 84.941 no 4k; `Q10×10 ≤ Q4×34`; teto linear 100k `Q100×4 ≤ Q4×100` (máximo 2.123.525) |
| Censo | 10.000 grupos por identidade-base, aceites RESOLVIDO conforme unidade acima, zeros incluídos, cap 8, multiplicidade 2 | zero erro de contrato, todas as fusões classificadas e FDR observado ≤1%; limite condicional reportado sem certificar |
| Tempo/CPU | Relógio, CPU do processo e host | diagnóstico; timeout, watchdog, memória e disco continuam obrigatórios |

Para arestas/direções e escores, o teto linear puro foi substituído antes de qualquer 100k porque a própria série 4k→10k já é superlinear. Ajustar `ln(C)=a+b ln(N)` nos quatro pontos 1k/2k/4k/10k e calcular também os três expoentes de segmentos adjacentes. O expoente protegido é `b* = max(b_OLS, max(b_segmento)) + 0,05`, margem absoluta pré-declarada. O teto ancora no 10k: `C100 ≤ floor(C10 × 10^b*)`. Arestas/direções: `b_OLS=1,2007553026`, máximo segmentar `1,2576340057`, `b*=1,3076340057`. Escores: `b_OLS=1,3045978054`, máximo segmentar `1,3338677082`, `b*=1,3838677082`. A margem 0,05 fica acima de todos os segmentos medidos e não será ajustada após resultado.

Proveniência dos quatro pontos: run 46063709894, SHA `3bd3658bf34fe71d242f9bf02188d6bc2ad899d0`; artefatos 1k 15230538109 (`sha256:f5e1a991e7725247719c0ad7dc5e9005b96dc16f48bbb8afe3c73afecd2a593b`), 2k 15230084958 (`sha256:a26aec15a08975443defedb8239b58e339ff83ed8e8487f60c4a5c37c083b303`), 4k 15231126962 (`sha256:e825b257d0bfe6b4b39a7b974fbbcfe4c19b5506478912d90ef023ca9b1efd91`) e 10k 15230949437 (`sha256:200a7bc2188f74b066852ee438607ea96adb7ba9481cbba9f28a8f4d7fed9a38`). Esse pré-registro define unidades e fórmulas, mas não autoriza 100k. A supervisão revisa e o PO decide.

## Resultado físico — run 46181061241, SHA 80a17f1be

O push substituto executou a run `46181061241` no SHA exato `80a17f1be7d38788841105ae5b38553385569599`. `diagnostic1k`, `optimized1k`, `optimized2k`, `optimized4k`, paridade 1k e auditor da curva passaram. O job `full10k-confirmation`, seed 355, também passou integralmente. O FULL mediu 86.290,5939 ms; relógio e CPU permanecem diagnósticos. Os cinco contadores formais passaram: `candidatePeople` pela união normalizada e própria base, 26.984 arestas Silver, 53.968 direções, 5.951 escores Gold e 193.179 lotes SQL. A curva não foi reaberta.

O censo da Fase A passou no critério complementado: zero erro de contrato de publicação/propagação, duas identidades Gold fundidas integralmente classificadas e FDR observado `6/4265 = 0,001406799531066823` (0,14068%), abaixo de 1%. O limite condicional foi `0,025281328940494324` e permanece `INSUFFICIENT_STATISTICAL_PRECISION`, sem certificação; cap 8 e multiplicidade 2 não mudaram. O artefato 15278983510 preserva o recibo; o arquivo `v9-full10k-confirmation.json` tem SHA-256 `5c101ec1a972068d5f42c783a34f5e99c5630fc90b18071f398f8352a2d5aa7b`.

A tentativa única seed 85229684 não alcançou ingestão, Runner ou publicação. O job `diagnostic-51835-once` foi rejeitado em seis segundos com `V9_PHASE4_SCALE_REJECTED_VOLUME_ADMISSION`, antes do primeiro fixture HTTP. Seu recibo registra `EXECUTION_INCOMPLETE_WITHOUT_FAILURE_RECEIPT` e `passAggregateParity=NOT_PROVEN`; não é reprodução nem não reprodução do SQL 51835. O artefato 15279645301 tem digest de upload `99e16459dc1cc702e6940747db1b8cd918d8ed158be57e72c419ee5b164c3a69`; o JSON extraído tem SHA-256 `ec014904030c6973f43b429000f2bc4c5ac3e4c7b5eb7dffcd7ae0103317b77c`.

A causa demonstrada é interna ao harness: workflow, `v9-phase4-scale.py` e Runner admitem `diagnostic51835-10k`, mas `v9-e2e-1k-http.py` aceitava em 10k somente `optimized10k`. A correção mínima acrescenta apenas o perfil diagnóstico exato à allowlist 10k e um teste dirigido que alcança a primeira leitura do fixture, preservando negativos de perfil/volume. Não altera produto, SQL, modelo, política, comparador, seed, timeout ou guardas externas. A tentativa autorizada foi consumida pelo defeito de admissão; a correção pode ser publicada e validada por CI não física, mas nova execução 10k exige autorização expressa do PO.

## Proposta de impacto de CI — não implementada

Propõe-se distinguir: (a) mudança executável, que pode invalidar uma medição; (b) mudança de critério, que pode reavaliar o mesmo recibo se todas as entradas exigidas estiverem presentes; e (c) mudança editorial, sem reexecução. Reuso exige assinatura verificável de todos os insumos e vínculo com run, SHA e artefato anteriores; preserva inclusive FAIL e nunca declara execução física no SHA documental. Evidência insuficiente é lacuna, não autorização de coleta. `paths-ignore` não prova ausência de impacto e checks obrigatórios/rulesets prevalecem. Essa classificação é somente proposta: não foi incorporada ao workflow e não concede execução.

## Rastreabilidade GOV-DOC-01

- Decisão: mensagem do PO de 28/11/2026 nesta missão; checkpoint canônico operacional na issue #1851.
- Evidência histórica: runs 46091915561, 46120818188 e 46166333738; relatório `Relatorio_V9_Ensaio_10k_20261125.md`.
- Implementação e medição: complemento de FDR/censo e gate aritmético validados na run 46181061241; captura 51835 não exercitada por defeito demonstrado de admissão, com correção mínima preparada e nova execução não autorizada.
- Não decidido/ativado: seis braços, política de abstenção, 100k, mudança de produto, promoção ou encerramento da Fase A.
