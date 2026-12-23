"""Pure, deterministic tournament scheduling logic. No Streamlit dependency."""
from __future__ import annotations
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from itertools import combinations
import math
import pandas as pd
import networkx as nx

DEFAULT_TEAMS = ["Arsenal", "Chelsea", "Liverpool", "Manchester City", "Manchester United", "Tottenham Hotspur", "Newcastle United", "Aston Villa"]


def normalize_teams(teams):
    cleaned = [str(t).strip() for t in teams if str(t).strip()]
    if len(cleaned) < 2:
        raise ValueError("Minimal dua klub diperlukan.")
    if len(cleaned) > 20:
        raise ValueError("Maksimal 20 klub untuk menjaga visualisasi tetap nyaman.")
    if len({t.casefold() for t in cleaned}) != len(cleaned):
        raise ValueError("Nama klub harus unik.")
    return cleaned


def make_matches(teams):
    teams = normalize_teams(teams)
    return [{"match_id": f"M{i:03d}", "home_team": a, "away_team": b}
            for i, (a, b) in enumerate(combinations(teams, 2), start=1)]


def build_graph(matches):
    g = nx.Graph()
    for m in matches:
        g.add_node(m["match_id"], label=f'{m["home_team"]} vs {m["away_team"]}')
    by_team = defaultdict(list)
    for m in matches:
        by_team[m["home_team"]].append(m["match_id"])
        by_team[m["away_team"]].append(m["match_id"])
    for team, ids in by_team.items():
        for a, b in combinations(ids, 2):
            g.add_edge(a, b, shared_team=team)
    return g


def greedy_coloring(graph):
    order = sorted(graph.nodes, key=lambda n: (-graph.degree[n], n))
    colors, steps = {}, []
    for i, node in enumerate(order, 1):
        colored_neighbors = {n: colors[n] for n in sorted(graph.neighbors(node)) if n in colors}
        blocked = set(colored_neighbors.values())
        color = next(c for c in range(1, len(graph.nodes) + 2) if c not in blocked)
        colors[node] = color
        steps.append({"step": i, "match_id": node, "degree": graph.degree[node],
                      "blocked_colors": ", ".join(map(str, sorted(blocked))) or "-",
                      "chosen_color": color,
                      "reason": "Slot terkecil yang tidak digunakan pertandingan bertetangga yang telah diwarnai."})
    return colors, steps


def generate_slots(start_date, weekdays, start_hour, duration_minutes, break_minutes, slots_per_day, max_days=60):
    if not weekdays:
        raise ValueError("Pilih minimal satu hari aktif.")
    if not 0 <= start_hour <= 23 or duration_minutes < 1 or break_minutes < 0 or slots_per_day < 1:
        raise ValueError("Konfigurasi waktu tidak valid.")
    if start_hour * 60 + slots_per_day * duration_minutes + (slots_per_day - 1) * break_minutes > 24 * 60:
        raise ValueError("Jumlah slot melampaui akhir hari. Kurangi slot per hari atau durasi.")
    slots = []
    for d in range(max_days):
        day = start_date + timedelta(days=d)
        if day.weekday() not in weekdays:
            continue
        for i in range(slots_per_day):
            start = datetime.combine(day, time(hour=start_hour)) + timedelta(minutes=i * (duration_minutes + break_minutes))
            end = start + timedelta(minutes=duration_minutes)
            slots.append({"slot_id": len(slots) + 1, "date": day.isoformat(),
                          "start_time": start.strftime("%H:%M"), "end_time": end.strftime("%H:%M")})
    return slots


def allocate(matches, colors, slots, field_count):
    if field_count < 1:
        raise ValueError("Minimal satu lapangan.")
    groups = defaultdict(list)
    for m in matches:
        groups[colors[m["match_id"]]].append(m)
    batches = []
    for color in sorted(groups):
        group = sorted(groups[color], key=lambda m: m["match_id"])
        for offset in range(0, len(group), field_count):
            batches.append((color, group[offset:offset + field_count]))
    if len(batches) > len(slots):
        raise ValueError(f"Slot tidak cukup: perlu {len(batches)} slot, tersedia {len(slots)}. Tambah hari/slot atau lapangan.")
    rows = []
    for idx, (color, group) in enumerate(batches):
        slot = slots[idx]
        for field, m in enumerate(group, 1):
            rows.append({**m, "color": color, **slot, "field": f"Lapangan {field}"})
    return sorted(rows, key=lambda x: (x["slot_id"], x["field"], x["match_id"]))


def validate(matches, graph, colors, schedule, field_count):
    issues = []
    ids = [m["match_id"] for m in matches]
    assigned = [r["match_id"] for r in schedule]
    if Counter(ids) != Counter(assigned):
        issues.append("Setiap pertandingan harus terjadwal tepat sekali.")
    for u, v in graph.edges:
        if colors.get(u) == colors.get(v):
            issues.append(f"Konflik pewarnaan: {u} dan {v}.")
            break
    by_slot = defaultdict(list)
    for row in schedule:
        by_slot[row["slot_id"]].append(row)
    for sid, rows in by_slot.items():
        teams = [t for r in rows for t in (r["home_team"], r["away_team"])]
        if len(teams) != len(set(teams)):
            issues.append(f"Klub bermain lebih dari sekali pada slot {sid}.")
        fields = [r["field"] for r in rows]
        if len(fields) != len(set(fields)) or len(rows) > field_count:
            issues.append(f"Kapasitas lapangan terlampaui pada slot {sid}.")
        if len({(r["date"], r["start_time"]) for r in rows}) != 1:
            issues.append(f"Waktu tidak konsisten pada slot {sid}.")
    return issues


def generate(teams, start_date, weekdays, start_hour=9, duration_minutes=120, break_minutes=30, slots_per_day=2, field_count=4):
    matches = make_matches(teams)
    graph = build_graph(matches)
    colors, steps = greedy_coloring(graph)
    slots = generate_slots(start_date, weekdays, start_hour, duration_minutes, break_minutes, slots_per_day)
    schedule = allocate(matches, colors, slots, field_count)
    issues = validate(matches, graph, colors, schedule, field_count)
    return {"teams": normalize_teams(teams), "matches": matches, "graph": graph,
            "colors": colors, "steps": steps, "schedule": schedule, "issues": issues,
            "color_count": max(colors.values()), "slot_count": len({r['slot_id'] for r in schedule}),
            "field_count": field_count}
