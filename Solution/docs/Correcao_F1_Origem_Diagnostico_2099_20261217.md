# Correção instrumental do F1 #2099 — 17/12/2026

**Autoridade:** mandato do PO de16/12 para o E2E final, permitindo repetição somente após falha técnica diagnosticada e corrigida. **Estado:** falha preservada, defeito local reproduzido/corrigido; candidata técnica ainda sem integração ou nova prova científica. [Mandato e decisão P1](Decisao_Adocao_DEV_Cpf_2099_E2E_20261216.md). Nenhuma alteração de política, parâmetros ou critérios.

## Resultado e limites da tentativa original

Run49966344071/1, SHA9d21aee1f60e232fc73a0b27c5bc548d97fd7f0b, artefato17076147450 autenticado pela API/run/attempt/SHA e ZIPsha25608722c083f508a790ee6265eec1222109c5bbf838577edede65e1dea56c0b365. O [recibo original](evidence/V9_Gold_Cpf_2099/f1-49966344071-failed.json) conserva functional1kPassed=false e integralAcceptanceEvaluated=false. Falha na etapa11, HTTP/SQL inicial; nenhuma das duas sequências do perfil aceito iniciou. Contratos/custódia/isolation passaram e ambas as limpezas passaram. [Relato#1851](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7794187481), [#2099](https://github.com/lucianox777/Jornada/issues/2099#issuecomment-7794187780).

O comando redirecionava a causa interna a arquivo não exportável e a VM o descartou. Não é possível atribuir retrospectivamente a linha exata do job ou excluir uma falha anterior. A reprodução abaixo identifica um defeito técnico determinístico na fase comum, suficiente para impedir qualquer avanço desse instrumento; não transforma essa limitação em prova de causalidade individual histórica.

## Reprodução e correção mínima

Em SQL/API locais próprios, descartáveis, loopback, imagem SQL pinada, memória limitada, sem #38: o volume auxiliar AA01 declarava1000pessoas/CPFs distintos, mas clonava o único codigoPessoaOrigem do template para todas. O preflight verificava CPFs/IDs, deixando passar essa inconsistência. O Processor preservou o contrato obrigatório da#2091 e rejeitou o pacote inteiro: classe SQL PACOTE_OU_CONTRATO_INVALIDO; motivo estruturado CODIGO_PESSOA_ORIGEM_DUPLICADO. O observador local capturou local-e2e.sh:641, retorno1, ao esperar PROCESSADA.

Corrigido somente o gerador auxiliar: uma origem sintética estável por base declarada, prefixo FONTE-E2E-VOL, seed355 e ordinal global já existente. Não é fallback do produto/Apoio, não deriva CPF nem cria parâmetro de identidade. O preflight independente exige presença, tipo, não vazio e unicidade das1000origens. Preservados o template canônico, manifest, registros, datas, CPFs, nomes, relações e todos os demais campos: [digests e evidências](evidence/V9_Gold_Cpf_2099/f1-instrument-reproduction.json). O corpus científico3551k/10k, gabarito e seus geradores não foram alterados.

Contraprova:7falhas antes,18/18testes depois. Na repetição local, o volume auxiliar passou fisicamente:1000Silver/1000registros/1000Gold/1000Serving,2000itens, replay idempotente e demais contagens originais. O comando local completo ainda terminou1 posteriormente na guarda Apoio exclusiva de CI, pois GITHUB_ACTIONS estava ausente. **Não é PASS do job local inteiro**, do F1 ou do #38; a guarda foi preservada, sem simular custódia hospedada. O componente corrigido foi comprovado e os demais aceites anteriores continuam no próprio escopo.

## Diagnóstico e pré-voo para a próxima admissão

O wrapper conserva exatamente --profile e2e --allow-reset e2e e o retorno do processo. BASH_ENV acrescenta somente observador ERR, sem imprimir comandos, e marcos de fases fechadas. O JSON sanitizado contém fase, módulo permitido, linha, retorno, cabeçalhos numéricos SQL e dois motivos de validação conhecidos; mensagens, respostas, caminhos privados, nomes, CPFs, conexões e segredos são excluídos. Códigos agregados não provam automaticamente qual requisição causou a interrupção. O log bruto passa a ficar dentro da área de custódia eliminada pelo cleanup; somente o diagnóstico validado por run/attempt/SHA é incorporado ao recibo público. Não participa dos critérios de qualidade ou transforma falha em sucesso.

O pré-voo local também identificou três schemas opcionais copiados do harness de engenharia e ausentes na instalação canônica: staging/catalogo/monitor. Sem a condição existente na referência de engenharia, um GRANT futuro falharia15151. Reutilizada a condição SCHEMA_ID: ausência implica nenhum efeito; todos os objetos obrigatórios continuam verificados por permissões efetivas. Prova SQL mínima:15151 antes; depois nenhuma permissão sobre schema ausente, SELECT/INSERT no Gold existente e CONTROL=0 para o consumidor. Sem modelo, emissão/consumo ou publicação. Nenhuma permissão operacional foi ampliada.

## Custos, governança e continuidade

Débito integral226sA; A conhecido142236s(39h30m36). Liberados somente6974s não consumidos da provisão7200. B hospedado conhecido283863s antes dos novos gates; ensaios locais em engenhariaB, separados de horas-runner:123,75s e152,93s de parede nas duas provas da cadeia, além da prova SQL mínima. Inventário global parcial, contadores preservados. Recursos locais próprios removidos, laboratório/NAS/IBGE intocados; materiais individuais não publicados.

Próximos passos autorizados: testes/contratos/segurança no HEAD, PR corretiva única, squash protegido e pós-merge/Diagnostics/regressões aplicáveis; somente então novo pré-registro F1 com justificativa técnica, SHA e custo reconciliados. Não repetir a campanha apenas para obter logs. V10 aguarda F1; ambos no SHA admitido final. Modelo/filhoD3/configuração/TEST e demais paradas intactos; nenhuma ativação ou escala nova. Nenhum arquivo de Solution/src ou sonda C# de integração foi alterado nesta correção.

### Verificações adicionais e lacunas preexistentes

A varredura offline ampliada test_e2e*.py encontrou182casos, com2falhas e1erro. Os mesmos três casos foram reproduzidos nos26casos dos módulos originais, na branch anterior, com arquivos de implementação/teste byte-identicamente iguais à base: alias nested/../a.json em e2e-offline-receipt-reconciliation e duas expectativas antigas de tamanho de leitura em e2e-external-truth-boundary. Não são PASS e não foram corrigidos como parte desta mudança; não dispensam qualquer gate aplicável que os execute. Os testes pertinentes da correção, os121incrementais, contratosCI/Bash e controlesD8 foram verificados separadamente. Nenhuma afirmação de suíte offline inteira verde é feita. Reconciliar esses testes legados em manutenção própria, sem alterar o caminho crítico ou critérios científicos por inferência.
