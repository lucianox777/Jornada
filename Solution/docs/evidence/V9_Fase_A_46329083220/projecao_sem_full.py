"""Projeção de cenários, somente aritmética sobre agregados publicados (29/11)."""
from dataclasses import dataclass
import json
import math


@dataclass(frozen=True)
class Measurement:
    population: int
    own: int
    foreign_passes: tuple
    scores: int
    batches: int
    full_seconds: float
    rss_bytes: int | None
    gold_read_seconds: float | None = None
    gold_scoring_seconds: float | None = None

    @property
    def incidence_count(self):
        # Nos quatro recibos, a união entre bases coincide com a soma inclusiva.
        return self.own + sum(self.foreign_passes)


# Ordem dos passes: FIRST_BIRTH_YEAR, LAST_M_PHON, PHON_M_LAST.
# 355: run 46295559049. 85229684: runs 46329083220 (4k) e 46301008353 (10k).
measurements = {
    355: (
        Measurement(4000, 569, (452, 13, 0), 1820, 85199, 52.9475121, 679297024),
        Measurement(10000, 1212, (2250, 92, 14), 5951, 194035, 159.9199646, 719683584, 46.379, 0.417),
    ),
    85229684: (
        Measurement(4000, 515, (326, 11, 2), 1340, 82787, 39.3444079, 926294016),
        Measurement(10000, 1399, (2545, 58, 4), 7174, 200203, 90.4597355, None, 26.256, 0.378),
    ),
}


def project(four, ten, population, method):
    scale = population / ten.population
    passes = []
    for n4, n10 in zip(four.foreign_passes, ten.foreign_passes):
        exponent = 2
        if method == "inclinação" and n4:
            exponent = math.log(n10 / n4) / math.log(ten.population / four.population)
        passes.append(n10 * scale ** exponent)
    incidences = ten.own * scale + sum(passes)
    scores = incidences * ten.scores / ten.incidence_count
    rest = ten.full_seconds - ten.gold_read_seconds - ten.gold_scoring_seconds
    seconds = (rest * scale + ten.gold_read_seconds * incidences / ten.incidence_count
               + ten.gold_scoring_seconds * scores / ten.scores)
    rss_anchor = ten.rss_bytes or four.rss_bytes * ten.population / four.population
    # Hipótese de sensibilidade: bytes residentes por escore acima da parcela linear.
    nonlinear_scores = max(0, scores - ten.scores * scale)
    memory = [(rss_anchor * scale + b * nonlinear_scores) / 2**30 for b in (128, 512)]
    return dict(population=population, method=method, foreignPasses=passes, incidences=incidences,
                scores=scores, batches=ten.batches * scale, hours=seconds / 3600, rssGiB=memory)


if __name__ == "__main__":
    for seed, (four, ten) in measurements.items():
        for method in ("densidade", "inclinação"):
            anchor = project(four, ten, ten.population, method)
            assert anchor["scores"] == ten.scores and anchor["incidences"] == ten.incidence_count
            assert math.isclose(anchor["hours"] * 3600, ten.full_seconds)
            for population in (100000, 11450000):
                print(json.dumps(dict(seed=seed, **project(four, ten, population, method)), ensure_ascii=False))
