# Criação por grupo coeso — desenho documental, sem execução autorizada

**ID:** GOV-V9-GRUPO-COESO-DESENHO-20261213. **Autoridade e alcance:** [mandato do PO de13/12](Mandato_Higiene_Origem_Grupo_Coeso_20261213.md), item5. **Estado:** PROPOSTA de estudo; não implementação, calibração, medição nova, escolha de limiar ou adoção. Somente relatórios/decisões/recibos existentes, sem SQL, painel, benchmark, geração de massa, código experimental ou recuperação do pacote#38. Tempo local limitado a60min, dentro da janela geral imutável; marcos registrados na#1851. Inferior0,05 e70k/100k suspensos; TEST lacrado; nenhuma reservaA/P5 ou ativação. O acesso automático indevido ocorrido na frente técnica#2091 não é evidência deste estudo nem autorização superveniente; [registroE03](Reconciliacao_1946_AA01_CRA1_20261213.md).

## 1. Evidências históricas e unidades

| Fonte preservada | Identidade da execução e alcance |
|---|---|
|[Primeiro contrasteS4b](Resultado_V9_Fase4_S4b_1k_20261125.md)|45624044593, SHA`79b45599c9877c984647b37ec7b02dab9d9b416f`, artefato15028342328, envelope`a8ba7a9f03a0ab566855d87addd31f27c075acfca6b7868fd391ca36b73fa48c`; contraste em memória, não publicação de alternativa |
|[Matriz ampliada1k](Relatorio_V9_Fase4_1k_20261125.md)|45628489423, SHA`ad991d2daf035b15876fbf9ffc98ae68e836877b`, artefato15029273008, envelope`da1148a2ae187256653f8b41a58dd4731f2d5b7a459d8f4f0fb3710e8f2d78a5`;48células,96trajetórias,144estados, sem publicação das variantes |
|[Histórico10k](Relatorio_V9_Ensaio_10k_20261125.md) e [plano](Plano_V9_Fase4_10k_20261125.md)|45632711583: timeout no censo pós-FULL, desafio cancelado;45648488128: falha no FULL; diagnósticos posteriores conservam seus próprios estados/limites, não dão resultado científico a alternativa não avaliada |
|[Diagnóstico documental atual](Diagnostico_Documental_Indefinidas_20261213.md)|P5B16:7030origens pendentes,6972com sinal do veto,4938com contraparteSilversemreferência; não é censo de grupos elegíveis nem estimativa de ganho.40k/20k13Dez não têm o mesmo detalhamento |

Não foram baixados novamente os artefatos antigos ou reconstruídos estados descartados. Identidades/digests e verificações históricas acima são as preservadas nos documentos canônicos, não nova autenticação. As duas execuções1k tiveram pseudônimos próprios; mesma seed/perfil e métricas não provam bytes individuais iguais entre tentativas. Dentro de um confronto futuro, os braços deverão receber **os mesmos ZIPs selados**, não novas gerações por braço.

No1k histórico: **1000pessoas-base completas,2349versões,1957origens,315CPF e2405pares verdadeiros** no fim das duas ondas. Não confundir novasIDs propostas, pessoas-base desdobradas, origens, versões ou incidências de reavaliação. O gabarito só avaliava; não alimentava scorer/grupo.

### Braços e decomposição correta

| Variante do primeiro contraste, pares de versões | TP | FN restantes | Pares verdadeiros recuperados frente(i) | IDs extras propostas | Pessoas-base desdobradas | Recall |
|---|---:|---:|---:|---:|---:|---:|
|(i), política oficial: pendentes continuamINDEFINIDA|563|1842|0|0|0|23,4096%|
|(ii), uma identidade por grupo literal|1591|814|**1028diretos**|457|1|66,1538%|
|(ii), grupo + continuidade da origem simulada|2255|150|**1692cumulativos**|456|0|93,7630%|
|(iii), uma identidade por registro literal|563|1842|0|1170|456|23,4096%|
|(iii), registro + continuidade da origem simulada|789|1616|226|1167|456|32,8067%|

Todas essas linhas tiveram0FP/fusões observados **naquela amostra**, não garantia populacional. Em(ii), **1028+664=1692**:664é o ganho adicional da continuidade, não1692adicionais. Nunca somar1028e1692. A primeira tabela conta IDs extras do contraste; a matriz seguinte conta total incluindo315referências da baseline:315+456=771na alternativa(ii) única. Nenhuma dessas quantidades significa INSERTsGold efetivamente executados para a variante.

Foram457grupos/1170versões, tamanhos2/3/4 em260/138/59grupos. O mínimo posterior de todas as direções internas observado ficou em[0,9999;1]. **0,9999 não é limiar aprovado, nem posterior conjunto de pureza do grupo.** A amostra não ocupou outras bandas e não prova comportamento perto de fronteiras ou em estresse.

Em(iii), cada versão pendente ganha identidade separada: não passa a compartilhar destino com sua contraparte verdadeira, logo não recupera pares literais. As456pessoas desdobradas não são456pares ou1170erros distintos. A continuidade colapsa versões da mesma origem e recupera226pares, mas não reúne por si só origens distintas da mesma pessoa; persistem456pessoas desdobradas. Isso distingue mera redução deINDEFINIDA de consolidação correta.

A continuidadeDT-10 foi **simulada em memória**, por liderança versão/ID; não publicou fisicamente outra política, não testou SQL de publicação/rollback, ledger, índice ouServing da alternativa. Não equivale à autorizaçãoDT-10/DT-15 nem ratifica aquela escolha histórica de líder como critério futuro. Ela usa a chave persistente da origem para levar versões relacionadas ao mesmo destino. `idPessoaEntrega`, linha, CPF ou UUID técnico não substituem `codigoPessoaOrigem`; retransmissão não é origem independente. A emenda de obrigatoriedade foi decidida, mas sua implementação#2091não está integrada. Não preencher chave faltante em corpus congelado para validar hipótese.

### FULL único versus duas ondas

| Regime histórico, estado final | TP(i)/FN(i) | TP(ii)/FN(ii) | Ganho(ii−i) | Pessoas desdobradas(i)/(ii) |
|---|---|---|---:|---|
|FULLúnico após ambas as ondas|563/1842|2255/150|1692|0/0|
|Duas rodadas, uma após cada onda|606/1799|2283/122|1677|4/6|

Na primeira onda há1957versões e1392pares verdadeiros; na final2349/2405. Recall parcial não usa denominador final. Duas rodadas frente à única: +43TP para(i),+28para(ii), porém4/6pessoas desdobradas, já presentes na primeira rodada. Mais oportunidades temporais podem melhorar associações e também fixar referências separadas; o segundo corte não apagou essas divisões. Zero novo desdobramento na segunda rodada não significa zero estoque de desdobramentos.306versões antigas resolvidas na rodada2de(ii), contra10em(i), evidenciam efeito histórico nesse desenho, sem provar o mecanismo incremental atual.

**Diferença causal importante:** a recuperação histórica foi identificada nas categorias`SEM_INDICIO` do desenho da época. Ela não demonstra o efeito em origens atuais com candidatoGold efetivamente rejeitado, objeto da exceção proposta. A categoria futura“sem candidatoGold” continua reservada ao PO. Portanto1028/1692não autorizam ampliar a elegibilidade ou prever o benefício da regra candidata atual. Os agregados não permitem reconstruir uma correspondência individual entre esses universos.

O fatorial não discriminou b1/b2/resumo ou r1/r2 na identidade dessa massa. Não autoriza equivalência populacional, uso de resumoGold como evidência segura ou herança r2. A alternativa(ii) usou fundador hipotético e atualizações em memória; não resolveu institucionalmente a autoridade fundadora. O runtime atual é INCREMENTAL, com D4–D6, origem/carimbo/ordem durável, reancoragemCPF, fila/publicação atômica e vínculo vigente; os doisFULLs antigos não são esse regime. Não transferir1692pares ou93,76% como ganho previsto atual.

### Limites dos contrastes10k de25/11

45632711583, SHA`b565fee07b08d6230851f2708d16ff7d5fe269ef`:23.204versões/oitoentregas admitidas; audit1kSUCCESS; comparável falhou no **censo pós-FULL**, `stage=post-full-census type=SQL_-2_0`, sem recibo completo de qualidade10k. Desafio cancelado porfail-fast, sem medição. Não é reprovação do grupo coeso, nem aprovação do desafio. Não houve plano real preservado para atribuir causa raiz ao timeout.

45648488128, SHA`f3ce585b`:23.204versões admitidas, depois timeout no próprioFULL; nenhumFULLcompleto/censo de qualidade. O intervalo31min49s incluía preparo e foi censurado pela falha, não tempo de conclusão. Tentativas diagnósticas, curvas técnicas1k/2k/4k e falhas de instrumento posteriores ficaram separadas nos relatórios; coleta de plano ou uma curva otimizada não mede a alternativa de identidade. Não reconstruir os bancos descartados. FULLoperacional foi retiradoP4; o plano antigo não é retomado aqui.70k/100k continuam suspensos.

## 2. Regra candidata, ainda reservada à decisão de produto

Seria uma **exceção futura à precedência29/11 e ao r1**, preservando o restante da política. Não é otimização classeA nem consequência automática do contrato de código. Proposta apenas para um grupo que atenda **conjuntamente**:

1. Complete-link em **todas** as direções internas exigidas, scores na precisão real, sem deduzir coesão pela cadeia transitiva ou por arredondamento.
2. Pelo menos **duas origens persistentes distintas e vigentes**, com censo reconciliado; várias versões, retransmissões e replays não contam como evidências independentes.
3. Nenhum membroRESOLVIDO, conflito, CPF ou vínculo protegido. Todas as versões vigentes de cada origem devem ser representadas e elegíveis; não selecionar só a versão favorável.
4. Estado dos candidatosGold distinguido por proveniência: rejeição realmente pontuada; ausência comprovada no universo autorizado; abstenção/insuficiência. Ranking vazio não é ausência: usar censo autenticado de pessoas candidatas, registros seguros/comparados/pontuáveis e pessoas sem evidência pontuável.
5. Evidênciab1suficiente e buscaGold com completude definida antes de executar. Abstenção, falha deblocking, evidência incompleta e margem insuficiente **não autorizam criar**.
6. Uma identidade por grupo elegível, com líder determinístico e tamanho máximo e unidade do cap **a definir pelo PO**. Sem usarUUIDaleatório ou ordem físicaSQL como desempate. O singleton conserva a política vigente; não criar subgrupos pós-resultado para contornar uma inelegibilidade ou cap.

Duas origens distintas não demonstram independência estatística; não multiplicar posteriors individuais nem usar o mínimo como probabilidade conjunta. O ramo inferior0,05 não participa dessa proposta. Grupo sem candidatoGold não fica automaticamente abrangido: a categoria está reservada ao PO. A regra de29/11 continua vigente até autorização própria, inclusive para candidato rejeitado. Modelo#38, scorer, pesos, blocking e parâmetros operacionais permanecem congelados; o limiar futuro de **coesão** não será escolhido do mínimo observado0,9999.

### Seis questões que não podem ser confundidas

| Dimensão | O que uma prova deve distinguir | Risco/decisão pendente |
|---|---|---|
|Coesão interna|compatibilidade de todas as direções, origens/versões vigentes e cap|não é probabilidade conjunta; termos comuns ou evidência dependente podem criar falso grupo |
|DuplicaçãoGold|há contraparte verdadeira já publicada, ausente doblocking ou ainda futura?|rejeitar candidato não prova pessoa nova; coesão não demonstra ausência naGold |
|Autoridade fundadora|qual evento autoriza a referência e qual evidência passa a ser segura para b1?|não ratificar circularmente ligação probabilística ou tornar todo membro seguro por herança |
|Pureza|todas as origens do destino pertencem à mesma base verdadeira?|só o avaliador usa gabarito; menos pendências não prova pureza |
|Amplificação|novas referências atraem terceiros ou contaminam versões/fatos em cortes futuros?|comparar pessoas/famílias quando disponíveis, versões contaminadas e falsos pares adicionais; preservar perdas |
|Efeitos publicados|ledger, vigência,Gold,índice,Serving e propagação atuais/históricas concordam?|uma proposta correta em memória pode falhar em publicação; nenhuma evidência antiga dispensa prova física futura |

Um líder determinístico seria representante técnico, **não** fonte automaticamente confiável. Uma identidade coletiva não autoriza modificar/reciclar `initial_uuid` ou apagar UUIDs históricos: DC-ID-01/DC-ID-02 permanecem. O rótulo canônico e a autoridade precisam de regra governada própria, preservando proveniência e transições. Propor ordem durável da admissão e chaves persistentes, semUUIDs aleatórios, não decide quem pode fundar autoridade. O PO precisa definir a interação com b1; resumoGold ou consenso entre fontes dependentes não podem substituí-la silenciosamente.

A criação isolada ampla(iii) é comparação conceitual/histórica, não terceiro braço autorizado. Pode resolver rótuloINDEFINIDA sem resolver a pessoa e elevar duplicação/fragmentação. Não recomendada como atalho; nem sua ausência deFP na amostra justifica adoção.

## 3. Desenho pré-registrável, sem autorização de executar

**Dois braços somente:** (i) política vigente versus(ii) grupo coeso aprovado especificamente. INCREMENTAL por cortes, bancos/estados independentes e descartáveis, mesma população, ordem durável, configuração, modelo e infraestrutura. **1k de pessoas-base completas primeiro**, não1kversões; escala maior depende de justificativa, nova previsão e autorização. Sugestão a submeter: seed355/perfilcomparável pelas referências históricas, sem selecionar seeds/casos segundo resultados; número de versões/entregas derivado dos contratos e selado antes dos braços. Não gerar agora nem alterar arquivos científicos congelados.

Uma materialização prospectiva selada uma vez por tentativa, mesmos ZIPs/ordem para os dois braços; hashes físicos e lógicos distintos quando aplicável, gabarito independente fora doZIP e do caminho de decisão. Comparar estados anteriores à primeira decisão divergente. Depois da diferença legítima de política, atribuir cascatas ao estado residente correspondente, separando efeito da política, divergência algorítmica e erro de publicação/propagação. Não exigir identidade de scores em estoques diferentes nem aceitar diferenças sem prova causal quando a implementação deveria ser a mesma.

**Separar agrupamento e continuidade sem desligar D4:** ambos os braços preservam a continuidade operacional vigente. Recibos/eventos devem permitir atribuir pares novos ao evento direto de grupo; a eventos posteriores da mesma origem; ou a cascatas em cortes seguintes. Categorias disjuntas, com regra de atribuição congelada antes da execução e exclusão explícita de dupla contagem. Comparação “antes/depois da continuidade” é observacional/avaliativa, não outra política operacional ou classificador paralelo. Não contar novamente pares recuperados no corte anterior. A recuperação deve alcançar observações pendentes anteriores da mesma origem, mesmo fora do run corrente, e fatos devem acompanhar a origem sem reescrever decisões históricas.

### Métricas e denominadores a selar

| Indicador | Unidade/denominador e recortes obrigatórios |
|---|---|
|INDEFINIDA|separar origens, versões vigentes/históricas, pessoas-base e incidências de reavaliação; motivo bruto/r1/disposiçãoSQL, por grupo/corte/estoque |
|Recall/FDR por fonte|unidade vigente de versão-fonte efetivamente elegível ao r1, incluindo perdas antes doblocking; histórico de elegibilidade preservado, sem excluir retrospectivamente fracassos |
|Propagação e régua ampliada|associações sem decisão própria separadas, classificadas pela verdade e pureza do destino; propagação fiel de erro continua erro; nenhuma decisão probabilística fabricada |
|Recall/FDR por pares|pares verdadeiros admitidos até o corte e pares aceitos; TP/FP/FN com universo declarado, sem converter fonte em par ou somar pares repetidos entre cortes |
|Consolidação|pessoas-base integrais/puras/coesas, bases divididas, destinos misturados, fusões falsas e pessoas afetadas; versões por base e estado inicial/final |
|Criações indevidas|por grupo/origem/identidade criada; duplicação imediata com contraparte já publicada, retrospectiva quando admitida depois; não somar categorias sobrepostas |
|Pureza/amplificação|destinos/bases contaminadas, versões/fatos e falsos pares extras em cada corte; mistura introduzida versus agravamento de erro prévio |
|Reavaliações/custo|pacote novo e estoque residente, pendências reavaliadas, candidatos/leiturasSQL, CPU/RSS/disco e tempo por corte/fase: Processor, congelamento,linkage,publicação,índice,recibo/avaliador e limpeza; não duplicar tempo compartilhado |
|Integridade/efeitos|recibos por entrega/lote, replay/idempotência, autorizações, vigência/carimbo, ledger, referências protegidas, índice automático,Serving e fatos; riscos de publicação e privacidade separados da qualidade estatística |

A criação de um destino puro porém duplicado pode manterFDRbaixo e ainda prejudicar a identidade; medir falsas novas referências e fragmentação separadamente. Não fabricar decisãoFS individual para membro publicado por fundação coletiva ou propagação: registrar seu mecanismo e a régua operacional ampliada sem dupla contagem. Preservar estimadores/nível de confiança/denominadores aplicáveis; FDR pontual baixo ou zero erros não certificam risco. Dependência entre versões/grupos/destinos pode impedir inferência: declarar INCONCLUSIVO/limitação, não afirmar cobertura válida por tamanho do painel. Unidade de autoridade compartilhada exige avaliação estatística própria antes de prometer limites. TEST permanece lacrado. As referências descritivas de outro estudo, incluindo5p.p/20%, não viram critérios eliminatórios deste desenho.

**Continuidade/encerramento:** critérios e tolerâncias devem ser fixados pelo PO **antes** de executar, além das proteções já vigentes. Violação de integridade, custódia, isolamento, autenticação/autorização ou referências protegidas mantém as paradas do mandato; não reduzí-las para obter ganho. Qualidade adversa deve ser preservada e submetida ao PO segundo critérios pré-registrados, sem selecionar nova seed/limiar ou repetir seletivamente. Nenhum resultado autoriza automaticamente outra escala ou ativação.

### Isolamento, transação e reversão

Exceção futura desabilitada por padrão e inacessível ao fluxo operacional sem autorização específica, vinculada a tentativa/ambiente/digests do modelo e configuração. Não reutilizar concessão do inferior ou do harness para outro escopo nem tocarDT-15. Reaproveitar Runner,Processor,fila durável,coordenador,publicação e manutenção de índice; não criar organizador paralelo. Instalação/emissão/consumo separados e revalidação transacional continuam necessários.

Ensaios futuros devem discriminar grupo elegível, singleton, versões repetidas, CPF,protegido,conflito,Goldrejeitado,ausênciaGold,busca incompleta,abstenção integral/mista,blocking/margem insuficientes, excesso de cap, concorrência entre dois executores, revogação, rollback e replay. Não gerar esses casos ou implementar agora. Uma criação física precisa de prova até ledger/Gold/índice/Serving, inclusive fatos históricos e origem fora do corte.

Rollback antes do commit deve deixar zero efeito parcial; após commit confirmado, manter recibo/histórico/idempotência, sem apagar fatos/autorizações. Desligar a configuração impede decisões futuras, mas **não desfaz automaticamente referências já publicadas**: isso exigiria transição governada e recuperação específica. No experimento, descartar bases/materiais privados ao final e publicar só agregados sanitizados. Sem transferência de estado entre jobs ou novo destino externo por inferência; nenhum recurso de JornadaLocal/NAS/IBGE.

## 4. População potencial e custo futuro

4938origens do diagnósticoP5B16 com contraparteSilversemreferência são apenas um universo de triagem; beneficiadas corretas podem ser zero. Faltam grafo elegível, coesão/pureza, múltiplas origens distintas vigentes, outros vetos e contraparteGold não recuperada. Não são4938pessoas ou novasIDs. Os6972com veto incluem1929sem outra origem no corpus e105com contraparte publicada; não supor que uma única alternativa beneficie todos. EmB9,995das1282novas pendências com veto tinham contraparte futura: reduzirINDEFINIDA cedo pode aumentar duplicação retrospectiva.40k e20k13Dez não permitem essa mesma estratificação; lacunas encerradas, sem reconstruir estados.

| Finalidade futura | Estimativa preliminar, não medida nem reservada |
|---|---|
|Trabalho local de engenharia|18–32h de contrato/implementação e8–16h de controles/análise, conforme autoridade/b1 e número de pontos transacionais; não confundir esforço com runner |
|EngenhariaB hospedada|aproximadamente4–6h-runner por integração substantiva com CI candidata/pós-merge/regressões/Diagnostics, mais eventual contingência a admitir em mandato próprio; referência de gates recentes, não dispensa nem garantia |
|Confronto científico1k real|**A/P5 pela finalidade**, nãoB: hipótese35–60min para dois braços, incluindo margem25%, custódia, preparação, verificações e encerramento; não admitido pelo presente estudo |
|Custódia e encerramento|reservar explicitamente no job científico; não exportar material privado, não confundir cleanup com prova de rollback; cada job≤330min se e quando autorizado |
|Escala maior|sem previsão suficiente ou admissão; depende de custo1k por fase/estoque e benefício/risco observados, nova autorização e saldo próprio |

Para dimensionar, F1histórico1k foi474s **pela run inteira com duas bases**, e a série histórica10kA/B/C4567s, em escopos/runtime próprios. Não multiplicar outra vez474s por dois nem somar preparo compartilhado novamente.474s×1,25=592,5s(9min52,5s) é apenas a referência com margem para o escopo antigo, não previsão da política nova. A faixa preliminar35–60min é hipótese conservadora para novos controles, captura e publicação, com preparo/custódia/encerramento explicitamente incluídos, sem decomposição medida suficiente para garantir o valor. Tempos de matriz em memória16,65s ou FULLhistórico34,38s não são duração de publicação incremental futura. Estado/autoridade novos podem elevar custos muito além da hipótese. Não usar o fracasso recente de93s como estimativa de1k concluído.

P5restante3681s(61min21s) e globalA57488s são saldos preservados, não reserva disponível automaticamente para este estudo. A faixa científica pode consumir quase todoP5 e pode não caber após previsão completa; submeter ao PO antes de qualquer execução. Não transferir ciência paraB para fazê-la caber. Nenhum componente desse futuro orçamento é consumido ou comprometido por este documento.

## 5. Lote único de decisões reservadas

1. Autorizar ou não a investigação futura e sua precedência frente ao caminho crítico; definir finalidade/aceite, tolerâncias, critérios de continuidade/encerramento e orçamento.
2. Limiar de coesão, tamanho máximo, papel da margem e tratamento de grupo acima do cap, sem usar0,9999observado como decisão já tomada.
3. Completude da buscaGold e tratamento de grupos sem candidatoGold; insuficiência não pode ser rebatizada como rejeição/ausência.
4. Autoridade fundadora, interação com b1, precedências e guardasSQL; líder técnico não decide confiabilidade. Ratificar o que constitui a única diferença entre os braços.
5. Autorizar custódia/execução específica, após resolverE03 da#2091 e a entrada congeladaE02; aprovação do desenho não aprova acesso ao#38, campanha, implantação ou ativação.

**Recomendação fundamentada:** vale propor uma investigação delimitada de(ii), pelo sinal histórico direto de1028pares e pelo contingenteSilversemreferência, sem prometer ganho atual. O acréscimo664da continuidade deve ser separado; a alternativa ampla(iii) tem evidência desfavorável de456pessoas divididas e não é atalho recomendado. A prioridade atual continua na política vigente e nos bloqueios já existentes. Antes de qualquer variante, o PO precisa resolver autoridade/b1/Goldduplicada e critérios de segurança. Nenhuma variante foi implementada, integrada, medida ou ativada por este desenho.
