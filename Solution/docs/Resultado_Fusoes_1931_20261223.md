# Mitigação de fusões no 40k DEV — resultado de C e proposta B

**GOV-V9-DEV-FUSOES-1931-RESULTADO-20261223 · PO · 23/12/2026 · DECIDIDO**

O PO rejeitou a adoção do braço C tal como ensaiado. Permanece vigente o perfil aceito DEV da [v9.1.0](https://github.com/lucianox777/Jornada/releases/tag/v9.1.0), inclusive D8 e primeira âncora CPF. A decisão encerra a autorização experimental de [22/12](Decisao_Escala_V9_DEV_1931_20261220.md#mitigação-experimental-das-fusões-em-2212). Não há nova tentativa, ativação, calibração ou campanha. O instrumento da [#2119](https://github.com/lucianox777/Jornada/pull/2119) já estava versionado e continua OFF por padrão. A cópia descartável do leitor de C não integra o código operacional da master.

A reunião dos resultados e propostas abaixo não altera o #38, o filho D3, a configuração, políticas, limiares, margem, prior, parâmetros ou verificadores. TEST lacrado, sem 100k, HML ou PROD. JornadaLocal, NAS e IBGE preservados. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7953992415) e [despacho](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7954004391).

**MEDIDO parcialmente.** [Relatório na #1931](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7993841860). O corte 29 é o último comum. C não concluiu o 40k. A conferência dos recibos não certifica desempenho ou qualidade populacional.

**C não será adotado.** No corte 29, a restrição de D8 evitou 132 falsos pares, mas deixou de recuperar 24.947 pares verdadeiros adicionais. A parcela de origens INDEFINIDA passou de 0,24% a 22,50% (denominador 77.521). O perfil DEV v9.1.0 permanece vigente. Nenhuma repetição.

### Custódia e alcance

Conferi repositório e repositório de origem, workflow `jornada-e2e-integral-v9-dev.yml`, evento manual na master, SHA, tentativa, job, nome e vínculo dos artefatos, SHA-256 integral dos ZIPs contra a API e o único membro `accepted-40k.json` de cada ZIP. A publicação dos recibos e o descarte privado passaram nas duas execuções.

* [A 50951153785/1](https://github.com/lucianox777/Jornada/actions/runs/50951153785/attempts/1), SHA `8daabea96bee083f604d7558160b484e91fa174e`, artefato 17512873253. ZIP `58a72cbcee306a3bc320c0a7e411779980ebaa7000b16259b30e379d43874f11`, JSON `8f746820ddd3dc1a2f1ad0283ef025955878e8e2a8b794cd9374db71adaafcb4`. Mantida a [referência reconciliada com 50820059622/1](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7951978742).
* [C 51077936500/1](https://github.com/lucianox777/Jornada/actions/runs/51077936500/attempts/1), SHA `c1c02a976ebc701b5a7ed6db29a131a777641560`, artefato 17581918904. ZIP `f2a7ae054654e1e288e1975b9e319c708e3d2528cb4f3c634fc2eab3b8f6ae4f`, JSON `984ff46d71d2b2285a58db6c2910385e332217d6a5ca3bedc14fe14e69374229`. Confirmados `restrictedD8=true`, leitor `e2dbd4dfef3b31ae9e290bca1fc1150141e3b1bea15a028eb21a44f1b6256603` e binário Runner registrado `19398dfd846b7092f95df6b3572e7858f9c74fd7ce58cd9a5fa6668c096aa483`.
* Mesmo pai, filho, configuração, árvore de referência, seed 41709, ordem B e quatro digests lógicos. Os selos de materialização diferem. O contraste é por conteúdo lógico e corte, sem alegar identidade física ou pareamento individual dos erros. Mesmos volumes, bases e pares verdadeiros em cada corte comum. De 93.402 versões previstas, 90.469 admitidas até o corte 29, com 40.000 bases presentes e 37.314 completas. Sem inferir os cortes 30–32.

**Encerramento.** C terminou com falha `CONTRAST_SAFE_CLOSURE` antes do corte 30. O job 157715185803 consumiu 17.890 s (4h58min10s) dos 19.800 s reservados. No recibo, 17.886 s decorridos. O maior corte levou 1.392,37 s. A admissão exigia ao menos max(1.200 s, 1,25 × 1.392,37 s) + 900 s de fechamento, cerca de 2.640 s, acima dos aproximadamente 1.914 s disponíveis. A guarda funcionou. C excedeu 1.200 s nos cortes 25, 26 e 29 (1.238, 1.392 e 1.377 s). Nenhum corte excedeu 3.600 s. A janela do Processor ficou abaixo de 302 s. Nenhuma reprovação de resolução, conflito de âncora ou empate em Best aprovado registrado. FDR observada máxima em A de 0,186% e em C de 0,055%, abaixo de 1% onde calculável. Sem certificação estatística, em razão da dependência da trajetória.

### Balanço até o corte 29, A → C

|Indicador|A|C|
|---|---:|---:|
|FP / pares de versões publicados|157 / 84.800|25 / 59.721|
|FDR observada|0,185%|0,042%|
|TP / 86.709 pares verdadeiros|84.643|59.696|
|FN|2.066|27.013|
|Recall|97,62%|68,85%|
|Bases fundidas / divididas|67 / 528|12 / 727|
|Episódios D1 + D2 / demais|25 / 17|0 / 6|
|Origens INDEFINIDA|183|17.444|
|CPF corretas / erradas, acumuladas|1.588 / 5|1.048 / 0|
|Tempo dos cortes / Runner, s|9.823 / 5.070|17.716 / 11.803|

**Mecanismo.** C impede que a criação D1, sozinha, fundamente evidência segura em b1. Nas identidades sem CPF e com uma origem, uma nova versão da mesma origem não satisfaz a exigência de outra origem. Sem autoridade independente, o próprio destino não fornece evidência segura para a nova comparação. O candidato permanece no censo. Pela regra de completude, até uma alternativa pontuável pode ficar bloqueada se outro concorrente não tiver evidência segura. A primeira âncora CPF também precisa passar pela comparação. Assim a corroboração exigida pode ficar impedida pelo próprio requisito. A reavaliação incremental volta a encontrar essas pendências nos cortes seguintes.

No corte 29, C registrou 26.777 incidências candidatas sem registro seguro classificadas por D1 e 19.517 decisões brutas sem evidência segura, contra zero em A. Houve 19.552 reavaliações entre 19.757 avaliações em C, ante 215 entre 226 em A. São unidades diferentes. Os agregados sustentam o mecanismo, sem provar a trajetória individual de todas as 17.444 origens ou que cada uma pertence à mesma origem da fundadora. A diferença de 6.733 s no Runner responde por 85,3% dos 7.894 s adicionais. A soma dos intervalos de leitura Gold passou de 1.297 para 7.109 s. Os tempos vêm de jobs distintos, sem isolamento causal do hardware.

**Como ler as tabelas.** Cada célula mostra A → C. Estoques ao fim do corte, CPF e tempos no intervalo. FDR = FP/(TP+FP), recall = TP/(TP+FN), traço quando o denominador é zero. Episódios ativos por destino e par de bases. Nas coortes, pares e fusões internos excluem os cruzamentos. Cada FP entre grupos incide em dois grupos, contado uma vez no total global. No corte 29, FP internos 22 → 15 e entre grupos 135 → 10. Os grupos temporais medem o sistema inteiro enquanto entram os pacotes daquele bloco, inclusive o estoque anterior. O último bloco é parcial.

Tempos em segundos, arredondados após agregação. Demais inclui autorização, diagnóstico do Processor, métricas de criação, integridade e recibos. CPF é parte do Processor e exclui auditoria e escrita de âncora. A validação da publicação é externa ao Runner. Subfases medidas pelos marcadores do Runner, com leitura Gold somando os intervalos `read-gold-*`. Não somar fases internas novamente ao total. Reavaliações contam versões previamente elegíveis por corte. Incidências candidatas e decisões brutas também podem se repetir entre cortes.

### Comparação por corte

|Corte|FP|Pares publicados|FDR %|FN|Recall %|Fundidas|Divididas|INDEFINIDA|Episódios D1/D2/outros|CPF certas/erradas no corte|
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1|0→0|0→0|—→—|0→0|—→—|0→0|0→0|2→2|0/0/0→0/0/0|0/0→0/0|
|2|0→0|2153→2071|0,000→0,000|54→136|97,55→93,84|0→0|50→53|10→127|0/0/0→0/0/0|132/0→129/0|
|3|0→0|6540→5829|0,000→0,000|154→865|97,70→87,08|0→0|93→111|26→696|0/0/0→0/0/0|116/0→98/0|
|4|4→4|13247→11307|0,030→0,035|308→2248|97,73→83,41|4→4|141→188|43→1491|0/0/2→0/0/2|150/0→112/0|
|5|4→4|15664→13567|0,026→0,029|389→2486|97,58→84,51|4→4|141→188|32→1481|0/0/2→0/0/2|0/0→0/0|
|6|4→4|18041→15753|0,022→0,025|494→2782|97,33→84,99|4→4|141→188|28→1478|0/0/2→0/0/2|0/0→0/0|
|7|4→4|20549→17954|0,019→0,022|589→3184|97,21→84,93|4→4|141→188|21→1474|0/0/2→0/0/2|0/0→0/0|
|8|7→7|23302→20257|0,030→0,035|678→3723|97,17→84,47|4→4|141→188|15→1470|0/0/2→0/0/2|0/0→0/0|
|9|11→7|23306→20257|0,047→0,035|678→3723|97,17→84,47|8→4|141→188|43→2004|1/0/3→0/0/2|0/1→0/0|
|10|14→9|25488→21812|0,055→0,041|720→4391|97,25→83,24|10→6|171→233|61→2990|1/0/4→0/0/3|120/0→88/0|
|11|15→10|29857→24813|0,050→0,040|813→5852|97,35→80,91|10→6|215→296|87→4228|1/0/4→0/0/3|144/0→97/0|
|12|15→10|36420→29191|0,041→0,034|958→8182|97,44→78,10|10→6|266→369|105→5610|1/0/4→0/0/3|146/0→90/0|
|13|20→11|38714→30958|0,052→0,036|1007→8754|97,46→77,95|10→6|266→369|82→5591|1/0/4→0/0/3|0/0→0/0|
|14|24→15|40988→32643|0,059→0,046|1059→9395|97,48→77,64|10→6|266→369|65→5579|1/0/4→0/0/3|0/0→0/0|
|15|24→15|43469→34414|0,055→0,044|1123→10169|97,48→77,18|10→6|266→369|55→5574|1/0/4→0/0/3|0/0→0/0|
|16|24→15|46007→36169|0,052→0,041|1188→11017|97,48→76,64|10→6|266→369|45→5567|1/0/4→0/0/3|0/0→0/0|
|17|30→15|46013→36169|0,065→0,041|1188→11017|97,48→76,64|16→6|266→369|110→6499|1/1/6→0/0/3|0/0→0/0|
|18|35→18|48214→37542|0,073→0,048|1231→11886|97,51→75,94|18→8|295→413|135→7805|1/1/7→0/0/4|122/0→71/0|
|19|54→22|52627→40250|0,103→0,055|1318→13663|97,55→74,65|25→10|329→464|146→9372|6/3/9→0/0/5|124/0→70/0|
|20|56→22|59439→44383|0,094→0,050|1454→16476|97,61→72,92|25→10|375→533|159→11034|6/3/9→0/0/5|171/0→92/0|
|21|56→22|61730→46016|0,091→0,048|1484→17164|97,65→72,82|25→10|375→533|130→11018|6/3/9→0/0/5|0/0→0/0|
|22|56→22|63953→47558|0,088→0,046|1550→17911|97,63→72,63|25→10|375→533|110→11012|6/3/9→0/0/5|0/0→0/0|
|23|61→23|66396→49127|0,092→0,047|1599→18830|97,65→72,28|25→10|375→533|95→11005|6/3/9→0/0/5|0/0→0/0|
|24|61→23|68989→50727|0,088→0,045|1676→19900|97,63→71,81|25→10|376→534|86→10999|6/3/9→0/0/5|0/0→0/0|
|25|75→23|69003→50727|0,109→0,045|1676→19900|97,63→71,81|37→10|376→534|157→12116|11/3/10→0/0/5|0/0→0/0|
|26|105→23|71293→52023|0,147→0,044|1738→20926|97,62→71,31|54→10|421→595|186→13733|17/3/14→0/0/5|110/3→66/0|
|27|129→23|75726→54470|0,170→0,042|1849→22999|97,61→70,30|58→10|473→661|197→15504|18/3/15→0/0/5|131/0→65/0|
|28|153→25|82405→58106|0,186→0,043|2011→26182|97,61→68,93|67→12|528→727|208→17451|22/3/17→0/0/6|122/1→70/0|
|29|157→25|84800→59721|0,185→0,042|2066→27013|97,62→68,85|67→12|528→727|183→17444|22/3/17→0/0/6|0/0→0/0|

### Por grupo de origem no corte 29

|Grupo|Bases|Versões|FP internos|FDR interna %|FN|Recall %|Fundidas internas|Divididas|INDEFINIDA|FP intergrupo incidentes|
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1|10000→10000|23464→23464|7→7|0,030→0,035|678→3723|97,17→84,47|4→4|141→188|15→1470|57→0|
|2|10000→10000|23195→23195|8→8|0,035→0,050|510→7294|97,80→68,56|2→2|125→181|30→4097|61→10|
|3|10000→10000|23337→23337|3→0|0,013→0,000|488→8883|97,92→62,09|4→0|110→165|41→5430|60→8|
|4|10000→10000|20473→20473|4→0|0,025→0,000|390→7113|97,58→55,83|4→0|152→193|97→6447|92→2|

### Por janela de admissão

|Cortes|Avaliações|Reavaliações|CPF certas|CPF erradas|FP entre grupos no fim|Episódios D1/D2/outros no fim|
|---:|---:|---:|---:|---:|---:|---:|
|1–8|17228→24230|162→6896|398→339|0→0|0→0|0/0/2→0/0/2|
|9–16|17381→53841|516→36178|410→275|1→0|9→0|1/0/4→0/0/3|
|17–24|18092→101377|965→83258|417→233|0→0|43→8|6/3/9→0/0/5|
|25–29|17990→97623|869→80308|363→201|4→0|135→10|22/3/17→0/0/6|
|1–29|70691→277071|2512→206640|1588→1048|5→0|135→10|22/3/17→0/0/6|

### Tempos por corte e por janela, em segundos

|Corte(s)|Total|HTTP|Processor|Runner|Validar publicação|Snapshot|Canon.|Qualidade|Demais|CPF dentro do Processor|
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1|153→158|0,5→0,6|91,4→91,5|48,5→49,6|1,1→1,2|2,6→3,7|1,1→1,4|1,0→1,2|7,0→9,2|4,8→5,7|
|2|236→286|0,4→0,4|151,5→181,5|64,7→80,4|1,7→2,1|4,3→5,7|1,9→2,2|1,3→1,4|9,8→12,5|70,0→100,8|
|3|222→315|0,4→0,4|121,4→181,6|77,7→103,9|2,4→2,9|5,4→7,3|2,4→2,6|1,6→1,8|11,2→14,3|58,8→87,7|
|4|281→340|0,4→0,4|151,7→181,5|101,8→125,7|2,9→3,8|6,1→8,2|2,7→3,2|1,9→2,1|13,6→15,6|71,6→103,3|
|5|110→160|0,4→0,4|31,6→31,3|51,6→95,0|3,2→3,9|5,7→8,0|3,0→3,5|1,9→1,9|12,8→16,4|0,0→0,0|
|6|112→162|0,6→0,4|31,3→31,3|52,6→95,3|2,9→4,3|6,2→8,4|2,9→3,5|2,0→2,0|13,4→16,7|0,0→0,0|
|7|112→163|0,4→0,4|31,3→31,3|52,5→96,1|3,4→4,4|6,1→8,6|3,2→3,6|2,0→2,0|13,4→17,0|0,0→0,0|
|8|114→170|0,5→0,4|31,3→31,3|53,2→101,3|3,5→5,0|6,3→9,2|3,3→3,6|2,0→2,2|13,9→17,1|0,0→0,0|
|9|298→383|0,4→0,4|151,6→181,5|111,2→158,2|5,0→6,5|8,8→12,0|4,7→4,7|2,4→2,7|14,0→17,4|78,4→111,2|
|10|348→497|0,4→0,5|151,7→211,6|154,4→234,5|6,1→7,5|10,7→14,3|5,1→5,8|2,9→2,9|16,4→20,3|87,3→131,9|
|11|410→552|0,4→0,4|181,5→211,5|183,1→284,9|5,9→8,3|11,6→15,7|5,5→6,1|3,3→3,5|18,1→22,0|96,1→136,1|
|12|414→606|0,4→0,5|151,5→211,6|214,8→333,3|6,8→9,4|12,3→16,5|5,9→7,2|3,5→3,9|18,7→23,3|86,0→122,9|
|13|176→383|0,4→0,4|31,4→31,3|97,2→290,9|5,7→9,6|12,1→16,8|6,1→7,1|3,4→3,5|19,4→23,8|0,0→0,0|
|14|177→398|0,4→0,4|31,4→31,3|97,1→303,2|6,5→11,0|12,0→17,4|6,7→6,8|3,3→3,6|19,9→24,2|0,0→0,0|
|15|178→393|0,4→0,5|31,3→31,3|96,9→296,9|6,5→12,2|12,3→17,1|6,7→7,3|3,4→3,8|20,2→24,3|0,0→0,0|
|16|178→392|0,4→0,4|31,3→31,3|97,0→294,4|6,4→12,4|12,5→18,2|6,8→7,0|3,4→3,6|20,0→25,1|0,0→0,0|
|17|441→714|0,5→0,4|181,8→241,6|200,5→398,7|7,7→13,8|15,6→21,2|7,5→8,5|4,5→4,3|22,7→25,8|100,7→141,4|
|18|565→851|0,5→0,5|211,6→241,7|287,8→530,4|9,9→15,1|18,8→22,4|8,6→8,8|4,2→4,7|23,6→27,3|119,4→164,2|
|19|643→982|0,6→0,5|181,8→241,6|392,8→654,2|10,6→17,2|18,4→24,0|9,5→9,9|4,9→5,0|24,8→29,5|107,6→144,3|
|20|471→1.041|0,4→0,4|181,6→241,6|216,8→704,8|11,4→20,4|18,6→25,6|9,8→10,5|5,0→5,5|27,4→31,8|99,6→148,8|
|21|254→773|0,4→0,5|31,4→31,3|149,9→648,4|11,9→20,4|18,8→25,4|9,5→10,6|5,0→5,4|26,7→31,5|0,0→0,0|
|22|250→791|0,5→0,6|31,4→31,3|146,3→661,7|11,8→22,8|18,6→26,5|9,5→10,1|5,0→5,5|27,3→32,7|0,0→0,0|
|23|251→783|0,4→0,5|31,6→31,3|146,0→653,3|12,3→22,9|18,2→25,8|10,7→11,4|4,5→4,9|27,5→33,1|0,0→0,0|
|24|249→803|0,5→0,4|31,3→31,3|144,0→669,6|12,3→26,0|17,8→26,3|10,5→11,5|5,0→5,1|28,0→32,8|0,0→0,0|
|25|656→1.238|0,5→0,5|241,8→301,7|329,5→826,9|15,2→27,2|23,4→30,5|11,5→11,7|5,3→5,9|28,6→33,6|146,2→192,2|
|26|821→1.392|0,4→0,5|211,8→271,6|520,6→1.003,5|16,0→30,3|23,0→33,0|12,0→11,7|5,5→5,9|31,8→35,9|134,0→176,2|
|27|807→772|0,5→0,5|211,7→241,8|501,4→405,6|16,8→33,8|24,4→33,7|12,8→13,9|6,0→6,2|33,8→37,2|127,1→151,4|
|28|578→837|0,5→0,5|181,6→211,5|294,8→493,4|18,3→35,5|26,0→35,2|13,8→14,7|7,2→6,6|36,0→39,7|98,5→136,6|
|29|318→1.377|0,5→0,4|31,4→31,4|185,2→1.209,0|17,8→38,5|24,9→35,3|13,5→13,7|6,6→7,5|37,9→40,9|0,0→0,0|
|1–8|1.341→1.755|3,5→3,5|641,6→761,2|502,6→747,2|21,2→27,6|42,7→58,9|20,5→23,5|13,7→14,6|95,0→118,9|205,2→297,5|
|9–16|2.178→3.606|3,2→3,5|761,6→941,4|1.051,9→2.196,2|48,9→76,9|92,3→128,0|47,5→52,0|25,7→27,4|146,7→180,4|347,8→502,1|
|17–24|3.124→6.738|3,7→3,8|882,4→1.091,6|1.683,9→4.921,0|87,9→158,6|144,7→197,3|75,6→81,2|38,0→40,4|208,2→244,5|427,3→598,7|
|25–29|3.180→5.617|2,5→2,4|878,2→1.058,0|1.831,4→3.938,4|84,0→165,3|121,7→167,7|63,5→65,7|30,7→32,1|168,0→187,2|505,9→656,4|
|1–29|9.823→17.716|12,9→13,3|3.163,9→3.852,3|5.069,8→11.802,8|241,9→428,4|401,4→551,8|207,1→222,4|108,1→114,5|617,8→730,9|1.486,2→2.054,7|

### Subfases do Runner e pressão sobre b1

|Corte(s)|Leitura Gold|full-publication|Manutenção índice|Recomposição Gold|Reavaliações|Incidências D1 sem evidência segura|Decisões brutas sem evidência segura|
|---:|---:|---:|---:|---:|---:|---:|---:|
|1|3,8→4,7|0,3→0,4|18,6→15,5|0,6→0,7|0→0|0→0|0→0|
|2|11,1→12,9|2,1→3,0|17,3→20,4|0,9→0,9|2→2|0→273|0→118|
|3|8,0→22,3|3,2→4,4|21,8→26,0|1,0→1,1|10→127|0→1.208|0→677|
|4|26,8→34,5|4,0→5,6|21,6→27,1|1,4→1,3|26→696|0→2.403|0→1.453|
|5|0,5→20,0|4,5→6,3|16,9→23,0|0,2→0,7|43→1.491|0→2.405|0→1.453|
|6|0,4→20,1|4,7→6,2|17,1→23,4|0,1→0,6|32→1.481|0→2.463|0→1.477|
|7|0,5→21,1|4,8→6,5|17,2→23,9|0,2→0,6|28→1.503|0→2.624|0→1.569|
|8|0,4→22,7|4,8→6,5|17,3→24,0|0,1→0,7|21→1.596|0→2.883|0→1.718|
|9|25,6→50,8|5,0→6,9|34,3→39,4|0,9→1,3|15→1.744|0→3.664|0→2.234|
|10|9,2→93,9|7,0→9,2|36,3→44,5|1,4→1,5|43→2.278|0→5.095|0→3.207|
|11|63,0→139,8|8,1→10,5|39,0→45,7|1,5→1,7|61→3.264|0→6.763|0→4.423|
|12|70,6→177,4|8,9→11,2|39,4→49,4|1,5→2,0|87→4.502|0→8.574|0→5.780|
|13|3,9→147,5|9,3→11,7|34,3→44,7|0,4→1,5|105→5.884|0→8.758|0→5.894|
|14|3,7→150,2|9,4→11,8|34,3→44,4|0,4→1,5|83→5.979|0→9.014|0→6.073|
|15|3,4→153,4|9,6→11,9|35,1→45,4|0,2→1,4|66→6.148|0→9.358|0→6.309|
|16|3,4→158,1|9,5→11,9|34,6→45,0|0,3→1,6|56→6.379|0→9.734|0→6.586|
|17|71,5→230,0|9,7→12,8|53,0→61,6|1,2→2,0|49→6.654|0→11.004|0→7.486|
|18|113,1→333,9|11,4→14,6|55,2→61,8|1,4→2,3|114→7.586|0→12.722|0→8.773|
|19|148,1→440,2|12,8→16,4|55,6→64,9|1,5→2,6|139→8.892|0→14.789|0→10.322|
|20|17,2→476,4|13,6→17,0|56,8→67,8|1,7→3,0|150→10.459|0→16.874|0→11.950|
|21|16,5→448,2|13,8→17,5|51,6→65,1|0,6→2,4|163→12.121|0→17.114|0→12.126|
|22|14,8→453,2|14,1→17,6|51,2→65,0|0,3→2,5|134→12.277|0→17.413|0→12.342|
|23|12,9→452,2|13,7→17,2|51,9→64,5|0,5→2,4|115→12.489|0→17.821|0→12.639|
|24|11,2→456,4|13,8→18,2|51,9→67,1|0,4→2,5|101→12.780|0→18.233|0→12.965|
|25|152,0→590,0|14,2→18,1|67,5→81,5|1,9→3,0|93→13.100|0→19.681|0→14.044|
|26|220,3→743,0|16,2→19,9|74,7→81,6|2,0→3,3|164→14.217|0→21.796|0→15.647|
|27|252,7→123,0|17,9→21,1|75,9→84,9|1,8→3,7|193→15.834|0→24.039|0→17.396|
|28|29,3→188,6|19,0→23,0|81,6→89,7|2,1→6,5|204→17.605|0→26.445|0→19.317|
|29|3,1→944,5|19,3→22,5|71,9→85,7|0,7→3,3|215→19.552|0→26.777|0→19.517|
|1–8|51,5→158,3|28,5→38,9|147,8→183,3|4,7→6,5|162→6.896|0→14.259|0→8.465|
|9–16|182,8→1.071,1|66,8→85,1|287,3→358,4|6,5→12,4|516→36.178|0→60.960|0→40.506|
|17–24|405,2→3.290,5|102,9→131,2|427,1→517,9|7,7→19,8|965→83.258|0→125.970|0→88.603|
|25–29|657,3→2.589,2|86,5→104,7|371,6→423,4|8,6→19,9|869→80.308|0→118.738|0→85.921|
|1–29|1.296,8→7.109,0|284,7→359,9|1.233,8→1.483,0|27,5→58,7|2.512→206.640|0→319.927|0→223.495|

---

**PROPOSTA / PENDENTE DE DECISÃO.** [Especificação na #1931](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7993886922). O documento descreve possibilidades futuras. Não autoriza implementá-las.

## Braço B — especificação para decisão futura

**Proposta, sem implementação, ajuste, despacho ou autorização de uso.** O [resultado parcial de C](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7993841860) mantém A como referência. A comparação de B seria com A, sem combinar B e C.

### 1. O que o scorer suporta

Em `Jornada.Linkage.Core/FellegiSunterScoring.cs` (linhas 290–303, 386, 435–440 e 472–475 da revisão c1c02a976), o prior do bloco só entra com cardinalidade informada e `DecisionEvidenceScoring` abaixo de 1 ou ausente. Para n positivo,

`p(n) = min(PRIOR_BLOCK_MAX, max(PRIOR_BLOCK_MIN, 1/n))`

`LogOdds = log(p(n)/(1−p(n))) + soma das contribuições de evidência`

Sem cardinalidade ou no regime V9 atual, vale `PRIOR_MATCH_PROBABILITY` global. Contagem informada não positiva é inválida. Sem candidato não há posterior a atribuir. O núcleo já protege numericamente o logito e a conversão logística. A fórmula por bloco exige n e dois limites, sem coeficiente adicional. A estratégia, a unidade de n e a regra de fallback precisam ser versionadas. B deve exigir limites congelados válidos (0 < mínimo ≤ máximo < 1), sem aceitar defaults silenciosos. Manter o prior global no artefato para o caminho vigente. Desligar a flag de evidência indiscriminadamente também afetaria o contrato V9.

**Unidade.** Em b1, `V9ControlledDevSecureEvidenceScore` dá um identificador distinto a cada observação segura, chama `V9FittedSnapshot.RankPreview` e então colapsa o ranking por pessoa. A chamada bilateral em `ProbabilisticLinkagePolicy` recebe `unique.Count` antes da abstenção TF. Assim, n conta registros candidatos distintos naquela chamada, não pessoas Gold, tamanho do estoque, soma dos passes nem apenas termos pontuados. Na conferência adicional do CPF, o conjunto de vigentes gera sua própria chamada. Inventariar os pontos de scoring, inclusive Silver e grupo coeso, e fixar o escopo antes do ajuste. Mudar a unidade para pessoas exigiria outra decisão.

**Por que faltam limites.** O ajuste em `V9FellegiSunterAdaptiveCalibrationAdapter` estima um único prior suavizado, (pares verdadeiros + α)/(pares verdadeiros + falsos + 2α), grava `DecisionEvidenceScoring=1` e exporta `frozen.Parameters`. `V9FittedSnapshot` exige esse regime. Não houve estimação por n nesse contrato. 0,000001 e 0,25 são fallbacks legados do cálculo e do `LinkageParameterEstimator`, sem validação como extremos do #38. O estimador `BlockingCandidatePriorEstimator` já mede prevalência agregada após blocking, insuficiente para identificar os extremos.

### 2. Ajuste proposto e validação independente

1. Antes de abrir resultados, pré-registrar populações, estoques e cortes, partições por pessoa e família, tratamento de dependência, unidade de ponderação, perda e desempate. Em TRAIN com verdade por CPF determinístico, ocultar CPF antes de formar chaves, candidatos e escores. Rótulo somente no avaliador. Aplicar a exclusão histórica da #2099 por proveniência, inclusive mapas encerrados e eventos posteriores do UUID escolhido pelo modelo (`CPF_MAP_PRIMEIRA_ANCORA_GOLD_2099`, teste `test_cpf2099_truth_sample_risk.py`). Evitar autocorrespondência e referência futura. Incluir casos com e sem contraparte disponível. Verificar viés da população com CPF frente à população sem CPF.
2. Reproduzir bloqueio, filtro de autoridade b1 e censo de registros exatamente como na inferência. Manter pares verdadeiros e falsos por n, consultas sem candidato, bloqueios perdidos, abstenções e versões repetidas. Para n>0 estimar a prevalência de verdade por par condicionado a n. Proposta de ajuste restrito dos dois extremos por perda logarítmica binomial em TRAIN, usando os totais verdadeiros e falsos de cada n contra p(n). Não presumir um único registro verdadeiro por consulta. Confrontar a curva com a prevalência empírica, em especial para pessoas com várias versões e consultas sem verdade no bloco. Se extremos não forem identificáveis, houver empates sem resolução prévia ou a forma 1/n for inadequada, declarar insuficiência. Sem escolher números por conveniência.
3. Congelar limites, unidade, estratégia, população, partição, algoritmo, hashes e verificadores antes de VALIDATION independente, sem retocar após observar o resultado. Conferir calibração por n e por faixa de estoque, perda, recall, FDR, FOR, novas referências, fusões, fragmentação e pendências, com denominadores de pares e versões elegíveis separados. Reamostrar por unidades independentes somente se sustentado pelo desenho. Dependência não resolvida implica incerteza indeterminada. Verificar cada escore, censo, margem, motivo e decisão contra oráculo independente. O oráculo escalar atual usa prior global e deve ganhar prova própria de B, sem delegar ao scorer avaliado.

### 3. Artefatos, efeito esperado e riscos

Propor inicialmente um derivado experimental somente do prior. Reutilizar pesos, m/u, TF, λ, blocking, limiares, margem e guardas do #38. Um novo digest e uma nova validação são indispensáveis. Não editar o #38, o filho D3, a configuração aceita ou a v9.1.0. Seriam necessários derivação D3 própria com a mesma regra nominal, configuração e autorizações segregadas, sem herdar certificação. Se a condicionante n tornar m/u ou TF incompatíveis, interromper a proposta restrita. Ajuste completo dependeria de novo mandato.

Para a mesma evidência, o deslocamento é `logit(p(n)) − logit(prior global)`. Um deslocamento comum a todos os concorrentes preserva matematicamente ordem e diferença de LogOdds naquele ranking. Pode alterar a passagem pelos limiares e os estoques seguintes. Entre as 44 incidências de decisão em episódios de A completo, 27 ficaram em [ln(19), ln(99)). Se p(n) for menor que o global, parte das decisões próximas de ln(19) pode deixar de vincular. Em blocos pequenos o sentido pode se inverter. Nomes comuns não são penalizados diretamente por essa fórmula. Os histogramas marginais não mostram quantas das 27 decisões reúnem nome comum e n alto. Há risco de dupla penalização com TF, queda de recall, mais INDEFINIDA, mudança de elegibilidade D1/D2, amplificação via D8 e perda ou desvio de primeiras âncoras CPF. Não estimar fusões evitadas sem contraste.

### 4. Ordem e custo indicativo, sem reserva

|Etapa futura|Ordem de grandeza e condição|
|---|---|
|Contrato, censo e oráculo|3–5 dias de engenharia, sujeitos ao inventário de consumidores e à existência de amostra adequada.|
|Ajuste restrito em TRAIN e VALIDATION cega ao ajuste|Planejar 1–3 h-runner por partição se o censo já estiver materializado. Hipótese de planejamento, sem medição desta calibração. Redimensionar com o volume de pares e custo de extração antes de autorizar.|
|Prova OFF e contraprovas ON|Controle público de 16 cortes, decisões e digests idênticos em OFF, casos sem candidato, TF, limites, empate, CPF, mistura e propagação. Prever 15–30 min locais para duas trajetórias e preparo, com base em aproximadamente 340 s por trajetória anterior, além dos gates de engenharia.|
|Contraste incremental 40k|Somente após aprovação das fases anteriores. Selar uma materialização e ordem comuns antes de A e B, bancos separados, mesmos 32 cortes e instrumentos. A histórico serve de verificação. Para pareamento individual prever A contemporâneo se a ordem completa não for recuperável. Os selos históricos distintos impedem presumir igualdade física.|
|Decisão do PO e eventual TEST|Relatar benefícios, danos, dependência, limites e custo. O PO decide se prossegue. TEST só após decisão e autorização específica, sem usá-lo para seleção.|

A levou 182–229 min por execução completa. Com 25% sobre 13.723 s e mais 15 min de fechamento, a referência de planejamento é 301 min por braço de custo semelhante, cerca de 602 min para dois. Para 32 cortes sob reserva de 330 min por job, um único job padrão não comporta o par. Dois jobs exigiriam custódia aprovada da mesma entrada e ordem ou regeneração comprovadamente idêntica. Não transferir chaves por inferência. O custo de B é desconhecido e pode ultrapassar a reserva, como evidencia o risco de reavaliações em C. O total condicional para ajuste, validação e par é da ordem de 12–16 h-runner, fora CI, preparação extra de corpus, testes de escala ou TEST. Confirmar viabilidade, orçamento e custódia antes de qualquer execução.

### 5. Outras opções pendentes

* **C estreito.** Permitir que versões da mesma origem da fundadora continuem pela via ordinária. Exigir corroboração apenas para outra origem. Precisaria definir autoridade por relação entre origem consultada e destino, sem consultar o gabarito, sem confundir homônimos com a mesma pessoa, sem quebrar consenso, vigência, conflitos ou revalidação CPF. Pode persistir bloqueio para uma segunda origem legítima.
* **#409.** Medir futuramente, sob autorização própria, frequências agregadas de homônimos, coincidências de nome, nascimento e filiação, tamanho de blocos, multiplicidade de versões e sobreposição entre gestores por faixa de estoque. Comparar com o gerador na mesma unidade e com a mesma normalização. O 40k sintético não estabelece a frequência real nem substitui validação institucional. Nenhum acesso a dados reais neste mandato.
