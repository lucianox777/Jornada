-- Prospective V2 oracle; the historical oracle and fixture are unchanged.
-- Independent oracle. @delivery is bound to the HTTP receipt by the caller.
DECLARE @expected TABLE (person_id nvarchar(120), record_code nvarchar(80), amount int, assigned bit);
INSERT @expected VALUES
 (N'P3-FUNCIONAL-PENDENTE',N'P3-AA01-PENDENTE',641,0),
 (N'P3-FUNCIONAL-CONTROLE',N'P3-AA01-CONTROLE',653,1);

SELECT x.assigned,bc.beneficio_concedido_id,bc.pessoa_uuid,ro.registro_observacao_id
INTO #proof
FROM @expected x
JOIN silver.registro_observacao ro ON ro.codigo_registro_origem=x.record_code
JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=ro.pessoa_observacao_id AND po.lote_id=ro.lote_id
JOIN ingestao.lote l ON l.lote_id=ro.lote_id AND l.entrega_id=@delivery
JOIN ref.gestor g ON g.gestor_id=ro.gestor_id AND g.codigo='SEHAB'
JOIN ref.tipo_registro tr ON tr.tipo_registro_id=ro.tipo_registro_id AND tr.codigo='AA01'
JOIN gold.beneficio_concedido bc ON bc.registro_observacao_id=ro.registro_observacao_id AND bc.entrega_id=l.entrega_id
JOIN serving.registro_integrado ri ON ri.registro_observacao_id=ro.registro_observacao_id AND ri.entrega_id=l.entrega_id
JOIN silver.pessoa_origem source_origin ON source_origin.pessoa_origem_id=po.pessoa_origem_id
  AND source_origin.codigo_pessoa_origem=po.codigo_pessoa_origem
JOIN ref.base_pessoa_origem source_base ON source_base.base_pessoa_origem_id=source_origin.base_pessoa_origem_id
JOIN identidade.v_vinculo_corrente vc ON vc.pessoa_observacao_id=po.pessoa_observacao_id
WHERE po.id_pessoa_entrega=x.person_id AND ro.natureza='BENEFICIO' AND ri.entrega_completa=1
  AND bc.codigo_registro_origem=x.record_code AND ri.codigo_registro_origem=x.record_code
  AND bc.registro_origem_id=ro.registro_origem_id AND ri.registro_origem_id=ro.registro_origem_id
  AND bc.tipo_registro_id=ro.tipo_registro_id AND ri.tipo_registro_id=ro.tipo_registro_id
  AND bc.tipo_registro_versao_id=ro.tipo_registro_versao_id AND ri.tipo_registro_versao_id=ro.tipo_registro_versao_id
  AND bc.gestor_id=ro.gestor_id AND ri.gestor_id=ro.gestor_id
  AND bc.status_analitico='VIGENTE' AND ri.status_analitico='VIGENTE'
  AND ro.operacao='INCLUSAO' AND bc.operacao=ro.operacao AND ri.operacao=ro.operacao
  AND ro.versao_interna=1 AND bc.versao_interna=1 AND ri.versao_interna=1
  AND ro.source_as_of=CONVERT(datetimeoffset(7),'2026-08-27T00:00:00-03:00')
  AND bc.source_as_of=ro.source_as_of AND ri.source_as_of=ro.source_as_of
  AND ro.data_inicio_concessao='20260101' AND bc.data_inicio_concessao=ro.data_inicio_concessao AND ri.data_inicio_concessao=ro.data_inicio_concessao
  AND ro.data_evento_concessao='20260819' AND bc.data_evento_concessao=ro.data_evento_concessao AND ri.data_evento_concessao=ro.data_evento_concessao
  AND ro.situacao_vigencia='VIGENTE' AND bc.situacao_vigencia=ro.situacao_vigencia AND ri.situacao_vigencia=ro.situacao_vigencia
  AND ro.valor_concedido=x.amount AND bc.valor_concedido=x.amount AND ri.valor_concedido=x.amount
  AND ((x.assigned=0 AND po.cpf IS NULL AND po.pessoa_origem_id IS NOT NULL AND po.codigo_pessoa_origem=N'FONTE-ENG-P3-PENDENTE'
        AND po.nome_completo IS NULL AND po.nome_mae IS NULL AND po.data_nascimento IS NULL
        AND (SELECT COUNT(*) FROM silver.pessoa_identificador_observacao i WHERE i.pessoa_observacao_id=po.pessoa_observacao_id)=1
        AND EXISTS(SELECT 1 FROM silver.pessoa_identificador_observacao i
                   WHERE i.pessoa_observacao_id=po.pessoa_observacao_id
                     AND i.tipo_identificador_codigo='CODIGO_BASE_ORIGEM'
                     AND i.namespace_codigo=source_base.codigo
                     AND i.base_pessoa_origem_id=source_origin.base_pessoa_origem_id
                     AND i.valor_original=N'FONTE-ENG-P3-PENDENTE'
                     AND i.valor_normalizado=N'FONTE-ENG-P3-PENDENTE')
        AND vc.pessoa_uuid IS NULL AND vc.status='NAO_RESOLVIDO'
        AND bc.pessoa_uuid IS NULL AND ri.pessoa_uuid IS NULL
        AND bc.estado_atribuicao_identidade='PENDENTE_IDENTIDADE' AND ri.estado_atribuicao_identidade='PENDENTE_IDENTIDADE')
    OR (x.assigned=1 AND po.codigo_pessoa_origem=x.person_id AND po.cpf='70819234532'
        AND vc.status='RESOLVIDO' AND vc.metodo_resolucao='CPF_DETERMINISTICO'
        AND vc.pessoa_uuid=bc.pessoa_uuid AND vc.pessoa_uuid=ri.pessoa_uuid
        AND bc.estado_atribuicao_identidade='ATRIBUIDA' AND ri.estado_atribuicao_identidade='ATRIBUIDA'));
IF (SELECT COUNT(*) FROM #proof)<>2 OR (SELECT COUNT(*) FROM #proof WHERE assigned=1)<>1
 OR (SELECT COUNT(*) FROM silver.registro_observacao r JOIN ingestao.lote l ON l.lote_id=r.lote_id WHERE l.entrega_id=@delivery)<>2
 OR (SELECT COUNT(*) FROM gold.beneficio_concedido WHERE entrega_id=@delivery)<>2
 OR (SELECT COUNT(*) FROM serving.registro_integrado WHERE entrega_id=@delivery)<>2
 THROW 52993,'DIRECTED_LAYERS',1;
IF EXISTS(SELECT 1 FROM #proof p JOIN serving.v_registros_pessoa v ON v.registro_id=CONCAT('B:',p.beneficio_concedido_id) WHERE p.assigned=0)
 OR EXISTS(SELECT 1 FROM #proof p JOIN serving.v_beneficios_concedidos_pessoa v ON v.beneficio_concedido_id=p.beneficio_concedido_id WHERE p.assigned=0)
 THROW 52994,'DIRECTED_PERSON_PROJECTION',1;
SELECT CONCAT(CONVERT(char(36),a.pessoa_uuid),'|',a.beneficio_concedido_id,'|',p.beneficio_concedido_id)
FROM #proof a CROSS JOIN #proof p WHERE a.assigned=1 AND p.assigned=0;
