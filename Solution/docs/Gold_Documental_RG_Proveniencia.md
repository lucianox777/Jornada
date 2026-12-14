# Gold documental — RG 1:N e proveniência (#903)

## Contrato de dados

O Linkage é o único responsável pela identidade. Canais não escolhem o vínculo e a Gold se abstém de publicar candidatos quando uma observação aponta para UUIDs distintos.

A projeção `silver.vw_documento_evidencia_candidato_gold` admite apenas evidências válidas, modelos publicados e atributos com comprovação admissível. `gold.vw_documento_evidencia_candidato_uuid` associa as ocorrências a UUIDs não ambíguos existentes na Gold. As duas projeções são somente leitura.

Para RG, `gold.vw_rg_documento_distinto` representa **vários RGs por pessoa**, com identidade documental composta por UUID, número normalizado, emissor e UF. Ocorrências repetidas do mesmo RG são agrupadas, sem eleição de documento vencedor por data; RGs distintos permanecem separados. Falta de número, emissor ou UF impede consolidação segura, mas não apaga o candidato Silver. `gold.vw_rg_documento_proveniencia` mantém a relação entre RG identificado e todas as evidências de origem distintas.

## Instalação e validação

Migração: `database/migrations/20261010_Gold_Documento_Candidatos_903.sql`.

Smoke: `database/tests/20261010_Gold_Documento_Candidatos_903_Smoke.sql`, somente em `JornadaE2E` ou `JornadaSyntheticDev`. A verificação estrutural e a simulação com variáveis não substituem testes com dados inseridos nas tabelas reais. Para aceite E2E, popular a base descartável com pelo menos dois RGs distintos para um UUID e duas evidências independentes para o mesmo RG; habilitar `SESSION_CONTEXT('gold_rg_fixture_required')=1` antes do smoke. Sem a fixture, não declarar a validação comportamental concluída.

## Limites

Não existe alteração automática de vínculo, calibração, escolha manual de campos por canal nem persistência física de coleção RG neste incremento. Outros tipos documentais exigem política de chave própria; não generalizar a chave de RG.

## Gate SQL descartável para views Silver/Gold (incremento de CI)

O job `integration-sql` passa a instalar a migração `20261010_Gold_Documento_Candidatos_903.sql` depois das migrações Silver e a verificar a existência e a definição das views de candidatos, coleção RG 1:N e proveniência. Antes, a CI instalava somente as migrações de catálogo/Silver, portanto a compilação da migração Gold não era exercitada nesse job. A verificação ocorre em `JornadaTest`, banco descartável do job; **é smoke estrutural, não ensaio comportamental E2E**. O teste com fixture realista de dois RGs e evidências repetidas, sob `JornadaE2E`/`JornadaSyntheticDev`, continua pendente e não pode ser substituído por views vazias.


## Matriz residual da #903 — revisão documental limitada

Fonte inicial: [auditoria já registrada](https://github.com/lucianox777/Jornada/issues/903#issuecomment-7072895389), publicada em22/11/2026 às02:25UTC (21/11 às23:25BRT), e [decisão de10/10](Decisao_Precedencia_Evidencias_Documentais_20261010.md). Não foi refeita auditoria do zero. Leitura do código em6d8382991; nenhuma execução SQL, teste de produto ou fixture nova.

| Requisito | Implementação inspecionada | Evidência existente | Estado e lacuna |
|---|---|---|---|
| Separar tipo, modelo e versão; catálogo relacional e imutabilidade do publicado | `20261010_Ref_Catalogo_Documental_903.sql`: tabelas ref, estados e triggers; bootstrap RG/CIN conservador | Migração no manifesto; smoke estrutural | **Implementado estruturalmente**; cadastro/edição governados via API e comportamento de upgrade não integralmente verificados nesta revisão |
| Silver0..N instâncias e valores comprovados, data documental separada de atendimento | `20261010_Silver_Documento_Evidencia_903.sql`; `SqlProcessorRepository.DocumentEvidence.cs`: append-only na transaçãoPessoa | `PersonDocumentEvidenceTests`: data própria, vários valores, duplicidades e hash de negócio; migrações e smoke | **Implementado em código**; regressão comportamental de ponta a ponta/idempotência documental específica não comprovada aqui |
| Modelo publicado, tipo ativo e atributo admissível | `20261010_Silver_Documento_Admissibilidade_903.sql`; lookup transacional de modelo e cobertura no Processor | SQL/constraints e testes versionados; ingresso grava `NAO_VALIDADO` | **Parcial no fluxo completo**: não confundir persistência com validação/promocão; não foi comprovada autorização/validação governada até consumo finalGold |
| Vários RGs porUUID e proveniência de ocorrências repetidas | `20261010_Gold_Documento_Candidatos_903.sql`: views candidatas, RG distinto por número/emissor/UF e proveniência1:N | [Contrato Gold/RG](Gold_Documental_RG_Proveniencia.md); smoke prevê `gold_rg_fixture_required=1` | **Parcial**: views são read-only. Não há nesta revisão recibo comportamental de doisRGs distintos e duas evidências do mesmoRG em tabelas reais |
| Escolha final por atributo: documento válido antes de autodeclaração e data própria; datas ausentes/empates governados | Views filtram admissibilidade e expõem candidatos; o próprio SQL declara que não elege vencedor por data/classe | Decisão10/10 e documentaçãoGold | **Ausente na projeção inspecionada / parcial no sistema**: seleção final integrada, desempate e abstenção não demonstrados; não inferir ausência em todos os demais caminhos sem auditoria autorizada |
| Preservar identidade, histórico, RG antigo/CIN e proveniência, sem colapsar por documento | Views abstêm mapeamentoUUID ambíguo; append-only e imutabilidade versionados | Testes de parser/hash; migrações e documentação | **Parcial / não verificado fisicamente** para coexistência completa, replay e rollback de ponta a ponta; não atribuir ao smoke garantia de linkage |
| Instalação idempotente e publicação/consulta governadas | Quatro migrações903 listadas em `database/migrations/manifest.txt`; CI tem etapa específica | CI49317522437/1, SHA técnico f3591fb4c: etapa `Documentary Silver/Gold schema smoke on disposable SQL database (#903)` SUCCESS, reutilizada do inventário autenticado | **Implementado e medido estruturalmente**. API, Serving documental e fluxo final por atributo **não verificados**; migração/smoke não equivalem ao aceite funcional |

**Encaminhamento:** #903 permanece aberta, com destino explícito para os resíduos acima na própria issue. Priorizar futura prova comportamental existente com fixture exigida, depois reconciliar o delta de seleção/publicação/governança; nenhuma implementação ou execução é admitida neste mandato. Não classificar automaticamente essas lacunas comoHML. A decisão10/10 e a proibição de fallback por atendimento permanecem; não foram alteradas políticas cadastrais ou de identidade. Limites: testes versionados não foram reexecutados e o sucesso agregado daCI não certifica todos os cenários desta matriz.
