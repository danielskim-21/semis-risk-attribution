import sqlite3

import pytest

from src.attribution import contributions, summary


@pytest.fixture
def con():
    c = sqlite3.connect(":memory:")
    c.executescript("""
    CREATE TABLE holdings (fund TEXT, period TEXT, as_of TEXT, name TEXT, cusip TEXT, ticker TEXT, value_usd REAL, weight_pct REAL);
    CREATE TABLE labels (ticker TEXT, period TEXT, label TEXT, level INTEGER, source TEXT, note TEXT);
    INSERT INTO holdings VALUES ('Select Semiconductors Portfolio','t1','d1','A','',"A",0,8),('Select Semiconductors Portfolio','t2','d2','A','',"A",0,9),
                                ('Select Semiconductors Portfolio','t1','d1','B','',"B",0,4),('Select Semiconductors Portfolio','t2','d2','B','',"B",0,5),
                                ('Select Semiconductors Portfolio','t2','d2','C','',"C",0,3);
    INSERT INTO labels VALUES ('A','t1','O',1,'reference',''),('A','t2','O',1,'reference',''),('B','t1','X',0,'reference',''),('B','t2','O',1,'reference',''),
                              ('C','t1','O',1,'reference',''),('C','t2','O',1,'reference','');
    """)
    return c


def test_effects_sum_to_total_change(con):
    s = summary(contributions(con))
    assert s["E1"] == 8 and s["E2"] == 17
    for k in ("a", "b", "shapley"):
        w = s["weight_shapley" if k == "shapley" else f"weight_{k}"]
        d = s["disc_shapley" if k == "shapley" else f"disc_{k}"]
        assert w + d == pytest.approx(s["dE"])


def test_disclosure_effect_only_from_label_changes(con):
    rows = {r["ticker"]: r for r in contributions(con)}
    assert rows["A"]["disc_eff_a"] == 0 and rows["B"]["disc_eff_a"] == 5


def test_strict_level_excludes_qualitative(con):
    s = summary(contributions(con, min_level=2))
    assert s["E1"] == 0 and s["E2"] == 0
