"""Aggregate the published class-D ledger without exporting identities or candidate rows."""
from uuid import UUID

FIELDS = ("reanchorings", "selected", "thirdWinners", "transfers", "confirmations", "abstentions")
NO_CASE = "cenário não exercitado nessa massa"


def validate(counts):
    if set(counts) != set(FIELDS) or any(type(n) is not int or n < 0 for n in counts.values()):
        raise ValueError("CPF_REVIEW_COUNTS")
    if (counts["selected"] != counts["transfers"] + counts["confirmations"] + counts["abstentions"]
            or counts["thirdWinners"] > counts["transfers"]
            or counts["selected"] and not counts["reanchorings"]):
        raise ValueError("CPF_REVIEW_BALANCE")


def read_cut(delivery, ordinal, scalar):
    if type(ordinal) is not int or not 1 <= ordinal <= 8:
        raise ValueError("CPF_REVIEW_CUT")
    delivery = UUID(str(delivery))
    # The frozen set and the transition ledger are independent of the view of raw/public decisions.
    raw = scalar(f"""SET NOCOUNT ON;
        SELECT CONCAT(
            (SELECT COUNT_BIG(*) FROM identidade.reancoragem_cpf_origem e
             JOIN ingestao.lote l ON l.lote_id=e.lote_id WHERE l.entrega_id=q.entrega_id),'|',
            (SELECT COUNT_BIG(DISTINCT pessoa_origem_id) FROM identidade.reavaliacao_cpf_run
             WHERE linkage_run_id=q.run_id),'|',
            d.thirdWinners,'|',d.transfers,'|',d.confirmations,'|',d.abstentions,'|',d.total,'|',
            (SELECT COUNT_BIG(*) FROM identidade.pessoa_origem_progressiva_evento
             WHERE linkage_run_id=q.run_id AND politica_versao=N'REAVALIACAO_APOS_CPF_D'))
        FROM ingestao.v9_fila_entrega q JOIN identidade.linkage_run r
        ON r.linkage_run_id=q.run_id AND r.correlation_id=q.entrega_id AND r.status='PUBLICADO'
        CROSS APPLY (SELECT COALESCE(SUM(terceiro_vencedor),0) thirdWinners,
            COUNT_BIG(CASE WHEN desfecho='TRANSFERENCIA' THEN 1 END) transfers,
            COUNT_BIG(CASE WHEN desfecho='CONSERVACAO' THEN 1 END) confirmations,
            COUNT_BIG(CASE WHEN desfecho='ABSTENCAO' THEN 1 END) abstentions,COUNT_BIG(*) total
            FROM identidade.v_desfecho_reavaliacao_cpf WHERE linkage_run_id=q.run_id) d
        WHERE q.entrega_id='{delivery}' AND q.ordinal={ordinal};""")
    parts = raw.split("|")
    if len(parts) != 8 or any(not p.isascii() or not p.isdecimal() for p in parts):
        raise ValueError("CPF_REVIEW_SQL_RECEIPT")
    *values, rows, events = map(int, parts)
    counts = dict(zip(FIELDS, values, strict=True))
    validate(counts)
    if rows != counts["selected"] or events != counts["transfers"]:
        raise ValueError("CPF_REVIEW_LEDGER")
    return counts


def summarize(cuts):
    if [cut["ordinal"] for cut in cuts] != list(range(1, 9)):
        raise ValueError("CPF_REVIEW_SEQUENCE")
    totals = dict.fromkeys(FIELDS, 0)
    for cut in cuts:
        counts = cut["cpfReview"]
        validate(counts)
        for key in FIELDS:
            totals[key] += counts[key]
    return dict(totals=totals, thirdDestinationCoverage="exercitado" if totals["thirdWinners"] else NO_CASE)


def reference_coverage(cuts, expected):
    """Identify the cuts needing attribution against the accepted class-A reference."""
    if len(expected) != 8 or [c["ordinal"] for c in cuts] != list(range(1, 9)):
        raise ValueError("CPF_REFERENCE_COVERAGE")
    differences = []
    reanchorings = 0
    for cut, reference in zip(cuts, expected, strict=True):
        validate(cut["cpfReview"])
        reanchorings += cut["cpfReview"]["reanchorings"]
        components = cut["individual"]["componentSha256"]
        if cut.get("currentLinkOracleVerified") is not True or components.keys() != reference.keys():
            raise ValueError("CPF_REFERENCE_COMPONENTS")
        changed = sorted(name for name, value in reference.items() if components[name] != value)
        if changed:
            differences.append(dict(cut=cut["ordinal"], components=changed, priorOrCurrentReanchorings=reanchorings))
    return differences
