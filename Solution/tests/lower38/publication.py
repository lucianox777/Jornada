"""Build the private harness batch. No stored procedure is installed or altered."""
from hashlib import sha256
from pathlib import Path

MIGRATION = Path(__file__).resolve().parents[2] / "database/migrations/20261203_V9_Incremental_Corte_SQL.sql"
PIN = "dd65aea69f51a97589cf2b92e0b6ee73c5c8baa926b77b68795403785c2911c6"
PROCEDURE = "identidade.sp_publicar_resolucao_progressiva_linkage_lote"

# Both session-local tables are populated by the harness before publication.
# Their lifetime is the disposable SQL session. The runtime never uses them.
SCOPE = """
    IF @@TRANCOUNT=0 OR (SELECT COUNT_BIG(*) FROM #lower38_scope)<>1
       OR NOT EXISTS(
          SELECT 1 FROM #lower38_scope s
          WHERE s.run_id=@linkage_run_id AND s.attempt IS NOT NULL
            AND s.lower_threshold>0 AND s.lower_threshold<s.upper_threshold AND s.upper_threshold=0.95
            AND s.snapshot_hash IS NOT NULL AND s.study_input_hash IS NOT NULL
            AND s.[authorization]='EXPERIMENTAL_DEV_ONLY'
            AND DB_NAME() COLLATE Latin1_General_100_BIN2=
                CONCAT('JornadaV9Dev_',REPLACE(LOWER(CONVERT(varchar(36),s.attempt)),'-',''))
            AND EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.V9.DevAttempt'
                       AND TRY_CONVERT(uniqueidentifier,CONVERT(nvarchar(36),value))=s.attempt)
            AND EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.EnvironmentProfile'
                       AND CONVERT(nvarchar(80),value) COLLATE Latin1_General_100_BIN2=N'Development'))
       THROW 51940,'Lower38 disposable attempt or experimental authorization mismatch.',1;

    IF EXISTS (
       SELECT pessoa_origem_id,pessoa_observacao_id FROM identidade.linkage_run_vigencia_versao
       WHERE linkage_run_id=@linkage_run_id
       EXCEPT SELECT pessoa_origem_id,pessoa_observacao_id FROM #lower38_members WHERE linkage_run_id=@linkage_run_id)
       OR EXISTS (
       SELECT 1 FROM #lower38_members c
       WHERE c.linkage_run_id<>@linkage_run_id OR NOT EXISTS (
           SELECT 1 FROM identidade.linkage_run_item i JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=i.pessoa_observacao_id
           WHERE i.linkage_run_id=c.linkage_run_id AND o.pessoa_observacao_id=c.pessoa_observacao_id
             AND o.pessoa_origem_id=c.pessoa_origem_id))
       THROW 51956,'Lower38 version coverage inconsistent with the run.',1;
"""

# Authorize only a real observation whose rejected raw ranking and verified
# frame were witnessed before either arm published. Bind the evidence to the
# run, model, package and stored score. No writes to the institutional issuer.
AUTHORIZE = """
    IF EXISTS (
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.raw_motivo=N'LIMIAR_INFERIOR_V9_GOVERNADO'
          AND NOT EXISTS (
            SELECT 1 FROM #lower38_scope s
            JOIN #lower38_evidence w ON w.run_id=s.run_id AND w.input_hash=s.study_input_hash
            JOIN identidade.linkage_resultado r ON r.linkage_run_id=s.run_id
                AND r.pessoa_observacao_id=w.observation_id
            JOIN identidade.modelo_linkage m ON m.modelo_id=r.modelo_id AND m.versao=r.modelo_versao
            WHERE s.run_id=@linkage_run_id AND w.observation_id=l.leader_observacao_id
              AND w.original_reason='ABAIXO_T_LINKAGE' AND w.original_status='NAO_RESOLVIDO'
              AND w.frame_hash IS NOT NULL AND w.snapshot_hash=s.snapshot_hash
              AND w.complete_frame=1 AND w.eligible_pass=1 AND w.candidates>0
              AND r.motivo=w.original_reason AND w.candidate=r.melhor_candidato_uuid AND w.score=r.score_melhor
              AND w.score>=0 AND w.score<s.lower_threshold
              AND r.status='NAO_RESOLVIDO' AND r.pessoa_uuid_resolvido IS NULL
              AND r.modelo_id=s.model_id AND m.status='ATIVO'
              AND l.politica_publicacao_versao='LOWER38_EXPERIMENTAL_DEV_ONLY'
              AND l.universo_referencia=CONCAT('V9_SNAPSHOT_SHA256:',CONVERT(varchar(64),s.snapshot_hash,2))
              AND l.motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO'))
        THROW 51941,'Lower38 experimental witness inconsistent with ranked observation.',1;
"""

# Membership is the captured input to publication. The local multi-member
# contract fixture supplies two confirmed observations to that boundary only.
# One missing or inconsistent witness prevents the entire exception.
EXCEPTION = """
            AND NOT EXISTS (
                SELECT 1 FROM #dt10_leaders l
                WHERE l.pessoa_origem_id=v.pessoa_origem_id
                  AND l.leader_observacao_id=v.representante_observacao_id
                  AND l.resultado_publicacao='NOVA_IDENTIDADE'
                  AND l.raw_motivo='LIMIAR_INFERIOR_V9_GOVERNADO'
                  AND l.current_state<>'REFERENCIA' AND l.ultimo_destino_externo_uuid IS NULL
                  AND EXISTS (SELECT 1 FROM #lower38_members c WHERE c.linkage_run_id=@linkage_run_id
                        AND c.pessoa_origem_id=l.pessoa_origem_id AND c.pessoa_observacao_id=l.leader_observacao_id)
                  AND NOT EXISTS (
                    SELECT 1 FROM #lower38_members c
                    WHERE c.linkage_run_id=@linkage_run_id AND c.pessoa_origem_id=l.pessoa_origem_id
                      AND NOT EXISTS (
                        SELECT 1 FROM #lower38_scope s
                        JOIN #lower38_evidence w ON w.run_id=s.run_id AND w.input_hash=s.study_input_hash
                        JOIN identidade.linkage_resultado b ON b.linkage_run_id=w.run_id AND b.pessoa_observacao_id=w.observation_id
                        JOIN #dt10_rows x ON x.linkage_resultado_id=b.linkage_resultado_id
                        WHERE s.run_id=c.linkage_run_id AND w.observation_id=c.pessoa_observacao_id
                          AND x.pessoa_origem_id=c.pessoa_origem_id AND x.protegido=0
                          AND w.original_status='NAO_RESOLVIDO' AND w.original_reason='ABAIXO_T_LINKAGE'
                          AND w.snapshot_hash=s.snapshot_hash AND w.frame_hash IS NOT NULL
                          AND w.complete_frame=1 AND w.eligible_pass=1 AND w.candidates>0
                          AND b.melhor_candidato_uuid=w.candidate AND b.score_melhor=w.score
                          AND w.score>=0 AND w.score<s.lower_threshold
                          AND b.modelo_id=l.modelo_id AND b.modelo_versao=l.modelo_versao
                          AND b.status='NAO_RESOLVIDO' AND b.pessoa_uuid_resolvido IS NULL
                          AND b.motivo=w.original_reason AND x.proposal_reason='LIMIAR_INFERIOR_V9_GOVERNADO'
                          AND b.resultado_publicacao='NOVA_IDENTIDADE' AND b.status_publicacao='RESOLVIDO'
                          AND b.pessoa_uuid_publicado=l.initial_uuid AND b.motivo_publicacao=l.motivo_publicacao
                          AND b.politica_publicacao_versao=l.politica_publicacao_versao
                          AND b.universo_referencia=l.universo_referencia)))
"""


def publication_batch(arm):
    if arm not in ("reference", "experimental"):
        raise ValueError("LOWER38_UNKNOWN_ARM")
    raw = MIGRATION.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("LOWER38_PUBLICATION_SQL_CHANGED")
    sql = raw.decode().split("CREATE OR ALTER PROCEDURE " + PROCEDURE, 1)[1]
    body = sql.split("\nAS\nBEGIN\n", 1)[1].split("\nEND;\nGO", 1)[0]
    # Keep all model, snapshot, parent, fit, score, upper-threshold and
    # fingerprint validations. Substitute only the authority for this session.
    body = body.replace("identidade.v9_dt10_lower_policy p WITH(UPDLOCK,HOLDLOCK)",
                        "#lower38_policy p").replace("identidade.v9_dt10_lower_policy p WITH(HOLDLOCK)",
                                                    "#lower38_policy p")
    auth_join = """            LEFT JOIN auditoria.modelo_linkage_aprovacao a WITH(HOLDLOCK)
              ON a.aprovacao_id=p.aprovacao_id"""
    body = body.replace(auth_join, "")
    begin = body.index("                   -- Canonical UTF-16")
    end = body.index("                   OR COALESCE(l.motivo_publicacao", begin)
    body = body[:begin] + """                   OR NOT EXISTS (
                      SELECT 1 FROM #lower38_scope s
                      WHERE s.run_id=@linkage_run_id AND s.model_id=p.modelo_id
                        AND s.snapshot_hash=p.snapshot_sha256 AND s.lower_threshold=p.limiar_inferior
                        AND s.upper_threshold=p.limiar_superior)
""" + body[end:]
    body = body.replace("@v9_dossie=a.dossie_sha256,", "").replace(
        "        JOIN auditoria.modelo_linkage_aprovacao a WITH(HOLDLOCK)\n          ON a.aprovacao_id=p.aprovacao_id", "")
    begin = body.index("        -- sp_assert_dossie_decisao_modelo_linkage")
    end = body.index("    END;", body.index("THROW 51833", begin))
    body = body[:begin] + AUTHORIZE + body[end:]
    veto = "            AND (r.melhor_candidato_uuid IS NOT NULL OR r.segundo_candidato_uuid IS NOT NULL));"
    if body.count(veto) != 1:
        raise ValueError("LOWER38_VETO_SHAPE")
    # The same input relation drives the veto in both arms.
    body = body.replace("FROM identidade.linkage_run_vigencia_versao m", "FROM #lower38_members m")
    if arm == "experimental":
        body = body.replace(veto, veto[:-2] + EXCEPTION + ");")
    body = body.replace("r.motivo AS raw_motivo,", "r.motivo AS raw_motivo, proposal.motivo AS proposal_reason,")
    body = body.replace("INTO #dt10_rows\n    FROM identidade.linkage_resultado r WITH(UPDLOCK,HOLDLOCK)",
                        "INTO #dt10_rows\n    FROM identidade.linkage_resultado r WITH(UPDLOCK,HOLDLOCK)"
                        "\n    LEFT JOIN #lower38_proposal proposal ON proposal.linkage_resultado_id=r.linkage_resultado_id")
    body = body.replace("x.raw_status, x.raw_motivo, x.modelo_id", "x.raw_status, x.raw_motivo, x.proposal_reason, x.modelo_id")
    body = body.replace("l.raw_motivo=N'LIMIAR_INFERIOR_V9_GOVERNADO'", "l.proposal_reason=N'LIMIAR_INFERIOR_V9_GOVERNADO'")
    body = body.replace("l.raw_motivo='LIMIAR_INFERIOR_V9_GOVERNADO'", "l.proposal_reason='LIMIAR_INFERIOR_V9_GOVERNADO'")
    body = body.replace("l.raw_motivo<>N'LIMIAR_INFERIOR_V9_GOVERNADO'", "COALESCE(l.proposal_reason,N'')<>N'LIMIAR_INFERIOR_V9_GOVERNADO'")
    # Validate the proposed envelope only for fresh rows. DT-10 already removed
    # ledger-backed replay rows; their final published envelope can differ.
    start = body.index("    -- A7 já fixou")
    body = body[:start] + """
    IF EXISTS (SELECT 1 FROM #dt10_rows x WHERE
        (x.proposal_reason IS NOT NULL AND
         (COALESCE(x.raw_motivo,N'')<>N'ABAIXO_T_LINKAGE'
          OR x.proposal_reason<>N'LIMIAR_INFERIOR_V9_GOVERNADO'
          OR COALESCE(x.motivo_publicacao,N'')<>N'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO'))
        OR (x.motivo_publicacao=N'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO' AND x.proposal_reason IS NULL))
        THROW 51965,'Disposable proposal or raw reason mismatch.',1;
""" + body[start:]
    return SCOPE + body


def native_publication_batch(arm):
    """Render the pinned publication contract for the native #38 in either custody arm."""
    from uuid import UUID

    winner = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee"
    model = UUID(bytes_le=bytes.fromhex(winner)[:16])
    batch = publication_batch(arm)
    parent = batch.index("                   OR LEN(COALESCE(JSON_VALUE(", batch.index("'$.Threshold'))<>p.limiar_superior"))
    end = batch.index("\n            THROW 51830", parent)
    if batch[parent:end].count("'$.GoldParentSnapshotSha256'") != 2:
        raise ValueError("LOWER38_NATIVE_PARENT_SHAPE")
    batch = batch[:parent] + """                   OR EXISTS (SELECT 1 FROM OPENJSON(CONVERT(varchar(max),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8) WHERE [key]='GoldParentSnapshotSha256' AND type<>0)))""" + batch[end:]
    for old, new in (("m.status<>N'ATIVO'", "m.status<>N'RASCUNHO'"),
                     ("m.status='ATIVO'", "m.status='RASCUNHO'"),
                     ("N'')<>N'GOLD'", "N'')<>N'BLIND_FS_COMPLETE_LINK_CANDIDATES'")):
        if batch.count(old) != 1:
            raise ValueError("LOWER38_NATIVE_CONTRACT_SHAPE")
        batch = batch.replace(old, new)
    # Validate both the marker and the byte-exact native store before any publication.
    guard = f"""
    IF NOT EXISTS (
        SELECT 1 FROM #lower38_scope s
        JOIN identidade.modelo_linkage m WITH(HOLDLOCK) ON m.modelo_id=s.model_id
        JOIN identidade.modelo_linkage_v9_operacional o WITH(HOLDLOCK) ON o.modelo_id=m.modelo_id
        JOIN #lower38_policy p ON p.modelo_id=m.modelo_id AND p.modelo_versao=m.versao
        WHERE s.run_id=@linkage_run_id AND s.model_id='{model}'
          AND s.snapshot_hash=0x{winner} AND p.snapshot_sha256=s.snapshot_hash
          AND m.versao=9 AND m.status=N'RASCUNHO' AND m.deduplicacao_metodo=N'V9_DEV_E2E_DISPOSABLE'
          AND m.snapshot_referencia='{winner}' AND o.winner_snapshot_sha256='{winner}'
          AND o.status=N'TEST_ONLY' AND o.contrato=N'JORNADA_V9_OPERATIONAL_SQL_MODEL_V1'
          AND o.snapshot_schema=N'V9_FITTED_SNAPSHOT_V3' AND o.joint_cell_count=81
          AND o.tf_slot_count=4 AND o.blocking_pass_count>0
          AND HASHBYTES('SHA2_256',o.payload_fitted)=s.snapshot_hash
          AND HASHBYTES('SHA2_256',p.snapshot_bytes)=s.snapshot_hash
          AND TRY_CONVERT(binary(32),o.fit_fingerprint_sha256,2)=p.fit_fingerprint
          AND o.projection_fingerprint_sha256=JSON_VALUE(CONVERT(varchar(max),o.payload_fitted)
              COLLATE Latin1_General_100_CI_AS_SC_UTF8,'$.ProjectionFingerprintSha256'))
        THROW 51957,'Lower38 native winner binding failed.',1;
"""
    return SCOPE + guard + batch.removeprefix(SCOPE)
