# Pausa das atualizações ordinárias do Dependabot

**DECIDIDO pelo PO em 03/12/2026.** Pausar as atualizações ordinárias de versão para NuGet em `/Solution` e GitHub Actions em `/`. O limite de PRs ordinárias abertas passa de um para zero em ambos os ecossistemas. Preservar cronogramas semanais, grupos e tipos de atualização configurados. Os alertas do Dependabot e as atualizações de segurança seguem suas configurações vigentes. Encerrar as PRs ordinárias #1995 e #1450 com o comentário da decisão.

A consulta anterior à mudança registrou alertas desabilitados e atualizações automáticas de segurança com enabled=false e paused=false. A decisão preserva esses ajustes do repositório.

A pausa tem prazo indeterminado. Quando o PO indicar a retomada, restabelecer o limite anterior de uma PR ordinária por ecossistema, ou o novo limite decidido, com revisão pelos gates ordinários.
