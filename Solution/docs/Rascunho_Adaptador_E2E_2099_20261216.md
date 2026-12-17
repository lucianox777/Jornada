# Adaptador instrumental do perfil E2E DEV aceito #2099

## Escopo e estado

Preparação em branch própria, com PR e gates obrigatórios antes de uso. A #2100 foi integrada por squash em `7f2ffb187fb72526f61e30220d3e761003ea917c`; CI49950893768 e Diagnostics49952680142 aprovados, este vinculado pelo log à mesma origem e SHA. As regressões longas ainda são conferidas separadamente. Nenhum novo aceite físico foi declarado.

O [esclarecimento do PO](Decisao_Adocao_DEV_Cpf_2099_E2E_20261216.md#esclarecimento-do-po--referência-histórica-no-v10-retomada-de-1612) define P1 como contraste histórico diagnóstico no V10 novo. O modo antigo e sua guarda de paridade permanecem intactos. A mudança é exclusivamente instrumental: **nenhuma diferença em Solution/src contra a master da adoção**.

## Preparação e controles

Novo `accepted2099` opt-in, falso por padrão, somente workflow_dispatch pelo proprietário na master protegida, runner hospedado Linux, DEV/Development. Modos científicos/experimentais incompatíveis são recusados. F1 usa `incremental_1k=false`, `incremental_10k_orders=false`, `causal_order=none`; o primeiro flag verdadeiro seleciona somente reprodutibilidade e não serve ao F1 funcional. V10 usa somente `incremental_10k_orders=true`, mantendo causal_order=none e os demais flags falsos.

O manifesto vincula a árvore runtime d6c384d6382f0642d87475c54ef0380cb689f25a, pai #38, filho D3 e configuração já aceitos. A derivação e instalação reutilizam Stock2097Probe e as migrações/procedures canônicas em bancos descartáveis. Não muda os bytes do #38, não recalibra nem abre TEST. Não cria fila, classificador, publisher ou primitiva de consumo paralelos.

Instalador, operador e consumidores são distintos. O operador emite grant específico por pacote, com validade de30min, tentativa/filho/configuração vinculados. O Processor usa leitor dedicado e o Runner é o único consumidor na transação canônica. Pré-voo verifica efetivamente os EXECUTE necessários e ausência de emissão, registro, consumo privado, db_owner, sysadmin, CONTROL/ALTER e EXECUTE geral sobre qualidade no consumidor. A autorização de conflitos é somente no objeto obrigatório, em bases eliminadas ao final. Nenhuma correção automática de privilégio ocorre após o pré-voo.

Recibos independentes consultam grant consumido, emissor, run publicado, modelo e cursor por entrega. F1 exige8concessões na primeira base e11na segunda (oito cortes, duas entregas Apoio AA01/CRA1 e fato dirigido). V10 exige8em cada uma das três bases. Nenhum replay emite grant adicional. Os recibos do perfil são agregados, ligados aoSHA/run/attempt e incorporados ao JSON público original; chaves, dados e conexões permanecem sob custódia temporária e são eliminados.

A cadeia inicial de APIs permanece com seu modelo original e escopo identificado. A prova do perfil aceito é a cadeia incremental em bases novas: F1 conserva comparação individual normalizada entre duas bases com mesmos ZIPs, APIs/fatos/recuperação/idempotência e busca desabilitada; V10 conserva24cortes, gabarito independente, corpus355/10.000bases/23.204versões, métricas, publicações, proteções, censos e verificadores existentes. Os indicadores P1 continuam com seus valores reais, inclusive diferenças; não são reescritos como igualdade.

## Verificação instrumental e limites

Compilação da sonda aprovada;121testes incrementais e14testes do adaptador aprovados, além dos contratos de CI/Bash existentes. Estes testes não são campanha científica, não provam a publicação física nova nem certificam FDR/FOR. Contraprovas rejeitam ausência de grant/corte, digest divergente, permissão faltante, tipos inválidos, publicação divergente e FDR por pares acima da barreira; diferenças P1 só são admitidas no modo novo expressamente autorizado. Diagnóstico SQL expõe exclusivamente fase de lista fechada e cabeçalho numérico, sem comando, dados ou credenciais.

## Previsão preliminar, antes do pré-registro por SHA

Históricos autenticados por API: F147741352584=474s; V1047742618603=4567s. São referências de outro perfil e não garantem a duração atual. O20k aceito49837930800 mediu2679,365s de janelas dos16cortes B, com custo crescente e análise/infraestrutura compartilhadas; não somar subconjuntos nem afirmar extrapolação linear.

F1: estimativa conservadora48min para preparo, duas sequências, extras, verificações e limpeza; margem25%=60min, dentro do job120min. V10: previsão preliminar140min (preparo20, ordens3×30, verificação20, encerramento10), margem25%=175min; reservar180min na admissão, dentro de330min. Atualizar pelos tempos efetivos do F1 e pelos gates antes do despacho. Nenhum timeout foi elevado e nenhuma campanha nova foi despachada por este documento.

Contabilidade conhecida: A142010s; B257321s com11465s de novos jobs concluídos sobre a base245856s. Inventário parcial por SHA/run/attempt/job; quatro regressões da master ainda em curso nesse corte contábil, portanto seus custos futuros não estão incluídos. Atualizar antes do despacho e depois de cada resultado, sem reiniciar contadores. D6 rege esta frente; nenhuma escala70k/100k, ativação ou acesso a TEST.

## Falha instrumental de segurança da primeira candidata

Run49954114483, job153973063368, etapa Repository safety and CI contract gates: o source-sanity recusou a atribuição Python do segredo aleatório como se fosse literal e dois exemplos de conexão no teste (placeholder sem marcador e TLS falso). Não há segredo real identificado. A contraprova é o próprio gate na candidata918cf262f, preservada. Correção mínima: nome explícito para o segredo efêmero, geração aleatória/máscara inalteradas, placeholder CHANGE_ME e Encrypt=Mandatory no exemplo. Nenhuma allowlist ou alteração de scanner. Gate completo e testes do adaptador repetidos antes do push corretivo. Execuções anteriores preservadas; nenhum consumo científico.
