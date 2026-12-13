# Representatividade da carga e prontidão do confronto 20k

**Resultado local, 13/12/2026: B.** Ganho da #2077 reproduzido, custos de diversidade/histórico localizados e limites quantificados; transferência ao #38 e prontidão P5 ainda não demonstradas. O próximo passo é uma proposta restrita de medição sob custódia, dependente de decisão, sem campanha executada.

**DECISÃO DO PO, 12/12/2026, engenharia B.** Continuidade da #2077, baseline protegida `4c15462c2dc6330ff2186f0017a2f5aa72f7face`, Source `2d310112dc6896176f622b580959f9e601778668`. Objetivo: explicar diferenças de carga/custo, localizar operações remanescentes e concluir por A (correção equivalente integrada e plano fundamentado), B (transferência ao #38 incerta e menor medição/decisão necessárias) ou C (bloqueio com evidências/autorizações mínimas). Uma melhoria isolada ou PR aberta não encerra a rodada.

Não há autorização de campanha/retry científico, consumo/realocação A/P5, acesso local ao pacote #38, TEST ou HML/PROD. Preservar #2076/#2077, critérios, modelo, limiares, margem, política, permissões, isolamentos e todas as evidências/FAILs. B14 permanece indeterminado. Saldo oficial reutilizado: A 30h39min38s, global 17h20min22s, P5 2h23min35s, reserva zero. Engenharia B tem contabilização própria; subtotal hospedado conhecido #2074–#2077 15h04min16s, parcial quanto ao histórico global.

## Limite e pré-registro imutável

Início UTC **2026-12-13T01:57:20.709240+00:00**, correspondente a **12/12/2026 22h57min20s BRT**. Janela única de seis horas, sem renovação; terminar novos ensaios antes de faltar margem de quinze minutos para preservar evidências/limpar. Até dezesseis percursos físicos medidos, incluindo referência preparatória e qualquer interrupção/reprovação. População máxima 8.000 bases, nunca versões no lugar de bases. Cada início/fim é registrado no inventário local; geração/preparo de um percurso que falhe também consome sua posição. Gates de integração são separados, obrigatórios e contabilizados, sem dispensa para caber na janela.

## Matriz curta pré-declarada

Modelo de controle eb07231b/recibo 93bb45f3, superior 0,95, inferior 0,05 e margem 0,5, sem nova frequência/modelo ou gabarito no decisor. Mesmos bytes de modelo por comparação. Sem abertura do #38; nenhuma variação de snapshot foi autorizada por inferência sobre seu tamanho. Snapshot de controle tem 45.402 bytes; tamanho e cardinalidades dos dicionários do #38 continuam desconhecidos nos metadados disponíveis. Sua política nominal histórica é AbstainCandidate, ContextPopulation 11911337, UnpublishedOccurrenceCount 20; isto não informa tamanho ou incidência de abstenção.

| Caso | Desenho | Percursos iniciais | Hipótese |
| --- | --- | ---: | --- |
| L4K64 | 8k bases totais; B1 4k referências CPF, B2 64 consultas dirigidas; restantes completam 16 entregas | 1 referência B1–B16 + 1 atual B1–B2 | Estoque maior com publicações mantidas, comparável ao S512/P64 no mecanismo; não reexecutar os pequenos |
| L4K760 | Mesmo estoque/atributos e 760 consultas em B2 | 1 referência B1–B16 + A/B/B/A B1–B2 | Publicações maiores com estoque mantido; A anterior à #2077, B atual; persistência do ganho com estoque/ledger maiores |
| G8K | Gerador existente seed 31709, dois grupos de 4k, quatro gestores, duas ondas, 16 entregas | 1 referência B1–B16 + 1 atual B1–B16 | Diversidade real dos pedidos/candidatos, reavaliações, versões, histórico e evidência incompleta; separar registros abstidos de candidatos sem registro seguro |

Nove percursos iniciais. Até seis posições adicionais, apenas se o perfil sustentar **uma** otimização residual: A/B/B/A contra a master #2077 no caso pertinente, mais até dois controles de falha realmente afetados; uma posição restante para impedimento/preparo. Todos contam no mesmo teto 16, sem aumentar timeout. Não executar um percurso sem margem conservadora de 35 minutos e quinze de encerramento, ou previsão maior já medida; os timeouts de produto continuam intocados. Não combinar exaustivamente fatores nem repetir os 96 cortes/controles válidos.

Mesma materialização selada, ordem, política, estado inicial e recursos por comparação. Referência preparatória obrigatória para admitir a etapa experimental; nenhuma dispensa de cobertura. O perfil parcial é engenharia sem novo ETAPA_3/4_PASS científico. Casos incompletos mantêm candidatos e denominadores e não viram ausência de candidato. Nenhuma aprovação por INSERT/concessão artificial.

Recursos mantidos: engine Linux existente, SQL descartável 2 CPUs/3072 MiB, SQL memory 2304 MiB, Query Store 128 MiB, aplicação no namespace de rede exclusivo e sem conexão persistente. JornadaLocal/NAS/IBGE preservados. A campanha histórica usava hosted_pilot sem caps Docker explícitos; isso difere da configuração local, e seus picos RSS/disco eram do host, não uso exclusivo do SQL. Hardware efetivo e memória SQL histórica não são inferidos desses picos.

Métricas por corte: versões/origens/Gold/ledger, novas observações e reavaliações, publicações inferiores, candidatos por observação e conjuntos distintos, registros seguros/pontuáveis, candidatos sem registros versus com registros não pontuáveis, fases parentais e subfases não aditivas, CPU/leituras/esperas/planos e instruções dominantes. Texto SQL/dados/IDs privados permanecem somente na área temporária; registros públicos usam códigos fechados, hashes, contagens e digests. Separar instrumentação de trabalho funcional. Aquecimento/ordem/caches/interferência são registrados, sem conclusão causal a partir de uma execução.

Qualquer otimização precisa de equivalência individual/agregada de campos, candidatos, LogOdds/ranking, decisões, concessões/publicações, estoques e denominadores, apenas com normalizações aprovadas. Isolamentos, verificações independentes, constraints/triggers/permissões e falha fechada preservados. Mudança persistente de schema, contrato, privilégio ou semântica vai ao PO antes de ampliar escopo.

## Entrega e previsão

Confrontar os novos recibos com P760/S512/U32, perfis 4k/8k anteriores e B9–B13 históricos, distinguindo medido/diferente/desconhecido. Não chamar perfis antigos de novas medições. Não transferir ganho percentual local ao pipeline #38 inteiro. B14–B16 ausentes não valem zero. Previsão completa inclui geração/preparo, dois braços, Processor/Runner/publicação, avaliador/verificações/instrumentação, 25% e encerramento, com hipóteses/incertezas explícitas. Se insuficiente, propor a menor medição governada, sua pergunta, desenho, limites/custo/reserva — **não executar**. Não repartir jobs ou reaproveitar estado de tentativas sem desenho próprio de custódia.

Documento temático, índice e resumo da #1851 serão sincronizados; histórico e aceites anteriores preservados. Alterações admissíveis só serão concluídas após integração protegida e pós-merge/Diagnostics/gates pertinentes. Mesmo um resultado favorável não autoriza outro 20k.

## Comparabilidade dos recibos existentes — antes dos novos resultados

Os números abaixo são **reconciliação de evidências existentes**, não execuções novas. Candidatos, versões comparadas e ausência de evidência são incidências por observação/corte; não pessoas-base distintas. Origens não equivalem a versões nem bases. Tempos internos são subconjuntos do Runner. Os perfis 4k/8k são a variante otimizada da #2073, anterior à instrumentação atual/#2077, não um contrafactual científico da nova master. [Dados e limitações](evidence/V9_Limiar_Inferior_38/load-representativeness/existing-comparability.json).

| Fonte | Corte | Origens | Observações avaliadas | Publicações inferiores | Incidências candidatas | Candidatas sem evidência pontuável | Registros não pontuáveis | Ledger s | Marcador Gold s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| #2077/P760-ABBA/B1 | 2 | 761 | 760 | 760 | 760 | 0 | 0 | 1.761 | 0.002 |
| #2077/S512-ABBA/B1 | 2 | 576 | 64 | 64 | 64 | 0 | 0 | 0.724 | 0.002 |
| #2077/U32V2-reference | 2 | 97 | 64 | 0 | 2112 | 2048 | 2048 | 0.428 | 0.001 |
| #2073/4000-control | 9 | 4897 | 2640 | 80 | 4765 | 3036 | 1905 | 3.372 | 4.278 |
| #2073/4000-control | 12 | 7838 | 3823 | 35 | 9421 | 5755 | 3316 | 7.091 | 8.569 |
| #2073/4000-control | 13 | 7838 | 3717 | 2 | 9662 | 5920 | 3491 | 2.100 | 8.840 |
| #2073/4000-control | 16 | 7838 | 4029 | 1 | 10574 | 6452 | 3941 | 8.326 | 9.618 |
| #2073/8000-control | 9 | 9721 | 5527 | 159 | 13357 | 8700 | 4252 | 4.347 | 6.515 |
| #2073/8000-control | 12 | 15459 | 8092 | 80 | 26248 | 15875 | 7283 | 5.257 | 14.699 |
| #2073/8000-control | 13 | 15459 | 7876 | 2 | 27058 | 16376 | 7631 | 4.075 | 14.736 |
| #2073/8000-control | 16 | 15459 | 8473 | 2 | 29927 | 17830 | 8599 | 10.694 | 15.584 |
| 48993654671/experimental | 9 | 24178 | 6001 | 760 | 10737 | 3666 | 0 | 620.930 | 27.743 |
| 48993654671/experimental | 10 | 28965 | 6535 | 436 | 15788 | 5100 | 0 | 368.239 | 51.389 |
| 48993654671/experimental | 11 | 33810 | 7553 | 262 | 20842 | 6772 | 0 | 230.152 | 72.483 |
| 48993654671/experimental | 12 | 38619 | 8814 | 181 | 26245 | 8586 | 1 | 154.410 | 90.563 |
| 48993654671/experimental | 13 | 38619 | 6140 | 2 | 24614 | 8773 | 1 | 10.604 | 82.962 |

**Diferença causal de carga já demonstrável pelo censo.** Em B9–B11 históricos experimentais, todos os registros comparados foram pontuáveis (9.632/13.962/18.422), mas havia 3.666/5.100/6.772 incidências candidatas sem evidência pontuável. Pelo contrato do censo, essas incidências têm zero registros comparados contabilizados no censo seguro (não prova de inexistência física em Silver); não são abstenções TF sobre registros comparados. B12/B13 têm apenas uma comparação não pontuável, portanto pelo menos 8.585/8.772 incidências de zero registros, respectivamente (limite inferior = candidatas sem evidência − registros não pontuáveis). Isso não identifica por si só a causa de ausência de registros, a qual exige procedência individual não preservada no agregado.

Nos 4k/8k de controle, milhares de registros efetivamente comparados se abstiveram. Não equiparar essa carga à científica nem alterar a fixture/TF para fabricar equivalência. P760/S512 tinham somente uma pessoa/conjunto candidato por consulta; U32 tinha 32 referências com termo TF não publicado por consulta. A nova captura distingue zero registros de registro não pontuável e mede cardinalidade distinta de pessoas/conjuntos, reavaliações e histórico.

**Snapshot:** controle de 45.402 bytes, V9_FITTED_SNAPSHOT_V3, 81 células conjuntas; quatro slots TF ativos com 120/104/121/91 termos publicados (pessoa primeiro/último, mãe primeiro/último). Blocking usa dois passes conjuntos de prefixos de nome/mãe, comprimentos 3 e 4. Esses são fatos da fixture, não características inferidas do #38. O digest, agrupamento BLIND e parâmetros nominais históricos do #38 são conhecidos; comprimento dos bytes, cardinalidade dos seus dicionários e diversidade dos conjuntos candidatos históricos continuam desconhecidos. Não inferir equivalência de estrutura pelo schema ou pela coincidência de contagens.

**Recursos:** histórico `hosted_pilot` sem caps Docker explícitos; RSS/disco agregados de host não determinam CPU/memória exclusivos do SQL. Os novos ensaios mantêm os caps locais de 2 CPUs/3 GiB e SQL 2304 MiB. A diferença de recursos existe, mas não prova por si só por que o histórico foi mais caro.

## Primeiro caso L4K64 — resultado exploratório

Concluídos dois percursos: referência B1–B16 (901,850 s, 8.000 versões admitidas) e atual B1–B2 (354,330 s, 4.064 versões efetivamente admitidas; não usar 8k no denominador desse perfil parcial). Corpus de 8k bases únicas, snapshot inalterado de 45.402 bytes. B2 teve 64 novas observações, 64 incidências candidatas, uma pessoa/conjunto candidato distinto, sem ausência de registros/TF; houve 64 publicações inferiores reais pelo Runner. Contratos, concessão, ledger, índice, Gold/Serving e verificações ordinárias passaram. É perfil de engenharia, não novo aceite científico.

Na referência, B1 levou 239,873 s: Processor observado 211,71 s, janela interna reserva→atualização final 207,447 s; não atribuir esse preparo à publicação inferior. B16 também concluiu sem aumentar timeout. No atual B2: corte 28,097 s, Runner 17,670 s, progressive-ledger 0,880 s, marcador Gold 2 ms; família completa de leitura Gold 91 ms; manutenção do blocking antes/durante publicação 3,077/7,078 s (subfases, não somar novamente ao Runner). Contra os pequenos, o estoque/histórico cresceram, mas o conjunto candidato permaneceu trivial: não representa a diversidade científica.

A captura SQL durante o preparo local é uma observação diagnóstica com interferência declarada, não ensaio balanceado: inserções de vínculo e atualização da referência progressiva ocorreram cerca de 4k vezes; CPU de módulos/procedures é inclusiva e não deve ser somada às instruções internas. O catálogo também localizou **A673858713D74B57**, uma consulta da própria coleta de operadores XML (`plan_operators`), com 73,420 s de CPU retida ao final do percurso atual. Esse custo é do instrumento local e está fora das janelas publicadas de corte; a campanha histórica não coletava Query Store/planos por esse caminho. Não usá-lo como explicação de B14/620,93 s nem como ganho do runtime. O custo funcional remanescente observado está especialmente na manutenção/leitura completa do blocking; a trajetória G8K verificará o comportamento com maior diversidade antes de qualquer correção.

## Reconciliação da granularidade temporal e checks locais

`phase_intervals` particiona um único relógio: em #2076/#2077, os novos marcos `read-gold-plan/open/stream/independent/hydrate/membership-guard/remount` subdividem a antiga janela `read-gold-candidates`. O marcador isolado não é uma duração parental. A tabela anterior preserva os marcadores brutos; a comparação normalizada usa a soma **disjunta** de toda a família `read-gold-*`. Em L4K64/B2 atual são 91 ms, dos quais 2 ms no marcador inicial; P760/B1–B2 da #2077 são 223/198 ms, S512 61/64 ms e U32V2 70 ms. B9 científico tinha somente o marco antigo de 27.743 ms. Não interpretar 2 ms como tempo completo, nem adicionar essa família novamente ao Runner. Recibos históricos permanecem intactos; `goldReadFamilyMs` é uma representação derivada com teste positivo de granularidades antiga/nova.

Onze testes dos casos/orçamento/censo/previsão/sanitização/exportação/isolamento do modo e quatro de diagnósticos passaram. Arquitetura passou nos 25 projetos versionados, self-test passou; 24 locks/procedência NuGet e superfície de segurança passaram, sem mudança de dependências. A primeira execução de arquitetura sobre a árvore local inteira acusou o utilitário ignorado `publication-tf-preflight/preflight.csproj`; ele não é projeto do produto e foi preservado. Reexecução sobre cópia dos projetos versionados, com a política canônica intacta, passou. A CI repete o gate em checkout limpo. Nenhuma exceção foi adicionada à matriz.

## Menor próximo passo proposto se a transferência permanecer incerta

**PROPOSTA, NÃO AUTORIZADA/NÃO EXECUTADA neste mandato.** A lacuna primária que um ensaio local adicional não resolve é o snapshot científico: solicitar um único microperfil hospedado de engenharia B, pelo procedimento existente de custódia, com teto de **15 minutos-runner**, débito zero A/P5, sem TRAIN/VALIDATION/TEST, scoring, publicação ou ativação. Pergunta: qual é o custo da validação 51830 por política com os bytes reais, e quanto do mecanismo repetido removido pela #2077 é efetivamente transferível? Não é uma nova campanha nem substitui o contraste de identidade.

Desenho mínimo: autenticar envelope e hashes científicos do ZIP original e JSON operacional; manter todo o material privado no job; emitir somente tamanho, schema/agrupamento, cardinalidades dos dicionários e agregados sanitizados. Usar banco SQL descartável, mesma política/snapshot imutáveis, comparar o bloco original de validação e o bloco atual em ordem A/B/B/A sobre tabelas **temporárias**, sem chamar o publicador ou emitir/consumir concessões. Conferir igualdade do resultado da validação e registrar CPU, leituras e relógio. As linhas temporárias não são decisões nem publicações aprovadas. Preservar todos os predicados originais e o fail-closed: qualquer incompatibilidade encerra sem adaptar o modelo/guardas. Preservar também controles de bytes adulterados e resultado esperado de rejeição.

Custo proposto: até 2 min de preparo/custódia + 2 min de instalação/materialização + 3 min para quatro blocos (máximo 45 s por bloco; timeout exclusivamente do ensaio, sem alterar produto) + 1 min de verificações/recibo = 8 min de trabalho; **25% = 10 min**, mais 3 min de descarte/encerramento, previsão 13 min e teto 15 min. Se o preparo ou a validação ultrapassarem essas parcelas, não iniciar bloco adicional; publicar custo parcial/limitação. Reserva solicitada: 15 min de **B hospedado**, zero de P5. Implementação/gates desse modo exigiriam orçamento B separado, registrado antes do despacho; esta previsão não os oculta no custo do microperfil. Sem exportar payload/chaves/SQL com parâmetros; verificar descarte e nenhuma conexão persistente.

A decisão necessária ao PO é autorizar esse acesso/perfil restrito no job de custódia e sua reserva B; a autorização de investigação local atual não o concede. Mesmo se favorável, esse microperfil não resolve a diversidade de candidatos/ausência de registros seguros nem mede B14–B16 e não autoriza o 20k. O passo executável subsequente é atualizar a previsão com o custo **medido** da guarda e, se ainda insuficiente, apresentar o menor ensaio operacional custodiado necessário, antes de qualquer reserva/campanha. Não pedir reconstrução dos materiais científicos descartados nem dividir jobs/reutilizar estado por inferência.

## Operação residual localizada, sem alteração especulativa

O catálogo e o plano estimado do primeiro B atual de L4K760 identificam o hash **3F40835B6B86DA21**, emitido por `V9OperationalBlockingManifest.ReadIsolatedAsync`: leitura completa das sete colunas e ordenação binária do manifesto, com conferência de contagem independente. O plano retido usa Clustered Index Scan em `PK_blocking_chave_v9`, Sort e paralelismo, estimando 123.998 linhas; é estimativa, não contagem física observada de spill/linhas executadas. CPU acumulada retida desse statement foi aproximadamente 29,06 s naquele percurso de dois cortes, não tempo exclusivo do B2 nem custo a somar ao Runner.

A ordenação binária, o hash com campos prefixados por comprimento, as condições de vigência/projeção e a contagem independente são contratos de integridade. Os índices existentes têm outra ordenação/colunas. Um novo índice de cobertura persistente exigiria ampliação expressa conforme este mandato; não foi criado. Também não se compartilhou o resultado pré-calculado entre conferências independentes nem se substituiu a ordem SQL por uma ordem CLR cuja equivalência não estivesse demonstrada. O perfil G8K verificará a contribuição desse caminho e dos demais statements com diversidade/reavaliação, sem pressupor que seja a causa histórica do tempo Gold/B14.

## Interrupção L4K760/B2 e ajuste finito da sequência

A referência de 16 cortes e os primeiros A1/B1 de dois cortes passaram. B2 interrompeu no primeiro corte depois de aproximadamente 212 s de observação do Processor: a pós-conferência exigiu o evento de sucesso por lote e não o encontrou (`PROCESSOR_INTERNAL_TIMING`). O log privado preservado contém **LEASE_LOST**, mensagem canônica de perda de lease, sem evento de sucesso. O cliente já observara o estado terminal usado na consulta SQL. A sequência permite a hipótese de corrida entre commit e heartbeat, mas não prova que a perda tenha sido benigna: não substituir o evento por uma presunção de sucesso, não ampliar lease/timeout e não declarar causa raiz resolvida. Bancos/contêineres descartados normalmente; nenhuma publicação de linkage foi admitida nesse percurso. Não é prova da causa histórica de B14.

B2 conta como FAIL e posição consumida no teto 16; A2 não foi iniciado. O contraste A1/B1 é descritivo, **não ABBA concluído**. Sem retry automático desse preparo de 4k CPF em um pacote. Prosseguir somente com o G8K independente já pré-declarado, cujos pacotes menores permitem examinar diversidade/estoque sem contornar a guarda; mantidos recursos, modelo e entradas do próprio caso. As contraprovas válidas da #2077 continuam com seus escopos. A incompletude e o custo de B2 serão parte do resultado final e do risco de prontidão, não apagados da matriz.

O recibo sanitizado `L4K760-processor-failure.json` vincula por SHA-256 o log privado: um evento de perda de lease, zero de sucesso. O código vigente remove `ingestao.lote_heartbeat` na mesma transação que finaliza o lote; a renovação exige a existência da linha/token e retorna falso se ela desaparecer. Isso demonstra um **interleaving possível** entre finalização e renovação; não prova o escalonamento efetivo do caso. A janela termina com recursos descartados, sem dados para reconstruir retrospectivamente esse escalonamento. A cobertura de marcos não foi relaxada, e a falha não foi convertida em PASS ou atribuída ao modelo.

## Leitura inicial G8K, antes da conclusão

O contraste de carga já aparece sem alteração de código: na referência G8K/B8, 9.395 versões persistidas e 3.985 observações reavaliadas, 2.115 pessoas e 1.775 conjuntos candidatos distintos; família Gold 4,379 s e duas manutenções de blocking 11,225 s. L4K760/B2 atual tinha uma pessoa/conjunto e família Gold 155 ms, apesar das 760 publicações inferiores. Isto demonstra que aumentar somente estoque/publicações na fixture dirigida não representa a diversidade/hidratação do caminho Gold. Não é comparação pareada de desempenho entre distribuições, nem permite atribuir causalidade a uma única variável ou transferir proporção ao #38. O resultado final incluirá todos os 16 cortes, sem selecionar apenas esse ponto.

**Preservação dos recibos públicos.** As exportações `*-reconciled.json.gz` acrescentam os arquivos agregados já escritos por cada percurso, seus hashes e os cinco digests (versões, origens, Gold, fatos e índice), avaliações/publicações inferiores e consumo da concessão por corte. A exportação exige cobertura exata, contagens inteiras, schema fechado e todos os digests; testes rejeitam campos privados/indevidos, estoques ausentes, booleanos como contagens e cortes faltantes. Os recibos originais continuam preservados. Isso não é nova execução nem nova comprovação científica; explicita as evidências já conferidas pelo comparador individual/estoques no percurso.

## Mecanismo de crescimento Gold demonstrado na referência G8K

Em L4K760/B2 atual, os hashes **693298F4F01E60A5** (leitura candidata) e **9E79B821B7812E1D** (conferência independente) executaram **uma vez cada**, com 30/41 leituras e CPU 544/474 µs. As 760 observações compartilham bindings de lookup no modelo de controle; seus dados individuais continuam distintos para classificação/censo. Não são 760 consultas físicas independentes à Gold.

Em G8K/B16 de referência, os mesmos dois hashes executaram **3.833 vezes cada**, com 3.482.921/3.532.289 leituras e CPU 4,944/4,704 s. A família Gold totalizou 13,354 s: abertura/execução 12,196 s; planejamento 0,361; stream 0,176; conferência independente 0,400; hidratação 0,028; remontagem 0,189 e marcador inicial 0,004 s. Os relógios SQL e cliente se sobrepõem e não são somados. O plano estimado das consultas usa `IX_blocking_chave_v9_lookup` por Index Seek, joins/Sort; a consulta de prova inclui Table Spool. Isto localiza o custo de milhares de lookups distintos, preservando duas consultas independentes, em vez de presumir uma varredura Gold sem índice. Não é uma proposta de eliminar a prova independente nem de repetir batches já investigados na #2073.

As leituras completas do blocking, hashes **5B80FDAF2C2A4DC5** e **04CB9496E3BBD584**, também permanecem relevantes, com Clustered Index Scan nos planos retidos. O catálogo é cumulativo/limitado aos 75 grupos mais caros, pode apresentar o mesmo hash para templates distintos e inclui CPU de módulos/triggers; não é total exclusivo do SQL, nem deve ser somado com deltas por corte. Capturas de operadores são planos estimados, não prova de spill, waits exclusivos ou cardinalidade efetiva.

**Limite da separação de fatores.** L4K64 versus L4K760 mantém o estoque anterior em 4k e o mesmo modelo, mas novas observações, tamanho do pacote e número de publicações crescem juntos: não atribuir a diferença de todo o corte exclusivamente ao ledger. A decomposição registra o trabalho de HTTP/Processor e os intervalos internos. A/B de L4K760 usa exatamente a mesma materialização/estado para comparar a correção; B2 interrompido impede chamar essa comparação de ABBA completa. G8K é outro perfil, sem igualdade física ou individual presumida com o antigo 8k da #2073; seus números anteriores são contexto.

## Resultado final local — B: transferência ao #38 ainda incerta

**MEDIDO/VALIDADO no escopo de engenharia; não ATIVADO.** O ganho da #2077 foi reproduzido no primeiro par de estoque 4k, com equivalência individual e cinco estoques. O contraste balanceado ficou incompleto pelo FAIL de cobertura temporal com sinal de perda de lease, preservado; não chamá-lo de ABBA concluído. G8K completou 16 cortes de referência e 16 experimentais, 8.000 bases/18.618 versões/15.459 origens, mesma materialização e ordem entre seus braços. Houve **860 publicações inferiores reais e 16 concessões consumidas** no experimental, pelo Runner canônico. Não são novos aceites científicos ou autorização de campanha.

### Custos G8K por corte

Valores em segundos. Ref/Exp identifica políticas diferentes, **não uma comparação de otimização do mesmo runtime**. Gold é a família completa de intervalos; blocking soma somente duas fases disjuntas de manutenção. Não adicionar subfases novamente ao Runner/corte. Todos os recibos e cinco digests por corte estão nos arquivos reconciliados.

| Corte | Corte Ref/Exp | Runner Ref/Exp | Ledger Ref/Exp | Gold Ref/Exp | Blocking Ref/Exp | Publicações inferiores Exp |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B1 | 52.471/52.377 | 16.315/16.238 | 2.522/2.788 | 1.805/1.818 | 6.383/6.222 | 63 |
| B2 | 56.650/58.129 | 19.229/19.994 | 1.477/1.763 | 2.038/1.864 | 8.435/9.350 | 159 |
| B3 | 62.690/63.628 | 24.272/24.536 | 1.555/1.877 | 2.809/2.566 | 10.787/11.349 | 107 |
| B4 | 69.413/70.060 | 29.878/30.119 | 1.940/2.254 | 3.826/3.462 | 11.987/13.137 | 77 |
| B5 | 53.184/53.399 | 28.548/28.643 | 1.643/1.795 | 3.607/3.104 | 12.387/13.315 | 4 |
| B6 | 45.534/57.663 | 29.506/31.586 | 1.698/1.880 | 4.361/3.545 | 12.085/14.562 | 3 |
| B7 | 49.853/51.255 | 33.543/31.819 | 6.874/5.699 | 4.408/3.355 | 11.525/12.916 | 0 |
| B8 | 48.865/46.301 | 32.124/29.208 | 5.063/2.036 | 4.379/3.253 | 11.225/12.697 | 4 |
| B9 | 85.943/88.671 | 42.415/44.497 | 4.065/3.600 | 6.130/5.359 | 17.937/20.834 | 159 |
| B10 | 97.633/99.056 | 52.947/53.564 | 3.654/3.576 | 9.342/6.441 | 22.242/25.729 | 104 |
| B11 | 111.046/106.636 | 64.610/59.386 | 4.153/4.336 | 11.288/7.348 | 29.139/27.767 | 92 |
| B12 | 113.336/112.428 | 65.836/64.256 | 4.330/4.709 | 12.761/8.582 | 25.729/28.397 | 80 |
| B13 | 101.072/96.047 | 67.998/63.477 | 4.099/4.038 | 12.824/8.195 | 27.244/28.283 | 2 |
| B14 | 97.353/87.025 | 72.114/61.941 | 4.481/3.653 | 13.201/8.021 | 30.254/27.749 | 4 |
| B15 | 112.208/91.333 | 78.785/65.156 | 4.264/4.133 | 13.618/8.207 | 30.336/29.031 | 0 |
| B16 | 94.607/103.067 | 67.805/76.055 | 3.956/16.189 | 13.354/8.320 | 25.591/27.849 | 2 |

| Custo agregado | Referência | Experimental |
| --- | ---: | ---: |
| Janelas completas dos 16 cortes | 1251.858 s | 1237.075 s |
| Runner (subconjunto) | 725.926 s | 700.476 s |
| Janela observada do Processor (subconjunto) | 332.136 s | 332.071 s |
| Progressive-ledger (subconjunto) | 55.774 s | 64.326 s |
| Família Gold (subconjunto) | 119.751 s | 83.440 s |
| Manutenção de leitura blocking (subconjunto) | 129.513 s | 135.847 s |
| Manutenção pós-publicação blocking (subconjunto) | 163.773 s | 173.340 s |
| Percurso completo, incluindo preparo/coleta final/limpeza | 1334.667 s | 1312.224 s |

O controlador G8K inteiro durou 2.647,858 s; as janelas completas somam 1.251,858/1.237,075 s. O restante inclui instalação, coleta final e encerramento, sem atribuição exclusiva. Os tempos internos são subconjuntos, não parcelas adicionais. A coleta SQL XML é custo do instrumento local, fora dos cortes; não transferi-la à campanha científica.

### Carga incompleta e histórico

| Corte experimental | Observações | Reavaliadas | Incidências candidatas | Conjuntos distintos | Zero registros seguros | Com registros, todos abstidos | Ledger s | Família Gold s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | 1818 | 110 | 2479 | 695 | 951 | 630 | 1.763 | 1.864 |
| B9 | 5527 | 3823 | 13357 | 1814 | 5173 | 3527 | 3.600 | 5.359 |
| B12 | 8092 | 6396 | 26248 | 3166 | 9668 | 6207 | 4.709 | 8.582 |
| B13 | 7876 | 7739 | 27058 | 3116 | 10064 | 6312 | 4.038 | 8.195 |
| B16 | 8473 | 8224 | 29927 | 3168 | 10928 | 6902 | 16.189 | 8.320 |

G8K reproduziu também o mecanismo de candidatos sem registros seguros, não apenas TF: B9 tem 5.173 incidências de zero registros e 3.527 com registros abstidos. O histórico científico B9 tinha pelo menos/exatamente 3.666 de zero registros e nenhum registro comparado abstido. Os mecanismos coexistem no controle, em proporção diferente; não são a mesma massa. Na referência G8K todos os cortes tiveram zero candidatos sem registros seguros. O código b1 exige origem segura e sua procedência; referências inferiores não se tornam automaticamente evidência segura. Essa regra explica um caminho possível, mas não se atribui individualmente todo caso histórico a ela sem os fatos de procedência descartados.

Ao final, a referência tinha 18.505 transições semânticas/91.135 resultados publicados e o experimental 17.687/83.271; 6.781/7.641 referências Gold, respectivamente. Isso amplia substancialmente histórico e diversidade em relação à fixture dirigida, mas continua abaixo das 38.619 origens científicas em B12/B13 e usa outro modelo/recursos. Leitura Gold científica de 90,563 s versus local de 8,582 s em B12 não permite atribuir a diferença exclusivamente ao estoque, ao SQL ou ao snapshot.

**Resultado adverso preservado:** nos pares de origens do controle, final Ref/Exp TP 1.312/979, FP 0/0, FN 9.452/9.785, recall 12,188%/9,095%, bases divididas 373/662. Não são métricas do #38 nem evidência para selecionar/ativar política. A barreira estatística das duas trajetórias é `STATISTICALLY_INDETERMINATE/DYNAMIC_DEPENDENT_TRAJECTORY`; zero FP pontual não certifica FDR/FOR. Todos os censos e indicadores, favoráveis ou desfavoráveis, estão preservados. `originPairs.people` conta bases e o campo histórico `resolved` conta entradas resolvidas no universo de origens; não interpretá-lo como número de bases integralmente resolvidas.

### Operações residuais e decisão de não iniciar outro ajuste especulativo

Além das leituras de blocking e das milhares de consultas distintas já localizadas, B16 experimental reteve CPU 4,369 s/739.936 leituras no hash **7B8534BB09068B53** (guarda de cobertura de `#runner_members`, linha 127) e 3,320 s/308.857 leituras em **A0ACA434C93D264C** (guarda de universo run_item/resultado, linha 199). O primeiro somou apenas 4,552 s de CPU retida no catálogo inteiro, concentrados no último corte, enquanto o intervalo cliente ledger foi 16,189 s. Não atribuir todo esse intervalo a uma consulta; nem somar CPU paralela/retida ao relógio cliente. A captura não demonstra sua contribuição no #38.

Essas guardas continuam obrigatórias. Índice temporário ou recompilação pontual são hipóteses técnicas ainda não medidas, não correções aprovadas por inferência; índice persistente/contrato/privilégio exigiria decisão específica. Não gastar novos quatro percursos longos para otimizar especulativamente esse outlier antes de resolver a lacuna do modelo real. O teto 16/6h é limite, não meta de consumo. Nenhum novo ajuste de runtime foi integrado nesta rodada: a master #2077 permanece a baseline funcional, com a nova instrumentação restrita ao perfil local e preservação das contraprovas existentes.

### Previsão atualizada e decisão mínima

O [resumo reproduzível](evidence/V9_Limiar_Inferior_38/load-representativeness/summary.json) reautentica o ZIP histórico por SHA-256 e reconcilia os 29 cortes/5.425 s. Inclui todo o resíduo não atribuído de 269,948 s (preparo/geração/desmontagem/trecho falhado), os dois braços, HTTP/Processor/Runner/publicação, avaliador, verificações e instrumentação histórica. Três cortes ausentes são extrapolados pela amplitude experimental observada, nunca tratados como zero. Aplicados 25% de margem e 900 s de encerramento: **132,506–174,714 min**, sem transferência automática de ganho da fixture. O custo incremental de instrumentação ainda não validado no #38 permanece desconhecido, não zero. Esta faixa é cenário, não teto ou intervalo de confiança.

P5 disponível **143,583 min**; extremo superior excede o saldo em **1.867,844 s (31min07,844s)**, antes da parcela desconhecida. Logo, prontidão para outro 20k **não demonstrada** e reserva científica continua zero. As extrapolações condicionais anteriores de 40k (340,49–579,47 min) e 100k (899,14–5.808,02 min) permanecem históricas/não validadas; não reduzir seus envelopes por estes ganhos locais nem afirmar viabilidade em job de 330 min.

Próximo passo proposto é o microperfil de custódia de até 15 min B descrito acima, sem scoring/publicação/ciência, para medir diretamente o custo dos bytes reais e caracterizar sua estrutura. **Depende de decisão do PO e não foi executado**. Ele não dispensa investigação do sinal de lease nem mede B14–B16; se os resultados ainda não sustentarem uma previsão completa, apresentar o menor complemento governado antes de reservar/despachar campanha. Não há autorização de novo 20k, realocação P5, mudança de política, TEST ou HML/PROD.

## Encerramento local e contabilidade

[Inventário local](evidence/V9_Limiar_Inferior_38/load-representativeness/local-accounting.json): **8 percursos iniciados/concluídos**, sete PASS e um FAIL (incluído), máximo 16; uma população máxima de 8k bases. Controladores serializados: 5796.593 s (96.610 min), dentro de 7618.853 s (126.981 min) de parede desde o início imutável, encerrados antes de seis horas. Tempos por percurso/subfase são subconjuntos, não débitos adicionais. A diferença de parede inclui preparo, inspeção/documentação e esperas; não é CPU exclusiva nem dinheiro.

Três diretórios privados próprios descartados; nenhuma chave/massa/SQL privado remanescente nessa área. Os flags originais de retenção descrevem o instante de captura; as exportações reconciliadas registram o descarte posterior. Nada do laboratório JornadaLocal/NAS/IBGE foi modificado. Gates hospedados serão contabilizados separadamente, sem renovar a janela ou iniciar novo perfil após este encerramento.

A/P5 novo **zero**. Mantidos A 30h39min38s, global 17h20min22s, P5 2h23min35s, reserva científica zero. Subtotal B hospedado conhecido anterior #2074–#2077 15h04min16s é parcial; somar apenas os jobs deduplicados desta integração, nunca o tempo de espera como runner. Estado desta entrega: implementação instrumental e documentação/medição concluídas localmente; integração/pós-merge dependem dos gates no SHA exato.

## Correção de representação do inventário público na CI

A CI candidata `49064933506/1` reprovou no Gitleaks, artefato `16655069683`, SHA-256 `2b2f453d798e31c922234e818bc7d73321cee353725cd6c6f142385416b59544`, conferido diretamente. Dois achados `generic-api-key` em `local-accounting.json` linhas 115/121 eram IDs aleatórios de correlação de percurso, gerados por `Budget.begin` e usados exclusivamente para associar begin/finish no arquivo local; não são credenciais, concessões SQL, chaves de massa ou valores usados em autenticação. Nenhum segredo real foi identificado nesses achados. Não há motivo para incidente global nem para presumir scanner aprovado.

A exportação pública agora usa ordinais sequenciais, mantendo cobertura, duração, status e pareamento exatos; o inventário local original e o FAIL da CI permanecem históricos. Não foi adicionada allowlist, mudado o scanner ou mascarado um segredo. Teste positivo/negativo cobre pareamento, duplicação, ausência de fim e não exportação do ID/relógio monotônico. Manifesto de digests atualizado. A correção não exige novo percurso físico: modelo, dados, decisões, runtime e resultados são idênticos. Nova candidata exige gates completos no SHA corrigido; custos da CI reprovada não são devolvidos nem omitidos.

**Pré-voo da correção do inventário:** 16 testes Python passaram. Gitleaks 8.30.1 extraído do arquivo com SHA-256 canônico `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb`, mesma configuração/raiz relativa, passou em cópia dos **3.656 arquivos versionados**, zero achados; nenhum allowlist ou scanner alterado. O export público preserva oito ordinais com seus begin/finish e o FAIL. Não repetir trajetórias físicas por uma representação de correlação sem efeito no processamento.
