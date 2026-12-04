# Série incremental DEV 1k/10k de 03/12/2026

[Checkpoint consolidado da #1851](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7397309887).

A #2000 foi integrada por squash na master protegida `8ae71c789805de99fc48b1d36ced8f5ffbfa78cb`. A árvore `Solution/src` é `aa914bf746628d14b55f3a9c6b49e6245697761b`. Os 12 workflows de push passaram. O Diagnostics 47223562923/1 corresponde ao jornada-ci 47221657460/1. O 1k reproduziu os oito cortes em duas bases limpas, sem diferenças de decisões, vínculos ou partições. [Pré-registro do 1k](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7395391566).

**MEDIDO em DEV sob custódia.** A run 47228152911/1 terminou às 21h49 BRT de 03/12. O recibo global declara `measured=true`. A, B e C completaram oito cortes cada em três bases distintas, com os mesmos oito ZIPs, 10.000 pessoas-base, 23.204 versões, gabarito independente e vencedor #38. Foram conferidos os envelopes, os digests, os pins, os recibos individuais e a igualdade de seus cortes com o agregado. [Pré-registro A/B/C e PASS 1k](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7395666796).

| Ordem | Recall no corte 8 | FDR no corte 8 | Fusões Gold | Pessoas-base divididas | Pendências finais |
|---|---:|---:|---:|---:|---:|
| A | 87,070% | 0,0395% | 1 | 458 | 2.142 |
| B | 88,481% | 0% | 0 | 425 | 2.013 |
| C | 87,866% | 0% | 0 | 430 | 2.090 |

**Efeito da ordem.** A reuniu duas pessoas-base em um destino e publicou oito pares falsos. B e C não publicaram pares falsos neste corpus. Entre A e B, o recall difere em 1,412 p.p. e há 328 pares verdadeiros adicionais em B entre os mesmos 23.232 pares verdadeiros. As contagens finais de bases divididas ocultam uma diferença importante: 148 bases estão divididas em ambas, 310 somente em A e 277 somente em B. As contagens de bases divididas por ordem são iguais nos cortes 4 e 8. Os recibos agregados não identificam a trajetória individual de cada base entre esses cortes. Os contrastes de pessoas afetadas entre ordens estão ao fim do relatório. A divergência exige decisão do PO sobre o prosseguimento; nenhuma política ou ordem foi selecionada.

**Custo.** A/B/C consumiu 4.668 s de runner (1h17min48s), ante previsão de 224,29 min e teto planejado de 330 min. A série consumiu 9.001 s históricos + 638 s do novo 1k + 4.668 s de A/B/C = **14.307 s (3h58min27s)**, com **20h01min33s** restantes do teto de 24 h. Não houve repetição das duas etapas desta nova série. HTTP / Processor / linkage somaram, em segundos, 0,40 / 518,51 / 924,20 em A, 0,43 / 518,51 / 922,86 em B e 0,42 / 518,58 / 906,89 em C. Preparo, reconciliação, recibos, limpeza e outras janelas também consomem tempo do job. A medição por corte não individualiza quanto do custo compartilhado pertence a versões novas e quanto pertence a pendências. A proporcionalidade com estoque maior e a superioridade ao FULL permanecem sem demonstração.

**Decisões e dependências para o PO.**

- **Qualidade entre ordens.** Deliberar sobre a próxima frente à luz da fusão exclusiva de A e das diferenças nas pessoas divididas. Até essa decisão ficam suspensos novos despachos científicos ou de escala e a adoção de alterações de política, modelo ou universo.
- **Reavaliação dirigida.** O plano pós-série confronta pendências com chaves de blocking afetadas ou referências Gold alteradas contra a reavaliação integral, por corte e ordem. Equivalência de decisões, vínculos e partições permite otimização técnica delegada. Qualquer diferença retorna ao PO antes da implementação. Limitar ou expirar pendências requer decisão de política.
- **Vigência dos registros factuais.** A7 rege a vigência cadastral de pessoa por dataReferencia. Uma mudança temporal para fatos, Gold, Serving ou índices além de A7 exige decisão específica. Os 24 cortes desta coorte têm pessoas sem fatos.
- **QUARENTENA na #1990.** O PO já decidiu avançar o cursor, também para a mesma fonte, mediante recibo auditável e prova de ausência de efeitos parciais. Uma recuperação elegível volta no fim da fila. A candidata continua em rascunho. Sua integração com A7 e os testes de recibo, replay e recuperação depende dos gates. A7 é pré-requisito do aceite incremental definitivo. Eventual mudança dessa regra retorna ao PO.
- **Produção.** Permanecem pré-requisitos a consolidação da migração da #2000 no manifesto com DT-06, prova de upgrade e reaplicação, e a revisão do hint de consenso em base crescente. A fila DEV também exige migração versionada antes de produção. A série mediu DEV sintético.

| Evidência | Artefato | SHA-256 verificado |
|---|---:|---|
| Reprodutibilidade 1k | 15785536620 | `a0134dfdf0747c5624cbcd67a5965c6c4e5c297a0b9cc149477cfb2ecebb3800` |
| A | 15785094493 | `06fb4a630388c0ffabcddd62158a678e310c9273ce8b85449ee3eb32e4af38d8` |
| B | 15787882875 | `8288132f0ddb3e6d4a3147ddf2ff81e7adb6864795113e9e88bc9a02945d4ad7` |
| C | 15790965464 | `e7f36ce58644fe5438c4462736933b55d37c8a7dc806ceb93b104625d804f27c` |
| Agregado A/B/C | 15789704150 | `bbaf3390e0871d233dc72bc66eecaf2d208500c67c1b866d2e42577159f9403c` |

### Qualidade e pendências nos 24 cortes

O estoque é cumulativo. Recall usa os pares verdadeiros de versões e FDR usa os pares publicados. Um denominador zero aparece como n.c. Uma fusão conta um destino Gold com mais de uma pessoa-base. Uma base dividida tem versões resolvidas em mais de um destino. A idade da pendência mais antiga é medida em pacotes.

| Ordem/corte | Gestor | Versões novas | TP/pares verdadeiros (recall) | FP/pares publicados (FDR) | FN | Fusões/bases afetadas | Bases divididas | Pendências (entradas/saídas) | Anteriores reavaliadas | Idade máx. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | SEHAB | 4915 | 0/0 (n.c.) | 0/0 (n.c.) | 0 | 0/0 | 0 | 171 (+171/−0) | 0 | 0 |
| A2 | SMADS | 4770 | 2015/2222 (90,684%) | 0/2015 (0,000%) | 207 | 0/0 | 140 | 669 (+506/−8) | 171 | 1 |
| A3 | SMDET | 4798 | 5935/6708 (88,476%) | 0/5935 (0,000%) | 773 | 0/0 | 304 | 1226 (+575/−18) | 669 | 2 |
| A4 | SMS | 4888 | 11720/13481 (86,937%) | 0/11720 (0,000%) | 1761 | 0/0 | 458 | 1845 (+640/−21) | 1226 | 3 |
| A5 | SEHAB | 936 | 13712/15654 (87,594%) | 0/13712 (0,000%) | 1942 | 0/0 | 458 | 1850 (+23/−18) | 1845 | 4 |
| A6 | SMADS | 944 | 15798/18021 (87,664%) | 0/15798 (0,000%) | 2223 | 0/0 | 458 | 1926 (+81/−5) | 1850 | 5 |
| A7 | SMDET | 949 | 18001/20559 (87,558%) | 0/18001 (0,000%) | 2558 | 0/0 | 458 | 2008 (+97/−15) | 1926 | 6 |
| A8 | SMS | 1004 | 20228/23232 (87,070%) | 8/20236 (0,040%) | 3004 | 1/2 | 458 | 2142 (+146/−12) | 2008 | 7 |
| B1 | SMS | 4888 | 0/0 (n.c.) | 0/0 (n.c.) | 0 | 0/0 | 0 | 142 (+142/−0) | 0 | 0 |
| B2 | SMDET | 4798 | 2063/2282 (90,403%) | 0/2063 (0,000%) | 219 | 0/0 | 139 | 617 (+482/−7) | 142 | 1 |
| B3 | SMADS | 4770 | 5943/6681 (88,954%) | 0/5943 (0,000%) | 738 | 0/0 | 291 | 1167 (+566/−16) | 617 | 2 |
| B4 | SEHAB | 4915 | 11879/13481 (88,117%) | 0/11879 (0,000%) | 1602 | 0/0 | 425 | 1761 (+619/−25) | 1167 | 3 |
| B5 | SMS | 1004 | 14137/15890 (88,968%) | 0/14137 (0,000%) | 1753 | 0/0 | 425 | 1756 (+25/−30) | 1761 | 4 |
| B6 | SMDET | 949 | 16253/18314 (88,746%) | 0/16253 (0,000%) | 2061 | 0/0 | 425 | 1828 (+82/−10) | 1756 | 5 |
| B7 | SMADS | 944 | 18449/20801 (88,693%) | 0/18449 (0,000%) | 2352 | 0/0 | 425 | 1917 (+98/−9) | 1828 | 6 |
| B8 | SEHAB | 936 | 20556/23232 (88,481%) | 0/20556 (0,000%) | 2676 | 0/0 | 425 | 2013 (+103/−7) | 1917 | 7 |
| C1 | SMADS | 4770 | 0/0 (n.c.) | 0/0 (n.c.) | 0 | 0/0 | 0 | 156 (+156/−0) | 0 | 0 |
| C2 | SMS | 4888 | 2001/2209 (90,584%) | 0/2001 (0,000%) | 208 | 0/0 | 137 | 653 (+500/−3) | 156 | 1 |
| C3 | SEHAB | 4915 | 5974/6713 (88,992%) | 0/5974 (0,000%) | 739 | 0/0 | 280 | 1240 (+603/−16) | 653 | 2 |
| C4 | SMDET | 4798 | 11807/13481 (87,583%) | 0/11807 (0,000%) | 1674 | 0/0 | 430 | 1823 (+607/−24) | 1240 | 3 |
| C5 | SMDET | 949 | 13854/15821 (87,567%) | 0/13854 (0,000%) | 1967 | 0/0 | 430 | 1908 (+105/−20) | 1823 | 4 |
| C6 | SEHAB | 936 | 15815/18087 (87,438%) | 0/15815 (0,000%) | 2272 | 0/0 | 430 | 1998 (+101/−11) | 1908 | 5 |
| C7 | SMS | 1004 | 18071/20662 (87,460%) | 0/18071 (0,000%) | 2591 | 0/0 | 430 | 2072 (+94/−20) | 1998 | 6 |
| C8 | SMADS | 944 | 20413/23232 (87,866%) | 0/20413 (0,000%) | 2819 | 0/0 | 430 | 2090 (+30/−12) | 2072 | 7 |

### Custo por fase e por corte

Tempos em segundos. Processor mede a espera física até o status de pacote processado. Linkage inclui congelamento, publicação e índice. As cinco colunas do scorer são internas ao linkage. Snapshot está incluído em leitura. O recibo ordinário não discrimina publicação e índice em janelas independentes.

| Ordem/corte | HTTP | Processor | Linkage | Leitura | Snapshot | Agrupamento | Score | Tradução |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | 0,14 | 91,11 | 97,85 | 17,04 | 17,03 | 0,05 | 0,10 | 0,04 |
| A2 | 0,04 | 121,07 | 118,00 | 38,54 | 38,53 | 0,14 | 0,38 | 0,04 |
| A3 | 0,03 | 91,08 | 136,46 | 47,65 | 47,63 | 0,31 | 0,46 | 0,05 |
| A4 | 0,05 | 91,09 | 147,60 | 48,18 | 48,16 | 0,51 | 0,40 | 0,04 |
| A5 | 0,03 | 31,04 | 106,15 | 39,90 | 39,89 | 0,46 | 0,32 | 0,04 |
| A6 | 0,05 | 31,03 | 103,26 | 38,53 | 38,52 | 0,49 | 0,33 | 0,02 |
| A7 | 0,03 | 31,05 | 106,11 | 38,03 | 38,02 | 0,53 | 0,34 | 0,02 |
| A8 | 0,03 | 31,04 | 108,77 | 39,27 | 39,26 | 0,57 | 0,33 | 0,02 |
| B1 | 0,15 | 91,11 | 96,99 | 16,90 | 16,89 | 0,05 | 0,12 | 0,04 |
| B2 | 0,04 | 121,07 | 122,67 | 43,63 | 43,62 | 0,14 | 0,36 | 0,04 |
| B3 | 0,04 | 91,06 | 126,94 | 38,84 | 38,83 | 0,31 | 0,49 | 0,04 |
| B4 | 0,05 | 91,06 | 151,29 | 47,72 | 47,70 | 0,52 | 0,47 | 0,05 |
| B5 | 0,03 | 31,06 | 107,81 | 39,80 | 39,79 | 0,48 | 0,42 | 0,02 |
| B6 | 0,05 | 31,06 | 100,20 | 37,13 | 37,12 | 0,43 | 0,34 | 0,02 |
| B7 | 0,04 | 31,06 | 108,38 | 36,93 | 36,92 | 0,47 | 0,36 | 0,02 |
| B8 | 0,03 | 31,04 | 108,58 | 38,10 | 38,09 | 0,47 | 0,36 | 0,02 |
| C1 | 0,14 | 91,14 | 94,08 | 16,36 | 16,34 | 0,05 | 0,10 | 0,04 |
| C2 | 0,04 | 121,07 | 119,09 | 38,31 | 38,30 | 0,13 | 0,36 | 0,04 |
| C3 | 0,03 | 91,06 | 125,36 | 34,02 | 34,00 | 0,33 | 0,44 | 0,05 |
| C4 | 0,05 | 91,04 | 146,35 | 44,97 | 44,95 | 0,55 | 0,44 | 0,04 |
| C5 | 0,04 | 31,04 | 104,67 | 34,46 | 34,45 | 0,44 | 0,30 | 0,03 |
| C6 | 0,06 | 31,05 | 98,15 | 32,79 | 32,78 | 0,51 | 0,32 | 0,02 |
| C7 | 0,03 | 31,04 | 108,93 | 36,86 | 36,85 | 0,52 | 0,33 | 0,02 |
| C8 | 0,03 | 31,13 | 110,28 | 36,24 | 36,22 | 0,56 | 0,36 | 0,02 |

### Pessoas afetadas nos estoques comparáveis

Os cortes 4 e 8 fecham respectivamente a primeira e a segunda onda para todas as ordens. As contagens abaixo distinguem conjuntos de pessoas-base. Uma pessoa afetada em várias comparações aparece em cada comparação pertinente.

| Ordens | Corte | Bases em fusões (só primeira / comuns / só segunda) | Bases divididas (só primeira / comuns / só segunda) |
| --- | --- | --- | --- |
| A/B | 4 | 0 / 0 / 0 | 310 / 148 / 277 |
| A/B | 8 | 2 / 0 / 0 | 310 / 148 / 277 |
| A/C | 4 | 0 / 0 / 0 | 219 / 239 / 191 |
| A/C | 8 | 2 / 0 / 0 | 219 / 239 / 191 |
| B/C | 4 | 0 / 0 / 0 | 199 / 226 / 204 |
| B/C | 8 | 0 / 0 / 0 | 199 / 226 / 204 |
