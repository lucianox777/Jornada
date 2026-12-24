"""Evaluator only. Aggregate reports only. Synthetic replay data use the separate #2124 writer."""
from collections import Counter, defaultdict
from math import floor, isfinite
from incremental_p5_measure import require
from scale_fusions import band, unique

CHOICES = ("noPerson", "noMother", "noTf", "vetoDate", "priorByN")
LEVELS = ("Missing", "ExactFull", "ExactFirstLast", "ReversedFirstLast", "HighFull",
          "HighFirstLast", "ExactLast", "ExactFirst", "Other")
FREQUENCIES = ("LT_1E4", "LT_1E3", "LT_1E2", "GE_1E2", "UNPUBLISHED", "MISSING", "INACTIVE")
DATES = ("EXACT", "DAY_MONTH_SWAP", "CENTURY_SHIFT", "ONE_DIGIT_ERROR", "TWO_DIGIT_ERROR",
         "PARTIAL_COMPONENT_AGREEMENT", "OTHER_DISAGREEMENT")


def check(condition):
    require(condition, "DECISION1931_COVERAGE")


def bucket(value):
    check(type(value) in (float, int) and isfinite(value))
    return 0 if not value else (1 if value > 0 else -1)*min(128, 1+floor(abs(value)*2))


def strata(pair, n, gap, frequencies):
    first, last = frequencies
    check(first in FREQUENCIES and last in FREQUENCIES)
    result = dict(first=first, surname=last, n="0" if not n else "1" if n == 1 else
                  "2-4" if n < 5 else "5-9" if n < 10 else "10-19" if n < 20 else "20-37" if n < 38 else "38+",
                  margin="NA" if gap is None else "LOW" if gap < .5 else "MID" if gap < 1 else "HIGH")
    if not pair:
        return result | dict(region="NA")
    check(pair["Person"] in LEVELS and pair["Mother"] in LEVELS and
          type(pair["Mask"]) is int and -1 <= pair["Mask"] <= 7)
    result.update(person=pair["Person"], mother=pair["Mother"], mask=pair["Mask"],
                  birth="MISSING" if pair["Mask"] == -1 else pair["Birth"] if pair["Birth"] in DATES else "COMPONENTS",
                  region=band(pair["Scores"][0]["LogOdds"]), dateTerm=bucket(sum(pair["Dates"])),
                  joint=bucket(pair["Joint"]), personTf=bucket(pair["PersonTf"]), motherTf=bucket(pair["MotherTf"]),
                  prior=bucket(pair["Prior"]))
    return result


def add(hist, fields):
    for key, value in fields.items():
        hist[key][str(value)] += 1


def classify(source, targets, link):
    if link is None:
        return "withTrue" if any(source in s for s in targets.values()) else "withoutTrue"
    check(link in targets and targets[link])
    return "true" if targets[link] == {source} else "false"


def veto(record):
    return (record["Mask"] == 7 and record["Mother"] == "ExactFull" and
            record["Person"] in ("ExactLast", "Other"))


def summarize(rows, observations, mapping, census, events, *, g4=False):
    seen = set()
    changes = {x:Counter(falseAvoided=0, trueLost=0, newFalse=0, newTrue=0,
                         winnerSwitch=0, linkSwitch=0, winnerAdded=0, winnerRemoved=0) for x in CHOICES}
    hist = defaultdict(lambda: defaultdict(Counter))
    totals = Counter()
    for row in rows:
        oid = row["Id"]
        people, records, links, decisions = (row[k] for k in ("People","Records","Links","Decisions"))
        n = len(people)
        check(oid not in seen and n == len(set(people)) and len(links) == len(decisions) == 6)
        seen.add(oid)
        source = observations[oid]
        targets = {person:{mapping[i] for i in members}
                   for person,members in zip(people,row["Membership"],strict=True)}
        if census is not None:
            c = census[oid]
            check(n == c["CandidatePeople"] and len(records) == c["ScoreableRecords"] == c["ComparedRecords"])
        best = {}
        for r in records:
            owner = r["Owner"]
            check(owner in targets and len(r["Scores"]) == 6)
            if g4 and veto(r):
                totals["g4ExcludedRecords"] += 1
                continue
            if owner not in best or r["Scores"][0]["LogOdds"] > best[owner]["Scores"][0]["LogOdds"]:
                best[owner] = r
        totals["evaluations"] += 1
        totals["people"] += n
        totals["records"] += len(records)
        totals["unscored"] += n-len({r["Owner"] for r in records})
        d = decisions[0]
        winner = d["MelhorCandidatoUuid"]
        gap = d["Margem"]
        check(winner is None or winner in best)
        for r in records:
            add(hist["recordTrue" if observations[r["Id"]] == source else "recordOther"],
                strata(r,n,gap,row["Bands"]))
        for owner in people:
            add(hist["candidateTrue" if source in targets[owner] else "candidateOther"],
                strata(best.get(owner),n,gap,row["Bands"]))
        actual = classify(source,targets,links[0])
        totals[actual] += 1
        totals["linkedMixed"] += int(bool(links[0]) and len(targets[links[0]]) > 1)
        fields = strata(best.get(winner),n,gap,row["Bands"])
        add(hist[actual],fields)
        if events is not None:
            events[oid] = (links,fields)
        for j,alt in enumerate(CHOICES,1):
            counts = changes[alt]
            after = classify(source,targets,links[j])
            other = decisions[j]["MelhorCandidatoUuid"]
            counts["falseAvoided"] += actual=="false" and after!="false"
            counts["trueLost"] += actual=="true" and after!="true"
            counts["newFalse"] += after=="false" and actual!="false"
            counts["newTrue"] += after=="true" and actual!="true"
            counts["winnerSwitch"] += bool(other and winner and other!=winner)
            counts["linkSwitch"] += bool(links[0] and links[j] and links[0]!=links[j])
            counts["winnerRemoved"] += bool(winner and not other)
            counts["winnerAdded"] += bool(other and not winner)
    if census is not None:
        check(seen == set(census))
    check(sum(totals[k] for k in ("false","true","withTrue","withoutTrue")) == len(rows))
    return dict(totals=totals, strata=hist, static=changes)


def aggregate(fusion, presence, receipt, cpf, side, *, g4=False):
    observations = {r["probeId"]:fusion.oracle[r["gestor"],r["origem"]] for r in presence}
    origins = {r["id"]:fusion.oracle[r["manager"],r["source"]] for r in cpf["origins"]}
    gold = {r["ObservationId"]:r["Census"] for r in receipt["observations"]}
    anchors = {r["observation"]:r["evidence"]["assessment"]["Census"] for r in cpf["decisions"]}
    data = receipt["anatomy"]
    check(set(unique(data["SilverRows"],"Id")) == set(gold))
    events = {"CPF_FIRST":{}, "PROBABILISTIC":{}}
    result = dict(schema="DECISIONS_1931_V1",cut=fusion.cut,
                  runner=summarize(data["Rows"],observations,origins,gold,events["PROBABILISTIC"],g4=g4),
                  cpf=summarize(side["anatomy"],observations,origins,anchors,events["CPF_FIRST"],g4=g4),
                  silver=summarize(data["SilverRows"],observations,observations,None,None,g4=g4))
    # An episode can have multiple co-entrants. Count its active FP once even then.
    stock = getattr(fusion,"opening_bands",{})
    history = {}
    counts = defaultdict(Counter)
    profile = defaultdict(lambda: defaultdict(Counter))
    for episode,(label,pairs,_,_) in fusion.active.items():
        if label[0] == fusion.cut:
            initiators = [events[cause][oid] for cause,oid in fusion.openers[episode] if cause in events]
            for links,_ in initiators:
                check(links[0] == episode[0])
            history[episode] = initiators
        else:
            history[episode] = stock[episode]
        rows = history[episode]
        category = label[2] if rows else "OTHER"
        totals = counts[category]
        totals["episodes"] += 1
        totals["fp"] += len(pairs)
        for _,fields in rows:
            add(profile[category],fields)
        if rows:
            for j,key in enumerate(CHOICES,1):
                if all(links[j]!=episode[0] for links,_ in rows):
                    totals[key+"DisplacedEpisodes"] += 1
                    totals[key+"ExposedFP"] += len(pairs)
    fusion.opening_bands = history
    check(sum(x["fp"] for x in counts.values()) == fusion.total)
    return result | dict(activeExposure=counts, openingStrata=profile)
