"""Full-snapshot network scores and deterministic competition ranks."""
import csv
import json

import networkx as nx

from network import build_graph

METRICS = ('degree', 'strength', 'pagerank', 'betweenness')


def analyze(users, interactions):
    users, interactions = list(users), list(interactions)
    graph = build_graph(users, interactions)
    directed = build_graph(users, interactions, directed=True)
    scores = {
        'degree': dict(graph.degree()),
        'strength': dict(graph.degree(weight='total')),
        'pagerank': nx.pagerank(directed, alpha=0.85, weight='total', tol=1e-12, max_iter=1000),
        'betweenness': nx.betweenness_centrality(graph, normalized=True, weight=None),
    }
    ranks = {}
    for metric, values in scores.items():
        ordered = sorted(graph, key=lambda n: (-round(values[n], 12), n))
        ranks[metric] = {}
        previous = None
        rank = 0
        for position, did in enumerate(ordered, 1):
            value = round(values[did], 12)
            if value != previous:
                rank = position
            ranks[metric][did] = rank
            previous = value
    return [dict(did=did, handle=graph.nodes[did]['handle'],
                 **{metric: scores[metric][did] for metric in METRICS},
                 **{f'{metric}_rank': ranks[metric][did] for metric in METRICS})
            for did in sorted(graph)]


def ranking(rows, metric, top=10):
    return sorted(rows, key=lambda row: (row[f'{metric}_rank'], row['did']))[:top]


def export(rows, snapshot):
    fields = ['did', 'handle', *METRICS, *(f'{metric}_rank' for metric in METRICS)]
    with (snapshot / 'centrality.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    metadata = json.loads((snapshot / 'posts.meta.json').read_text()) | {
        'population': 'All snapshot users plus referenced authors outside the hosted-account list.',
        'interactions': 'Replies, quotes, and likes count equally; self-interactions excluded; duplicate URI/kind records deduplicated.',
        'degree': 'Distinct neighbors in the undirected graph; raw count, not normalized.',
        'strength': 'Total interactions in both directions; each interaction contributes once per endpoint.',
        'pagerank': 'Directed performer-to-recipient edges, weighted by interaction count; alpha=0.85; uniform teleportation and dangling redistribution; scores sum to 1.',
        'betweenness': 'Undirected, unweighted shortest paths, normalized over the full population; unreachable pairs contribute zero.',
        'isolates': 'Degree, strength and betweenness are zero; PageRank includes uniform teleportation mass.',
        'ranks': 'Competition ranks (1, 1, 3); values rounded to 12 decimals for ties; DID orders tied chart rows.',
        'display': 'Compute on the entire snapshot; top selection affects only the chart.',
    }
    (snapshot / 'centrality.meta.json').write_text(json.dumps(metadata, indent=2) + '\n')
