# Referência 4k da seed 85229684 para a Fase A

**GOV-V9-REFERENCIA-4K-85229684-20261129 — DECIDIDO pelo PO em 29/11/2026.** Na coorte publicada na run 46301008353/1, o PO reconhece como resolvida a ocorrência indevida do SQL 51835 sob D. A proteção de integridade continua exigível. Atribuir à composição das coortes a reprovação dos escores Gold ou o aumento de densidade segue como **hipótese**. [Decisão D, medição e recibo histórico](Decisao_GOV_V9_Vigencia_Cadastral_51835_20261129.md#resultado-da-execução-única-sob-d)

O PO autorizou **um FULL optimized4k, seed 85229684**, publicado apenas em DEV descartável. Usar o SHA operacional verde `fe839cf8aba7a98bab0620c3ec061b2298dffd47`, o gerador, configuração, política D, vencedor #38, parâmetros e instrumentação da medição de 10k. Conservar qualidade, publicação, propagação e integridade. A autorização exclui nova execução 10k ou 100k, readmissão automática, publicação operacional, ativação, calibração, TRAIN, VALIDATION, TEST e campanha. O objeto de reavaliação é o recibo já selado da 46301008353/1, SHA-256 `5f91baf28e534111376e7ae45206b2653e3b58904bd8b7ed3e2a861ad5720115`.

## Comparabilidade antes da publicação 4k

O gerador inicia Xoshiro256StarStar com a seed e cria todas as pessoas-base antes de gerar suas observações. Depois sorteia multiplicidade, gestores e conteúdo observado, com o gerador já avançado conforme o tamanho da população. O mesmo mecanismo e a mesma seed permitem comparar populações de dois tamanhos; a composição observacional de 4k não é um recorte comprovado do conjunto de 10k. Não há sorteio de outra seed, seleção de subconjunto, ponderação para igualar distribuições ou escolha de perfil após a medição. A ponte pseudonimiza os identificadores de cada tentativa. [Gerador](../src/Jornada.Linkage.SyntheticCorpus/SyntheticCorpusGenerator.cs) · [Ondas](../src/Jornada.Linkage.SyntheticCorpus/SyntheticIngestionWavePlanner.cs)

Parâmetros comuns: perfil demographic-primary, mesmos insumos IBGE e distribuição diária de nascimento, erro clean, quatro gestores, duas ondas, chegada tardia e revelação de CPF iguais a zero, correções de nome/mãe e recuperação do nascimento iguais a um, dataReferencia 2026-11-22T00:00:00+00:00. A chave privada é fresca. A verdade fica fora do Runner. Comparar pelo número real de fontes elegíveis S e referências pré-FULL com versão resolvida G, sem substituir esses denominadores pelo número de pessoas-base.

**MEDIDO somente no preparo de entrada 4k.** O gerador e o preflight de insumos do SHA operacional produziram 4.000 pessoas-base, 7.756 origens persistentes no total e 9.313 versões entregues (8.214 sem CPF e 1.099 com CPF). Na primeira onda, SEHAB/SMADS/SMDET/SMS trouxeram 1.956/1.921/1.917/1.962 versões. Na segunda, 388/389/398/382. O fingerprint dos insumos é `4ffe093078e8cb62ed4dfbd421071f7bdfc4c874666d741cd42ef01543fc6ff3`. Estes valores permitem conferir os insumos pré-FULL no ambiente descartável. Este preparo não invocou o Runner. G4 será medido na base real, antes do FULL.

No 10k físico preservado da mesma seed, S10=20.501 e G10=1.690; as 16.993 origens são as origens persistentes **participantes do run**, unidade distinta das origens totais do preflight 4k. O recibo público 10k não traz a distribuição de versões por gestor e onda. A relação de versões sem CPF por pessoa-base é de 2,0535 no preparo 4k e de 2,0501 no universo elegível 10k. A proximidade desta razão não comprova equivalência cadastral integral nem causalidade. [Recibo 10k preservado](evidence/V9_Fase_A_46301008353/v9-vigencia-d-public.json)

## Conferências pré-especificadas após o resultado histórico

Este método específico por coorte é uma **revisão posterior ao resultado 10k**. Registrar os dois vereditos lado a lado. A referência histórica conserva FAIL_REOPEN_CURVE por 7.174 escores Gold (limite 6.188) e ESCALATED_DENSITY_INCREASE em P_PHON_M_LAST (0→4); o histórico, seus recibos e sua aritmética permanecem integrais.

- Arestas Silver, direções Silver, escores de registros Gold e lotes SQL da instância usam inteiros: observado10 × 10 ≤ referência4 × 34. Os observados preservados são 27.237, 54.474, 7.174 e 200.203, respectivamente. Medir os lotes no mesmo escopo com observadores; tempo e CPU têm papel diagnóstico.
- Na própria base, comparar 1.399 × 10 ≤ própria4 × 34. Para a união entre bases, usar 2.607 × S4 × G4 ≤ união4 × 20.501 × 1.690. Para cada passe inclusivo, aplicar a mesma desigualdade às duas contagens do passe, inclusive quando a referência for zero. Os observados entre bases são 2.545 em P_FIRST_BIRTH_YEAR, 58 em P_LAST_M_PHON e 4 em P_PHON_M_LAST. A união deduplica destinos; os passes inclusivos podem se sobrepor. A exceção da seed 355 é exclusiva daquela seed.
- O 10k tem identidade PASS, publicação observada, zero erros de publicação/propagação e zero falsos aceites em 4.471. Reusar essa evidência na sua unidade original. A troca de referência de escala não certifica FDR nem modifica o censo.
- Se a referência específica passar, apresentar ao PO a avaliação metodológica e o checklist integral da Fase A. Se reprovar, investigar os escores por registro Gold e as incidências por passe, distinguindo decomposição aritmética de causa comprovada. Sem ativação ou encerramento automático.

## Admissão no SHA operacional

Por inspeção, a matriz e o catálogo PROFILES de fe839cf8a vinculam optimized4k a (4000, 355, clean). O preflight compara a seed do manifesto com o catálogo, e o recibo também deriva sua seed desse catálogo. O teste dirigido com o manifesto 4k real e o catálogo fixado reproduziu V9_E2E_ORACLE_SCALE_GENERATION_PROFILE antes de qualquer FULL. Alterar apenas SCALE_SEED não admite nem rotula corretamente 85229684. O Runner reconhece optimized4k para 4.000, e o probe SQL admite Start e Finish. Uma adaptação de controle deve preservar a checagem positiva de seed e a proveniência do checkout; o registro de entrada local acima usou a função de validação de insumos com a seed explícita. [Catálogo e preflight](../scripts/v9-phase4-scale.py) · [Workflow](../../.github/workflows/jornada-v9-phase4-scale.yml)

## Complemento do PO de 29/11 às 18h24 BRT

**DECIDIDO.** O PO autorizou o adaptador exclusivo de harness para admitir optimized4k com a seed 85229684 no preflight, no processamento e na emissão do recibo. O produto, procedures, Runner, modelo #38, seus parâmetros, os critérios e D executam no SHA operacional verde. Inventariar as admissões e testá-las com positivos e negativos antes de usar a única tentativa. A proibição de nova execução 10k alcança a coorte 85229684 e outras novas populações; o FULL seed 355 disparado automaticamente pela CI da #1940 segue a exceção de 28/11. O complemento resolve o impedimento registrado acima. [Decisão integral transmitida a pedido do PO](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7262853630)

### Inventário das admissões e da emissão

Busca no workflow, código, scripts e SQL por optimized4k, 4000, perfis de escala, SCALE_SEED, seed 355/85229684, modos de geração, volume, preflight e probes. A matriz ordinária conserva a seed 355. O evento único é synchronize da #1940 sobre b769e7e238183b4df5a3eeaa8a7a44e9b5b38c11, attempt 1, após sucesso da curva e do FULL automático. Checkout do produto em fe839cf8a; segundo checkout identifica o HEAD de controle. Só dois arquivos Python do harness são copiados para o checkout operacional. [Workflow](../../.github/workflows/jornada-v9-phase4-scale.yml)

| Ponto no caminho físico | Entrada ou prova conferida |
|---|---|
| Workflow, gate de repositório e bind | Repo, atores e PR próprios, evento, before e tentativa únicos, SHA operacional, raiz/UUID novos. Variáveis fixas 4000/85229684/clean. Testes do adaptador antes do preparo. |
| SyntheticCorpus Program / gerador / planejador de ondas | CLI admite seed explícita, número de pessoas e gestores, perfil de erros e parâmetros das ondas. Manifestos e fingerprint acompanham o insumo e o gabarito independente. |
| v9-phase4-scale.py, profile / preflight / preflight_inputs | Mapa histórico optimized4k/355. O novo ramo exige decisão, perfil, seed, volume, ambiente, SHA operacional e evento de controle correspondentes. Compara seed e perfil com o manifesto real. |
| v9-e2e-1k-wave-preflight.py / v9-e2e-ibge-bridge-preflight.py | Conferem manifesto de geração, seed da ponte, verdade, fingerprint, ZIPs, quatro gestores por onda, unidades e cobertura. O adaptador reconcilia os totais e a composição por gestor/onda já pré-registrados. |
| v9-phase4-scale.py, ingest / v9-e2e-1k-http.py, ingest | Reconfere manifesto e recibo antes do HTTP; a admissão física exige DEV/PR/Actions/repo, perfil optimized4k/4000, preflight PASS, população e duas ondas. O Processor recebe os pacotes pelo caminho real. |
| v9-phase4-scale-execute.sh / V9DevE2EFullCommand | Banco descartável marcado para a tentativa e sem run prévio. Par optimized4k/4000 admitido em DiagnosticPopulation e ScaleAdmitted. Runner confere admissão privada, volume, população, linhagem e digest de preflight no caminho FULL de publicação. |
| full_sql_probe Start e Finish / SQL | O shell valida ambas as operações para optimized4k. Os dois scripts SQL do probe são independentes de seed/perfil. V9Phase4Matrix mede recursos na instância isolada; a consulta DT-10 exige o FULL específico publicado. |
| diagnostic_receipt / write_diagnostic_receipt | Confere publicação, membership, diagnósticos e proveniência dos passes; verifica novamente (perfil, população, seed), manifesto e composição antes de criar o recibo. A decomposição posterior conta registros por incidência e máscara disjunta de passes sem consultar o gabarito no Runner. |
| Comparador específico e histórico | O leitor específico confere SHA do produto, seed, vencedor, universo, membership, contadores e digest do recibo 10k preservado. O avaliador histórico e o coletor D da execução 10k continuam vinculados aos seus perfis. |

Os demais hits de busca pertencem aos testes de escala local/cluster, campanhas, perfis diagnósticos 51835, ensaio de seis braços e CI geral. Seus seletores não são chamados no job específico. O relatório V9DevFullDiagnostics rotula o perfil observado. O watchdog aplica recursos/tempo; nenhum deles escolhe seed. [Preflight e emissor](../scripts/v9-phase4-scale.py) · [HTTP](../scripts/v9-e2e-1k-http.py) · [Executor e probes](../scripts/v9-phase4-scale-execute.sh) · [Admissão do Runner](../src/Jornada.Linkage.Runner/V9DevE2EFullCommand.cs)

**IMPLEMENTADO e testado localmente no harness.** Verificados o manifesto físico 4k pré-registrado, a fronteira HTTP, a chamada do FULL interrompida por stub no teste, Start e Finish e a gravação do recibo. Negativos exercitam evento/attempt/SHA inválidos, perfil/volume/erro/seed incorretos, manifesto adulterado ou recibo rotulado com seed 355. A suíte dirigida Python passou em 85 testes; os 12 testes .NET de admissão passaram, incluindo a validação da população no Runner sem iniciar FULL. Só a execução física mede os contadores 4k. [Testes do harness](../tests/scripts/test_v9_reference4k_admission.py) · [Teste .NET](../tests/Jornada.Tests/Unit/V9DevE2EFullAdmissionTests.cs) · [Comparador](../scripts/v9-comparar-referencia-4k-85229684.py)

## Resultado da referência específica e investigação da reprovação

**MEDIDO em DEV. Escala reprovada pelas duas referências.** O evento synchronize da #1940 de b769e7e23 para f31fcf5f0 admitiu uma vez o job reference4k-85229684-once, run 46329083220/1. A matriz de quatro braços, a paridade, a auditoria da curva e a confirmação automática 10k da seed 355 passaram. O job específico publicou o FULL 4k sob D, em 39,34 s, com membership e censo PASS. A etapa de comparação emitiu FAIL_REOPEN_CURVE e o job preservou os quatro JSON agregados antes do descarte. O produto executou em fe839cf8aba7a98bab0620c3ec061b2298dffd47, também usado pelo 10k de 46301008353/1. O relógio e a CPU (21,34 s no Runner 4k) são diagnósticos. [Job e etapas](https://github.com/lucianox777/Jornada/actions/runs/46329083220/job/141569866808) · [Recibo físico](evidence/V9_Fase_A_46329083220/diagnostic-receipt.json) · [Membership](evidence/V9_Fase_A_46329083220/membership-receipt.json) · [Recursos](evidence/V9_Fase_A_46329083220/v9-full-extra-resource.json)

O 10k observado é o mesmo em ambas as colunas. A primeira conserva a referência vigente na medição. A segunda aplica a revisão metodológica decidida pelo PO após o resultado. Os tetos de contagem abaixo são o piso de 3,4 × referência. Para densidade, as células informam a quantidade 4k e o veredito da comparação inteira de produtos cruzados. [Recibo histórico](evidence/V9_Fase_A_46301008353/v9-vigencia-d-public.json) · [Comparação específica reproduzida offline, idêntica byte a byte](evidence/V9_Fase_A_46329083220/comparison.json)

| Medida | Observado 10k | Referência histórica 4k, seed 355 | Referência específica 4k, seed 85229684 |
|---|---:|---:|---:|
| Escores Gold | 7.174 | 1.820, teto 6.188, **FAIL** | 1.340, teto 4.556, **FAIL** |
| Arestas Silver | 27.237 | 8.524, teto 28.981, PASS | 8.096, teto 27.526, PASS |
| Direções comparadas | 54.474 | 17.048, teto 57.963, PASS | 16.192, teto 55.052, PASS |
| Lotes SQL da instância | 200.203 | 84.941, teto 288.799, PASS | 82.787, teto 281.475, PASS |
| Incidências da própria base | 1.399 | 569, teto 1.934, PASS | 515, teto 1.751, PASS |
| Fontes elegíveis S × referências Gold G | 20.501 × 1.690 | 8.294 × 648 | 8.214 × 641 |
| União entre bases | 2.607 | 465, PASS | 339, **cresceu** |
| P_FIRST_BIRTH_YEAR inclusivo entre bases | 2.545 | 452, PASS | 326, **cresceu** |
| P_LAST_M_PHON inclusivo entre bases | 58 | 13, PASS | 11, PASS |
| P_PHON_M_LAST inclusivo entre bases | 4 | 0, **cresceu** | 2, PASS |
| Veredito de escala | | **FAIL_REOPEN_CURVE** | **FAIL_REOPEN_CURVE** |

### De onde vem o excesso observado

O contador Gold mede escores por tripla de fonte, destino e registro de evidência do destino. Uma incidência fonte–destino pode envolver vários registros. O Runner confere a unicidade das triplas, a contagem e o digest contra membership. Na referência 4k, 854 incidências se desdobraram em 1.340 escores. Na própria base, 515 incidências geraram 830 escores. Entre bases, 339 geraram 510, distribuídos em 494 escores do passe P_FIRST_BIRTH_YEAR, 14 de P_LAST_M_PHON e 2 de P_PHON_M_LAST. A tabela de máscaras disjuntas no recibo conserva as sobreposições da própria base e a multiplicidade por incidência. [Verificação no Runner](../src/Jornada.Linkage.Runner/V9DevE2EFullCommand.cs) · [Decomposição física 4k](evidence/V9_Fase_A_46329083220/diagnostic-receipt.json)

No 10k, 4.006 incidências geraram 7.174 escores. O crescimento de **5,354×** se decompõe exatamente em dois fatores: incidências (4.006/854, **4,691×**) e escores médios por incidência ((7.174/4.006)/(1.340/854), **1,141×**). Mantida apenas para diagnóstico a média 4k de 1,569, as 4.006 incidências já corresponderiam a cerca de 6.286 escores, acima de 4.556. A média observada no 10k foi 1,791. A diferença total para o teto específico é 2.618. O recibo sanitizado 10k conserva as incidências por passe e o total de escores. A repartição de seus 7.174 escores por passe e multiplicidade não foi preservada; os demais artefatos de escala da mesma run pertencem à matriz ou à confirmação da seed 355. Alocar o total 10k proporcionalmente aos passes produziria uma estimativa sem prova física. [Recibo do 10k da seed 85229684](evidence/V9_Fase_A_46301008353/v9-vigencia-d-public.json)

A união entre bases cresceu de 339 para 2.607, enquanto o espaço S×G cresceu de 5.265.174 para 34.646.690 (6,580×). A densidade passou de 64,39 para 75,25 incidências por milhão de pares possíveis (+16,87%). A contagem calculada à densidade 4k seria 2.230,74. Dos +376,26 acima dessa projeção, P_FIRST_BIRTH_YEAR responde aritmeticamente por +399,81, P_LAST_M_PHON por −14,38 e P_PHON_M_LAST por −9,16 (valores arredondados). Neste par de medições a soma dos três passes entre bases coincide com a união em ambos os tamanhos. A comparação exata da união dá 13.726.308.618 > 11.745.227.910. O passe de primeiro nome e ano de nascimento localiza o aumento de densidade sob a nova referência. A causa cadastral específica dentro desse passe (por exemplo, concentração de determinadas assinaturas nas fontes e destinos do 10k) continua indeterminada.

**Alcance.** A reprovação persiste usando a mesma seed e o mesmo SHA operacional. Mudar a referência alterou quais passes escalaram e aumentou o excesso de escores de 986 para 2.618. Os resultados demonstram mais incidências e mais registros pontuados por incidência. As duas populações têm tamanhos e composição observacional distintos e não isolam a causa dessa composição. A evidência não identifica defeito no scorer, no blocking ou na publicação.

**Identidade e decisão pendente.** No 4k houve 6.595 origens vigentes no run e 257 pendências por candidato sem associação, zero fusões e zero pares falsos no censo. No 10k permanecem zero erros de publicação/propagação, zero fusões e zero falsos aceites em 4.471 aceites, com limite condicional 1,0663% e sem certificação estatística. O SQL 51835 continua resolvido no alcance da coorte sob D. A autorização 4k está consumida. Escala e Fase A permanecem abertas. Cabe ao PO decidir se mantém o bloqueio com esta caracterização ou se encomenda investigação adicional delimitada da composição de evidência Gold e das assinaturas de primeiro nome/ano. O checklist de aprovação não foi acionado. [Comparação e identidade](evidence/V9_Fase_A_46329083220/comparison.json)

O artefato v9-reference4k-85229684-46329083220-1 tem digest GitHub sha256:abebcefa545b4dd22e68e26d0b46275de9524c5183b565f162139a426f1bfffe. O SHA-256 do JSON de comparação é aeca6c243df128a0b9e7e75434bcc7b7c7c444e34db290c727edae2d3a8d74b1. O comparador offline verificou o digest original do 10k antes da reavaliação.

## Decisão complementar das 22h49 BRT e projeção para a #1931

**DECIDIDO pelo PO em 29/11/2026, após os resultados.** Os FAILs das duas referências permanecem no histórico. Prospectivamente, na seed 355, a estabilidade dos contadores serve para detectar regressão e toda diferença exige explicação. A viabilidade de escala passa a ser decidida por projeções absolutas de FULL, memória, lotes SQL e escores Gold para 100k e produção, modelando incidências por passe e limitando trabalho Gold por incidência. O teto linear de 3,4× deixa de aprovar ou reprovar escala para decisões futuras. P_FIRST_BIRTH_YEAR é o principal candidato a análise de otimização no §4.2. O blocking segue congelado. Entrega analítica na #1931, sem nova coorte ou ativação. Os valores de orçamento abaixo são **PROPOSTAS ao PO**, sem implementação em CI. [Decisão integral](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7266472513)

### Variabilidade que entra no cálculo

Os quatro pontos usam o mesmo SHA operacional fe839cf8a. O 10k da seed 85229684 é a publicação física selada em 46301008353/1. As três colunas de passes contam incidências entre bases. Em todos os pontos a soma dos passes coincide com a união física. As incidências próprias entram uma vez, mesmo quando vários passes atingem o destino. RSS é o pico do processo do Runner, em GiB. SQL inclui os observadores na instância. [Run de referência 355](https://github.com/lucianox777/Jornada/actions/runs/46295559049) · [4k específico](evidence/V9_Fase_A_46329083220/diagnostic-receipt.json) · [10k específico](evidence/V9_Fase_A_46301008353/v9-vigencia-d-public.json)

| Seed / pessoas-base | Próprias | FIRST_BIRTH_YEAR | LAST_M_PHON | PHON_M_LAST | Gold / incidências | Gold/inc. | Lotes SQL | FULL s | RSS GiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 355 / 4k | 569 | 452 | 13 | 0 | 1.820 / 1.034 | 1,760 | 85.199 | 52,95 | 0,633 |
| 355 / 10k | 1.212 | 2.250 | 92 | 14 | 5.951 / 3.568 | 1,668 | 194.035 | 159,92 | 0,670 |
| 85229684 / 4k | 515 | 326 | 11 | 2 | 1.340 / 854 | 1,569 | 82.787 | 39,34 | 0,863 |
| 85229684 / 10k | 1.399 | 2.545 | 58 | 4 | 7.174 / 4.006 | 1,791 | 200.203 | 90,46 | ausente no recibo |

**Verificação de regressão da seed 355.** Entre as runs 46295559049 e 46334996825 (mudança de harness/documentação), próprios, união, cada passe, escores, arestas e direções coincidiram exatamente em 4k e 10k. Os lotes SQL da instância mudaram de 85.199 para 84.945 (−254) e de 194.035 para 193.470 (−565). A instrumentação lê o contador global da instância, inclusive a carga dos observadores. Foram 55 versus 42 amostras no 4k e 161 versus 115 no 10k. Os RPCs marcados caíram 6 e 18, respectivamente, e os batches marcados ficaram em 246 e 537. O escopo e a quantidade de amostras explicam por que esse contador pode variar entre execuções equivalentes. Os agregados não permitem atribuir cada lote da diferença ao emissor. Essa parcela fica explicitamente sem conciliação exata, sem tolerância introduzida ou declaração de estabilidade exata do SQL. [Segunda medição da CI vigente](https://github.com/lucianox777/Jornada/actions/runs/46334996825) · [Leitura do contador da instância](../src/Jornada.Linkage.Runner/V9Phase4Matrix.cs)

### Hipóteses e extrapolação absoluta

N é o número de pessoas-base e x=N/10.000. O cenário de produção usa 11,45 milhões de pessoas-base como referência municipal de planejamento. Não há distribuição produtiva medida de chaves, versões por pessoa, coexistência de gestores ou concentração das assinaturas. As duas seeds mostram sensibilidade a essa composição. Os intervalos abaixo são cenários, sem interpretação probabilística. [Referência municipal e limitações](V9_Pressao_Chaves_Indice_Colisao_Por_Gestor_20261014.md#o-que-falta-para-prever-1145-milhões)

- **Densidade constante.** Para cada passe entre bases, prever U10 × x², assumindo S e G proporcionais a N e densidade igual à do 10k daquela população. Para a própria base usar própria10 × x. A projeção soma as incidências entre bases observando o padrão sem sobreposição dos quatro pontos. Sobreposição futura reduziria a união projetada para os mesmos totais inclusivos.
- **Inclinação observada.** Para cada passe, prever U10 × x^p com p=ln(U10/U4)/ln(2,5). Para PHON_M_LAST na seed 355, o zero no 4k torna p indefinido. Usa-se o cenário quadrático ancorado nas 14 incidências 10k. Contagens raras amplificam a incerteza. As incidências próprias conservam a hipótese linear. O cálculo reproduz a âncora 10k em ambos os cenários.
- **Gold e SQL.** Escores projetados = incidências projetadas × média de registros pontuados por incidência do 10k da mesma seed. Lotes da instância = lotes10 × x, mantendo o caminho de publicação e a instrumentação. Uma mudança de fan-out que também aumente lotes por fonte invalidaria a hipótese linear de SQL.
- **Tempo de FULL.** Escalar a fase exclusiva read-gold-candidates pela razão de incidências, a fase full-gold-scoring pela razão de escores e o restante do elapsed por x. As duas fases medidas duraram 46,379/0,417 s na seed 355 e 26,256/0,378 s na 85229684. A parcela restante inclui manutenção de blocking, Silver e publicação. Quedas de localidade, spill, contenção, alteração de hardware ou manutenção superlinear podem elevar muito o tempo.
- **Memória.** Cenário de reserva do processo: RSS10 × x, somado a 128–512 bytes por escore que exceder a quantidade linear escores10 × x. Os bytes são hipóteses de retenção, sem ajuste por regressão. Para 85229684, o RSS10 não foi preservado. Usou-se explicitamente o RSS4 × 2,5 como âncora de reserva (2,16 GiB), o que também multiplica custos fixos. A projeção não dimensiona toda a instância SQL, cache, tempdb nem o host. Não se pode certificar capacidade de memória produtiva com esses recibos.

| Pessoas-base / seed | Modelo entre bases | Incidências projetadas | Escores Gold | Lotes SQL | FULL horas | RSS Runner GiB |
|---|---|---:|---:|---:|---:|---:|
| 100k / 355 | densidade | 247.720 | 413.168 | 1.940.350 | 1,22 | 6,74–6,87 |
| 100k / 355 | inclinação | 153.095 | 255.344 | 1.940.350 | 0,87 | 6,73–6,80 |
| 100k / 85229684 | densidade | 274.690 | 491.919 | 2.002.030 | 0,68 | 21,62–21,77 |
| 100k / 85229684 | inclinação | 462.851 | 828.879 | 2.002.030 | 1,03 | 21,66–21,93 |
| 11,45 M / 355 | densidade | 3,090 bilhões | 5,154 bilhões | 222.170.075 | 11.294 | 1.381–3.222 |
| 11,45 M / 355 | inclinação | 0,846 bilhão | 1,411 bilhão | 222.170.075 | 3.119 | 935–1.437 |
| 11,45 M / 85229684 | densidade | 3,419 bilhões | 6,124 bilhões | 229.232.435 | 6.335 | 3.198–5.385 |
| 11,45 M / 85229684 | inclinação | 18,462 bilhões | 33,061 bilhões | 229.232.435 | 34.116 | 6.410–18.230 |

O cálculo aberto abaixo também emite as três incidências projetadas por passe em cada uma das oito linhas. Em 100k, FIRST_BIRTH_YEAR varia de 127.003 a 445.055 incidências entre bases nos cenários, ante 3.783–12.572 para LAST_M_PHON e 23–1.400 para PHON_M_LAST. O grande afastamento das projeções municipais é consequência de prolongar por 1.145× uma inclinação estimada entre apenas dois pontos. [Calculador offline e insumos agregados](evidence/V9_Fase_A_46329083220/projecao_sem_full.py)

### Orçamentos propostos para decisão do PO

| Recurso por FULL | 100k DEV | Produção, 11,45 M | Fundamento da proposta |
|---|---:|---:|---|
| Janela de FULL | 2 h | 24 h | Janela parcial para o FULL em DEV e ciclo diário como objetivo operacional proposto para produção. |
| RSS do Runner | 8 GiB | 256 GiB | Envelopes de processo a arbitrar com a capacidade física. Reservar SQL e sistema operacional separadamente. |
| Lotes SQL da instância, com observadores | 2,2 milhões | 250 milhões | Arredondamento acima do maior cenário linear, com cerca de 10% e 9% de folga. |
| Escores Gold | 1 milhão | 500 milhões | No 100k, reserva de cerca de 21% sobre o maior cenário. Em produção, limite de trabalho deliberadamente abaixo do custo projetado, a conciliar com a janela diária e capacidade contratada. |

Como detector proposto de trabalho redundante, usar **média de até 2,0 escores por incidência** em cada FULL (contra máximo observado de 1,791 entre os quatro pontos), além da reconciliação por incidência entre o número de escores e os registros de origem elegíveis distintos. Repetir uma tripla fonte–destino–registro é defeito verificável. Média acima de 2,0 também pode decorrer de versões legítimas e deve abrir investigação da multiplicidade antes de classificar redundância. O limite proposto não corta candidatos ou registros.

**Encaminhamento ao PO.** No 100k, tempo, lotes e escores ficam dentro dos valores propostos nos quatro cenários. A reserva estimada de RSS da seed 85229684 excede 8 GiB e depende justamente da âncora imputada. No porte municipal todos os cenários excedem janela, RSS e escores. Sob as premissas e orçamentos propostos, a viabilidade produtiva não está demonstrada. Cabe ao PO decidir janela, capacidade e orçamentos, e priorizar em §4.2 o diagnóstico de FIRST_BIRTH_YEAR. Os resultados são projeções analíticas feitas com os recibos existentes, sem medição 100k, promoção de política ou aprovação da Fase A.
