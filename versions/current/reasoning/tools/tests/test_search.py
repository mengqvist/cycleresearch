"""Keyword search: chunking, ranking, filters, the cache, source folders and the CLI.
Run: uv run python -m unittest discover -s reasoning/tools/tests -v
"""
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import search
from test_handoff import BODY, Investigation


def node_text(nid, title, result='', extra=''):
    return (f'# {nid} — {title}\nOutcome: {"DONE" if result else "OPEN"}\nRevision: {1 if result else 0}\n'
            f'Parent: root\nDepends on: none\n{extra}\n' + BODY + (f'\n## Result\n{result}\n' if result else ''))


class SearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.root = self.repo / 'reasoning'
        (self.root / 'nodes').mkdir(parents=True)

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def labels(self, query, **kw):
        hits, _, _ = search.search(self.root, query, **kw)
        return [h.chunk.label for h in hits]

    def test_tokens_drop_common_words_and_light_endings(self):
        self.assertEqual(search.tokens('The rates were measured, and Measuring the rate'),
                         ['rate', 'measur', 'measur', 'rate'])
        self.assertEqual(search.tokens('pH 7 and N062'), ['ph', '7', 'n062'])

    def test_nodes_are_searched_by_section_and_grouped_per_node(self):
        self.write('nodes/N001.md', node_text('N001', 'Does salt change the melt', 'Salt raises the melt by 4 C.'))
        self.write('nodes/N002.md', node_text('N002', 'Map the coil baseline'))
        hits, total, _ = search.search(self.root, 'salt melt')
        self.assertEqual([h.chunk.node for h in hits], ['N001'])
        self.assertEqual(total, 2)  # the title and the Result
        self.assertEqual(hits[0].also, ['Result'] if hits[0].chunk.label == 'N001' else ['title'])
        lines = search.snippet(self.root, hits[0].chunk, 'salt melt')
        self.assertTrue(lines and 'alt' in lines[0])

    def test_findings_rank_above_nodes_saying_the_same(self):
        same = 'Rates are stable across labs.'
        self.write('nodes/N001.md', node_text('N001', 'Compare the lab rates', same))
        self.write('nodes/N002.md', f'# N002 — Rates are stable across labs\nKind: finding\nTopic: Rates\nOutcome: DONE\n'
                                    f'Revision: 1\nDepends on: N001\nChecked: N001@1\n\n## Result\n{same}\n')
        hits, _, _ = search.search(self.root, 'stable rates')
        self.assertEqual([(h.chunk.node, h.chunk.kind) for h in hits], [('N002', 'findings'), ('N001', 'nodes')])
        self.assertEqual(self.labels('stable rates', kinds={'nodes'}), ['N001 Result'])

    def test_log_notes_evidence_and_the_generated_tree(self):
        self.write('log.md', '# Log\n\n1. N001@1: salt raises the melt.\n\n- N002 created under root\n')
        self.write('map.md', '# Map\n\n## Current picture\nSalt matters.\n\n## Tree\n<!-- tree:begin (generated) -->\n'
                             'N001 RESOLVED Does salt change the melt\n<!-- tree:end -->\n')
        self.write('evidence/run.txt', '\n'.join(f'row {i}' for i in range(70)) + '\nsalt 4.0\n')
        self.assertEqual(sorted(self.labels('salt')), ['log 1', 'map: Current picture', 'reasoning/evidence/run.txt'])
        hits, _, _ = search.search(self.root, 'salt', kinds={'evidence'})
        self.assertEqual((hits[0].chunk.first, hits[0].chunk.last), (61, 71))
        self.assertEqual(self.labels('generated'), [])  # the Tree block is not searched

    def test_overlapping_windows_of_a_file_show_once(self):
        self.write('evidence/a.txt', '\n'.join(['cobalt'] * 50))
        hits, total, _ = search.search(self.root, 'cobalt')
        self.assertEqual((len(hits), total), (1, 2))  # windows 1-30 and 21-50 overlap, so one is shown

    def test_phrases_must_appear_and_common_words_alone_are_refused(self):
        self.write('nodes/N001.md', node_text('N001', 'Long helices fray at the ends'))
        self.write('nodes/N002.md', node_text('N002', 'The ends of long chains'))
        self.assertEqual(self.labels('"long helices" ends'), ['N001'])
        with self.assertRaisesRegex(ValueError, 'common word'):
            search.search(self.root, 'the of')

    def test_the_cache_follows_changes_and_deletions(self):
        p = self.write('nodes/N001.md', node_text('N001', 'Cobalt in the sample'))
        self.assertEqual(self.labels('cobalt'), ['N001'])
        self.assertTrue((self.root / search.CACHE).exists())
        p.write_text(node_text('N001', 'Nickel in the sample'))
        os.utime(p, ns=(p.stat().st_mtime_ns + 10**9,) * 2)
        self.assertEqual((self.labels('cobalt'), self.labels('nickel')), ([], ['N001']))
        p.unlink()
        self.assertEqual(self.labels('nickel'), [])
        (self.root / search.CACHE).write_bytes(b'not a pickle')
        self.write('nodes/N002.md', node_text('N002', 'Nickel again'))
        self.assertEqual(self.labels('nickel'), ['N002'])  # a damaged cache is rebuilt

    def test_source_folders_from_the_file_and_the_option(self):
        (self.repo / 'doc').mkdir()
        (self.repo / 'doc/paper.txt').write_text('The truth maintenance system records reasons.\n')
        (self.repo / 'doc/paper.pdf').write_bytes(b'%PDF truth')
        (self.repo / 'more').mkdir()
        (self.repo / 'more/notes.md').write_text('Truth again.\n')
        self.assertEqual(self.labels('truth'), [])
        self.assertEqual(self.labels('truth', extra=['more']), ['more/notes.md'])
        self.write(search.SOURCE_PATHS, '# folders of source text\ndoc\n')
        hits, _, _ = search.search(self.root, 'truth maintenance')
        self.assertEqual([(h.chunk.label, h.chunk.kind) for h in hits], [('doc/paper.txt', 'sources')])

    def test_similar_titles(self):
        titles = {'N001': 'Does salt raise the melting temperature?', 'N002': 'Map the coil baseline',
                  'N003': 'Salt and melting'}
        self.assertEqual(search.similar_titles('Does salt raise the melting point', titles), ['N001'])
        self.assertEqual(search.similar_titles('Salt melting', titles), ['N003', 'N001'])
        self.assertEqual(search.similar_titles('Coil', titles), [])


class SearchCommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.inv = Investigation(Path(tmp.name) / 'reasoning')

    def ok(self, *args):
        p = self.inv.run(*args)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p

    def test_search_reports_state_and_new_names_similar_titles(self):
        a = self.ok('new', '--title', 'Does salt raise the melting temperature', '--parent', 'root',
                    '--draft', self.inv.draft(BODY)).stdout.strip()
        p = self.ok('new', '--title', 'Does salt raise the melting point', '--parent', 'root', '--draft', self.inv.draft(BODY))
        self.assertIn(f'Similar titles already exist: {a} — Does salt raise the melting temperature', p.stderr)
        out = self.ok('search', 'salt', 'melting').stdout
        self.assertIn(f'1. {a} node r0 READY — Does salt raise the melting temperature  [title]', out)
        self.assertIn('No matches for cobalt in findings.', self.ok('search', 'cobalt', '--only', 'findings').stdout)
        p = self.inv.run('search', 'salt', '--only', 'papers')
        self.assertTrue(p.stderr.startswith('node: --only takes'), p.stderr)
        node = self.inv.root / f'nodes/{a}.md'
        node.write_text(node.read_text() + 'Edited by hand.\n')
        self.assertIn('salt', self.ok('search', 'salt').stdout)  # read-only, so outside edits only warn


if __name__ == '__main__':
    unittest.main()
