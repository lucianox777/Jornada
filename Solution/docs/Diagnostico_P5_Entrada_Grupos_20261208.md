# Entrada de novos grupos e origens INDEFINIDA no P5

**DECIDIDO em 08/12/2026.** O PO priorizou as transições de entrada dos grupos da trajetória B e a distinção entre composição da população (H1), competição (H2) e reavaliação de residentes (H3). As hipóteses podem coexistir. O diagnóstico de custo é separado da atribuição de causa. Continuam vigentes o modelo #38, os contratos, a custódia, as regras de identidade e a reavaliação integral. Um único ensaio prospectivo incremental até 20 mil bases pode ser admitido após comprovação da lacuna, ensaio de não interferência, gates e pré-registro. Reavaliação dirigida, 70k, 100k, transferência e P6 permanecem fora desta implementação.

### Evidência dos 32 cortes já medidos

O piloto registra por corte o número de origens novas e o número de origens cujo par (estado, UUID canônico) mudou, incluindo toda admissão. Sua diferença dá a quantidade exata de origens antigas com alguma mudança publicada. Cada uma altera o saldo de INDEFINIDA em, no máximo, uma unidade. Assim, para variação líquida D e R residentes alteradas, as novas INDEFINIDA ficam entre D−R e D+R, respeitados zero e o número de admissões. O denominador da última coluna é o estoque total de origens no fim do corte.

| Corte de entrada | Origens novas | Saldo INDEFINIDA antes → depois | Residentes com par alterado | Novas INDEFINIDA possíveis | Anteriores ainda INDEFINIDA no fim | Observações anteriores reavaliadas | INDEFINIDA / origens |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4864 | 0 → 159 | 0 | 159–159 | 0–0 | 0 | 3.27% |
| 9 | 4821 | 1761 → 3052 | 1 | 1290–1292 | 1760–1762 | 2095 | 12.62% |
| 17 | 4860 | 7030 → 8760 | 0 | 1730–1730 | 7030–7030 | 8400 | 20.15% |
| 25 | 4919 | 13655 → 15629 | 1 | 1973–1975 | 13654–13656 | 16245 | 24.81% |

Em B17, exatamente 1.730 das 4.860 origens novas ficaram INDEFINIDA e as 7.030 anteriores persistiram. As 8.400 reavaliações são observações, incluindo múltiplas versões por origem. Nos três cortes de entrada, uma conversão maciça das residentes para INDEFINIDA é incompatível com os limites observados. Uma referência antiga pode competir com uma origem nova mesmo quando a própria referência conserva estado e UUID.

| Grupo | Percentual INDEFINIDA após a 1ª e a 2ª onda (denominador fixo) | Saídas da condição na 2ª onda | Entradas na condição entre fronteiras na 2ª onda |
|---|---:|---:|---:|
| 1 | 9.42% → 9.10% (19357) | 62 | 0 |
| 2 | 18.44% → 18.20% (38619) | 90 | 0 |
| 3 | 23.65% → 23.51% (58070) | 81 | 0 |
| 4 | 27.68% → 27.56% (77521) | 90 | 0 |

Em cada um dos 16 cortes de segunda onda, o total de pares publicados alterados coincide com a queda de INDEFINIDA e não há novas origens. Logo todas as alterações entre fronteiras foram saídas de INDEFINIDA. O agregado não discrimina o estado de destino entre REFERENCIA e PROVISORIA nem transições intermediárias. Os perfis de CPF, mãe e nascimento dos pacotes são marginais; não identificam individualmente quem saiu.

**Contraste prospectivo anterior.** No B8 havia 1.761 origens INDEFINIDA entre 19.357, e 2.095 observações pendentes. Para 2.036 dessas observações não havia contraparte em destino de referência; uma tinha contraparte apenas em destino impuro e 58 tinham candidato Gold puro. O recibo não separa ausência na Silver de falta de publicação. Nos cortes 5–8, respectivamente 1, 2, 7 e 4 observações saíram mesmo conservando a vizinhança observada. Em cada corte, todas as saídas registradas tinham decisão própria no destino publicado. Assim também as 14 a tiveram. A tupla de escores não identifica a dependência decisiva. As testemunhas individuais históricas foram descartadas. O contraste e o piloto não preservam a associação entre procedência de cada candidato e mudança de vigência, margem ou referência.

**Fontes conferidas.** Recibo histórico 16083978197, execução 47852208561/1, e contraste 16122926248, execução 47956344275/1, ambos verificados contra o digest GitHub e a origem. A evidência mostra que a entrada de novas origens domina o crescimento líquido nas fronteiras de grupo. A separação dos mecanismos que determinam o desfecho *das novas* requer o nível individual. [Piloto](https://github.com/lucianox777/Jornada/actions/runs/47852208561) · [Contraste](https://github.com/lucianox777/Jornada/actions/runs/47956344275).

**Sobreposição demonstrável de H1 e H2 no 10k prospectivo.** No primeiro corte, todas as 159 observações pendentes estavam sem contraparte em destino de referência. Em 158 o motivo foi ABAIXO_T_LINKAGE, que no scorer exige um melhor candidato efetivamente pontuado. Logo esses 158 casos reuniram ausência de referência verdadeira publicada e presença de candidato pontuado de outra base. No B8, pelo limite de inclusão-exclusão, entre 1.948 e 2.007 das 2.095 pendentes reuniram as duas características (2.036 sem referência verdadeira e 2.007 abaixo do limiar). O cruzamento não prova o que teria sido publicado sem o candidato. A classificação “decisão própria no destino publicado” exige uma linha do run com UUID publicado coincidente; isoladamente ela também não demonstra que o escore individual tenha aprovado a associação.

**Disponibilidade na entrada.** Os grupos são conjuntos disjuntos de pessoas-base completas e a primeira entrega de cada grupo contém uma única origem SMS por base nele admitida. Assim, nos cortes 1, 9, 17 e 25, nenhuma *outra origem* da mesma pessoa-base já havia sido admitida para aquelas novas SMS. Uma referência determinística da própria origem é uma unidade distinta. A proporção de origens novas que terminam INDEFINIDA cresce de 159/4.864 (3,27%) para cerca de 26,8%, 35,6% e 40,1%, embora essa indisponibilidade de outra origem verdadeira se aplique nos quatro cortes. A presença de CPF nas primeiras entregas foi 567/4.864, 621/4.821, 581/4.860 e 608/4.919. A indisponibilidade de contraparte sozinha não distingue a progressão; a atribuição entre composição mais fina e candidatos de bases alheias continua aberta. Por construção, uma referência pura formada exclusivamente por bases dos grupos anteriores nunca é contraparte verdadeira de uma base nova.

### Captura, custódia e critérios de admissão

O PO autorizou o ensaio pequeno hospedado no job integral que detém a permissão de custódia. A revisão de permissões rejeitou a recuperação local do modelo privado pelo gh. No local foram usados controles de dados construídos e o gerador 31709, com dois grupos de 80 bases, 16 ZIPs e 360 versões. O job hospedado fixa um único conjunto de ZIPs e processa as mesmas admissões em duas bases limpas da seed 31709. Compara por corte os sete conjuntos da publicação com a captura adicional ligada e desligada, mediante as normalizações vigentes. A aprovação exige 16 cortes nos dois braços, digests pareados iguais, reconciliação de origens e canais, integridade do índice, da publicação e do recibo. Um ensaio incompleto impede o 20k.

O estudo privativo de cada corte observa a origem após o Processor e antes do linkage, os candidatos do scorer, a evidência Gold, grupos, escores por registro, ranking, margem, referências e canais efetivamente publicados. O gabarito só participa da avaliação. Classifica origens por grupo de admissão e por estado entre cortes, incluindo primeira entrada, reentrada, persistência, saída para REFERENCIA e para PROVISORIA. Distingue contraparte ausente do corpus considerado, ainda não admitida, já presente em Silver sem referência e já presente com referência. A procedência de um candidato deriva das bases que nele tinham vínculo com referência antes da decisão. Destino com bases de ambos os grupos é compartilhado; procedência desconhecida tem categoria própria. Candidatos acrescentados e removidos usam a procedência da fronteira correspondente. O motivo registrado e a disposição de publicação CANDIDATO_SEM_ASSOCIACAO podem coexistir com a falta de uma contraparte verdadeira. Mudanças simultâneas de dependências são relatadas como coincidentes salvo quando há motivo de publicação e vínculo que comprovem a via aplicada.

**Ensaio e medição têm débitos separados.** Para o ensaio pequeno, estimar 24 min de preparo, quatro sequências equivalentes a oito pacotes, capturas e comparação; com 25% e 15 min de encerramento, 45 min previstos e limite de job de 65 min. Para o 20k, as janelas históricas dos grupos 1 e 2 somaram 34,05 min, sem toda a captura nova. Estimar 100 min (12 preparo e selagem, 65 processamento e captura, 18 análise individual, 5 verificação e recibo), 125 min com margem e 15 min de encerramento, total 140 min, limite de job 150 min. O tempo adicional de leitura, armazenamento temporário e análise é incerto. Os dois compromissos máximos somam 215 min, inferiores ao saldo global de 24h38min32s e à parcela P5 de 8h44min06s. Recalcular depois da prova pequena. O watchdog, o descarte e o limite de 330 min continuam vigentes.

Para o 20k, gerar uma única população de 40.000 bases 41709, usar os dois primeiros grupos completos, fixar os hashes de cada pacote e os digests de conteúdo ordenado e canônico por grupo. Conferir os hashes dos dois arquivos científicos individuais da população completa já selados na #2045, o digest do gabarito coincidente com o piloto, a projeção canônica conhecida do primeiro grupo e o digest de composição das 16 entregas históricas (volume, perfis, onda, gestor e estoques). A identidade lógica do segundo grupo decorre da seleção determinística das mesmas bases e da derivação versionada a partir dessas fontes; não existe digest histórico independente do conteúdo individual desse grupo que permita uma comparação direta. A ordem medida é sempre a selada nesta tentativa.

### Prova hospedada de não interferência — VALIDADO na seed 31709

A #2047 integrou o instrumento na master ca6219756a59e7ae90ee9ae3946eefa94885a1d3. A execução pequena 48075551647/1 recebeu os mesmos 16 ZIPs em duas bases descartáveis, cobrindo 160 pessoas-base e 360 versões. Os sete conjuntos de publicação coincidiram, individualmente normalizados, nos 16 cortes. Digest da selagem `aedfed597527c6b573ac453fe5eee333974846184f44d9aa4641845c0d6be857`. Digest da comparação pareada `0ad7f08848a19c5d90eaec5783f9e4356791034bc79351326877f204ea518225`. O recibo agregado 16173274425 foi conferido diretamente contra a origem e o SHA-256 `4c211869b8d09a48cae5315b5960f1b0da1a2fa373c1bd09d7346fda5403fb95`. [Execução](https://github.com/lucianox777/Jornada/actions/runs/48075551647) · [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7519197425).

Entre B3 e B6, duas origens com contraparte em referência permaneceram INDEFINIDA. Uma registrou evidência insuficiente para blocking e a outra, candidato abaixo do limiar. Em B7, duas observações saíram da pendência com candidatos e escores estáveis. A captura registrou propagação na origem, destino publicado coincidente e observação irmã publicada no mesmo destino. Esta realização sustenta a inclusão da publicação e da vigência entre as dependências da reavaliação. A causa individual das 14 saídas históricas permanece em aberto. A pequena população teve zero incidências de candidatos provenientes do grupo anterior. A entrada do segundo grupo no ensaio maior foi pré-registrada para medir essa procedência em carga comparável.

O job pequeno consumiu 9min51s de P5. Medições acumuladas de 23h31min19s, saldo global de 24h28min41s e parcela P5 de 8h34min15s antes do ensaio maior. A engenharia da #2047 consumiu 4h12min46s em 66 jobs executados da candidata, da master e dos dois Diagnostics. B acumulado de 72h27min58s. [Recibo e admissão do 20k](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7519520788).

### Resultado do diagnóstico incremental de 20k — MEDIDO em DEV

A run 48077805253/1 concluiu 16 cortes da ordem B no mesmo SHA da prova pequena, com 20.000 pessoas-base completas, 38.619 origens e 46.659 versões transportadas. O recibo 16182965172 foi verificado contra origem, tentativa, SHA, modelo, ordem, integridade e cobertura. SHA-256 do artefato `7ac8955f47f71e98661ae322846d2ca4f0e6c94e5f66fb21df720c6f1900b249`. Digest da selagem `5accf7142e59cfe326e1c5260ef00ac0d7cbc1270c038f5d6e77e48d0fe5e51d`. Os oito conteúdos canônicos do primeiro grupo coincidiram com a #2045. A ordem individual de linhas diferiu nas oito entregas. O segundo grupo foi reconstruído pelas fontes e pelo plano determinístico descritos no pré-registro. Os resultados individuais referem-se a esta realização prospectiva. [Execução e artefato](https://github.com/lucianox777/Jornada/actions/runs/48077805253) · [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7519520788).

**Entrada do segundo grupo.** Em B1, 159 das 4.864 novas origens terminaram INDEFINIDA (3,27%). Em B9 foram 1.292 das 4.821 (26,80%). Das 1.761 origens já indefinidas em B8, 1.760 persistiram e uma passou a REFERENCIA. O aumento líquido de 1.291 origens reconcilia exatamente o estoque de B9, de 3.052. Em B16 havia 1.759 indefinidas no primeiro grupo e 5.271 no segundo, totalizando 7.030 origens e 8.400 observações pendentes. A tabela discrimina as transições de fronteira. “Primeira” contempla origens que entram nessa condição pela primeira vez.

| Corte | Origens novas admitidas | Primeira INDEFINIDA entre novas | Primeira entre residentes | Reentradas | Persistiram | Saíram para REFERENCIA | Saíram para PROVISORIA | INDEFINIDA G1 | INDEFINIDA G2 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4864 | 159 | 0 | 0 | 0 | 0 | 0 | 159 | 0 |
| 2 | 4723 | 494 | 0 | 0 | 156 | 3 | 0 | 650 | 0 |
| 3 | 4845 | 586 | 0 | 0 | 634 | 16 | 0 | 1220 | 0 |
| 4 | 4925 | 633 | 0 | 0 | 1190 | 30 | 0 | 1823 | 0 |
| 5 | 0 | 0 | 0 | 0 | 1790 | 33 | 0 | 1790 | 0 |
| 6 | 0 | 0 | 0 | 0 | 1782 | 8 | 0 | 1782 | 0 |
| 7 | 0 | 0 | 0 | 0 | 1769 | 13 | 0 | 1769 | 0 |
| 8 | 0 | 0 | 0 | 0 | 1761 | 8 | 0 | 1761 | 0 |
| 9 | 4821 | 1292 | 0 | 0 | 1760 | 1 | 0 | 1760 | 1292 |
| 10 | 4787 | 1407 | 0 | 0 | 3018 | 34 | 0 | 1759 | 2666 |
| 11 | 4845 | 1420 | 0 | 0 | 4371 | 54 | 0 | 1759 | 4032 |
| 12 | 4809 | 1404 | 0 | 0 | 5716 | 75 | 0 | 1759 | 5361 |
| 13 | 0 | 0 | 0 | 0 | 7077 | 43 | 0 | 1759 | 5318 |
| 14 | 0 | 0 | 0 | 0 | 7060 | 17 | 0 | 1759 | 5301 |
| 15 | 0 | 0 | 0 | 0 | 7044 | 16 | 0 | 1759 | 5285 |
| 16 | 0 | 0 | 0 | 0 | 7030 | 14 | 0 | 1759 | 5271 |

**H1 e H2 coexistem.** Todas as 1.292 novas INDEFINIDA de B9 estavam sem referência verdadeira. Para 291 não havia outra origem da mesma base no corpus considerado e para 1.001 a contraparte ainda seria admitida. Em 1.282/1.292 (99,23%) houve candidato de outra base, motivo ABAIXO_T_LINKAGE e disposição CANDIDATO_SEM_ASSOCIACAO. Esta última guarda impede usar o caminho de ausência de candidato para criar uma identidade quando a vigente tem candidato rejeitado. Entre as 1.292, 1.092 encontraram candidatos exclusivamente do grupo anterior, 159 dos dois grupos, 31 apenas do grupo novo e dez nenhum candidato Gold. Entre essas dez, nove registraram candidato Silver não resolvido e uma evidência insuficiente para blocking. Assim, referências do primeiro grupo participaram do caminho observado de 1.251/1.292 origens (96,83%). Em B1, 158 das 159 indefinidas registraram a mesma guarda com candidato de outra base do próprio grupo e uma tinha evidência de blocking insuficiente. A indisponibilidade de contraparte é comum às duas entradas. A oferta de candidatos alheios de estoque anterior distingue a segunda. A comparação observacional entre grupos com pessoas diferentes não identifica quantas origens mudariam de estado se essas referências fossem removidas.

**Contrapartes já admitidas.** Nas 5.271 indefinidas do segundo grupo em B16, 1.282 não tinham outra origem no corpus, 3.933 tinham contraparte na Silver sem referência e 56 tinham contraparte com referência. Dessas últimas, três dispunham apenas de destino impuro e 53 recuperaram candidato puro e ainda permaneceram INDEFINIDA. A perda anterior à pontuação também ocorreu. Em B12, entre as 1.404 novas indefinidas, 18 tinham referência pura ausente dos candidatos e 45 recuperaram candidato puro; 34 registraram margem insuficiente. Esses recortes usam dimensões diferentes e podem se sobrepor.

**H3 e custo.** Em B9, a chegada de G2 adicionou 360 incidências de candidato de G2 às avaliações residentes de G1. Das 2.095 observações reavaliadas, 980 mudaram a vizinhança pontuada e 1.115 conservaram todos os campos de dependência capturados. Houve mudança de ranking em 201, evidência de origem segura em 318, chaves de blocking em 312 e decisão e publicação em uma. As contagens se sobrepõem. A maior parte do aumento das indefinidas nesse corte decorreu das novas admissões. O trabalho sobre o estoque continuou crescendo, inclusive quando a contagem de origens residentes quase não variou. Em B16 foram 8.127 avaliações anteriores entre 8.421 (96,51%) e 25.992 escores Gold relativos às anteriores. Pelo gabarito do corte final, as associações por pares de origens tiveram 21.227 TP, 18 FP e 5.714 FN, com sete destinos mistos, 14 bases afetadas por fusões e 829 bases divididas. A execução teve finalidade diagnóstica.

**Saídas com candidatos e escores constantes.** Os cortes B5–B8 reproduziram as frequências 1/2/7/4, e B13–B16 tiveram 3/2/6/7. Em todas as 32 saídas prospectivas, a decisão individual e a vizinhança pontuada permaneceram estáveis; mudaram a confirmação mais recente, a vigência e a publicação. O motivo publicado registrou propagação na origem e uma observação irmã representativa publicada no mesmo destino. Esse encadeamento demonstra a via operacional na realização selada. As testemunhas privadas da realização histórica das 14 foram descartadas; a coincidência das frequências não comprova identidade individual entre realizações. Para futura avaliação de reavaliação dirigida, seria necessário invalidar as dependências de uma origem antes da decisão quando o pacote altera a confirmação vigente, a observação representativa ou o vínculo estabelecido de uma irmã, além das mudanças de candidatos, evidências e ranking. A publicação observada após o fato serve de verificação, não de sinal prospectivo. As 1.115 avaliações aparentemente estáveis em B9 não constituem economia demonstrada. A reavaliação integral permanece o oráculo, pendentes prova de equivalência por corte e benefício líquido com a manutenção dessas dependências.

**Medição por fase.** Em segundos, a janela observada do Processor inclui a observação pelo cliente. Linkage inclui publicação; índice está contido na publicação. Leituras lógicas são page lookups no intervalo observado. A captura e a carga residente variam entre cortes. Os tempos não isolam o custo causal de uma dependência específica.

| Corte | Versões no pacote | Avaliadas novas | Reavaliadas | Escores Gold das anteriores | Processor (s) | Linkage (s) | Publicação (s) | Índice (s) | Page lookups no linkage | Corte observado (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4864 | 4297 | 0 | 0 | 61.8 | 75.9 | 57.6 | 50.3 | 9110772 | 151.1 |
| 2 | 4723 | 4147 | 159 | 264 | 61.4 | 94.9 | 54.0 | 43.1 | 17083446 | 173.8 |
| 3 | 4845 | 4298 | 650 | 1322 | 61.4 | 113.6 | 55.8 | 42.0 | 23552244 | 196.2 |
| 4 | 4925 | 4308 | 1220 | 2823 | 61.3 | 133.2 | 58.8 | 41.9 | 29560582 | 219.4 |
| 5 | 1041 | 30 | 1823 | 4721 | 31.4 | 88.0 | 30.9 | 22.3 | 19258752 | 143.6 |
| 6 | 979 | 79 | 1818 | 4940 | 31.6 | 88.3 | 30.1 | 21.6 | 19446234 | 144.2 |
| 7 | 1017 | 109 | 1887 | 5361 | 31.3 | 91.2 | 31.4 | 22.0 | 21574726 | 147.6 |
| 8 | 1070 | 131 | 1976 | 5781 | 31.3 | 94.9 | 31.7 | 22.7 | 22732757 | 151.7 |
| 9 | 4821 | 4200 | 2095 | 6506 | 61.3 | 173.8 | 73.6 | 60.2 | 41195875 | 268.3 |
| 10 | 4787 | 4200 | 3386 | 10182 | 61.3 | 220.1 | 69.0 | 49.7 | 61898627 | 317.2 |
| 11 | 4845 | 4220 | 4759 | 14365 | 61.4 | 282.7 | 74.0 | 48.7 | 93884402 | 381.9 |
| 12 | 4809 | 4213 | 6125 | 18724 | 61.3 | 170.0 | 75.1 | 49.4 | 41182592 | 272.1 |
| 13 | 997 | 242 | 7454 | 22900 | 15.2 | 300.3 | 55.2 | 36.9 | 98337781 | 357.0 |
| 14 | 953 | 244 | 7649 | 23987 | 15.2 | 297.9 | 50.9 | 37.0 | 97610271 | 357.0 |
| 15 | 1000 | 276 | 7874 | 24980 | 31.4 | 306.6 | 55.1 | 36.1 | 100957225 | 381.5 |
| 16 | 983 | 294 | 8127 | 25992 | 31.4 | 313.5 | 51.6 | 37.7 | 102087350 | 389.4 |

O maior RSS agregado observado no host durante Processor ou drain foi de 9.684.484.096 bytes; o menor espaço livre entre os fins de fase registrados foi de 82.769.797.120 bytes. O job consumiu 1h11min38s, frente a 2h20min previstos. Com os dois ensaios debitados, A acumula 24h42min57s de medições, saldo global de 23h17min03s e parcela P5 de 7h22min37s. O total com a engenharia contabilizada até a #2047 é 97h10min55s. Estado privado descartado. Os limites históricos de B17 e B25 continuam vigentes; este ensaio termina em B16.
