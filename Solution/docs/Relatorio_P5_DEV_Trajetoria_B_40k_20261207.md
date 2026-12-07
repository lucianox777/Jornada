# P5 em DEV · trajetória B até 40 mil pessoas-base

**MEDIDO em 07/12/2026.** O piloto autorizado concluiu os 32 cortes, de zero a 40.000 pessoas-base completas, em um único job de **1h56min47s**. Foram 93.402 versões cadastrais e 77.521 origens. Cada corte passou pelas verificações de fila, publicação, vigência, referências protegidas e reconciliação com o gabarito. O recibo terminou em `COMPLETE`. O marco é diagnóstico e intermediário. A continuidade além de 40k depende de decisão específica do PO. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7486573693) · [Execução](https://github.com/lucianox777/Jornada/actions/runs/47852208561) · [Recibo agregado](https://github.com/lucianox777/Jornada/actions/runs/47852208561/artifacts/16083978197).

## Procedência e custo

O piloto usou a master protegida `c0ee98b7c9138548e4dc2b1c277bb1598ea0b8b9`, árvore de runtime da classe D `cd15cda528ed329f150d79d92cc6aac750ebc265`, modelo #38 e seed independente 41709. A ordem B admitiu quatro grupos disjuntos de 10.000 pessoas-base, com duas ondas de quatro gestores em cada grupo. O gabarito ficou fora da aplicação. O job 146743576385 da run 47852208561/1 começou às 12h17min26s e terminou às 14h14min13s BRT. Os passos de medição, upload do agregado e descarte privado passaram. [Instrumento e decisão](https://github.com/lucianox777/Jornada/pull/2042).

O SHA-256 do ZIP baixado, `c600c315bef1fa75ae4f2ca04b4430da6f5fe8b8a17a4b62e020bcc910330e2e`, coincidiu com os metadados do GitHub. A conferência associou SHA, run, tentativa, trajetória, modelo e seed ao pré-registro e reconciliou cada ordinal com o plano selado. Digest do plano `9920518999471e8e780a65edf5ec9378175e4153669e93a9e6212ce5c53f797d` e do gabarito `2b195ea48dc06f080d604b6f28814e80b2ea4f66ac0d2e8deabc3dc1bea9582e`.

| Uso do job | Quantidade | Tempo |
|---|---:|---:|
| Formação do estoque | 28 pacotes | 6.006,605 s |
| Provas SEHAB da segunda onda | 4 pacotes | 787,555 s |
| Fora das janelas dos pacotes, incluindo preparo, publicação do agregado e encerramento | 1 job | 212,840 s |
| **Total debitado a P5** | **32 pacotes** | **7.007 s** |

Na entrada, as medições dedicadas acumulavam 21h05min34s. Após o débito, A soma **23h02min21s de 48h**, o saldo é **24h57min39s** e a parcela remanescente da reserva P5 de 11h é **9h03min13s**. O saldo fora dessa parcela é 15h54min26s. A previsão comprometia 225 minutos e o custo real ficou 108min13s abaixo do compromisso. As regressões D permanecem debitadas. Antes da CI documental deste relatório, B somava 60h18min11s e A+B somavam 83h20min32s no perímetro inventariado antes do despacho mais o piloto. O checkpoint final reconcilia os jobs posteriores.

## Pacotes de prova comparáveis

Os quatro pacotes são cadastrais, da SEHAB na onda 2, sem fatos nem origem nova. Todos os registros de pessoa traziam mãe e data de nascimento. A fração com CPF variou de 11,9% a 12,7%. O volume variou entre 983 e 1.070 versões. A tabela mostra o estoque completo após a prova, os itens anteriores reavaliados no corte e as origens que permaneceram indefinidas após a publicação.

| Bases | Versões da prova | Com CPF | Anteriores reavaliadas | Origens indefinidas | Destinos fundidos¹ | Bases divididas¹ | s/pacote | ms/versão |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10.000 | 1.070 | 135 | 1.976 | 1.761 | 2 | 471 | 76,067 | 71,1 |
| 20.000 | 983 | 125 | 8.127 | 7.030 | 7 | 829 | 134,723 | 137,1 |
| 30.000 | 986 | 117 | 15.924 | 13.655 | 12 | 1.127 | 217,312 | 220,4 |
| 40.000 | 1.007 | 120 | 25.018 | 21.365 | 23 | 1.419 | 359,453 | 357,0 |

¹ Contagem no estado publicado das origens em REFERENCIA. Um destino fundido contém origens de mais de uma base verdadeira. Uma base dividida tem origens em mais de um destino publicado. As bases e os destinos constituem unidades distintas.

Do primeiro ao quarto marco, o estoque quadruplicou e o tempo por pacote cresceu **4,73 vezes**. Por versão da prova, cresceu **5,02 vezes**. O linkage anterior à publicação passou de 31,601 para 237,627 s (7,52 vezes), enquanto a publicação passou de 22,826 para 73,882 s (3,24 vezes). No Processor, a soma dos intervalos de reserva até a atualização final dos lotes passou de 13,465 para 8,654 s. A janela observada pelo cliente ficou entre 15,176 e 15,739 s nessas quatro provas.

As consultas a páginas da instância durante o linkage anterior à publicação passaram de 10.904.759 para 93.565.781. Nas janelas de HTTP, observação do Processor e drenagem, somadas, as operações de leitura de arquivo do banco foram 17, 4, 21 e 1 por prova. São contadores de escopos diferentes. O RSS agregado máximo amostrado no host atingiu 12,04 GiB e o espaço ocupado no filesystem atingiu 70,18 GiB, incluindo uso prévio do runner. O recibo contém os contadores por pacote, RSS e espaço livre nas fronteiras internas de publicação e índice e os limites temporais da #2036.

**Interpretação.** Há evidência de crescimento acima do proporcional ao estoque entre os extremos para o tempo das provas e para a fase anterior à publicação. O número de observações anteriores reavaliadas passou de 1.976 para 25.018, e a composição do estado de identidade também mudou. A trajetória única, com uma prova por marco, não permite separar causalmente o custo do estoque, o volume reavaliado, a distribuição dos candidatos e os efeitos de cache. A conclusão se limita ao intervalo 10k–40k desta trajetória e deste runtime.

## Custos por corte

Tempos em segundos. A coluna Processor é a janela observada pelo cliente após o envio. A coluna SQL é a soma, por lote, do intervalo entre a última reserva e a atualização final (#2036). O linkage termina no início da publicação. O índice está incluído na publicação. O total do pacote inclui envio, consulta de status, drenagem, instrumentação e conferências. Os demais marcos internos e indicadores por lote estão no recibo agregado. Todos os 32 lotes foram processados na primeira tentativa.

| Corte | Gestor | Uso | Versões | Bases completas | Processor | SQL | Linkage pré-publicação | Publicação | Índice | Total |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | SMS | formação | 4.864 | 805 | 61,310 | 41,941 | 12,181 | 34,696 | 29,758 | 112,236 |
| 2 | SMDET | formação | 4.723 | 1.917 | 61,314 | 36,373 | 24,011 | 32,429 | 25,881 | 122,129 |
| 3 | SMADS | formação | 4.845 | 3.607 | 61,286 | 34,298 | 41,058 | 37,011 | 27,607 | 144,498 |
| 4 | SEHAB | formação | 4.925 | 6.450 | 61,265 | 34,181 | 53,025 | 36,668 | 24,840 | 156,591 |
| 5 | SMS | formação | 1.041 | 7.220 | 15,201 | 12,612 | 29,476 | 23,312 | 16,902 | 73,716 |
| 6 | SMDET | formação | 979 | 8.014 | 15,214 | 14,715 | 29,074 | 23,704 | 16,954 | 74,202 |
| 7 | SMADS | formação | 1.017 | 8.930 | 15,218 | 13,272 | 28,399 | 23,266 | 16,371 | 72,982 |
| 8 | SEHAB | prova | 1.070 | 10.000 | 15,203 | 13,465 | 31,601 | 22,826 | 16,359 | 76,067 |
| 9 | SMS | formação | 4.821 | 10.809 | 61,266 | 32,197 | 43,748 | 46,726 | 38,369 | 158,836 |
| 10 | SMDET | formação | 4.787 | 11.950 | 31,218 | 30,470 | 51,252 | 47,656 | 33,610 | 138,232 |
| 11 | SMADS | formação | 4.845 | 13.691 | 31,196 | 30,734 | 61,062 | 56,570 | 36,152 | 157,366 |
| 12 | SEHAB | formação | 4.809 | 16.552 | 61,249 | 33,012 | 96,625 | 58,508 | 38,549 | 225,781 |
| 13 | SMS | formação | 997 | 17.290 | 15,231 | 8,597 | 63,939 | 43,715 | 29,403 | 132,554 |
| 14 | SMDET | formação | 953 | 18.097 | 15,187 | 8,246 | 65,385 | 39,176 | 28,723 | 130,131 |
| 15 | SMADS | formação | 1.000 | 19.017 | 15,180 | 9,314 | 65,187 | 42,592 | 28,210 | 133,185 |
| 16 | SEHAB | prova | 983 | 20.000 | 15,739 | 13,317 | 67,980 | 40,096 | 29,068 | 134,723 |
| 17 | SMS | formação | 4.860 | 20.766 | 61,317 | 37,391 | 82,938 | 60,150 | 45,932 | 216,755 |
| 18 | SMDET | formação | 4.826 | 21.926 | 31,240 | 30,771 | 101,651 | 68,012 | 46,441 | 214,159 |
| 19 | SMADS | formação | 4.835 | 23.633 | 61,332 | 39,047 | 118,354 | 68,112 | 44,404 | 262,698 |
| 20 | SEHAB | formação | 4.930 | 26.611 | 61,281 | 32,580 | 133,491 | 74,478 | 47,293 | 284,775 |
| 21 | SMS | formação | 979 | 27.359 | 15,201 | 10,159 | 123,364 | 57,097 | 41,301 | 211,707 |
| 22 | SMDET | formação | 957 | 28.137 | 15,282 | 9,389 | 127,058 | 57,090 | 41,047 | 216,175 |
| 23 | SMADS | formação | 964 | 29.014 | 15,185 | 14,545 | 127,875 | 55,539 | 40,010 | 215,821 |
| 24 | SEHAB | prova | 986 | 30.000 | 15,176 | 8,806 | 126,307 | 56,534 | 40,409 | 217,312 |
| 25 | SMS | formação | 4.919 | 30.789 | 61,292 | 36,207 | 153,894 | 76,647 | 57,326 | 312,366 |
| 26 | SMDET | formação | 4.872 | 31.948 | 61,435 | 38,022 | 195,567 | 88,274 | 55,192 | 367,538 |
| 27 | SMADS | formação | 4.797 | 33.679 | 61,224 | 36,471 | 222,550 | 88,746 | 57,033 | 397,701 |
| 28 | SEHAB | formação | 4.863 | 36.550 | 61,323 | 36,008 | 234,404 | 90,783 | 57,205 | 413,746 |
| 29 | SMS | formação | 1.022 | 37.314 | 15,174 | 10,511 | 236,082 | 71,377 | 50,911 | 350,879 |
| 30 | SMDET | formação | 998 | 38.160 | 31,374 | 16,226 | 230,390 | 71,525 | 51,177 | 362,165 |
| 31 | SMADS | formação | 928 | 38.993 | 15,188 | 7,996 | 230,178 | 72,646 | 51,519 | 347,681 |
| 32 | SEHAB | prova | 1.007 | 40.000 | 15,316 | 8,654 | 237,627 | 73,882 | 52,036 | 359,453 |

O último corte conferiu 93.402 confirmações, 93.402 observações, 9.758 observações atualmente vinculadas por propagação e 11.421 vínculos protegidos. O índice tinha 916.453 linhas. A consulta de vigência materializada coincidiu com o cálculo de referência em todos os cortes. Os 23 destinos com mistura e as 1.419 bases divididas no marco final permanecem registrados. Esta população e o perfil cadastral do piloto têm escopo próprio. Os aceites A e D e a ressalva histórica da classe A permanecem vigentes.

## Previsão de 70k e 100k para decisão do PO

**Medido.** Os quatro blocos consecutivos de 10k consumiram 13,87, 20,18, 30,66 e 48,53 min nas janelas dos oito pacotes por bloco, incluindo as provas. O restante do job somou 3,55 min.

**Hipóteses.** O cenário de custo constante repete o custo do quarto bloco para cada bloco futuro. O cenário de incremento constante acrescenta a cada bloco futuro a última diferença observada entre blocos, 17,87 min. Ambos usam os tempos efetivamente medidos para o prefixo, 3,55 min de custos compartilhados por job e margem de 25% sobre a soma. A tabela dá minutos por job, antes de qualquer custo adicional de custódia. Os cenários ilustram sensibilidade. Valores fora desse intervalo continuam possíveis.

| Trajeto hipotético | Custo constante | Incremento constante |
|---|---:|---:|
| 0 → 70k com reconstrução do prefixo | 327,95 | 461,97 |
| 0 → 100k com reconstrução do prefixo | 509,92 | 978,98 |
| 40k → 70k a partir de estado recuperado | 186,40 | 320,42 |
| 70k → 100k a partir de estado recuperado | 186,40 | 521,44 |

**Estado e retomada.** SQL, Bronze, ZIPs individuais e material privado da execução foram descartados. O agregado e os digests permitem auditar o resultado. Eles não permitem reconstruir o estado individual adquirido por esse runner. No cenário de reconstrução, prever nova formação do prefixo desde zero, com entradas prospectivamente fixadas e comprovação da equivalência lógica das bases, versões, ordem e gabarito antes de atribuir continuidade ao resultado. O prefixo custou 116,78 min neste ambiente. O custo futuro e a geração de entradas fisicamente diferentes por chave efêmera exigem tratamento explícito.

No desenho com retomada entre jobs, o prefixo também tem de ser reconstruído uma vez para produzir um primeiro ponto recuperável. Dimensionado a partir deste job com margem de 25%, ele consumiria 145,98 min antes da preparação de custódia. Para cada fronteira, prever snapshot consistente de SQL e Bronze com cursor, recibos, índice e configuração fixados, proteção do material privado, recuperação em job isolado, confronto de oráculos e digests e continuidade da próxima admissão. O tempo de criar, transferir, recuperar e verificar o estado ainda não foi medido. No cenário de incremento constante, os três jobs idealizados (0–40, 40–70, 70–100) somam 987,84 min com margem, antes da custódia. O último isoladamente supera 330 min. Mesmo 40–70 deixa apenas 9,58 min dos 330 min previstos após a margem e antes da custódia. O controle de encerramento continua exigindo 15 min de folga na decisão de iniciar o próximo pacote.

**Decisão pendente.** O plano revisado para o PO é dimensionar a custódia e avaliar blocos menores com prova de retomada antes de autorizar qualquer novo despacho. Com o estado descartado, a reconstrução em job único de 0 a 70k também supera o teto no cenário de incremento constante. A viabilidade até 100k, a independência da ordem e a capacidade em produção continuam em aberto. P6 permanece reservado.

**Atualização de governança em 07/12, posterior ao encerramento.** O PO autorizou o diagnóstico da trajetória, o contraste no prefixo de 10k e o estudo condicionado da reavaliação dirigida. A tabela dos 32 cortes, os limites dos agregados históricos e as condições para novas medições constam do [aditivo de diagnóstico](Aditivo_P5_Diagnostico_Reavaliacao_Dirigida_20261207.md).
