# Blocos grandes no avaliador em lote · diagnóstico DEV

**GOV-V9-BLOCOS-1931-20261228 · DECIDIDO pelo PO em 28/12/2026 · [#1931](https://github.com/lucianox777/Jornada/issues/1931).** Complementa a [curva de escala em lote](Curva_Lote_1931_20261227.md). A [medição anterior](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8149277051) encontrou em 400 mil bases 62,17% dos falsos vínculos por fonte na faixa de 50 ou mais candidatos, com 26,02% das fontes. Pergunta do estudo — exigir mais evidência ou margem nessa região reduz a inclinação do FDR sem custo desproporcional em recall?

A decisão autoriza a [ferramenta offline](../tools/Rescore1931/) e uma matriz manual em [workflow próprio](../../.github/workflows/v9-rescore-1931.yml). Mantém a [v9.2.0](Perfil_DEV_G4_1931_20261226.md), o #38 original e o encerramento da recalibração. O prior livre é uma referência descritiva. Nenhuma regra de produto é alterada. Sem treino, recalibração, TEST, pipeline, dados reais ou ativação.

## Entradas e controle

A [release sintética](https://github.com/lucianox777/Jornada/releases/tag/dados-sinteticos-52206547812) fixa os dez ZIPs por [SHA-256](../tools/Rescore1931/inputs.sha256). O script verifica o ZIP e as somas internas. Cada direção fornece as evidências do #38. Reconciliar soma dos termos, logística, escores de oito casas e abstenções TF. Usar o escore contratual arquivado para preservar o arredondamento. Conferir o predicado G4 por vetor. Manter o grau distinto n anterior a TF e ao veto. Reconstruir os grupos sem consultar rótulo de verdade nem o grupo arquivado.

A guarda de compatibilidade do complete-link requer primeiro e último tokens literais, mãe e data. O vetor nominal usa o sobrenome de conteúdo, que pode diferir do último token. Por isso o gerador congelado recupera as observações da mesma seed e perfil, com SHA-256 obrigatório igual ao manifesto. Reutilizam-se todas as arestas arquivadas, sem regenerar blocking nem recalcular comparações textuais. O núcleo BuildDev recebe apenas as arestas capazes de atender ao piso bilateral original de 0,99, preservando a ordem, o limite 16 e a verificação de todos os pares internos. A resolução considera também candidatos mais fracos e preserva o concorrente ao calcular margem.

**IMPLEMENTADO.** Para reproduzir a prova a partir de Solution, compilar em Release o gerador parametrizado e tools/Rescore1931. Executar `bash tools/Rescore1931/prove.sh DIRETORIO_DOS_ZIPS DIRETORIO_NOVO`. O modo prove recusa qualquer diferença de grupo ou campo da decisão, de digest canônico das arestas ou decisões, de contagem por faixa, de FDR ou recall nas duas unidades. As referências demographic-primary mantêm G4 desligado. A grade usa só SP_DECADE_TWINS_V1 com G4.

## Pré-especificação do experimento

- R1 exige LogOdds ≥ ln(19) + a ln(max(1, n/n0)), a em {0,25 | 0,5 | 1}, n0 em {10 | 20 | 50}.
- R2 mantém margem 0,5 abaixo de n0 e exige M a partir de n0. M em {1 | 2 | 3}, n0 em {20 | 50 | 100}.
- R3 cruza por produto cartesiano as duas fronteiras de Pareto da seed 08, cada uma calculada na respectiva família completa. Minimizar FDR por pares e maximizar recall por fonte. Domínio exige ao menos uma melhora estrita. Preservar empates.
- Referências fora da escolha — atual e prior livre. Neste último, substituir o logit do prior por −ln(n−1) quando n ≥ 2, preservando o prior global para n = 1. Recalcular posterior e LogOdds contratuais antes de agrupar. Grau zero continua sem candidato.

Operacionalização prévia à medição. Após G4 e antes de agrupar, as restrições adicionais da regra incidem em cada direção, com o n da respectiva fonte. Na faixa agravada da R2, comparar a aresta com o melhor outro registro pontuado e não vetado, sem exigir margem quando não há rival. Aresta de grupo requer ambas as direções elegíveis. Fora da faixa, vale o contrato original, cuja margem 0,5 é aplicada após colapsar por grupo. Na resolução final, aplicar o limiar e a margem da regra ao melhor e ao segundo grupo, sem ocultar o concorrente abaixo do limiar. Nenhuma regra nova altera a ordenação dos empates.

Escolha em 400 mil na seed 2026122708 pelo menor FDR por pares entre as regras com perda líquida de recall por fonte ≤ 0,5 ponto ante a atual. Comparações por produtos inteiros. Empate exato usa maior recall por fonte e depois ID ordinal para reprodutibilidade. Conjunto vazio fica sem escolha. Congelar as fronteiras e a escolha no artefato da primeira tarefa antes das demais. Seeds 00/02/04/06 completam a curva par. Confirmação sem reajuste nas seeds 01/03/05/07/09. Prefixo 20261227, tamanhos 25, 50, 100, 200 e 400 mil. Sem somar referências sem G4 às curvas.

Relatar por tamanho e paridade os FDR e recalls por fonte e par, abstenções, conflitos, falsos evitados e verdadeiros perdidos por faixa de n, entradas novas e separação de gêmeos. Faixas por limite inferior 0, 1, 2, 5, 10, 20, 50, 100. Os deltas por fonte comparam desfechos da mesma fonte. Pares são comparados como conjuntos não ordenados entre gestores. Expoentes log-log e incrementos consecutivos em pontos percentuais, sem imputar zeros. O lote não reproduz cascata, amplificação nem estoque. A confirmação no pipeline exigiria mandato próprio para 40k. Medições das variantes pendentes de pré-registro e despacho, sem adoção.

## Prova local de 28/12 · VALIDADO apenas o controle

Os dez ZIPs conferiram com os digests da release e os 16 arquivos sintéticos regenerados coincidiram com os hashes de observações. As 16 comparações passaram sem diferença de grupo, decisão, digest ou métrica. Soma das células — 4.430.515 decisões, 74.871.456 pares e 3.091.873 grupos. D indica décadas com G4, R indica demographic-primary sem G4. Os dois dígitos completam a seed 20261227xx.

| Célula | Fontes | Arestas | Grupos | FP fonte | FP pares |
|---|---:|---:|---:|---:|---:|
| D00 | 42237 | 91006 | 29560 | 11 | 13 |
| R00 | 42351 | 74584 | 29586 | 8 | 8 |
| D01 | 42623 | 91941 | 29735 | 16 | 15 |
| R01 | 42623 | 78195 | 29721 | 2 | 3 |
| D02 | 85295 | 326940 | 59663 | 47 | 43 |
| D03 | 85375 | 318855 | 59505 | 43 | 48 |
| D04 | 170199 | 1169641 | 118628 | 132 | 135 |
| R04 | 170335 | 912053 | 118743 | 95 | 100 |
| D05 | 170804 | 1147812 | 119126 | 141 | 150 |
| R05 | 170797 | 893039 | 119376 | 103 | 115 |
| D06 | 340436 | 4537752 | 237935 | 526 | 576 |
| D07 | 340924 | 4490786 | 237658 | 563 | 598 |
| D08 | 681342 | 17316978 | 475726 | 1818 | 1905 |
| R08 | 681296 | 13263488 | 475694 | 1152 | 1232 |
| D09 | 682027 | 17063372 | 475662 | 1867 | 1942 |
| R09 | 681851 | 13095014 | 475555 | 1203 | 1250 |
