"""Evaluate group arrivals only after operational publication. Public output is aggregate."""
from collections import Counter, defaultdict

from incremental_p5_corpus import aggregate_digest
from incremental_p5_measure import require


def read_before(sql):
    # The cursor holds the head after Processor. No other package may enter during this read.
    rows = sql("""SELECT DISTINCT CONCAT(o.gestor_codigo,'|',o.codigo_pessoa_origem,'|',o.estado,'|',o.canonical_uuid,'|',g.pessoa_uuid)
                  FROM serving.v_identidade_origem_progressiva o
                  JOIN silver.pessoa_observacao p ON p.pessoa_origem_id=o.pessoa_origem_id
                  LEFT JOIN identidade.v_vinculo_corrente v ON v.pessoa_observacao_id=p.pessoa_observacao_id AND v.status='RESOLVIDO'
                  LEFT JOIN gold.pessoa g ON g.pessoa_uuid=v.pessoa_uuid AND g.estado_identidade='REFERENCIA'""")
    return [row.split("|") for row in rows.splitlines()]


def cohort_flows(prior, current, admissions, ever, cut):
    result = defaultdict(Counter)
    require(prior.keys() <= current.keys() and current.keys()==admissions.keys(), "GROUP_ORIGINS")
    for origin, state in current.items():
        group = (admissions[origin]-1)//8+1
        row = result[group]
        old = prior.get(origin)
        if old is None:
            require(admissions[origin] == cut, "GROUP_ADMISSION")
        row["origins"] += 1
        row["newOrigins"] += old is None
        row["priorUndefined"] += old == "INDEFINIDA"
        row["undefined"] += state == "INDEFINIDA"
        if state == "INDEFINIDA":
            if old == state:
                row["persisted"] += 1
            elif origin in ever:
                row["returned"] += 1
            else:
                row["firstNew" if old is None else "firstResident"] += 1
        elif old == "INDEFINIDA":
            require(state in ("REFERENCIA","PROVISORIA"), "GROUP_STATE")
            row["toReference" if state=="REFERENCIA" else "toProvisional"] += 1
    for row in result.values():
        require(row["undefined"]==sum(row[k] for k in ("firstNew","firstResident","returned","persisted"))
                and row["priorUndefined"]==sum(row[k] for k in ("toReference","toProvisional","persisted")), "GROUP_FLOW")
    return result


class GroupDiagnostic:
    def __init__(self,cuts):
        self.truth = {}
        self.admitted = {}
        self.by_base = defaultdict(set)
        self.block = {}
        for c in cuts:
            for code,base in c["origins"].items():
                origin = c["manager"],code
                require(self.truth.setdefault(origin,base)==base and self.block.setdefault(base,c["block"])==c["block"], "GROUP_TRUTH")
                self.admitted.setdefault(origin,c["ordinal"])
                self.by_base[base].add(origin)
        self.states = {}
        self.ever = set()
        self.dependencies = {}
        self.records = []
        self.prior_candidates = {}
        self.prior_target_groups = {}

    def observe(self, cut, raw, rank, pre, ids, decisions, scores, old_scores, after, candidates, versions):
        data = raw["rows"]
        states = {(r["gestor"],r["origem"]):r["estado"] for r in data["origins"]}
        admissions = {o:i for o,i in self.admitted.items() if i<=cut}
        flow = cohort_flows(self.states,states,admissions,self.ever,cut)
        self.ever.update(o for o,state in states.items() if state=="INDEFINIDA")
        before = {}
        bound_refs = defaultdict(set)
        provenance = defaultdict(set)
        for g,c,state,u,target in raw["groupBefore"]:
            origin = (g,c)
            require(before.setdefault(origin,(state,u.lower()))==(state,u.lower()), "PRE_ORIGIN_STATE")
            if target:
                bound_refs[origin].add(target.lower())
                provenance[target.lower()].add(self.truth[origin])
        require(before.keys()==states.keys(), "GROUP_BEFORE")
        by_target = {u:set(bs) for u,bs in raw["prelinks"].items()}
        require(dict(provenance)==by_target, "PRE_REFERENCE_MEMBERSHIP")
        pure = defaultdict(set)
        impure = set()
        for u,bs in by_target.items():
            if len(bs)==1:
                pure[next(iter(bs))].add(u)
            else:
                impure.update(bs)
        validity = defaultdict(list)
        for row in data["causalValidity"]:
            validity[row["gestor"],row["origem"]].append((row.get("captured"),row.get("disposition"),row.get("member"),row.get("representative")))
        group_members = defaultdict(list)
        for row in rank["sources"]:
            group_members[row["group"]].append(ids[row["source"]])
        witness = {k:members for members in group_members.values() for k in members}
        origin_observations = defaultdict(list)
        for k in decisions:
            origin_observations[k[:2]].append(k)
        block = (cut-1)//8+1
        reason_codes = {"ABAIXO_T_LINKAGE","MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE","EVIDENCIA_INSUFICIENTE_PARA_BLOCKING",
                        "V9_R1_SILVER_CANDIDATO_NAO_RESOLVIDO","V9_R1_INDEFINIDO_SEM_EVIDENCIA_SEGURA",
                        "SEM_CANDIDATO_NO_RULESET_BLOCKING","V9_R1_INDEFINIDO_CANDIDATO_FRACO","V9_R1_INDEFINIDO_COM_INDICIO"}
        competitors = defaultdict(Counter)
        pending = defaultdict(Counter)
        visits = defaultdict(Counter)
        changed_candidates = defaultdict(Counter)
        target_groups = {u:{self.block[b] for b in bs} for u,bs in by_target.items()}
        stable_exits = Counter()
        proof_flags = {u.lower():aggregate_digest(records) for u,records in pre["origins"].items()}
        index_rows = defaultdict(list)
        for row in pre["keys"]:
            index_rows[row["person"].lower()].append((row["feature"],row["value"]))
        key_digests = {u:aggregate_digest(sorted(rows)) for u,rows in index_rows.items()}
        stamps = defaultdict(list)
        for r in data["causalConfirmations"]:
            stamps[r["gestor"],r["origem"]].append((r["stamp"],r["admission"],r["observation"]))
        canon = {(r["gestor"],r["origem"]):r.get("canonicalUuid") for r in data["origins"]}
        supplies = defaultdict(Counter)
        next_deps = {}
        passes = {ids[s["id"]]:aggregate_digest(s["passes"]) for s in pre["sources"]}
        for origin,state in states.items():
            base = self.truth[origin]
            group = self.block[base]
            peers = self.by_base[base]-{origin}
            observed = set(origin_observations[origin])
            search = set().union(*(candidates[k] for k in observed)) if observed else set()
            search = {u.lower() for u in search}
            known = {u for u in search if u in by_target}
            foreign = {u for u in known if base not in by_target[u]}
            if not peers:
                availability = "noOtherOriginInCorpus"
            elif all(self.admitted[o]>cut for o in peers):
                availability = "otherOriginNotAdmitted"
            else:
                availability = "otherOriginInSilver"
            has_peer_ref=any(bound_refs[p] for p in peers if p in before)
            if availability=="otherOriginInSilver":
                availability="otherOriginWithReference" if has_peer_ref else "otherOriginInSilverWithoutReference"
            if not observed:
                recovery = "noOwnEvaluation"
            elif not pure[base]:
                recovery = "onlyImpureReference" if base in impure else "noTrueReference"
            else:
                recovery = "pureCandidateRetrieved" if search & pure[base] else "pureCandidateNotRetrieved"
            blocks = {self.block[b] for u in known for b in by_target[u]}
            source = ("unattributed" if known!=search else "shared" if len(blocks)>1 else
                      "previous" if blocks and max(blocks)<block else "current" if blocks else "none")
            cohort = "newAdmission" if admissions[origin]==cut else ("olderGroup" if group<block else "residentCurrentGroup")
            if state=="INDEFINIDA":
                reasons=sorted({decisions[k]["motivo"] if decisions[k]["motivo"] in reason_codes else "OTHER" for k in observed})
                prevented=any(row[1]=="CANDIDATO_SEM_ASSOCIACAO" for row in validity[origin])
                pending[group][(cohort,availability,recovery,source,bool(foreign),"+".join(reasons) or "none",prevented)] += 1
            if observed:
                competitors[group][(state,source,bool(foreign),availability)] += 1
            for k in observed:
                d=decisions[k]
                member_data = [(m, before[m[:2]]) for m in sorted(witness[k])]
                v = versions[k]
                deps = dict(neighborhood=scores[k], passes=passes[k], origin=before[origin],
                            groupReferences=aggregate_digest(member_data), validity=aggregate_digest(sorted(validity[origin],key=str)),
                            rank=(d.get("firstUuid"),d.get("secondUuid"),d.get("score_melhor"),d.get("score_segundo"),d.get("margem")),
                            decision=(d["status"],d.get("resolvedUuid"),d["motivo"]),
                            publication=(d.get("resultado_publicacao"),d.get("motivo_publicacao"),d.get("publishedUuid")))
                us=sorted(u.lower() for u in candidates[k])
                deps["secureEvidence"]=aggregate_digest([(u,proof_flags.get(u)) for u in us])
                deps["blockingKeys"]=aggregate_digest([(u,key_digests.get(u)) for u in us])
                deps["latestConfirmation"]=max(stamps[origin],default=None)
                for u in us:
                    blocks_for_u=target_groups.get(u,set())
                    supplier=("unattributed" if not blocks_for_u else "shared" if len(blocks_for_u)>1 else
                              "current" if block in blocks_for_u else "previous")
                    correctness=("unattributed" if u not in by_target else "otherBase" if base not in by_target[u]
                                 else "pureTrue" if len(by_target[u])==1 else "mixedTrue")
                    supplies[group][cohort,supplier,correctness]+=1
                previous=self.dependencies.get(k)
                if v["ordinal"]<cut:
                    if k in self.prior_candidates:
                        now = {u.lower() for u in candidates[k]}
                        old = self.prior_candidates[k]
                        for action,delta,provenance in (("added",now-old,target_groups),("removed",old-now,self.prior_target_groups)):
                            for u in delta:
                                suppliers = provenance.get(u,set())
                                tag = ("unattributed" if not suppliers else "shared" if len(suppliers)>1 else
                                       "current" if block in suppliers else "previous")
                                changed_candidates[group][action,tag]+=1
                    changes=tuple(sorted(key for key in deps if previous is not None and previous[key]!=deps[key]))
                    visits[group]["noPriorWitness" if previous is None else "+".join(changes) or "observedUnchanged"]+=1
                if k in old_scores and k not in after:
                    require(previous is not None and previous["neighborhood"]==scores[k], "GROUP_STABLE_EXIT")
                    cause="undetermined"
                    if d.get("motivo_publicacao")=="REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM" and d.get("publishedUuid") and d["publishedUuid"]==canon[origin]==v.get("currentUuid"):
                        representatives={ids[row[3]] for row in validity[origin] if row[3] in ids}
                        sibling=any(m!=k and decisions.get(m,{}).get("publishedUuid")==canon[origin] for m in representatives)
                        cause="originPropagationWithPublishedSibling" if sibling else "recordedOriginPropagation"
                    elif previous["decision"]==deps["decision"] and previous["publication"]!=deps["publication"]:
                        cause="sameIndividualDecisionChangedPublication"
                    changed=tuple(sorted(key for key in deps if previous[key]!=deps[key]))
                    stable_exits[(cause,"+".join(changed) or "none")]+=1
                next_deps[k]=deps
        def table(counter,fields):
            return [dict(zip(fields,k),count=n) for k,n in sorted(counter.items())]
        rows=[]
        for g,f in sorted(flow.items()):
            require(sum(pending[g].values())==f["undefined"], "GROUP_PENDING")
            rows.append(dict(group=g,flow=dict(f),pending=table(pending[g],("cohort","availability","recovery","candidateProvenance","foreignCandidate","reasons","candidatePublicationGuard")),
                             evaluatedOrigins=table(competitors[g],("state","candidateProvenance","foreignCandidate","availability")),
                             candidateIncidences=table(supplies[g],("cohort","supplierGroup","truthClass")),
                             priorEvaluationChanges=dict(visits[g]), candidateChanges=table(changed_candidates[g],("direction","supplierGroup"))))
        self.records.append(dict(cut=cut,groups=rows,stableExits=table(stable_exits,("channel","changedFields"))))
        self.states=states
        self.dependencies=next_deps
        self.prior_candidates={k:{u.lower() for u in us} for k,us in candidates.items()}
        self.prior_target_groups=target_groups
