SELECT r.linkage_resultado_id,p.initial_uuid,N'LIMIAR_INFERIOR_V9_GOVERNADO' AS motivo
INTO #lower38_proposal
FROM identidade.linkage_resultado r JOIN #lower38_members m ON m.pessoa_observacao_id=r.pessoa_observacao_id
JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=m.pessoa_origem_id
JOIN identidade.fn_vigencia_publicacao_linkage(@run_id) v ON v.pessoa_origem_id=m.pessoa_origem_id
WHERE r.linkage_run_id=@run_id AND r.resultado_publicacao='INDEFINIDA' AND v.estado='VIGENTE_NO_RUN'
AND p.estado<>'REFERENCIA' AND p.ultimo_destino_externo_uuid IS NULL
AND NOT EXISTS(SELECT 1 FROM #lower38_members x LEFT JOIN #lower38_evidence w ON w.observation_id=x.pessoa_observacao_id
               WHERE x.pessoa_origem_id=m.pessoa_origem_id AND w.observation_id IS NULL)
AND NOT EXISTS(SELECT 1 FROM silver.pessoa_observacao o JOIN identidade.vinculo_fonte f ON f.pessoa_observacao_id=o.pessoa_observacao_id
               WHERE o.pessoa_origem_id=m.pessoa_origem_id AND f.ativo=1 AND f.metodo_resolucao IN
               ('CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO','CORRECAO_GOVERNADA','CONFLITO_GOVERNADO'));

CREATE UNIQUE CLUSTERED INDEX ix_lower38_proposal ON #lower38_proposal(linkage_resultado_id);
-- Only publication-envelope fields are writable. The scorer reason remains immutable.
UPDATE r SET resultado_publicacao='NOVA_IDENTIDADE',pessoa_uuid_publicado=p.initial_uuid,
    status_publicacao='RESOLVIDO',motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO',
    politica_publicacao_versao='LOWER38_EXPERIMENTAL_DEV_ONLY',
    universo_referencia=CONCAT('V9_SNAPSHOT_SHA256:',CONVERT(varchar(64),@pin,2))
FROM identidade.linkage_resultado r JOIN #lower38_proposal p ON p.linkage_resultado_id=r.linkage_resultado_id;
