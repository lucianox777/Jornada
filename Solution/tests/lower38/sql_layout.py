"""Experimental physical layouts in an attested disposable engineering database."""
import json
import time
from incremental_p5_measure import require

LAYOUTS = ('none','page-v9','page-v9-gold-ref','page-v9-value-first')
CONTENT = """
    SELECT CONVERT(varchar(64),HASHBYTES('SHA2_256',CONCAT(
        (SELECT * FROM identidade.blocking_chave_v9 ORDER BY blocking_chave_id FOR JSON PATH,INCLUDE_NULL_VALUES),N'|',
        (SELECT * FROM identidade.blocking_chave_v9_cobertura
         ORDER BY normalizacao_versao,projection_schema_version,projection_fingerprint_sha256
         FOR JSON PATH,INCLUDE_NULL_VALUES),N'|',
        (SELECT * FROM gold.pessoa ORDER BY pessoa_uuid FOR JSON PATH,INCLUDE_NULL_VALUES))),2);
"""


def apply(sql,database,attempt,layout):
    require(layout in LAYOUTS,'ENGINEERING_LAYOUT_SCOPE')
    sql(database,f"EXEC runner_dev.assert_attempt '{attempt}';")
    def index_stats():
        raw=sql(database,"""
        SELECT (SELECT OBJECT_SCHEMA_NAME(i.object_id)+'.'+OBJECT_NAME(i.object_id) AS tableName,
          i.name,p.data_compression_desc,s.row_count AS physicalIndexRows,
          s.used_page_count,s.reserved_page_count FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
        FROM sys.indexes i JOIN sys.partitions p ON p.object_id=i.object_id AND p.index_id=i.index_id
        JOIN sys.dm_db_partition_stats s ON s.partition_id=p.partition_id
        WHERE i.object_id=OBJECT_ID('identidade.blocking_chave_v9')
           OR (i.object_id=OBJECT_ID('gold.pessoa') AND i.name='IX_gold_pessoa_referencia_candidatos')
        ORDER BY i.object_id,i.index_id;
    """,json_rows=True)
        return [json.loads(line) for line in raw.splitlines() if line.strip()]
    indexes_before=index_stats()
    before=sql(database,CONTENT)
    started=time.monotonic()
    if layout != 'none':
        sql(database,"ALTER INDEX ALL ON identidade.blocking_chave_v9 REBUILD WITH(DATA_COMPRESSION=PAGE);",timeout=90)
    if layout=='page-v9-value-first':
        sql(database,"""
          IF NOT EXISTS(SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('identidade.blocking_chave_v9')
                        AND name='IX_blocking_chave_v9_value_lookup')
           CREATE INDEX IX_blocking_chave_v9_value_lookup
             ON identidade.blocking_chave_v9(valor_normalizado,atributo,pessoa_uuid)
             INCLUDE(normalizacao_versao,projection_schema_version,projection_fingerprint_sha256,vigencia_fim)
             WITH(DATA_COMPRESSION=PAGE);
        """,timeout=90)
    if layout=='page-v9-gold-ref':
        sql(database,"""
          IF NOT EXISTS(SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('gold.pessoa')
                        AND name='IX_gold_pessoa_referencia_candidatos')
           CREATE INDEX IX_gold_pessoa_referencia_candidatos ON gold.pessoa(pessoa_uuid)
             INCLUDE(estado_identidade) WHERE estado_identidade=N'REFERENCIA';
        """,timeout=90)
    elapsed=time.monotonic()-started
    require(sql(database,CONTENT)==before,'ENGINEERING_LAYOUT_CONTENT_CHANGED')
    require(sql(database,"""
        SELECT (SELECT COUNT_BIG(*) FROM sys.foreign_keys
                 WHERE parent_object_id=OBJECT_ID('identidade.blocking_chave_v9') AND (is_disabled=1 OR is_not_trusted=1))
             + (SELECT COUNT_BIG(*) FROM sys.check_constraints
                 WHERE parent_object_id=OBJECT_ID('identidade.blocking_chave_v9') AND (is_disabled=1 OR is_not_trusted=1));
    """)=="0",'ENGINEERING_LAYOUT_CONSTRAINTS')
    return dict(scope='ENGINEERING_B_PHYSICAL_LAYOUT_NO_BUSINESS_DATA_CHANGE',layout=layout,
                ddlSeconds=elapsed,physicalContentSha256=before,
                indexesBefore=indexes_before,indexes=index_stats(),
                blockingReceiptJsonBytes=int(sql(database,"""
                  SELECT DATALENGTH(COALESCE((
                    SELECT blocking_chave_id,pessoa_uuid,normalizacao_versao,projection_schema_version,
                      projection_fingerprint_sha256,atributo,valor_normalizado,semantica_temporal,
                      vigencia_inicio,vigencia_fim,gerado_em
                    FROM identidade.blocking_chave_v9 ORDER BY blocking_chave_id
                    FOR JSON PATH,INCLUDE_NULL_VALUES),N'[]'));
                """,timeout=30)))
