"""D8 evaluator only: private oracle/CPF-presence input, aggregate base counts out.

No CPF values are read or emitted here. Categories involving creation kinds may
overlap; the explicit joint partition prevents double counting their union.
"""
from collections import defaultdict
from incremental_p5_measure import require


CPF_PRESENCE_SQL = """SELECT (SELECT g.codigo gestor,p.codigo_pessoa_origem origem,p.versao_interna versao,
    CONVERT(bit,CASE WHEN NULLIF(LTRIM(RTRIM(p.cpf)),'') IS NULL THEN 0 ELSE 1 END) hasCpf
    FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
    FROM silver.pessoa_observacao p JOIN ref.gestor g ON g.gestor_id=p.gestor_id
    JOIN ingestao.lote l ON l.lote_id=p.lote_id
    JOIN ingestao.v9_fila_entrega q ON q.entrega_id=l.entrega_id"""


def split_bases(cuts, rows, cpf_rows):
    oracle = {(c['manager'], code):base for c in cuts for code,base in c['origins'].items()}
    groups = {base:c.get('block',1) for c in cuts for base in c['origins'].values()}
    def key(r): return r['gestor'],r['origem'],r['versao']
    versions = {key(r):r for r in rows['versions']}
    cpf = {key(r):r['hasCpf'] for r in cpf_rows}
    require(len(versions)==len(rows['versions']) and len(cpf)==len(cpf_rows)
            and cpf.keys()==versions.keys() and all(type(v) is bool for v in cpf.values()),
            'STOCK2097_SPLIT_CPF_COVERAGE')
    created = {kind:set() for kind in ('D1','D2')}
    reasons = {'NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO':'D1',
               'NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO':'D2'}
    for r in rows['decisions']:
        if r['resultado_publicacao']=='NOVA_IDENTIDADE' and r['motivo_publicacao'] in reasons:
            require(bool(r['publishedUuid']), 'STOCK2097_SPLIT_CREATION_TARGET')
            created[reasons[r['motivo_publicacao']]].add(r['publishedUuid'])
    by_base = defaultdict(list)
    for k,r in versions.items():
        require(k[:2] in oracle,'STOCK2097_SPLIT_ORACLE_COVERAGE')
        by_base[oracle[k[:2]]].append((cpf[k],r['currentUuid'] if r['estado']=='RESOLVIDO' else None))
    def summarize(selected):
        counts = dict(splitBases=0, withCpf=0, withoutCpf=0, cpfVersusNoCpfDestinations=0,
                      involvingD1=0, involvingD2=0, neither=0, onlyD1=0, onlyD2=0, bothD1D2=0)
        for base in selected:
            records=by_base[base];targets={t for _,t in records if t}
            if len(targets)<2: continue
            counts['splitBases']+=1
            counts['withCpf' if any(c for c,_ in records) else 'withoutCpf']+=1
            anchored={t for c,t in records if c and t};unanchored={t for c,t in records if not c and t}
            counts['cpfVersusNoCpfDestinations']+=bool(anchored and unanchored and len(anchored|unanchored)>1)
            d1=bool(targets&created['D1']);d2=bool(targets&created['D2'])
            counts['involvingD1']+=d1;counts['involvingD2']+=d2
            counts['bothD1D2' if d1 and d2 else 'onlyD1' if d1 else 'onlyD2' if d2 else 'neither']+=1
        require(counts['splitBases']==counts['withCpf']+counts['withoutCpf']
                ==sum(counts[k] for k in ('neither','onlyD1','onlyD2','bothD1D2')),
                'STOCK2097_SPLIT_PARTITION')
        return dict(unit='DISTINCT_ADMITTED_BASE_PEOPLE',denominator=len(selected),**counts)
    result=summarize(set(by_base))
    result['groups']={g:summarize({b for b in by_base if groups[b]==g}) for g in sorted(set(groups.values()))}
    return result
