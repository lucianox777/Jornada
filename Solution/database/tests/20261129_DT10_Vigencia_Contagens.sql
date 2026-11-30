-- Somente leitura. Executar após o encerramento do probe do FULL.
SET NOCOUNT ON;
DECLARE @run uniqueidentifier=CONVERT(uniqueidentifier,'$(RunId)');
IF NOT EXISTS(SELECT 1 FROM identidade.linkage_run WHERE linkage_run_id=@run AND tipo_run='FULL' AND status='PUBLICADO')
    THROW 52989,'Recibo de vigencia exige o FULL publicado indicado.',1;
;WITH fontes AS (
    SELECT DISTINCT s.pessoa_origem_id
    FROM identidade.linkage_run_item i JOIN silver.pessoa_observacao s ON s.pessoa_observacao_id=i.pessoa_observacao_id
    WHERE i.linkage_run_id=@run AND s.pessoa_origem_id IS NOT NULL
), protegidas AS (
    SELECT DISTINCT s.pessoa_origem_id
    FROM identidade.linkage_run_item i JOIN silver.pessoa_observacao s ON s.pessoa_observacao_id=i.pessoa_observacao_id
    JOIN identidade.vinculo_fonte v ON v.pessoa_observacao_id=s.pessoa_observacao_id AND v.ativo=1
    WHERE i.linkage_run_id=@run AND v.metodo_resolucao IN
        ('CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO','CORRECAO_GOVERNADA','CONFLITO_GOVERNADO')
), estados AS (
    SELECT CASE WHEN c.pessoa_origem_id IS NULL THEN 'SEM_CORTE'
                WHEN d.estado IS NOT NULL THEN d.estado
                WHEN p.pessoa_origem_id IS NOT NULL THEN 'PRECEDENCIA_PROTEGIDA'
                ELSE 'SEM_DECISAO' END AS estado
    FROM fontes f LEFT JOIN identidade.linkage_run_vigencia_origem c ON c.linkage_run_id=@run AND c.pessoa_origem_id=f.pessoa_origem_id
    LEFT JOIN identidade.linkage_run_decisao_origem d ON d.linkage_run_id=@run AND d.pessoa_origem_id=f.pessoa_origem_id
    LEFT JOIN protegidas p ON p.pessoa_origem_id=f.pessoa_origem_id
)
SELECT CONVERT(nvarchar(2048),(SELECT estado,COUNT_BIG(*) AS origens FROM estados GROUP BY estado ORDER BY estado FOR JSON PATH));
