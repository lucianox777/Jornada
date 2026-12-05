"""Private per-cut proof of the cadastral representative and its publication."""
from incremental_order_census import require


def capture(rows, by_id, by_key, stable, ordinal):
    if "causalValidity" not in rows:
        return []
    origins = {k[:2]: tuple(s[:2]) for k, s in stable.items()}

    def observation(identifier, owner, content=None):
        if identifier is None:
            return None
        key = by_id[identifier]
        require(key[:2] == owner and (content is None or by_key[key]["conteudo"] == content),
                "CAUSAL_CONFIRMATION_OWNER")
        return tuple(stable[key])

    latest = {}
    for row in rows.get("causalConfirmations", []):
        owner = row["gestor"], row["origem"]
        key = observation(row["observation"], owner, row["content"])
        position = row["stamp"], row["received"], row["admission"]
        require(1 <= position[2] <= ordinal and key is not None, "CAUSAL_CONFIRMATION_ORDER")
        previous = latest.get(owner)
        require(previous is None or previous[0] != position or previous[1] == key, "CAUSAL_CONFIRMATION_TIE")
        if previous is None or previous[0] < position:
            latest[owner] = position, key

    grouped = {}
    for row in rows["causalValidity"]:
        owner = row["gestor"], row["origem"]
        representative = observation(row["representative"], owner)
        member = observation(row["member"], owner, row["memberHash"])
        head = (row["captured"], row["disposition"], representative, row["ledgerVersion"])
        stored, members = grouped.setdefault(owner, (head, set()))
        require(stored == head and (member is None or member not in members), "CAUSAL_VALIDITY_DUPLICATE")
        if member is not None:
            members.add(member)
    result = []
    for owner, (head, members) in grouped.items():
        winner = latest.get(owner, (None, None))[1]
        verified = False
        if head[0] == "CONFIRMADA_A7":
            require(winner is not None and members == {winner}, "CAUSAL_A7_CAPTURE")
            # A protected origin may have no separate probabilistic publication.
            if head[1] in ("VIGENTE_NO_RUN", "SEM_PROPOSTA_VIGENTE"):
                require(head[2] == winner, "CAUSAL_A7_REPRESENTATIVE")
                verified = True
        result.append((origins[owner], *head, sorted(members), winner, verified))
    return result


def publication_changes(old, new, groups, evidence, ledger, protected, prior):
    """Admit only a change in publication with identical raw ranking and a proven temporal branch."""
    validity = [{tuple(row[0]): row[1:] for row in trace.get("validityWitness", [])} for trace in (old, new)]
    cut = new["cut"]
    decisions = [{(tuple(r[0]), r[1]): r for r in trace["components"]["decisionsByOrigin"] if len(r) == 10}
                 for trace in (old, new)]
    proven = set()
    protected_origins = {key[:2] for key in protected}
    for key in decisions[0].keys() & decisions[1].keys():
        version, ordinal = key
        a, b = (d[key] for d in decisions)
        if a == b:
            continue
        from incremental_p3_causal import row_string
        fingerprints = row_string(a), row_string(b)
        if ordinal != cut:
            if fingerprints in prior:
                proven.add(fingerprints)
            continue
        owner = version[:2]
        if (owner not in validity[0] or owner not in validity[1] or owner in protected_origins
                or version not in evidence[0] or version not in evidence[1]
                or evidence[0][version] != evidence[1][version] or groups[0][version] != groups[1][version]
                or a[2:4] != b[2:4] or a[7:] != b[7:]):
            continue
        before, after = (v[owner] for v in validity)
        if not after[6] or (before[1], before[2]) == (after[1], after[2]):
            continue
        # Compare both observable effects to the frozen representative and the specific ledger version.
        def matches(effect, witness, entries):
            state, rep, revision = witness[1:4]
            if state == "SEM_PROPOSTA_VIGENTE" or (state == "VIGENTE_NO_RUN" and rep and tuple(rep) != version):
                entry = entries.get((owner, revision))
                if not entry:
                    return False
                _, origin_state, _, person, _, complete, event_cut = entry
                if not complete or (event_cut is not None and event_cut > cut):
                    return False
                if origin_state == "REFERENCIA" and person is not None:
                    return effect[4:7] == ["ASSOCIACAO_EXISTENTE", "REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM", person]
                if origin_state == "INDEFINIDA" and person is None:
                    reason = "SEM_PROPOSTA_VIGENTE" if state == "SEM_PROPOSTA_VIGENTE" else "INDEFINICAO_PROGRESSIVA_PROPAGADA_NA_ORIGEM"
                    return effect[4:7] == ["INDEFINIDA", reason, None]
            if state in ("EMPATE_CONTRADITORIO", "VIGENTE_FORA_DO_RUN", "EVIDENCIA_INCOMPLETA"):
                return effect[4:7] == ["INDEFINIDA", "VIGENCIA_" + state, None]
            return False
        if all(matches(row, witness, entries) for row,witness,entries in zip((a,b),(before,after),ledger)):
            proven.add(fingerprints)
            prior.add(fingerprints)
    return proven
