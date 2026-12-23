# Homônimos, blocos e qualidade cadastral · #409 e #1931

**GOV-V9-HOMONIMOS-409-20261223 · PO · 23/12/2026 · DECIDIDO.** O PO autorizou construir o [kit local](../tools/Homonimos409/) e medir a linha sintética em quatro tamanhos. O objetivo é avaliar a exposição a homônimos antes de interpretar as fusões de [#1931](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7951978742). Complementa a [decisão sobre C e proposta de B](Resultado_Fusoes_1931_20261223.md). A [#409](https://github.com/lucianox777/Jornada/issues/409) permanece aberta para medição real representativa e autorizada. Perfil DEV v9.1.0 preservado. Sem linkage incremental, calibração, campanha de escala operacional ou acesso a bases institucionais, #38 ou painel TEST lacrado.

**IMPLEMENTADO e MEDIDO em sintético.** [Curvas completas em JSONL](Curvas_Homonimos_409_20261223.txt), quatro linhas em ordem crescente. SHA-256 `07ee89844034db2fd869d5453ab553cb25094aac8e23f47f2290b66d20ae7736`. **Sem validação populacional ou ativação.** O [protocolo do custodiante](Protocolo_Custodiante_409.md) separa preparação e liberação.

## Resultados

Uma pessoa contribui uma vez pela primeira versão observada, em ordem de onda e gestor, inclusive quando faltam campos. A pessoa entra no denominador de uma combinação somente se todos os campos estiverem presentes. Cada chave com n pessoas gera n(n−1)/2 pares não ordenados. R significa célula retida, inclusive zeros e supressão complementar.

| Pessoas | Versões | Pessoas com nome repetido | Pares de nome | Nome e nascimento, pares / elegíveis | Com mãe também, pares / elegíveis |
|---:|---:|---:|---:|---:|---:|
| 10.000 | 23.464 | 338 (3,38%) | 421 | R / 9.913 | R / 9.411 |
| 40.000 | 93.402 | 2.714 (6,79%) | 7.569 | R / 39.600 | R / 37.657 |
| 100.000 | 233.565 | 9.349 (9,35%) | 42.056 | R / 98.996 | R / 94.122 |
| 1.000.000 | 2.335.007 | 180.898 (18,09%) | 4.292.138 | 141 / 990.095 | R / 940.528 |

**Pessoas em blocos não unitários / elegíveis.** Primeiro passe por prenome e ano. Segundo por último token e fonética da mãe. Terceiro por fonética do nome e último token da mãe. Não somar passes, que se sobrepõem.

| Pessoas | P_FIRST_BIRTH_YEAR | P_LAST_M_PHON | P_PHON_M_LAST | Pessoas em bloco de 20–49 no primeiro passe |
|---:|---:|---:|---:|---:|
| 10.000 | 2.774 / 9.913 | 112 / 9.491 | 10 / 9.491 | R |
| 40.000 | 20.184 / 39.600 | 982 / 38.034 | 164 / 38.034 | 1.918 |
| 100.000 | 65.147 / 98.996 | 3.901 / 95.074 | 767 / 95.074 | 4.345 |
| 1.000.000 | 864.202 / 990.095 | 99.657 / 949.930 | 29.468 / 949.930 | 223.000 |

**Unidades nominais na faixa ≥1%**, contadas nas pessoas. A frequência do termo usa o total de ocorrências da unidade na própria população ou na referência municipal publicada. As duas colunas por unidade podem coincidir na faixa superior e divergir nas demais.

| Pessoas | Prenome local / IBGE | Sobrenome local / IBGE | Sobrenomes elegíveis | Pessoas em uma só Secretaria |
|---:|---:|---:|---:|---:|
| 10.000 | 1.191 / 1.079 | 3.561 / 3.547 | 9.955 | 4.026 |
| 40.000 | 4.349 / 4.349 | 14.447 / 14.024 | 39.834 | 16.033 |
| 100.000 | 10.779 / 10.779 | 35.011 / 35.011 | 99.573 | 40.095 |
| 1.000.000 | 107.134 / 107.134 | 352.279 / 352.279 | 995.931 | 399.907 |

Em 40k, 50,97% das pessoas elegíveis ao passe prenome/ano compartilham bloco. A fração sobe a 87,28% em 1 milhão. O bloco estático inclui a própria pessoa. O número de outras pessoas nesse bloco é n−1. Consultas incrementais veem outro estoque, aliases, versões e união de passes. O número de candidatos de uma decisão não pode ser reconstruído por essa distribuição.

A [atribuição do braço A](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7951978742) mediu 42 episódios, 179 falsos pares e 44 incidências de decisões, 27 com LogOdds em [ln(19), ln(99)). Entre as 44, as faixas ≥1% da fonte incluíram 24 prenomes e 35 sobrenomes, ante 4.349/40.000 e 14.024/39.834 nas pessoas do kit. Os histogramas são marginais. Essa concentração orienta a comparação futura com população representativa, sem atribuir causa, risco individual ou taxa municipal. O próprio gerador usa o IBGE. A comparação com essa fonte é dependente. Mantém-se [a especificação de B](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-7993886922) como proposta.

## Reprodução offline

Partir de `Solution` no commit da entrega, com SDK do repositório e pacotes restaurados pelos locks. O projeto de ferramenta usa os assemblies de Release, sem novos pacotes, como o benchmark de CPU. A matriz de arquitetura registra o novo executável sem referências de projeto.

```sh
set -eu
dotnet restore Jornada.sln --locked-mode
dotnet build src/Jornada.Linkage.SyntheticCorpus -c Release --no-restore
dotnet build src/Jornada.Linkage.Parameters.Worker -c Release --no-restore
dotnet build tools/Homonimos409 -c Release
python3 tools/Homonimos409/test_kit.py -v
dotnet tools/Homonimos409/bin/Release/net10.0/Homonimos409.dll synthetic > curvas.jsonl
cmp curvas.jsonl docs/Curvas_Homonimos_409_20261223.txt
```

O [gerador](../tools/Homonimos409/Synthetic.cs) reproduz o perfil demographic-primary clean de quatro gestores e duas ondas de [generate_waves](../scripts/e2e-http-cohort-driver.py), sem entregas HTTP. Primeiro bloco de 40 mil com seed 41709. Para limitar memória, mais 24 blocos de 40 mil, seeds consecutivas até 41733 e pessoas distintas entre blocos. Os cortes são prefixos aninhados da mesma sequência, ordenada por bloco e ID de base ordinal. Frequências e coincidências são cumulativas, inclusive entre blocos. A concordância de volumetria com a referência não autentica igualdade de ZIPs. Nenhum uso de partições ou resultados científicos. As quatro medidas são descritivas de uma realização, sem intervalo amostral, extrapolação municipal ou inferência de viabilidade operacional.

Verificam-se o manifesto da projeção IBGE e o arquivo de nascimentos sintéticos pelos digests fixados no kit. O leitor oficial verifica a projeção. A normalização dos nomes segue `IdentityComparison.NormalizeText` como em [Processor](../src/Jornada.Processor.Worker/SqlProcessorRepository.Persistence.cs). Os passes usam [BlockingProjectionKeyProjector](../src/Jornada.Contracts/BlockingProjectionKeys.cs). As unidades TF usam [UnitToken](../src/Jornada.Linkage.Core/V9NominalTfTermCoverage.cs) como em [Fusion1931Probe](../tests/Jornada.Integration.Tests/Fusion1931Probe.cs). IBGE 2022, município 3550308, UF 35, sexo e período TODOS, distribuição publicada por tipo. O [sobrenome IBGE](Justificativa_Retificacao_Proxy_IBGE_Ultimo_Sobrenome_V9_20261012.md) cobre todas as posições e só aproxima o último sobrenome de conteúdo. Termos não publicados ficam separados, sem imputação.

## Contrato local e dicionário

O adaptador autorizado do custodiante deve preparar texto UTF-8 JSONL sem linhas vazias. Primeira linha, por exemplo, `{"Linked":true,"Universe":{"1":10000}}`. `Universe` mapeia o slot numérico local de cada Secretaria para seu total de versões devidas no período, segundo relação independente, deduplicada e congelada antes da aferição. Use `{}` se desconhecido. Cada linha seguinte contém somente `Ordinal` inteiro positivo estritamente crescente e `Rows`, vetor não vazio em ordem de data e, nos empates, ordem estável de admissão.

- `Linked=true` requer uma linha por pessoa, com chave confiável transversal previamente verificada e nunca enviada ao kit. Retirar replays, preservar versões distintas. `Linked=false` requer uma versão por linha. Nesse modo a unidade é registro, coincidências podem incluir a mesma pessoa, proteção é por registro, não se estimam pessoas, trajetórias, versões por pessoa ou sobreposição. Tratar esse modo com cautela reforçada.
- Cada versão tem `Office` inteiro 0–99, `Day` data ISO de referência, `Name`, `Mother`, `Birth` (data ISO), `Cpf`, `Reason` como strings ou nulos explícitos. `Expected` é booleano obrigatório se houver universo daquele slot. Marcar verdadeiro só para correspondência única com a lista de versões devidas e enviadas. Fora dela, falso. Sem universo, omitir. Declarações inconsistentes de cobertura são recusadas.
- `Referral` e `FollowUpDue` são booleanos opcionais, padrão falso. Usar o primeiro encaminhamento documentado sem CPF prévio válido, com `Day` do evento. O segundo indica janela de acompanhamento vencida no corte, definida previamente no protocolo local. Não inferir encaminhamento do motivo. Sem registro de eventos não medir efetividade. Os testes contêm exemplos exclusivamente artificiais.

**Saída.** Um objeto por população, sem rótulos fornecidos pelo operador. Posições abaixo na ordem do vetor. `units` é o denominador total. Dividir somente componentes visíveis da mesma população, período e unidade. A posição retida `null` não é denominador utilizável.

- `first`, `last` usam `.eligible` e contagens de pessoas por frequência `.local` e `.ibge` nas faixas <0,01%, de 0,01 a <0,1%, de 0,1 a <1%, ≥1%. A última posição adicional do IBGE indica sem publicação. A diferença entre total e elegíveis mede falta de token somente quando divulgável.
- `name`, `nameBirth`, `nameBirthMother` e os três passes usam `.eligible`, `.pairs`, `.repeated` (unidades em chaves de n≥2), `.keys` (quantidade de chaves) e `.members` (unidades), estes dois últimos por n de 1, 2–4, 5–9, 10–19, 20–49, 50–99 e ≥100. Ausência de componente impede a formação da chave.
- `versions` e `offices` contam pessoas com 1, 2, 3, 4 e ≥5 versões ou Secretarias distintas. `Sxx.Syy` é a interseção de pessoas, sobreposta às demais. Em 40k, 23.967 pessoas aparecem em mais de uma Secretaria e 9.134 simultaneamente em S00 e S01. Slots sintéticos 00–03 seguem SEHAB, SMADS, SMDET e SMS. Nenhuma estatística representa o órgão real.
- Por slot, `.units` conta unidades presentes e `.sent` versões recebidas. Em `.coverage` usar segunda / primeira posição, correspondências únicas / universo esperado. Nos vetores `.quality1` a `.quality5` a primeira posição é sempre o total enviado. A segunda mede, respectivamente, falta de nome, falta de mãe, nascimento ausente ou posterior à referência, trio completo e trio completo com CPF válido ou motivo corrente explícito. A última é completude estrutural. Em 40k S00, 22.453/23.573 (95,25%) atenderam ao último indicador. Nenhuma taxa de envio foi estimada no gerador por falta de universo externo. A data segue a onda de índice zero do gerador, 22/11/2026 mais o ordinal começando em zero. A correção de um deslocamento inicial de um dia alterou uma versão de S03 no milhão nos indicadores 3–5.
- `cpfLast` usa a última observação por unidade. `Sxx.cpf` usa todas as versões da Secretaria. Ordem conforme [taxonomia](Pessoa_V5_Contrato_371.md) e [contrato corrente](../src/Jornada.Processor.Worker/PersonContractRules.cs) com classes de auditoria adicionais. CPF estruturalmente válido, NAO_INFORMADO_ORIGEM, SEM_DOCUMENTACAO_BASE_DECLARADA, COM_DOCUMENTACAO_SEM_CPF_CONHECIDO, EM_REGULARIZACAO, legado SEM_CPF, motivo ausente ou desconhecido, CPF inválido, CPF informado junto com motivo. O teste de dígito não atesta titularidade. Preservar códigos novos no sistema de origem e revisar o contrato antes de interpretar desconhecidos. Uma faixa de indisponibilidade documental pode separar declarações explícitas e somar os não esclarecidos apenas como cenário superior. Nenhuma categoria prova inexistência no cadastro federal. Em 40k, 35.087/40.000 últimas observações tinham ausência na origem pela regra do gerador. Não inferir condição documental, prevalência ou ausência em todas as versões.
- `referrals` conta pessoas encaminhadas. `outcomes` distingue sem retorno após vencimento, sem retorno ainda censurado, retorno com situação documental explícita sem CPF utilizável, retorno inconclusivo ou conflitante, CPF válido e internamente consistente observado depois. `days` divide o último grupo por intervalo até a primeira observação válida em dia posterior (1–30, 31–90, 91–365, >365). Uma associação temporal não estima o efeito causal de encaminhar.

## Divulgação e limites

O precedente [de cinco ocorrências](V9_V3_U_Fallback_Attribution_Protocol_20261106.md) está no [acumulador sintético](../src/Jornada.Linkage.Parameters.Worker/V9SourceGapAttribution.cs). O kit usa a mesma constante. Células com contagem ou suporte abaixo do mínimo ficam retidas, inclusive zero. Versões repetidas da mesma pessoa não bastam para alcançar o suporte no modo com chave. Há supressão complementar nos vetores com células positivas pequenas e em taxas com complemento pequeno. A liberação exige esquema fechado, verificação local e revisão de inferências cruzadas. O verificador confere formato e limiar, sem autenticar o conteúdo de arquivos substituídos. Somente liberar bytes produzidos e conferidos localmente.

**PROPOSTA PENDENTE DO PO.** Avaliar o mínimo de cinco também no contexto institucional, sujeito a análise de risco, complementaridade entre tabelas, publicações sucessivas e definição do controlador. A regra sintética isolada não garante anonimização. Uma medição representativa requer método amostral ou censo, cobertura dos sistemas e períodos, análise de não resposta, conflitos e sensibilidade à escolha da primeira versão. Decidir o método de incerteza segundo o desenho efetivo antes de publicar estimativas. Sem aprovação, permanece vedado o uso real neste mandato.

## Verificação local

**VALIDADO no escopo de engenharia.** Release .NET 10, seis testes de caixa-preta, controles de arquitetura e superfície de segurança. A execução final das quatro populações levou cerca de 48 s e foi reproduzida byte a byte. Os testes exercitam normalização, chaves completas e ausentes, versões, interseções, regularização, motivos de ausência, consistência de universo e recusa de vazamento individual, contagens pequenas e estruturas indevidas. A verificação local é independente dos gates de integração. Resultados da PR e do pós-merge serão vinculados à #409.
