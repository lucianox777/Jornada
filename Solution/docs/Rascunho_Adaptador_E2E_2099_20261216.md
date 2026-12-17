# Rascunho instrumental E2E #2099 — NÃO ADMITIDO

Proposta em branch isolada, sem merge ou autorização de execução. A definição do papel do P1 no aceite do perfil novo permanece pendente; ver Impedimento_E2E_Perfil_2099_20261216.md na #2100.

Implementação parcial: opt-in na master protegida, seleção pai/filho/configuração congelados, emissão por operador e consumo pelo Runner, principais distintos e preparação canônica. Não modifica nenhum arquivo de Solution/src além do que já veio da #2100 (filtros de verdade). Não é um organizador de fila, classificador, certificado ou nova política. Não foi executado com #38 nem aplicado a banco local.

Testes instrumentais iniciais: admissão/parâmetros/modoOFF/credenciais e concessão 7 casos; contratos existentes da CI/Bash 39 casos. Não constituem validação física ou completude. Faltam revisão de privilégios/instalação, consumo integral, integração de recibos do perfil em todos os extras do F1, provas negativas/falha fechada e a resolução da comparação P1. NÃO DESPACHAR nem integrar esse rascunho por inferência.

TEST lacrado, nenhum consumo A, nenhum privilégio concedido ou banco criado por este rascunho. O CLI canônico do Runner continua intacto; mudanças em guardas operacionais não são usadas para adaptar o teste.
