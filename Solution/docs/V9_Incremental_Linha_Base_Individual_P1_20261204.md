# Linha de base individual do P1 em DEV

**MEDIDO em 04/12/2026.** A tentativa 47272111210/1, na master protegida `a3f2e8eca`, reproduziu os 24 cortes da referência 47228152911/1. Cada ordem recebeu os mesmos oito ZIPs sob custódia, com 10.000 pessoas-base e 23.204 versões. O recibo agregado é o artefato 15814452692, SHA-256 `207e14e0159260ab6e5a95266ccd2ab53e7c09959b5ef1e249ff6efd5aa6e588`. As 168 assinaturas semânticas e os denominadores por corte estão na [referência para P3](../scripts/incremental-p1-individual-baseline.json). Esta evidência estabelece a referência anterior a D1–D6.

## Unidades e qualidade observada

A ordem A apresentou o menor recall final por fonte (87,59%) e por par (87,07%) e o maior FDR final nas duas unidades (0,0490% por fonte e 0,0395% por par). Em B e C, o FDR final observado foi zero. O recall por fonte exige contraparte de outro gestor no mesmo destino puro. O contador por par considera todos os pares verdadeiros já presentes. A diferença de unidade é visível no primeiro corte de A, com 4.176 aceites puros por fonte, zero pares publicados e nenhuma fonte com contraparte intergestores. As três ordens compartilham a população.

| ordem | corte | TPpar | FPpar | FNpar | recallPar | FDRpar | TPfdr | FPfdr | denFdr | FDRfonte | TPRec | denRec | recallFonte | limiteCondicional | fusoesGold | basesDivididas | pendencias |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 1 | 0 | 0 | 0 | NC | NC | 4176 | 0 | 4176 | 0.0000% | 0 | 0 | NC | 2.0388% | 0 | 0 | 171 |
| A | 2 | 2015 | 0 | 207 | 90.6841% | 0.0000% | 7883 | 0 | 7883 | 0.0000% | 3631 | 3937 | 92.2276% | 0.8580% | 0 | 140 | 669 |
| A | 3 | 5935 | 0 | 773 | 88.4764% | 0.0000% | 11553 | 0 | 11553 | 0.0000% | 7716 | 8593 | 89.7940% | 0.5453% | 0 | 304 | 1226 |
| A | 4 | 11720 | 0 | 1761 | 86.9372% | 0.0000% | 15247 | 0 | 15247 | 0.0000% | 11919 | 13590 | 87.7042% | 0.3990% | 0 | 458 | 1845 |
| A | 5 | 13712 | 0 | 1942 | 87.5942% | 0.0000% | 16073 | 0 | 16073 | 0.0000% | 12489 | 14227 | 87.7838% | 0.3764% | 0 | 458 | 1850 |
| A | 6 | 15798 | 0 | 2223 | 87.6644% | 0.0000% | 16841 | 0 | 16841 | 0.0000% | 13076 | 14891 | 87.8114% | 0.3576% | 0 | 458 | 1926 |
| A | 7 | 18001 | 0 | 2558 | 87.5578% | 0.0000% | 17588 | 0 | 17588 | 0.0000% | 13672 | 15570 | 87.8099% | 0.3410% | 0 | 458 | 2008 |
| A | 8 | 20228 | 8 | 3004 | 87.0696% | 0.0395% | 18342 | 9 | 18351 | 0.0490% | 14258 | 16279 | 87.5852% | 0.5300% | 1 | 458 | 2142 |
| B | 1 | 0 | 0 | 0 | NC | NC | 4171 | 0 | 4171 | 0.0000% | 0 | 0 | NC | 2.0425% | 0 | 0 | 142 |
| B | 2 | 2063 | 0 | 219 | 90.4032% | 0.0000% | 7923 | 0 | 7923 | 0.0000% | 3692 | 4023 | 91.7723% | 0.8527% | 0 | 139 | 617 |
| B | 3 | 5943 | 0 | 738 | 88.9537% | 0.0000% | 11578 | 0 | 11578 | 0.0000% | 7788 | 8613 | 90.4215% | 0.5440% | 0 | 291 | 1167 |
| B | 4 | 11879 | 0 | 1602 | 88.1166% | 0.0000% | 15331 | 0 | 15331 | 0.0000% | 12086 | 13590 | 88.9330% | 0.3965% | 0 | 425 | 1761 |
| B | 5 | 14137 | 0 | 1753 | 88.9679% | 0.0000% | 16233 | 0 | 16233 | 0.0000% | 12743 | 14299 | 89.1181% | 0.3723% | 0 | 425 | 1756 |
| B | 6 | 16253 | 0 | 2061 | 88.7463% | 0.0000% | 16990 | 0 | 16990 | 0.0000% | 13328 | 14978 | 88.9838% | 0.3541% | 0 | 425 | 1828 |
| B | 7 | 18449 | 0 | 2352 | 88.6929% | 0.0000% | 17745 | 0 | 17745 | 0.0000% | 13914 | 15642 | 88.9528% | 0.3377% | 0 | 425 | 1917 |
| B | 8 | 20556 | 0 | 2676 | 88.4814% | 0.0000% | 18480 | 0 | 18480 | 0.0000% | 14470 | 16279 | 88.8875% | 0.3231% | 0 | 425 | 2013 |
| C | 1 | 0 | 0 | 0 | NC | NC | 4049 | 0 | 4049 | 0.0000% | 0 | 0 | NC | 2.1396% | 0 | 0 | 156 |
| C | 2 | 2001 | 0 | 208 | 90.5840% | 0.0000% | 7865 | 0 | 7865 | 0.0000% | 3614 | 3922 | 92.1469% | 0.8604% | 0 | 137 | 653 |
| C | 3 | 5974 | 0 | 739 | 88.9915% | 0.0000% | 11625 | 0 | 11625 | 0.0000% | 7887 | 8748 | 90.1578% | 0.5414% | 0 | 280 | 1240 |
| C | 4 | 11807 | 0 | 1674 | 87.5825% | 0.0000% | 15269 | 0 | 15269 | 0.0000% | 11988 | 13590 | 88.2119% | 0.3983% | 0 | 430 | 1823 |
| C | 5 | 13854 | 0 | 1967 | 87.5672% | 0.0000% | 16013 | 0 | 16013 | 0.0000% | 12584 | 14269 | 88.1912% | 0.3779% | 0 | 430 | 1908 |
| C | 6 | 15815 | 0 | 2272 | 87.4385% | 0.0000% | 16754 | 0 | 16754 | 0.0000% | 13143 | 14906 | 88.1725% | 0.3596% | 0 | 430 | 1998 |
| C | 7 | 18071 | 0 | 2591 | 87.4601% | 0.0000% | 17577 | 0 | 17577 | 0.0000% | 13767 | 15615 | 88.1652% | 0.3412% | 0 | 430 | 2072 |
| C | 8 | 20413 | 0 | 2819 | 87.8659% | 0.0000% | 18403 | 0 | 18403 | 0.0000% | 14365 | 16279 | 88.2425% | 0.3246% | 0 | 430 | 2090 |

## Fusão e perdas

A primeira fusão de A ocorreu no corte 8. Uma fonte foi publicada em referência que já continha oito versões de outra base. O resultado gerou oito falsos pares e nove aceites por fonte em destino impuro. Nas duas bases atingidas, o instrumento contou três incidências de candidatos Gold, cinco linhas de evidência b1, duas decisões brutas resolvidas e nenhuma referência protegida. As seis incidências de contrapartes verdadeiras disponíveis estavam representadas nos candidatos. A perda ocorreu na associação a destino incorreto após a recuperação.

Em B, as duas bases fundaram referências distintas no primeiro corte. Em C, as duas já tinham referências distintas no segundo corte. No corte final dessas duas ordens, a publicação apenas confirmou referência progressiva nas bases em questão, com uma incidência de candidato Gold e duas linhas b1. As duas ordens terminaram sem fusões. O contraste descreve as trajetórias observadas e os escores do recibo. Ele não isola o efeito causal de um campo demográfico individual.

Atribuição exclusiva dos FN por fonte no corte 8. Os percentuais usam o total de FN da própria ordem.

| Causa na avaliação | A (2.021) | B (1.809) | C (1.914) |
| --- | ---: | ---: | ---: |
| Contraparte indisponível na última avaliação | 343 (16,97%) | 309 (17,08%) | 319 (16,67%) |
| Perda no blocking | 99 (4,90%) | 95 (5,25%) | 88 (4,60%) |
| Abaixo do limiar | 1297 (64,18%) | 1151 (63,63%) | 1271 (66,41%) |
| Margem insuficiente | 199 (9,85%) | 179 (9,89%) | 168 (8,78%) |
| Abstenção por regra | 31 (1,53%) | 23 (1,27%) | 22 (1,15%) |
| Histórica pendente com origem resolvida | 0 (0,00%) | 0 (0,00%) | 0 (0,00%) |
| Pendência | 0 (0,00%) | 0 (0,00%) | 0 (0,00%) |
| Referência estabelecida | 0 (0,00%) | 0 (0,00%) | 0 (0,00%) |
| Múltipla ou indeterminada | 52 (2,57%) | 52 (2,87%) | 46 (2,40%) |

A decomposição por par e por fonte fecha em todos os cortes. Na unidade por fonte, “contraparte indisponível” identifica a situação na última avaliação daquela fonte. A fonte só entra no denominador do corte quando a contraparte já chegou. Os casos indeterminados permanecem explícitos.

## Precisão, custo e escopo

O limite superior condicional final de FDR foi 0,5300% em A, 0,3231% em B e 0,3246% em C. No primeiro corte de A, o limite era 2,0388%, com zero falsos aceites observados. O método usa cap 8 e alfa global 0,05 para 24 comparações. A hipótese de independência dos grupos continua sem validação independente. A certificação permanece no TEST lacrado do calibrador.

O job consumiu 56min48s. Somando as tentativas históricas e o primeiro FAIL P1, o consumo acumulado foi 5h03min05s e o saldo passou a 18h56min55s. O aceite funcional dos dois E2E permanece no P3. O runtime do P1 foi `aa914bf`, com o vencedor #38 congelado.
