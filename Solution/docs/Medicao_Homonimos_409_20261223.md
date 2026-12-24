# Homônimos, blocos e qualidade cadastral · #409 e #1931

**GOV-V9-HOMONIMOS-409-20261223 · PO · 23/12/2026 · DECIDIDO.** O PO autorizou construir o [kit local](../tools/Homonimos409/) e medir a linha sintética em quatro tamanhos. O objetivo é avaliar a exposição a homônimos antes de interpretar as fusões de [#1931](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7951978742). Complementa a [decisão sobre C e proposta de B](Resultado_Fusoes_1931_20261223.md). A [#409](https://github.com/lucianox777/Jornada/issues/409) permanece aberta para medição real representativa e autorizada. Perfil DEV v9.1.0 preservado. Sem linkage incremental, calibração, campanha de escala operacional ou acesso a bases institucionais, #38 ou painel TEST lacrado.

**Emenda municipal do PO de 23/12/2026 · GOV-409-SIGILO-MUNICIPAL-20261223 · DECIDIDO e IMPLEMENTADO.** Para o kit das Secretarias o PO adota o mínimo municipal de dez do critério de sigilo de nomes do Censo 2022. Substitui apenas neste kit a aplicação provisória do precedente sintético de cinco. A regra abrange totais, complementos, diferenças e suporte. A classe experimental do calibrador não é alterada. Sem autorização para medir dados pessoais. A versão anterior da #2121 permanece no histórico e não deve ser utilizada para novas liberações.

**MEDIDO em sintético e reeditado sem nova geração.** [Curvas municipais em JSONL](Curvas_Homonimos_409_20261223.txt), quatro linhas em ordem crescente. SHA-256 `788b8f32ba0b7d9f7e576446b8f67c61876a1cc7003ae624cc02d20a9457b64f`. [Protocolo do custodiante](Protocolo_Custodiante_409.md). A reedição lê exclusivamente o agregado de SHA fixado no commit anterior. Ignora detalhes cuja proteção não possa ser comprovada. Não recompõe células históricas retidas.

## Resultados municipais por faixa

As populações são tamanhos do desenho. **Cada valor publicado v representa o intervalo inteiro de v até v+9**. R retém inclusive zeros e complementos. Somar limites inferiores não fornece o total exato. Nas tabelas, a barra separa a faixa do numerador da faixa do denominador. Não dividir seus limites inferiores para publicar taxas exatas.

Uma pessoa contribui uma vez pela primeira versão observada em ordem de onda e gestor. Cada combinação requer todos os campos presentes. Cada chave de n pessoas produz n(n−1)/2 pares não ordenados.

| População | Pessoas com nome repetido | Pares de nome | Nome e nascimento, pares / elegíveis | Com mãe também, pares / elegíveis |
|---:|---:|---:|---:|---:|
| 10.000 | 330 | 420 | R / 9.910 | R / 9.410 |
| 40.000 | 2.710 | 7.560 | R / 39.600 | R / 37.650 |
| 100.000 | 9.340 | 42.050 | R / 98.990 | R / 94.120 |
| 1.000.000 | 180.890 | 4.292.130 | 140 / 990.090 | R / 940.520 |

**Exposição por passe.** Prenome e ano, último token e fonética da mãe, fonética do nome e último token da mãe. O bloco estático inclui a própria pessoa. Os demais membros não equivalem aos candidatos de uma consulta incremental, sujeitos a ordem, aliases e união de passes. Não somar passes sobrepostos.

| População | P_FIRST_BIRTH_YEAR | P_LAST_M_PHON | P_PHON_M_LAST |
|---:|---:|---:|---:|
| 10.000 | 2.770 / 9.910 | 110 / 9.490 | R / 9.490 |
| 40.000 | 20.180 / 39.600 | 980 / 38.030 | 160 / 38.030 |
| 100.000 | 65.140 / 98.990 | 3.900 / 95.070 | 760 / 95.070 |
| 1.000.000 | 864.200 / 990.090 | 99.650 / 949.930 | 29.460 / 949.930 |

**Frequência ≥1%.** Pessoas na faixa segundo o total de ocorrências da unidade na população local ou na referência publicada. A concordância em uma faixa não garante concordância nas demais.

| População | Prenome local / IBGE | Sobrenome local / IBGE | Sobrenomes elegíveis | Uma só Secretaria |
|---:|---:|---:|---:|---:|
| 10.000 | 1.190 / 1.070 | 3.560 / 3.540 | 9.950 | 4.020 |
| 40.000 | 4.340 / 4.340 | 14.440 / 14.020 | 39.830 | 16.030 |
| 100.000 | 10.770 / 10.770 | 35.010 / 35.010 | 99.570 | 40.090 |
| 1.000.000 | 107.130 / 107.130 | 352.270 / 352.270 | 995.930 | 399.900 |

No 40k, cerca de metade dos elegíveis compartilha o bloco de prenome e ano, contra aproximadamente 87% no milhão. Na [atribuição do braço A](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7951978742), nomes comuns apareceram com frequência entre os episódios de fusão. São unidades e denominadores diferentes. O gerador usa o próprio IBGE, portanto a comparação com essa fonte é dependente. Sem inferência de risco individual, causa ou taxa municipal. Ver [diagnóstico de escore](Anatomia_Escore_1931_20261223.md).

## Reprodução offline

Partir de `Solution` no commit da entrega, com SDK do repositório e pacotes restaurados pelos locks. O projeto de ferramenta usa os assemblies de Release, sem novos pacotes, como o benchmark de CPU. A matriz de arquitetura registra o novo executável sem referências de projeto.

```sh
set -eu
dotnet restore Jornada.sln --locked-mode
dotnet build src/Jornada.Linkage.SyntheticCorpus -c Release --no-restore
dotnet build tools/Homonimos409 -c Release
python3 tools/Homonimos409/test_kit.py -v
git show 62e2b989d7642bef0913cfe70655e93188a7d37d:Solution/docs/Curvas_Homonimos_409_20261223.txt | python3 tools/Homonimos409/republish.py > curvas.jsonl
cmp curvas.jsonl docs/Curvas_Homonimos_409_20261223.txt
```

O [gerador](../tools/Homonimos409/Synthetic.cs) reproduz o perfil demographic-primary clean de quatro gestores e duas ondas de [generate_waves](../scripts/e2e-http-cohort-driver.py), sem entregas HTTP. Primeiro bloco de 40 mil com seed 41709. Para limitar memória, mais 24 blocos de 40 mil, seeds consecutivas até 41733 e pessoas distintas entre blocos. Os cortes são prefixos aninhados da mesma sequência, ordenada por bloco e ID de base ordinal. Frequências e coincidências são cumulativas, inclusive entre blocos. A concordância de volumetria com a referência não autentica igualdade de ZIPs. Nenhum uso de partições ou resultados científicos. As quatro medidas são descritivas de uma realização, sem intervalo amostral, extrapolação municipal ou inferência de viabilidade operacional.

Verificam-se o manifesto da projeção IBGE e o arquivo de nascimentos sintéticos pelos digests fixados no kit. O leitor oficial verifica a projeção. A normalização dos nomes segue `IdentityComparison.NormalizeText` como em [Processor](../src/Jornada.Processor.Worker/SqlProcessorRepository.Persistence.cs). Os passes usam [BlockingProjectionKeyProjector](../src/Jornada.Contracts/BlockingProjectionKeys.cs). As unidades TF usam [UnitToken](../src/Jornada.Linkage.Core/V9NominalTfTermCoverage.cs) como em [Fusion1931Probe](../tests/Jornada.Integration.Tests/Fusion1931Probe.cs). IBGE 2022, município 3550308, UF 35, sexo e período TODOS, distribuição publicada por tipo. O [sobrenome IBGE](Justificativa_Retificacao_Proxy_IBGE_Ultimo_Sobrenome_V9_20261012.md) cobre todas as posições e só aproxima o último sobrenome de conteúdo. Termos não publicados ficam separados, sem imputação.

## Contrato local e dicionário

O adaptador autorizado do custodiante deve preparar texto UTF-8 JSONL sem linhas vazias. Primeira linha, por exemplo, `{"Linked":true,"Universe":{"1":10000}}`. `Universe` mapeia o slot numérico local de cada Secretaria para seu total de versões devidas no período, segundo relação independente, deduplicada e congelada antes da aferição. Use `{}` se desconhecido. Cada linha seguinte contém somente `Ordinal` inteiro positivo estritamente crescente e `Rows`, vetor não vazio em ordem de data e, nos empates, ordem estável de admissão.

- `Linked=true` requer uma linha por pessoa, com chave confiável transversal previamente verificada e nunca enviada ao kit. Retirar replays, preservar versões distintas. `Linked=false` requer uma versão por linha. Nesse modo a unidade é registro, coincidências podem incluir a mesma pessoa, proteção é por registro, não se estimam pessoas, trajetórias, versões por pessoa ou sobreposição. Tratar esse modo com cautela reforçada.
- Cada versão tem `Office` inteiro 0–99, `Day` data ISO de referência, `Name`, `Mother`, `Birth` (data ISO), `Cpf`, `Reason` como strings ou nulos explícitos. `Expected` é booleano obrigatório se houver universo daquele slot. Marcar verdadeiro só para correspondência única com a lista de versões devidas e enviadas. Fora dela, falso. Sem universo, omitir. Declarações inconsistentes de cobertura são recusadas.
- `Referral` e `FollowUpDue` são booleanos opcionais, padrão falso. Usar o primeiro encaminhamento documentado sem CPF prévio válido, com `Day` do evento. O segundo indica janela de acompanhamento vencida no corte, definida previamente no protocolo local. Não inferir encaminhamento do motivo. Sem registro de eventos não medir efetividade. Os testes contêm exemplos exclusivamente artificiais.

**Saída.** Um objeto por população, sem rótulos fornecidos pelo operador. Posições abaixo na ordem do vetor. `units` é o denominador total. Para uma taxa entre faixas visíveis da mesma população, período e unidade, limitar o resultado entre numerador mínimo / denominador máximo e numerador máximo / denominador mínimo, truncando em 100%. A posição retida `null` não é denominador utilizável.

- `first`, `last` usam `.eligible` e contagens de pessoas por frequência `.local` e `.ibge` nas faixas <0,01%, de 0,01 a <0,1%, de 0,1 a <1%, ≥1%. A última posição adicional do IBGE indica sem publicação. Não deduzir ausências subtraindo intervalos.
- `name`, `nameBirth`, `nameBirthMother` e os três passes usam `.eligible`, `.pairs`, `.repeated` (unidades em chaves de n≥2), `.keys` (quantidade de chaves) e `.members` (unidades), estes dois últimos por n de 1, 2–4, 5–9, 10–19, 20–49, 50–99 e ≥100. Ausência de componente impede a formação da chave.
- `versions` e `offices` contam pessoas com 1, 2, 3, 4 e ≥5 versões ou Secretarias distintas. `Sxx.Syy` é a interseção de pessoas, sobreposta às demais. A interseção S00 e S01 em 40k ficou na faixa 9.130–9.139. Slots sintéticos 00–03 seguem SEHAB, SMADS, SMDET e SMS. Nenhuma estatística representa o órgão real.
- Por slot, `.units` conta unidades presentes e `.sent` versões recebidas. Em `.coverage` usar segunda / primeira posição, correspondências únicas / universo esperado. Nos vetores `.quality1` a `.quality5` a primeira posição é sempre o total enviado. A segunda mede, respectivamente, falta de nome, falta de mãe, nascimento ausente ou posterior à referência, trio completo e trio completo com CPF válido ou motivo corrente explícito. A última é completude estrutural. Em 40k S00, cerca de 95% atenderam ao último indicador. Nenhuma taxa de envio foi estimada no gerador por falta de universo externo. A data segue a onda de índice zero do gerador, 22/11/2026 mais o ordinal começando em zero. A data foi conferida na #2121.
- `cpfLast` usa a última observação por unidade. `Sxx.cpf` usa todas as versões da Secretaria. Ordem conforme [taxonomia](Pessoa_V5_Contrato_371.md) e [contrato corrente](../src/Jornada.Processor.Worker/PersonContractRules.cs) com classes de auditoria adicionais. CPF estruturalmente válido, NAO_INFORMADO_ORIGEM, SEM_DOCUMENTACAO_BASE_DECLARADA, COM_DOCUMENTACAO_SEM_CPF_CONHECIDO, EM_REGULARIZACAO, legado SEM_CPF, motivo ausente ou desconhecido, CPF inválido, CPF informado junto com motivo. O teste de dígito não atesta titularidade. Preservar códigos novos no sistema de origem e revisar o contrato antes de interpretar desconhecidos. Uma faixa de indisponibilidade documental pode separar declarações explícitas e somar os não esclarecidos apenas como cenário superior. Nenhuma categoria prova inexistência no cadastro federal. Em 40k, cerca de 88% das últimas observações tinham ausência na origem pela regra do gerador. Não inferir condição documental, prevalência ou ausência em todas as versões.
- `referrals` conta pessoas encaminhadas. `outcomes` distingue sem retorno após vencimento, sem retorno ainda censurado, retorno com situação documental explícita sem CPF utilizável, retorno inconclusivo ou conflitante, CPF válido e internamente consistente observado depois. `days` divide o último grupo por intervalo até a primeira observação válida em dia posterior (1–30, 31–90, 91–365, >365). Uma associação temporal não estima o efeito causal de encaminhar.

## Divulgação e limites

A agregação inicial ocorre em memória. Cada faixa numérica contém dez inteiros. Se uma célula positiva ou seu suporte estiver abaixo de dez, reter sua partição, com proteção complementar dos totais e das tabelas relacionadas. O modo com chave conta também pessoas distintas. O detalhe de chaves e membros é solidário. Para coincidências raras, `.coarse` agrupa membros em chave única e repetida, com pelo menos dez chaves repetidas antes de publicar pares ou exposição. Quando o agregado anterior não permite comprovar todas as faixas finas, a reedição as retém conjuntamente. A saída ao vivo pode por isso conter mais faixas que a reedição.

As contagens são divulgadas somente em dezenas, inclusive totais. Diferenças de limites publicados são múltiplos de dez, sem resíduo positivo de um a nove. O verificador recusa contagens exatas fora dessa grade, subtotais incompatíveis, dimensões indevidas e vetores truncados. A liberação exige revisão do custodiante contra outras tabelas e publicações, inclusive as anteriores. O verificador não autentica o arquivo e não prova anonimização diante de informação auxiliar externa. A #409 segue aberta para desenho representativo, revisão de base legal, RIPD, risco de diferenciação e autorização institucional. Não estimar ausência municipal de CPF com a simulação.

**VALIDADO em engenharia.** Sete testes de caixa-preta, incluindo falha da versão anterior diante da regra nova, supressão de totais, grupos pequenos, complementos e verificação do arquivo reeditado. Corpo de evidência anterior preservado no histórico. Nenhuma execução de escala.

### 24/12 · #409 · pares de versões por CPF

**Decidido pelo PO e implementado no kit.** Complemento para medir risco de um veto de data, sem adotá-lo. A chave é o CPF normalizado e validado sem motivo de ausência concorrente. Contar todos os pares não ordenados de versões por CPF na entrada, inclusive entre Secretarias e ordinais distintos, independentemente de Linked. Um CPF com v versões contribui v(v−1)/2 pares. Esta seleção pode excluir populações de interesse e conter CPF indevidamente compartilhado. Não é prova de identidade.

Vetor cpfBirthPairs na ordem igual, parcial, totalmente divergente, ausente e padrão. Prioridade de classificação para padrão em qualquer versão (01/01, ano inválido indicado por InvalidBirthYear com Birth nulo, ou data posterior ao Day da própria versão), depois ausência, igualdade e parcial (algum componente coincide ou dia/mês transpostos). Demais casos são totalmente divergentes. Cada célula é publicada separadamente sem total ou complemento, em faixas municipais de dez pares e com suporte mínimo de dez CPFs distintos. Os agregados antigos permanecem verificáveis. Os resultados abaixo usam as entradas e seeds das curvas de 23/12, sem linkage. Cada valor indica limite inferior de faixa com largura dez. Traço indica supressão e não permite concluir ausência.

|Perfil|Bases|Igual|Parcial|Totalmente divergente|Ausente|Padrão|
|---|---:|---:|---:|---:|---:|---:|
|Atual|10.000|1.620|100|—|40|—|
|Décadas|10.000|1.580|100|—|40|—|
|Atual|40.000|6.500|400|—|150|10|
|Décadas|40.000|6.480|400|—|140|10|
|Atual|100.000|16.410|970|—|430|40|
|Décadas|100.000|16.430|980|—|410|40|
|Atual|1.000.000|164.440|10.020|—|4.450|760|
|Décadas|1.000.000|164.080|9.910|—|4.410|750|

Comparados os campos publicados das curvas anteriores. O histórico do perfil atual foi reemitido com supressão conservadora de alguns histogramas de chaves e membros. Mantidas as supressões históricas. Nove testes do kit passaram. Medição em população real depende de governança e autorização próprias.

## Pares com possível gemelaridade · PO 24/12/2026 · #409 e #1931

**DECIDIDO, IMPLEMENTADO e VALIDADO em sintéticos.** A [análise de décadas](Gemeos_1931_409_20261224.md) motivou um indicador local de pares de pessoas distintas com nome completo da mãe normalizado igual e mesma data de nascimento. Em cada unidade na ordem selada, a primeira versão elegível representa a pessoa. Exige CPF válido e sem motivo de ausência, nome da mãe informado, prenome identificável e data presente não posterior à referência. Não se descarta 01/01 por inferência. Valores convencionais como esse podem inflar coincidências. Sem unidade confiável, cada linha é candidata. Cada CPF normalizado entra no máximo uma vez em todo o painel. O mesmo CPF em Secretarias diferentes não gera uma dupla.

O vetor opcional `cpfTwinPairs` mantém a leitura de curvas antigas. Contam-se pares não ordenados. As três posições correspondem ao prenome normalizado igual, diferente com similaridade alta (Jaro–Winkler do projeto ≥ 0,92), e demais diferenças. Usam-se o componente de prenome do V9, o nome materno completo de IdentityComparison e a validação de CpfRules. Não há total publicado. Só se divulga a faixa de dez se houver pelo menos dez pares **e** dez CPFs contribuintes na célula. Conferir também risco de recomposição entre edições conforme o [protocolo](Protocolo_Custodiante_409.md).

Em Solution, após a compilação Release, usar os modos `synthetic-40k` e `decades-40k` no mesmo binário. Ambos param após o primeiro lote, seed 41709. Usar `verify` separadamente para cada linha JSON. Nos prefixos de 10 mil e 40 mil de ambos os perfis, os três valores foram suprimidos. Isso não permite afirmar ausência de pares. Testes positivos com três classes publicáveis e negativos de repetição, CPF inválido, componentes ausentes, suporte insuficiente, esquema e sigilo passaram. Não houve ensaio de outra escala.

A coincidência é indicadora de possíveis gêmeos. Homônimas, cadastros incorretos e datas-padrão geram falsos positivos. A perda por ausência de CPF em qualquer integrante, divergência materna e erro de data produz subcontagem. Não é prova de parentesco nem taxa populacional. Dados reais continuam fora do mandato.

### Conferência da taxa do gerador

A [publicação de 2016 sobre São Paulo](https://doi.org/10.1017/thg.2016.75) e seu [resumo indexado](https://pubmed.ncbi.nlm.nih.gov/27776569/) confirmam o [extrato](../tools/Homonimos409/sinasc-sp.json) de 2003–2014, mães residentes no município, 140 hospitais. Foram **24.589 partos duplos em 2.056.016 partos**, ou 11,95953728‰, arredondados a 11,96‰. O gerador usa a fração inteira exata por oportunidade de parto, ocupando duas posições na ocorrência de gêmeos. Os 736 partos de ordem superior ficam fora do numerador. Incluí-los daria 25.325/2.056.016, ou 12,31751115‰, outra medida. A realização de 509 duplas em 40 mil pessoas não é a fração imposta por parto.

O [TabNet municipal do SINASC](https://prefeitura.sp.gov.br/web/saude/tabnet/nascidos_vivos) descreve nascidos vivos por residência ou ocorrência. O [dicionário](https://prefeitura.sp.gov.br/documents/d/saude/dicionario_de_dados_sinasc) diferencia gravidez única, dupla, tripla ou mais e ignorada. A unidade pública é a declaração por nascido vivo. O estudo usou informação adicional para identificar partos. Não se obteve uma tabulação pública equivalente por parto no mesmo período e recorte. Não dividir mecanicamente as declarações por dois. Diferença numérica independente diante do TabNet permanece não verificada. Nenhuma alteração no gerador ou na fonte.

## Custo potencial de G4 por CPF · PO 24/12/2026 · #409

**DECIDIDO e IMPLEMENTADO.** Ver [G4 com cascata](Cascata_G4_1931_20261224.md). O vetor opcional `cpfG4Pairs` conta pares não ordenados de **versões** com o mesmo CPF válido, sem motivo concorrente de ausência, a mesma mãe completa normalizada e a mesma data presente, válida e não futura. Contam-se também versões em unidades ou Secretarias distintas. Data convencional válida, inclusive 01/01, pode produzir coincidência artificial. Deduplicar retransmissões na entrada.

As quatro posições são igual, parecido, diferente e possível prenome composto registrado parcialmente. Esta última tem precedência para evitar dupla contagem. Exige extensão estrita em palavras inteiras, com a cauda do nome curto depois do primeiro token preservada no final do nome longo e o primeiro token curto presente no prefixo restante. Assim, tanto ANA SILVA quanto MARIA SILVA podem corresponder a ANA MARIA SILVA. Não há coincidência apenas por substring, como ANA em MARIANA. A heurística pode confundir extensão de sobrenome com extensão de prenome. Nos demais casos usa-se o prenome da projeção do kit e, depois da igualdade, Jaro-Winkler ≥ 0,92 como em `cpfTwinPairs`.

**MEDIDO e VALIDADO apenas em sintético** pelo kit Release, modos `synthetic-40k` e `decades-40k`, com verificação dos quatro relatórios. Faixas inclusivas. R inclui zero e células sem pelo menos dez pares e dez CPFs contribuintes distintos. Sem total ou subtotal complementar.

| Perfil | Bases | Igual | Parecido | Diferente | Contido |
|---|---:|---:|---:|---:|---:|
| Atual | 10.000 | 970–979 | 60–69 | R | R |
| Atual | 40.000 | 3.880–3.889 | 220–229 | 20–29 | 40–49 |
| Décadas | 10.000 | 940–949 | 60–69 | R | R |
| Décadas | 40.000 | 3.910–3.919 | 210–219 | 10–19 | 30–39 |

A classe diferente estima a exposição de pares potencialmente verdadeiros. G4 usa níveis do nome integral, pode encontrar outras evidências e depende do blocking. CPF incorreto e versões sem CPF limitam a interpretação. A métrica de CPFs distintos indica benefício potencial. Não deduzir saldo líquido entre indicadores de unidades diferentes.
