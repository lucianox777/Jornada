-- SQLCMD a partir de Solution, conforme o instalador canônico.
-- Restaurar as definições escalares e de lote na precedência da #1199.
-- Preservar os cortes e recibos já gravados para auditoria e replay.
:on error exit
:r database/migrations/20261029_Linkage_NoCandidate_Literal_Guards.sql
:r database/migrations/20261026_DT10_V9_Lower_Governed_Off.sql
