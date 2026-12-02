import math
import unittest

from centrality import analyze, ranking
from network import build_graph


def users(*names):
    return [{'did': name, 'handle': name} for name in names]


def event(source, target, index, kind='like'):
    return {'uri': f'at://{source}/event/{index}', 'source': source, 'target': target, 'kind': kind}


class CentralityTests(unittest.TestCase):
    def test_known_star_scores_direction_and_ties(self):
        events = [event('a', 'b', i) for i in range(3)] + [event('a', 'c', 3)]
        rows = analyze(users('a', 'b', 'c', 'd'), events)
        result = {r['did']: r for r in rows}
        self.assertEqual([result[n]['degree'] for n in 'abcd'], [2, 1, 1, 0])
        self.assertEqual([result[n]['strength'] for n in 'abcd'], [4, 3, 1, 0])
        self.assertAlmostEqual(result['a']['betweenness'], 1 / 3)
        self.assertEqual(result['d']['betweenness'], 0)
        self.assertGreater(result['b']['pagerank'], result['c']['pagerank'])
        self.assertGreater(result['c']['pagerank'], result['a']['pagerank'])
        self.assertGreater(result['d']['pagerank'], 0)
        self.assertAlmostEqual(sum(r['pagerank'] for r in rows), 1)
        self.assertEqual([result[n]['degree_rank'] for n in 'abcd'], [1, 2, 2, 4])
        self.assertEqual([r['did'] for r in ranking(rows, 'degree', 3)], ['a', 'b', 'c'])

    def test_duplicates_and_self_interactions_do_not_change_scores(self):
        events = [event('a', 'b', 0, 'reply'), event('b', 'a', 1, 'quote')]
        baseline = analyze(users('a', 'b'), events)
        extra = events + events + [event('a', 'a', 2), event('b', 'a', 3, 'repost')]
        self.assertEqual(analyze(users('a', 'b'), extra), baseline)
        directed = build_graph(users('a', 'b'), events, directed=True)
        self.assertEqual(directed['a']['b']['reply'], 1)
        self.assertEqual(directed['b']['a']['quote'], 1)
        self.assertEqual(directed.number_of_edges(), 2)

    def test_disconnected_and_edgeless_populations(self):
        rows = analyze(users('a', 'b', 'c', 'd', 'e'), [event('a', 'b', 0), event('c', 'd', 1)])
        self.assertTrue(all(r['betweenness'] == 0 for r in rows))
        self.assertTrue(all(math.isfinite(r['pagerank']) for r in rows))
        empty = analyze(users('a', 'b'), [])
        self.assertEqual([r['pagerank'] for r in empty], [0.5, 0.5])
        self.assertEqual([r['strength'] for r in empty], [0, 0])
        self.assertEqual(analyze([], []), [])

    def test_reversing_interactions_reverses_attention(self):
        forward = {r['did']: r for r in analyze(users('a', 'b'), [event('a', 'b', 0)])}
        reverse = {r['did']: r for r in analyze(users('a', 'b'), [event('b', 'a', 0)])}
        self.assertGreater(forward['b']['pagerank'], forward['a']['pagerank'])
        self.assertGreater(reverse['a']['pagerank'], reverse['b']['pagerank'])
        for metric in ['degree', 'strength', 'betweenness']:
            self.assertEqual(forward['a'][metric], reverse['a'][metric])


if __name__ == '__main__':
    unittest.main()
