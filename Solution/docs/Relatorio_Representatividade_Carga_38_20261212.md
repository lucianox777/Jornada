# Representatividade da carga e prontidão do confronto 20k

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

Oito testes dos casos/orçamento/censo/previsão e quatro de diagnósticos passaram. Arquitetura passou nos 25 projetos versionados, self-test passou; 24 locks/procedência NuGet e superfície de segurança passaram, sem mudança de dependências. A primeira execução de arquitetura sobre a árvore local inteira acusou o utilitário ignorado `publication-tf-preflight/preflight.csproj`; ele não é projeto do produto e foi preservado. Reexecução sobre cópia dos projetos versionados, com a política canônica intacta, passou. A CI repete o gate em checkout limpo. Nenhuma exceção foi adicionada à matriz.

## Menor próximo passo proposto se a transferência permanecer incerta

**PROPOSTA, NÃO AUTORIZADA/NÃO EXECUTADA neste mandato.** A lacuna primária que um ensaio local adicional não resolve é o snapshot científico: solicitar um único microperfil hospedado de engenharia B, pelo procedimento existente de custódia, com teto de **15 minutos-runner**, débito zero A/P5, sem TRAIN/VALIDATION/TEST, scoring, publicação ou ativação. Pergunta: qual é o custo da validação 51830 por política com os bytes reais, e quanto do mecanismo repetido removido pela #2077 é efetivamente transferível? Não é uma nova campanha nem substitui o contraste de identidade.

Desenho mínimo: autenticar envelope e hashes científicos do ZIP original e JSON operacional; manter todo o material privado no job; emitir somente tamanho, schema/agrupamento, cardinalidades dos dicionários e agregados sanitizados. Usar banco SQL descartável, mesma política/snapshot imutáveis, comparar o bloco original de validação e o bloco atual em ordem A/B/B/A sobre tabelas **temporárias**, sem chamar o publicador ou emitir/consumir concessões. Conferir igualdade do resultado da validação e registrar CPU, leituras e relógio. As linhas temporárias não são decisões nem publicações aprovadas. Preservar todos os predicados originais e o fail-closed: qualquer incompatibilidade encerra sem adaptar o modelo/guardas. Preservar também controles de bytes adulterados e resultado esperado de rejeição.

Custo proposto: até 2 min de preparo/custódia + 2 min de instalação/materialização + 3 min para quatro blocos (máximo 45 s por bloco; timeout exclusivamente do ensaio, sem alterar produto) + 1 min de verificações/recibo = 8 min de trabalho; **25% = 10 min**, mais 3 min de descarte/encerramento, previsão 13 min e teto 15 min. Se o preparo ou a validação ultrapassarem essas parcelas, não iniciar bloco adicional; publicar custo parcial/limitação. Reserva solicitada: 15 min de **B hospedado**, zero de P5. Implementação/gates desse modo exigiriam orçamento B separado, registrado antes do despacho; esta previsão não os oculta no custo do microperfil. Sem exportar payload/chaves/SQL com parâmetros; verificar descarte e nenhuma conexão persistente.

A decisão necessária ao PO é autorizar esse acesso/perfil restrito no job de custódia e sua reserva B; a autorização de investigação local atual não o concede. Mesmo se favorável, esse microperfil não resolve a diversidade de candidatos/ausência de registros seguros nem mede B14–B16 e não autoriza o 20k. O passo executável subsequente é atualizar a previsão com o custo **medido** da guarda e, se ainda insuficiente, apresentar o menor ensaio operacional custodiado necessário, antes de qualquer reserva/campanha. Não pedir reconstrução dos materiais científicos descartados nem dividir jobs/reutilizar estado por inferência.

## Operação residual localizada, sem alteração especulativa

O catálogo e o plano estimado do primeiro B atual de L4K760 identificam o hash **3F40835B6B86DA21**, emitido por `V9OperationalBlockingManifest.ReadIsolatedAsync`: leitura completa das sete colunas e ordenação binária do manifesto, com conferência de contagem independente. O plano retido usa Clustered Index Scan em `PK_blocking_chave_v9`, Sort e paralelismo, estimando 123.998 linhas; é estimativa, não contagem física observada de spill/linhas executadas. CPU acumulada retida desse statement foi 29,061 s naquele percurso de dois cortes, não tempo exclusivo do B2 nem custo a somar ao Runner.

A ordenação binária, o hash com campos prefixados por comprimento, as condições de vigência/projeção e a contagem independente são contratos de integridade. Os índices existentes têm outra ordenação/colunas. Um novo índice de cobertura persistente exigiria ampliação expressa conforme este mandato; não foi criado. Também não se compartilhou o resultado pré-calculado entre conferências independentes nem se substituiu a ordem SQL por uma ordem CLR cuja equivalência não estivesse demonstrada. O perfil G8K verificará a contribuição desse caminho e dos demais statements com diversidade/reavaliação, sem pressupor que seja a causa histórica do tempo Gold/B14.

## Interrupção L4K760/B2 e ajuste finito da sequência

A referência de 16 cortes e os primeiros A1/B1 de dois cortes passaram. B2 interrompeu no primeiro corte depois de aproximadamente 212 s de observação do Processor: a pós-conferência exigiu o evento de sucesso por lote e não o encontrou (`PROCESSOR_INTERNAL_TIMING`). O log privado preservado contém **LEASE_LOST**, mensagem canônica de perda de lease, sem evento de sucesso. O cliente já observara o estado terminal usado na consulta SQL. A sequência permite a hipótese de corrida entre commit e heartbeat, mas não prova que a perda tenha sido benigna: não substituir o evento por uma presunção de sucesso, não ampliar lease/timeout e não declarar causa raiz resolvida. Bancos/contêineres descartados normalmente; nenhuma publicação de linkage foi admitida nesse percurso. Não é prova da causa histórica de B14.

B2 conta como FAIL e posição consumida no teto 16; A2 não foi iniciado. O contraste A1/B1 é descritivo, **não ABBA concluído**. Sem retry automático desse preparo de 4k CPF em um pacote. Prosseguir somente com o G8K independente já pré-declarado, cujos pacotes menores permitem examinar diversidade/estoque sem contornar a guarda; mantidos recursos, modelo e entradas do próprio caso. As contraprovas válidas da #2077 continuam com seus escopos. A incompletude e o custo de B2 serão parte do resultado final e do risco de prontidão, não apagados da matriz.
