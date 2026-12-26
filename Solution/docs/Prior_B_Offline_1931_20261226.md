# Prior por número de registros candidatos · #1931 · 26/12/2026

**PARADO na Parte 1.** Em décadas, o Runner evitaria 22 dos 110 vínculos falsos, mas criaria 73 novos. O saldo foi **−51 (−46,36%)** frente ao mínimo de **+22 (+20%)**. Logo, 110 → 161 falsos. O recall estimado de pares caiu 0,102 p.p., dentro de 0,25 p.p. As condições eram conjuntas. A primeira, por si, impede a Parte 2. Nenhuma implementação do braço, run de linkage ou adoção.

**GOV-V9-PRIOR-B-1931-20261226 · DECIDIDO pelo PO.** Mandato de 26/12 e [especificação de B](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7993886922). Recalibração dos pesos adiada. O PO autorizou ajustar apenas os limites do prior nos arquivos sintéticos e condicionou a etapa dinâmica ao saldo do Runner em décadas e à perda de recall. [Congelamento antes da leitura de décadas neste estudo](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8095490796). O [plano de recalibração](Plano_Recalibracao_V9_1931_20261226.md) continua proposta. Vigente em DEV a [v9.2.0 com G4](Perfil_DEV_G4_1931_20261226.md). TEST lacrado. Resultado **MEDIDO offline**, sem validação independente de uma política.

**Decisão de integridade e alcance.** Dados exclusivamente sintéticos e modelos e arquivos derivados deixam de exigir sigilo ou custódia especial. Permanece a identificação por digest para reprodução. Prevalece neste âmbito sobre as exigências correspondentes da [custódia anterior](Decisao_GOV_V9_Custodia_Vencedor38_20261125.md). Dados reais ou mistos, HML, PROD, segredos e credenciais ficam fora dessa dispensa. Nenhuma mudança de workflow, acesso, parâmetro do #38, filho D3, configuração, pesos, TF, limiar ou margem.

## Mecanismo e estabilidade

O prior global implícito era 0,245247. Para um único registro, o ajuste atribui 0,782854, elevando o LogOdds em 2,4065. A prevalência média de verdade entre todos os pares de n=1 não representa a precisão dos vínculos marginais que passaram a cruzar o limiar. Em décadas, entre os novos vínculos do Runner com n=1, **64 eram verdadeiros e 60 falsos**. Sozinho, esse estrato produz mais erros que os 22 evitados em todos os blocos. Dos 73 novos falsos, 24 envolvem o irmão no destino. Nos blocos com cinco registros ou mais o sinal do deslocamento é negativo. Em controle o saldo também foi −51 (11 evitados e 62 novos).

Cada n é o tamanho da chamada bilateral, contado em registros distintos após o filtro de autoridade e antes de G4 e do máximo por pessoa. No CPF, o ranking e a conferência adicional das vigentes têm conjuntos próprios. Contam-se uma vez por chamada os pares direcionais realmente avaliados, inclusive reavaliações e as duas direções de Silver. T indica mesma base sintética, F indica bases distintas. Ausência de registro não recebe escore. O campo n bruto do JSON conta pessoas em Gold e não serve diretamente para o ajuste. Reconciliados os IDs distintos em Records com SecureRecords, ComparedRecords e ScoreableRecords nas duas rotas Gold, sem lacuna. Silver usa os vizinhos distintos. A segunda chamada CPF usa as observações distintas em Current de todas as candidatas, incluindo OutsideB1.

| Ajuste | Pares T / F | L | U | Perda mínima | Perda com limites do outro perfil |
|---|---:|---:|---:|---:|---:|
| Controle, único usado | 38.550 / 205.576 | 1/64 | 21.332/27.249 | 65.023,564 | 65.647,554 |
| Décadas, só estabilidade | 41.461 / 293.859 | 1/104 | 19.120/27.835 | 86.226,449 | 86.943,453 |

No controle, 217.645 pares vieram do Runner, 14.050 da primeira avaliação CPF, 6.549 das 1.595 verificações adicionais das vigentes e 5.882 de Silver. Essas verificações adicionais entram na perda somente quando acionadas no caminho observado. No replay, recalcular a conferência para quem passa a satisfazer seus pré-requisitos. A exposição por n do CPF usa o tamanho da competição inicial. Não contar a revalidação como vínculo adicional.

Ajuste por enumeração dos intervalos delimitados por 1/n. Para cada prefixo saturado em U e sufixo saturado em L, usar as proporções T/(T+F) agrupadas e projetadas nos intervalos admissíveis, incluindo fronteiras e L=U. Minimizar a soma de −T log p − F log(1−p) com p = clamp(1/n,L,U). As fronteiras internas comuns são contadas só uma vez. Os mínimos coincidentes nas fronteiras representam o mesmo par de limites. O ajuste inverso reduz U em 9,595 p.p. e L em 38,46% relativos. Há apenas 199 pares acima de n=64 no controle. A cauda e a mistura de rotas limitam o transporte. Sem seleção pela inversão.

## Contraste de decisões

Preservados os termos arquivados, incluindo BothTf, e o arredondamento a oito casas. Recalculados agrupamento completo e competição Silver, máximo elegível por pessoa, G4, limiar 0,95, margem 0,5, b1, conflitos de grupo r1, restrições CPF e vigentes. A ausência por G4 não cria identidade. Conferidos os 64 cortes, cabeçalhos e hashes dos gzip, agregados por replay, grupos, vencedores, vínculos e exposição observada e histórica. Uma segunda contagem pelos cruzamentos do logit do limiar a partir do escore arquivado confirmou os quatro saldos do Runner.

**B** usa o ajuste de controle nos dois perfis. **Livre** usa 1/n por registro para n≥2, mantendo o global em n=1. **Arquivo** reproduz priorByN sem limites gravado originalmente com número de pessoas em Gold e conjunto principal também na revisão CPF. A diferença de unidade importa. O saldo líquido de falsos do Runner em décadas é +6 no arquivo, +9 livre e −51 em B. Mesmo as alternativas descritivas ficam aquém de +22. Não se escolhe outra após o resultado.

FE = falsos evitados, VP = verdadeiros perdidos, NF e NV = novos falsos e verdadeiros. Trocas indicam mudança de vencedor entre dois presentes e mudança entre dois vínculos. A verdade exige destino puro da mesma base. Rotas não se somam. Silver é auxiliar. Uma pessoa pode ser reavaliada, logo os totais são eventos.

|Perfil|Rota|Prior|F / V originais|FE|VP|NF|NV|Trocas melhor / vínculo|
|---|---|---|---|---|---|---|---|---|
|Controle|runner|B|47 / 32279|11|9|62|117|0 / 0|
|Controle|runner|Livre|47 / 32279|11|9|13|15|0 / 0|
|Controle|runner|Arquivo|47 / 32279|10|8|5|18|0 / 0|
|Controle|cpf|B|5 / 1588|3|1|1|1|0 / 0|
|Controle|cpf|Livre|5 / 1588|3|1|0|0|0 / 0|
|Controle|cpf|Arquivo|5 / 1588|2|1|0|0|0 / 0|
|Controle|silver|B|0 / 944|0|0|2|6|0 / 0|
|Controle|silver|Livre|0 / 944|0|0|0|1|0 / 0|
|Controle|silver|Arquivo|0 / 944|0|0|0|1|0 / 0|
|Décadas|runner|B|110 / 32154|22|19|73|73|0 / 0|
|Décadas|runner|Livre|110 / 32154|22|19|13|9|0 / 0|
|Décadas|runner|Arquivo|110 / 32154|18|15|12|10|0 / 0|
|Décadas|cpf|B|8 / 1572|3|3|0|1|0 / 0|
|Décadas|cpf|Livre|8 / 1572|3|3|0|0|0 / 0|
|Décadas|cpf|Arquivo|8 / 1572|1|3|0|0|0 / 0|
|Décadas|silver|B|1 / 3110|0|0|39|4|0 / 0|
|Décadas|silver|Livre|1 / 3110|0|0|9|0|0 / 0|
|Décadas|silver|Arquivo|1 / 3110|0|0|9|0|0 / 0|

### B por rota, faixa de n e condição da fonte

G designa uma fonte com irmão gêmeo no gabarito, N as demais. A coluna final restringe os erros à presença efetiva do irmão no destino. Faixas sem avaliações são omitidas. Todas as trocas de vencedor e de vínculo foram zero também em cada estrato. A inclusão e a recusa não são trocas.

|Perfil|Rota|n|Fonte|Aval.|F / V originais|FE|VP|NF|NV|Irmão FE / NF|
|---|---|---|---|---|---|---|---|---|---|---|
|Controle|runner|0|N|23561|0 / 0|0|0|0|0|0 / 0|
|Controle|runner|1|N|23317|7 / 18790|0|0|49|102|0 / 0|
|Controle|runner|2-4|N|14043|9 / 8683|0|0|13|15|0 / 0|
|Controle|runner|5-9|N|4999|5 / 2780|0|0|0|0|0 / 0|
|Controle|runner|10-19|N|2502|9 / 1066|1|3|0|0|0 / 0|
|Controle|runner|20-37|N|2149|12 / 687|9|4|0|0|0 / 0|
|Controle|runner|38+|N|720|5 / 273|1|2|0|0|0 / 0|
|Controle|cpf|0|N|3246|0 / 0|0|0|0|0|0 / 0|
|Controle|cpf|1|N|1491|0 / 978|0|0|1|1|0 / 0|
|Controle|cpf|2-4|N|1059|1 / 390|0|0|0|0|0 / 0|
|Controle|cpf|5-9|N|374|0 / 116|0|0|0|0|0 / 0|
|Controle|cpf|10-19|N|195|1 / 63|1|0|0|0|0 / 0|
|Controle|cpf|20-37|N|123|3 / 35|2|0|0|0|0 / 0|
|Controle|cpf|38+|N|31|0 / 6|0|1|0|0|0 / 0|
|Controle|silver|0|N|68420|0 / 0|0|0|0|0|0 / 0|
|Controle|silver|1|N|1623|0 / 556|0|0|2|5|0 / 0|
|Controle|silver|2-4|N|983|0 / 315|0|0|0|1|0 / 0|
|Controle|silver|5-9|N|256|0 / 70|0|0|0|0|0 / 0|
|Controle|silver|10-19|N|9|0 / 3|0|0|0|0|0 / 0|
|Décadas|runner|0|G|488|0 / 0|0|0|0|0|0 / 0|
|Décadas|runner|0|N|20404|0 / 0|0|0|0|0|0 / 0|
|Décadas|runner|1|G|2439|9 / 197|0|0|23|0|0 / 23|
|Décadas|runner|1|N|19885|1 / 15556|0|0|37|64|0 / 0|
|Décadas|runner|2-4|G|1266|19 / 348|0|0|1|0|0 / 1|
|Décadas|runner|2-4|N|15383|23 / 9101|0|0|12|9|0 / 0|
|Décadas|runner|5-9|G|337|3 / 106|1|0|0|0|1 / 0|
|Décadas|runner|5-9|N|7712|19 / 3937|3|1|0|0|0 / 0|
|Décadas|runner|10-19|G|164|1 / 54|0|0|0|0|0 / 0|
|Décadas|runner|10-19|N|3753|15 / 1778|7|3|0|0|0 / 0|
|Décadas|runner|20-37|G|47|1 / 21|0|0|0|0|0 / 0|
|Décadas|runner|20-37|N|2191|9 / 729|5|7|0|0|0 / 0|
|Décadas|runner|38+|G|36|1 / 11|1|0|0|0|0 / 0|
|Décadas|runner|38+|N|1134|9 / 316|5|8|0|0|0 / 0|
|Décadas|cpf|0|G|50|0 / 0|0|0|0|0|0 / 0|
|Décadas|cpf|0|N|2795|0 / 0|0|0|0|0|0 / 0|
|Décadas|cpf|1|G|42|0 / 11|0|0|0|0|0 / 0|
|Décadas|cpf|1|N|1405|1 / 841|0|0|0|1|0 / 0|
|Décadas|cpf|2-4|G|41|3 / 23|0|0|0|0|0 / 0|
|Décadas|cpf|2-4|N|1113|1 / 400|1|0|0|0|0 / 0|
|Décadas|cpf|5-9|G|21|0 / 5|0|0|0|0|0 / 0|
|Décadas|cpf|5-9|N|568|0 / 167|0|1|0|0|0 / 0|
|Décadas|cpf|10-19|G|12|0 / 4|0|0|0|0|0 / 0|
|Décadas|cpf|10-19|N|281|2 / 74|1|0|0|0|0 / 0|
|Décadas|cpf|20-37|G|1|0 / 1|0|0|0|0|0 / 0|
|Décadas|cpf|20-37|N|106|1 / 30|1|1|0|0|0 / 0|
|Décadas|cpf|38+|G|1|0 / 1|0|0|0|0|0 / 0|
|Décadas|cpf|38+|N|56|0 / 15|0|1|0|0|0 / 0|
|Décadas|silver|0|G|2691|0 / 0|0|0|0|0|0 / 0|
|Décadas|silver|0|N|66589|0 / 0|0|0|0|0|0 / 0|
|Décadas|silver|1|G|1343|0 / 1115|0|0|6|0|0 / 6|
|Décadas|silver|1|N|2032|1 / 596|0|0|24|4|0 / 0|
|Décadas|silver|2-4|G|726|0 / 674|0|0|1|0|0 / 1|
|Décadas|silver|2-4|N|1272|0 / 456|0|0|8|0|0 / 0|
|Décadas|silver|5-9|G|15|0 / 14|0|0|0|0|0 / 0|
|Décadas|silver|5-9|N|369|0 / 116|0|0|0|0|0 / 0|
|Décadas|silver|10-19|G|2|0 / 2|0|0|0|0|0 / 0|
|Décadas|silver|10-19|N|159|0 / 107|0|0|0|0|0 / 0|
|Décadas|silver|20-37|N|41|0 / 30|0|0|0|0|0 / 0|

## Exposição no corte 32

Um episódio é uma dupla de bases no mesmo destino. Contar seus FP ativos uma única vez se todas as decisões identificadas que abriram o episódio deixarem de escolher aquele destino. A coluna final restringe a exposição aos pares de irmãos gêmeos. Trata-se de exposição bruta. Não descontar automaticamente esses FP do estoque. A rota Silver só intervém via agrupamento.

|Perfil|Abertura|Observados episódios / FP|Arquivo|Livre|B|B entre irmãos|
|---|---|---|---|---|---|---|
|Controle|PROBABILISTIC|37 / 160|12 / 43|13 / 46|13 / 46|0 / 0|
|Controle|CPF_FIRST|5 / 19|2 / 10|3 / 13|3 / 13|0 / 0|
|Décadas|PROBABILISTIC|73 / 414|14 / 90|17 / 102|17 / 102|1 / 9|
|Décadas|CPF_FIRST|6 / 38|1 / 8|2 / 12|2 / 12|0 / 0|

## Curvas acumuladas e limites

**Decisões do Runner.** FDR = falsos / vínculos. Recall condicional = vínculos verdadeiros / avaliações com a base correta entre os candidatos, incluindo destinos mistos no denominador. Contagem cumulativa de avaliações. Não é recall de pares nem mede perdas anteriores ao blocking.

|Perfil|Bases|Com contraparte|FDR observado → B|Recall condicional observado → B|
|---|---|---|---|---|
|Controle|10k|8164|0,0247% → 0,0493%|99,1058% → 99,4243%|
|Controle|20k|16232|0,0374% → 0,0929%|98,8911% → 99,3655%|
|Controle|30k|24419|0,0744% → 0,1646%|98,9516% → 99,3530%|
|Controle|40k|32617|0,1454% → 0,3017%|98,9637% → 99,2948%|
|Décadas|10k|8156|0,0742% → 0,0617%|99,0559% → 99,2521%|
|Décadas|20k|16180|0,2059% → 0,2860%|98,8566% → 99,1162%|
|Décadas|30k|24360|0,2610% → 0,3880%|98,8424% → 99,0722%|
|Décadas|40k|32588|0,3409% → 0,4974%|98,6682% → 98,8339%|

**Pares de versões, estimativa local sem cascata.** Reconstituir os destinos observados e reconciliar TP e FP com cada recibo. Para cada versão com decisão alterada e destino observado correspondente, substituir apenas o vínculo direto pelo da simulação, inclusive recusa. Preservar atribuições incompatíveis com essa substituição, vínculos protegidos, criações e propagações já publicadas. Conservar a diferença enquanto o destino original persistir e não houver reavaliação que a substitua. Não imputar publicação Silver independente. Recontar pares no estoque assim modificado. FDR = FP/(TP+FP), recall = TP/pares verdadeiros do gabarito, inclusive perdas. A coluna Δv conta versões substituídas nesse retrato. Na aplicação a uma versão resolvida, exigir que o vínculo original coincida com o destino atual e venha da rota CPF ou do método LINKAGE_PROBABILISTICO. No caso não resolvido, testar o vínculo novo apenas com destino corrente e vínculo original nulos. Não prever o resultado SQL de uma reavaliação nem reconstruir candidatos futuros. É uma aproximação da exposição direta, sensível às substituições posteriores.

|Perfil|Bases|Pares verdadeiros|Δv|TP observado → B|FP observado → B|FDR observado → B|Recall observado → B|
|---|---|---|---|---|---|---|---|
|Controle|10k|23973|0|23295 → 23295|7 → 7|0,0300% → 0,0300%|97,1718% → 97,1718%|
|Controle|20k|47171|2|45983 → 45978|24 → 23|0,0522% → 0,0500%|97,4815% → 97,4709%|
|Controle|30k|70604|11|68932 → 68919|61 → 45|0,0884% → 0,0653%|97,6319% → 97,6134%|
|Controle|40k|94248|28|91898 → 91860|179 → 148|0,1944% → 0,1609%|97,5066% → 97,4663%|
|Décadas|10k|23953|2|23211 → 23206|17 → 14|0,0732% → 0,0603%|96,9023% → 96,8814%|
|Décadas|20k|47152|12|45852 → 45828|98 → 89|0,2133% → 0,1938%|97,2430% → 97,1921%|
|Décadas|30k|70641|27|68773 → 68712|253 → 213|0,3665% → 0,3090%|97,3556% → 97,2693%|
|Décadas|40k|94385|50|91791 → 91695|452 → 374|0,4900% → 0,4062%|97,2517% → 97,1500%|

Expoente descritivo da taxa = log(FDR40/FDR10)/log(4). Não ajustar como se os cortes fossem independentes.

|Perfil|Série|Observado|Arquivo|Livre|B|
|---|---|---|---|---|---|
|Controle|Pares|1,347|1,196|1,170|1,210|
|Controle|Runner|1,278|1,197|1,308|1,307|
|Décadas|Pares|1,372|1,401|1,372|1,376|
|Décadas|Runner|1,100|1,191|1,170|1,505|

A exposição bruta de B no controle atinge 16 dos 42 episódios e 59 dos 179 FP. Em décadas, 19 de 79 episódios e 114 de 452 FP, incluindo um dos 21 episódios de irmãos (9 de 119 FP).

**Interpretação.** A projeção local pode reduzir pares falsos e ainda aumentar decisões falsas. Por exemplo, em décadas apenas 50 versões recebem substituição direta no estoque final. Decisões repetidas, vínculos de publicação diferente e efeitos futuros não viram uma substituição por evento. Para n=1 a regra sem limites conservava o prior global. O novo teto eleva a chance de associação nessa faixa. O ganho em blocos grandes não compensa esse efeito. Em décadas a inclinação dos pares permanece próxima à observada. Não há evidência de estabilização, certificação ou autorização para testar outra fórmula.

## Rastreabilidade

Ambas as execuções em `863e7cd468fa520e1375022c6b8aa39d812e6964`, master, tentativa 1, seed 41709, ordem B, perfil G4. ZIPs conferidos contra os digests da API. Os arquivos antigos identificam o comportamento G4 incorporado à v9.2.0, não o SHA da release.

|Perfil|Run|Artefato|SHA-256 do ZIP|
|---|---|---|---|
|Controle|[51688784565/1](https://github.com/lucianox777/Jornada/actions/runs/51688784565)|17833718373|`9dad5ba7e4e64bce24474f7bd9318c04624819c94414fa8b76b7e491df4fa4e4`|
|Controle|[51688784565/1](https://github.com/lucianox777/Jornada/actions/runs/51688784565)|17833378751|`4ed97b81400f1fe18fcd104cf644e587d894cefd04701345a48efb64e6a497ae`|
|Décadas|[51688739647/1](https://github.com/lucianox777/Jornada/actions/runs/51688739647)|17822676545|`ba9ba44c97781e1f8d870425073823eb13b72eec960dea4e2afd043cd561ca72`|
|Décadas|[51688739647/1](https://github.com/lucianox777/Jornada/actions/runs/51688739647)|17822239263|`4eb49543832e2dbfb4c91c1d454eca0143e0c23a38972f886214342b501d9ee5`|

### Censo reproduzível da estimação

Uma linha por n positivo e observado em pelo menos um painel. Controle com 244.126 pares nas chamadas, décadas com 335.320. Sem correção por dependência por se tratar de otimização descritiva. Não há afirmação de precisão estatística. O arquivo de décadas já havia orientado hipóteses anteriores. O congelamento separa o ajuste desta análise, sem tornar a amostra cega. O global, os extremos e as prevalências são propriedades de universos diferentes.

|n|Controle T|Controle F|Décadas T|Décadas F|
|---|---|---|---|---|
|1|21332|5917|19120|8715|
|2|6409|11229|7243|13045|
|3|3097|10580|4090|14309|
|4|1851|10853|2288|13816|
|5|1193|8417|1626|12574|
|6|863|8023|1140|12006|
|7|567|6314|946|11528|
|8|381|5643|655|9777|
|9|397|5507|580|9320|
|10|248|4392|420|7570|
|11|203|4175|409|7951|
|12|161|3751|320|7108|
|13|133|3910|244|6126|
|14|133|3885|222|5602|
|15|90|2925|187|5078|
|16|95|3521|124|4804|
|17|102|3706|150|4712|
|18|55|2753|174|4650|
|19|68|3447|131|3612|
|20|93|4207|106|3834|
|21|65|3190|98|4186|
|22|38|2118|89|4179|
|23|72|4689|99|3926|
|24|30|1938|77|3763|
|25|43|3657|49|3951|
|26|46|2840|76|4006|
|27|63|4014|47|4084|
|28|37|3519|42|3402|
|29|49|3605|33|2751|
|30|56|3964|25|2285|
|31|30|3690|45|3675|
|32|43|5237|24|3208|
|33|59|4099|46|3452|
|34|44|3900|31|3335|
|35|16|2119|43|4017|
|36|16|3332|27|3933|
|37|54|3128|35|2851|
|38|39|3381|8|942|
|39|38|3628|21|2046|
|40|36|3564|17|1623|
|41|20|2399|22|2766|
|42|34|2696|14|2002|
|43|24|1997|18|1745|
|44|25|2351|21|2267|
|45|14|2101|18|2907|
|46|19|2419|17|2283|
|47|9|837|8|2295|
|48|11|1285|22|2378|
|49|7|1120|8|3324|
|50|7|1043|6|1794|
|51|9|909|11|2437|
|52|5|411|17|2011|
|53|9|1104|10|2163|
|54|0|54|8|1288|
|55|0|715|16|1799|
|56|0|504|11|2285|
|57|0|57|6|1875|
|58|1|57|7|2023|
|59|0|59|1|943|
|60|0|0|5|1255|
|61|4|179|3|729|
|62|0|0|6|862|
|63|0|0|2|817|
|64|3|317|15|1777|
|65|2|128|3|712|
|66|0|0|2|658|
|67|0|0|0|268|
|68|0|0|14|2026|
|69|2|67|6|1305|
|70|0|0|5|1185|
|71|0|0|2|566|
|72|0|0|2|286|
|73|0|0|21|1877|
|74|0|0|6|586|
|75|0|0|2|448|
|76|0|0|8|752|
|77|0|0|0|77|
|78|0|0|1|233|
|79|0|0|1|631|
|80|0|0|1|159|
|81|0|0|0|162|
|82|0|0|1|81|
|84|0|0|0|1008|
|85|0|0|3|167|
|86|0|0|1|85|
|88|0|0|0|528|
|91|0|0|0|273|
|93|0|0|1|371|
|98|0|0|0|294|
|99|0|0|0|297|
|102|0|0|0|306|
|104|0|0|0|624|
|119|0|0|2|117|
