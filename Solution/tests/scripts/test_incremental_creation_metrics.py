import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
sys.path.insert(0,str(Path(__file__).resolve().parent/"fixtures"))
from incremental_threshold_stock import StockHistory
from threshold_creation_metrics_d0f0d879 import HistoricalCreationMetrics


class HistoricalHistory(HistoricalCreationMetrics, StockHistory):
    pass


def panel(history_type, bases):
    rng = random.Random(31709)
    history = history_type([])
    for base in range(bases):
        group = 1+base%2
        history.groups[base] = group
        for member in range(3):
            origin = ("DEV", str(base), str(member))
            history.oracle[origin] = base
            first = rng.randint(1,16)
            history.origin_reference_before[origin] = (first,bool(rng.getrandbits(1)))
            if rng.randrange(4):
                history.first_publication[origin] = rng.randint(1,16)
            if rng.randrange(3):
                history.events[origin] = dict(origin=origin,base=base,cut=rng.randint(1,16),
                    target=str(base),immediate=bool(rng.getrandbits(1)),lower=bool(rng.getrandbits(1)))
    return history


class CreationMetricsEquivalenceTests(unittest.TestCase):
    def test_all_horizons_groups_and_fields_match_frozen_reference(self):
        before, after = panel(HistoricalHistory,40), panel(StockHistory,40)
        for horizon in range(1,17):
            for group in (None,1,2):
                with self.subTest(horizon=horizon,group=group):
                    self.assertEqual(before.creation_metrics(horizon,group),after.creation_metrics(horizon,group))
        self.assertEqual([dict(cut=h,metrics=before.creation_metrics(h)) for h in range(1,17)],
                         after.creation_metrics_by_cut(16))

    def test_own_publication_is_excluded_and_upper_horizon_is_inclusive(self):
        history = panel(StockHistory,0)
        own, other = ("DEV","a"), ("DEV","b")
        history.oracle = {own:"X",other:"X"}
        history.groups = {"X":1}
        history.events = {own:dict(origin=own,base="X",cut=2,target="x",immediate=False,lower=True)}
        history.first_publication = {own:4,other:5}
        self.assertEqual(history.creation_metrics(4)["lowerCreations"]["retrospectiveCounterpartPublications"],0)
        self.assertEqual(history.creation_metrics(5)["lowerCreations"]["retrospectiveCounterpartPublications"],1)
        history.first_publication[other] = 2
        self.assertEqual(history.creation_metrics(5)["lowerCreations"]["retrospectiveCounterpartPublications"],0)
