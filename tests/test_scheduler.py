from datetime import date
import pytest
from scheduler import DEFAULT_TEAMS, make_matches, build_graph, greedy_coloring, generate, normalize_teams

def test_round_robin():
    m=make_matches(DEFAULT_TEAMS)
    assert len(m)==28
    assert len({tuple(sorted((x['home_team'],x['away_team']))) for x in m})==28
    for t in DEFAULT_TEAMS:
        assert sum(t in (x['home_team'],x['away_team']) for x in m)==7

def test_graph_conflict():
    m=make_matches(['A','B','C','D']);g=build_graph(m)
    ids={frozenset((x['home_team'],x['away_team'])):x['match_id'] for x in m}
    assert g.has_edge(ids[frozenset(('A','B'))],ids[frozenset(('A','C'))])
    assert not g.has_edge(ids[frozenset(('A','B'))],ids[frozenset(('C','D'))])

def test_coloring_deterministic_valid():
    g=build_graph(make_matches(DEFAULT_TEAMS))
    colors,steps=greedy_coloring(g)
    assert colors==greedy_coloring(g)[0]
    assert len(steps)==28
    assert all(colors[a]!=colors[b] for a,b in g.edges)

def test_full_schedule():
    r=generate(DEFAULT_TEAMS,date(2026,12,23),set(range(7)))
    assert not r['issues']
    assert len(r['schedule'])==28
    assert r['slot_count']>=r['color_count']
    assert len({x['match_id'] for x in r['schedule']})==28

def test_capacity_split():
    r=generate(DEFAULT_TEAMS,date(2026,12,23),set(range(7)),field_count=1)
    assert not r['issues']
    assert r['slot_count']==28

def test_bad_inputs():
    with pytest.raises(ValueError): normalize_teams(['A','a'])
    with pytest.raises(ValueError): generate(DEFAULT_TEAMS,date.today(),set())
    with pytest.raises(ValueError): generate(DEFAULT_TEAMS,date.today(),{0},start_hour=23,slots_per_day=3)
