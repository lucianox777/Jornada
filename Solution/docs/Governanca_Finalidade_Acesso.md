# Governança de finalidade de acesso

**DECIDIDO pelo PO em 30/11/2026 às 23h05 BRT.** A decisão de produto rege a candidata. A habilitação de uma implantação exige evidência institucional própria.

1. BASE. Perfil de referência PMSP: Portaria SGM nº 211/2026; Decreto nº 60.663/2021 e Resolução CCGD nº 2/2022 (compartilhamento como padrão); Decreto nº 59.767/2020, alterado pelo Decreto nº 65.117/2026; Portaria CGM nº 27/2026. Em qualquer perfil: LGPD, arts. 7º, 23 e 26, e art. 11 para dados sensíveis. Outros órgãos implantadores registram sua própria base normativa na configuração.

2. FINALIDADE. A estabelecida pelo ato normativo do órgão implantador (no perfil PMSP, a Portaria SGM nº 211/2026), vinculada à credencial e à adesão do gestor consultante. Sem finalidade por requisição; sem X-Jornada-Finalidade.

2-bis. PERFIL E PROTEÇÕES ESTRUTURAIS. Os itens 3 a 6 são as políticas do perfil normativo de referência PMSP, parametrizáveis em outras implantações. Nenhum perfil pode desabilitar as proteções estruturais do produto: autenticação, autorização, auditoria, revogação, sigilo estrutural do endereço de casa-abrigo e preservação das restrições de origem.

3. COMPARTILHAMENTO — COMPORTAMENTO VIGENTE CONFIRMADO. Compartilhar é o padrão; restringir é exceção definida pelo gestor de origem sobre os próprios dados, por atributo e consumidor. Não se exige autorização individual por atributo, cidadão ou requisição para o compartilhamento restrito institucionalmente habilitado; permanecem as autorizações expressas exigidas para o compartilhamento específico (item 6).

4. ADESÃO DO GESTOR. Registra a classificação por base de dados, aproveitando o catálogo de bases do órgão (no perfil PMSP, o Catálogo Municipal de Bases de Dados): RESTRITO como padrão, confirmado pelo gestor, e apenas as exceções. Atributos herdam a classificação da base. Revisão quando o catálogo solicitar ou anualmente, o que vier primeiro. A ausência de classificação aplicável não constitui autorização.

5. RESTRITO. Consulta pelos gestores habilitados, com comunicação automática ao fornecedor a partir da solicitação de acesso, painel de consumidores e auditoria de consumo. Sem aprovação manual nem aviso a cada consulta.

6. ESPECÍFICO. Restrição geral com exceções expressamente autorizadas pelo gestor de origem, registradas com referência ao processo administrativo e às condições por ele estabelecidas (no perfil PMSP, processo SEI, Resolução CCGD nº 2/2022, art. 11). Exceção não prevalece sobre proibição legal, sigilo estrutural ou revogação.

7. DADOS SENSÍVEIS. Observam o art. 11 da LGPD; reaproveita-se o embasamento aprovado dentro do seu alcance, sem autorização por requisição.

8. EMBASAMENTO. Adesões, restrições e exceções registram o embasamento — lei específica, competência legal do gestor ou ato de autorização — como referência. O sistema registra e aplica; não julga.

9. ATRIBUTOS. Definições e versões não são apagadas nem reutilizadas com outro significado. Suspensão de recebimento e de compartilhamento permanece possível. Eliminação de dados pessoais fica fora do escopo.

10. GATES DE GOVERNANÇA. Esta decisão resolve a arquitetura do produto, não a prontidão institucional de cada implantação. A engenharia comprova que o sistema funciona; o órgão implantador comprova que está autorizado a usá-lo nas condições configuradas.

 a) GTPR_PURPOSE_LEGAL_BASIS_DECISION — superado arquiteturalmente; identificador e evidências históricas preservados.

 b) GOVERNANCE_PROFILE_CAPABILITY — gate técnico interno do produto, fora da lista de gates externos. Comprova, com dados sintéticos, a aplicação de perfis normativos versionados (finalidade, base legal, classificação, restrição, autorização, revogação e auditoria), com o perfil de referência PMSP e um segundo perfil sintético de regras funcionalmente distintas, sem recompilar. Estado: decidido, pendente de implementação e validação (anexo).

 c) DEPLOYMENT_GOVERNANCE_READINESS — requisito externo exigível por implantação (órgão, perfil aprovado, finalidade, base legal, classificação, autorizações e responsabilidades), antes da operação com dados reais, integrado ao governance-readiness-gate existente, sem mecanismo paralelo.

 Nenhum desses controles bloqueia o desenvolvimento DEV, a RC técnica com dados sintéticos nem a publicação do código. Ficam preservadas as exigências atuais de homologação; HML com dados sintéticos não dispensa os gates institucionais e operacionais vigentes. Marcos: DECIDIDO, IMPLEMENTADO, VALIDADO e AUTORIZADO PARA PRODUÇÃO, este por implantação. Os gates HML_REPRESENTATIVE_VOLUMETRY e LINKAGE_REPRESENTATIVE_STATISTICAL_VALIDATION permanecem inalterados.

A credencial/contrato de projeção autorizado vincula a consulta à adesão do gestor, com autenticação, scopes, autorização por recurso e auditoria persistente. A publicação da RC técnica com dados sintéticos conserva as exigências de HML e produção.

A [#503](https://github.com/lucianox777/Jornada/issues/503) preserva o encaminhamento histórico. A [#1968](https://github.com/lucianox777/Jornada/issues/1968) contém o escopo e os critérios de aceite do gate técnico interno após E2E_INTEGRAL_PASS.

### Evidência por implantação

Antes de operar com dados reais, executar o gate existente com `--require-approved --deployment-agency <órgão esperado> --deployment-approval <registro institucional>`. O órgão esperado vem da implantação. O registro traz `agency`, `status=APROVADO`, referências para `approvedProfile`, `purpose`, `legalBasis`, `classification`, `authorizations` e `responsibilities`, e a aprovação com data, papel e evidência pelo mesmo formato dos controles existentes. A configuração institucional fica sob custódia do órgão. O resultado sem registro específico mantém `deploymentGovernance.approved=false`. As aprovações de schemas, retenção, recuperação de desastres e ciclo de vida de identidade continuam exigíveis em modo estrito.
