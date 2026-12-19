"""Regression checks for node records, computed state and standing, and the generated map.
Run: uv run python -m unittest discover -s reasoning/tools/tests -v
"""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tree

TOOL = Path(tree.__file__)


def node(nid='N001', outcome='OPEN', revision=None, parent='root', depends='none', result='', extra=''):
    """A node file. extra holds further header lines, such as 'Checked: N002@1'."""
    if revision is None:
        revision = 1 if result else 0
    head = f'# {nid} — A bounded question\nOutcome: {outcome}\nRevision: {revision}\nParent: {parent}\nDepends on: {depends}\n'
    return head + (extra.strip() + '\n' if extra.strip() else '') + f'''
## Task and local context
Determine whether the recorded evidence supports the claim.

## Done when
A supported answer or an explicit inconclusive result is recorded.

## Next operation
Check the source and report what it establishes.

## Required context
None.

## Result
{result}
'''


def done(nid, checked='', result='Value.', **kw):
    return node(nid, outcome=kw.pop('outcome', 'DONE'), result=result,
                extra=(f'Checked: {checked}\n' if checked else '') + kw.pop('extra', ''), **kw)


class TreeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'nodes').mkdir()

    def parse(self, text, nid='N001'):
        p = self.root / 'nodes' / f'{nid}.md'
        p.write_text(text)
        lint = tree.Lint()
        return tree.parse_node(p, lint), lint

    def check(self, specs, cycle=10, claims=None):
        lint = tree.Lint()
        nodes = {}
        for nid, text in specs.items():
            p = self.root / 'nodes' / f'{nid}.md'
            p.write_text(text)
            nodes[nid] = tree.parse_node(p, lint)
        tree.check(nodes, lint, cycle, claims)
        return nodes, lint

    def states(self, specs, claims=None):
        nodes, lint = self.check(specs, claims=claims)
        self.assertEqual(lint.errors, 0, lint.items)
        views = tree.compute(nodes, claims, self.root)
        return {k: v.state for k, v in views.items()}, views

    def cli(self, *args):
        return subprocess.run([sys.executable, TOOL, '--root', self.root, *args], capture_output=True, text=True)

    # ------------------------------------------------------------ records

    def test_each_header_is_unique_and_required(self):
        _, lint = self.parse(node().replace('Outcome: OPEN', 'Outcome: OPEN\nOutcome: DONE'))
        self.assertTrue(any('duplicate' in m for _, _, m in lint.items))
        for header in tree.REQUIRED_HEADERS:
            with self.subTest(header=header):
                text = '\n'.join(l for l in node().splitlines() if not l.startswith(header + ':'))
                _, lint = self.parse(text)
                self.assertTrue(any(f"missing '{header}:'" in m for _, _, m in lint.items))

    def test_title_must_agree_with_filename(self):
        _, lint = self.parse(node('N002'))
        self.assertTrue(any('title must identify' in m for _, _, m in lint.items))

    def test_status_headers_and_pins_from_older_versions_are_errors(self):
        _, lint = self.parse(node().replace('Outcome: OPEN', 'Status: READY'))
        self.assertTrue(any('unrecognised header' in m for _, _, m in lint.items))
        _, lint = self.parse(node(depends='N002@1'))
        self.assertTrue(any('revisions are recorded in Checked' in m for _, _, m in lint.items))

    def test_open_nodes_need_a_handoff_and_finished_ones_a_result(self):
        _, lint = self.parse(node().replace('## Next operation\nCheck the source and report what it establishes.\n', ''))
        self.assertTrue(any("'## Next operation'" in m for _, _, m in lint.items))
        n, lint = self.parse(done('N001').split('## Done when')[0] + '## Result\nAn answer.\n')
        self.assertEqual(lint.errors, 0, lint.items)  # a finished node needs no next operation
        _, lint = self.parse(node(outcome='DONE'))
        self.assertTrue(any("'## Result'" in m for _, _, m in lint.items))

    def test_empty_result_scaffolding_is_not_a_result(self):
        _, lint = self.parse(node(outcome='DONE', revision=1, result='Finding:\nBasis:\nCould be wrong if:'))
        self.assertTrue(any("'## Result'" in m for _, _, m in lint.items))

    def test_revision_zero_means_no_result(self):
        _, lint = self.parse(node(revision=0, result='Something.'))
        self.assertTrue(any('revision 0' in m for _, _, m in lint.items))
        _, lint = self.parse(node(revision=2))
        self.assertTrue(any('has no Result' in m for _, _, m in lint.items))
        n, lint = self.parse(node(result='Provisional.'))  # an open node may hold a provisional result
        self.assertEqual((n.revision, lint.errors), (1, 0))

    def test_fenced_examples_do_not_create_sections(self):
        text = node(result='```\n## Next operation\n```\nReal answer.')
        n, lint = self.parse(text)
        self.assertEqual(lint.errors, 0, lint.items)
        self.assertIn('Real answer.', n.sections['result'])

    def test_render_node_round_trips(self):
        text = done('N002', checked='N001@3', parent='N001', depends='N001',
                    extra='Evidence: evidence/out.txt (0123456789ab)\nCycles: 4, 7')
        n, lint = self.parse(text, 'N002')
        self.assertEqual(lint.errors, 0, lint.items)
        again = tree.render_node(n, tree.body_of(text))
        self.assertEqual(tree.parse_text('N002', again, tree.Lint()), tree.parse_text('N002', text, tree.Lint()))

    # ------------------------------------------------------------ computed state

    def test_open_node_waits_only_for_results_it_needs(self):
        s, v = self.states({'N001': node(), 'N002': node('N002', depends='N001')})
        self.assertEqual(s['N002'], 'WAITING')
        self.assertEqual(v['N002'].blockers, ['N001'])
        s, v = self.states({'N001': node(result='Provisional.'), 'N002': node('N002', depends='N001')})
        self.assertEqual(s['N002'], 'READY')  # a provisional result is noted, not waited on
        self.assertIn('provisional', v['N002'].reasons[0])

    def test_finished_node_is_resolved_only_on_current_checks(self):
        base = {'N001': done('N001')}
        s, _ = self.states({**base, 'N002': done('N002', depends='N001', checked='N001@1')})
        self.assertEqual(s['N002'], 'RESOLVED')
        s, v = self.states({'N001': done('N001', revision=2), 'N002': done('N002', depends='N001', checked='N001@1')})
        self.assertEqual(s['N002'], 'NEEDS_REVIEW')
        self.assertIn('N001 is now r2; checked r1', v['N002'].reasons)

    def test_held_comes_before_review_and_lifts_by_early_cutoff(self):
        # N003 rests on N002, which rests on N001; N001 has moved to r2.
        specs = {'N001': done('N001', revision=2), 'N002': done('N002', depends='N001', checked='N001@1'),
                 'N003': done('N003', depends='N002', checked='N002@1')}
        s, v = self.states(specs)
        self.assertEqual((s['N002'], s['N003']), ('NEEDS_REVIEW', 'HELD'))
        self.assertEqual(v['N003'].blockers, ['N002'])
        specs['N002'] = done('N002', depends='N001', checked='N001@2')  # reviewed, revision kept
        s, _ = self.states(specs)
        self.assertEqual((s['N002'], s['N003']), ('RESOLVED', 'RESOLVED'))

    def test_diamond_is_reviewed_once_after_its_inner_premise_settles(self):
        specs = {'N001': done('N001', revision=2), 'N002': done('N002', depends='N001', checked='N001@1'),
                 'N003': done('N003', depends='N001, N002', checked='N001@1, N002@1')}
        s, _ = self.states(specs)
        self.assertEqual(s['N003'], 'HELD')  # not reviewed against a new N001 beside an old N002
        specs['N002'] = done('N002', depends='N001', checked='N001@2', revision=2, result='Changed.')
        s, v = self.states(specs)
        self.assertEqual(s['N003'], 'NEEDS_REVIEW')
        self.assertEqual(len(v['N003'].reasons), 2)

    def test_children_are_premises_except_challenges_and_conflicts(self):
        specs = {'N001': done('N001', checked='N002@1'), 'N002': done('N002', parent='N001'),
                 'N003': node('N003', parent='N001', extra='Challenges: N002')}
        s, _ = self.states(specs)
        self.assertEqual(s['N001'], 'RESOLVED')  # the open challenge child does not hold it
        specs['N004'] = node('N004', parent='N001')
        s, v = self.states(specs)
        self.assertEqual(s['N001'], 'HELD')  # a new ordinary child must be integrated
        specs['N004'] = done('N004', parent='N001')
        s, v = self.states(specs)
        self.assertEqual(s['N001'], 'NEEDS_REVIEW')
        self.assertIn('N004 is a premise this result has not checked', v['N001'].reasons)
        specs['N004'] = done('N004', parent='N001', outcome='RETIRED')
        s, _ = self.states(specs)
        self.assertEqual(s['N001'], 'RESOLVED')  # a retired child it never checked is not a premise

    def test_retired_or_moved_checked_child_sends_the_parent_to_review(self):
        specs = {'N001': done('N001', checked='N002@1'), 'N002': done('N002', parent='N001', outcome='RETIRED')}
        s, v = self.states(specs)
        self.assertEqual(s['N001'], 'NEEDS_REVIEW')
        self.assertIn('N002 was checked but is no longer a premise', v['N001'].reasons)

    def test_upheld_challenge_defeats_only_the_revision_it_examined(self):
        specs = {'N001': done('N001'), 'N002': done('N002', depends='N001', checked='N001@1'),
                 'N003': done('N003', checked='N001@1', extra='Challenges: N001\nVerdict: UPHELD')}
        s, v = self.states(specs)
        self.assertEqual((s['N001'], s['N002']), ('NEEDS_REVIEW', 'HELD'))
        self.assertEqual(v['N001'].defeated_by, ['N003'])
        specs['N001'] = done('N001', revision=2, result='Corrected.')
        s, _ = self.states(specs)
        self.assertEqual((s['N001'], s['N002']), ('RESOLVED', 'NEEDS_REVIEW'))

    def test_an_unsettled_upheld_challenge_holds_its_target(self):
        specs = {'N001': done('N001'), 'N004': done('N004', revision=2),
                 'N003': done('N003', depends='N004', checked='N001@1, N004@1', extra='Challenges: N001\nVerdict: UPHELD')}
        s, v = self.states(specs)
        self.assertEqual((s['N003'], s['N001']), ('NEEDS_REVIEW', 'HELD'))
        self.assertIn('N003 finds r1 wrong but is NEEDS_REVIEW', v['N001'].reasons)

    def test_a_defeated_challenge_holds_its_target_until_reworked(self):
        specs = {'N001': done('N001'),
                 'N002': done('N002', checked='N001@1', extra='Challenges: N001\nVerdict: UPHELD'),
                 'N003': done('N003', checked='N002@1', extra='Challenges: N002\nVerdict: UPHELD')}
        s, _ = self.states(specs)
        self.assertEqual((s['N002'], s['N001']), ('NEEDS_REVIEW', 'HELD'))
        specs['N002'] = done('N002', checked='N001@1', revision=2, result='On reflection it stands.',
                             extra='Challenges: N001\nVerdict: REJECTED')
        s, v = self.states(specs)
        self.assertEqual((s['N002'], s['N001']), ('RESOLVED', 'RESOLVED'))
        self.assertEqual(v['N001'].withstood, ['N002'])

    def test_open_challenge_changes_nothing(self):
        s, _ = self.states({'N001': done('N001'), 'N002': node('N002', extra='Challenges: N001')})
        self.assertEqual(s['N001'], 'RESOLVED')

    def test_unresolved_conflict_contests_its_parties_and_what_rests_on_them(self):
        specs = {'N001': done('N001'), 'N002': done('N002'), 'N003': done('N003', depends='N002', checked='N002@1'),
                 'N004': node('N004', outcome='BLOCKED', extra='Conflicts: N001, N002'), 'N005': done('N005')}
        s, v = self.states(specs)
        self.assertEqual(s['N003'], 'RESOLVED')  # workflow is unaffected
        self.assertEqual(v['N003'].contested, ['N004'])
        self.assertEqual(v['N005'].standing, 'established')
        specs['N004'] = done('N004', checked='N001@1, N002@1', extra='Conflicts: N001, N002\nVerdict: N002')
        s, v = self.states(specs)
        self.assertEqual((s['N001'], s['N002'], s['N003']), ('RESOLVED', 'NEEDS_REVIEW', 'HELD'))
        self.assertEqual(v['N003'].contested, [])
        specs['N004'] = done('N004', checked='N001@1, N002@1', extra='Conflicts: N001, N002\nVerdict: RECONCILED')
        s, _ = self.states(specs)
        self.assertEqual(s['N002'], 'RESOLVED')

    def test_assumptions_make_everything_resting_on_them_conditional(self):
        specs = {'N001': done('N001', outcome='ASSUMED'), 'N002': done('N002', parent='N003'),
                 'N003': done('N003', depends='N001', checked='N001@1, N002@1')}
        s, v = self.states(specs)
        self.assertEqual(s['N003'], 'RESOLVED')
        self.assertEqual(v['N003'].conditional, ['N001'])
        self.assertEqual(v['N003'].standing, 'conditional on N001')
        self.assertEqual(v['N002'].standing, 'established')

    def test_evidence_changes_send_the_finding_to_review(self):
        (self.root / 'evidence').mkdir()
        f = self.root / 'evidence/out.txt'
        f.write_text('1\n')
        specs = {'N001': done('N001', extra=f'Evidence: evidence/out.txt ({tree.file_hash(f)})')}
        self.assertEqual(self.states(specs)[0]['N001'], 'RESOLVED')
        f.write_text('2\n')
        s, v = self.states(specs)
        self.assertEqual((s['N001'], v['N001'].reasons), ('NEEDS_REVIEW', ['evidence evidence/out.txt has changed']))
        f.unlink()
        self.assertIn('missing', self.states(specs)[1]['N001'].reasons[0])

    def test_a_claim_shows_on_its_node_but_never_holds_consumers(self):
        claims = {'N001': {'owner': 'x', 'cycle': 1, 'generation': 'g'}}
        s, v = self.states({'N001': done('N001'), 'N002': done('N002', depends='N001', checked='N001@1')}, claims)
        self.assertEqual((s['N001'], s['N002']), ('IN_FLIGHT', 'RESOLVED'))
        self.assertTrue(v['N001'].settled)

    def test_evidence_links_are_files_under_evidence(self):
        n, _ = self.parse(done('N001', result='See [out](../evidence/a.txt), [n](N002.md#result) and '
                                              '[web](https://example.org/x) and [b](<../evidence/b c.csv>).'))
        self.assertEqual(tree.evidence_links(n, self.root), ['evidence/a.txt'])

    # ------------------------------------------------------------ lint

    def test_circular_support_includes_challenges(self):
        for specs in ({'N001': done('N001', depends='N002', checked='N002@1'), 'N002': done('N002', depends='N001', checked='N001@1')},
                      {'N001': done('N001'), 'N002': node('N002', depends='N001', extra='Challenges: N001')},
                      {'N001': done('N001', checked='N002@1', extra='Challenges: N002\nVerdict: UPHELD'),
                       'N002': done('N002', checked='N001@1', extra='Challenges: N001\nVerdict: UPHELD')}):
            with self.subTest(specs=sorted(specs)):
                nodes, lint = self.check(specs)
                self.assertTrue(any('circular support' in m for _, _, m in lint.items), lint.items)
                tree.compute(nodes, None, self.root)  # terminates
                self.assertIn('N002', '\n'.join(tree.render_tree(nodes, tree.compute(nodes, None, self.root))))

    def test_parent_cycles_are_errors_and_render_without_crashing(self):
        nodes, lint = self.check({'N001': node(parent='N002'), 'N002': node('N002', parent='N001')})
        self.assertTrue(any('parent cycle' in m for _, _, m in lint.items))
        self.assertIn('unrooted', '\n'.join(tree.render_tree(nodes, tree.compute(nodes, None, self.root))))

    def test_verdicts_belong_to_finished_challenges_and_conflicts(self):
        cases = [(done('N002', checked='N001@1', extra='Challenges: N001'), 'needs a verdict'),
                 (done('N002', checked='N001@1', extra='Challenges: N001\nVerdict: MAYBE'), 'UPHELD or REJECTED'),
                 (node('N002', extra='Challenges: N001\nVerdict: UPHELD'), 'only a challenge or conflict finished DONE'),
                 (done('N002', extra='Verdict: UPHELD'), 'only a challenge or conflict has a verdict'),
                 (done('N002', extra='Conflicts: N001, N003\nVerdict: N009'), 'RECONCILED or the parties'),
                 (done('N002', outcome='ASSUMED', checked='N001@1', extra='Challenges: N001'), 'not ASSUMED'),
                 (node('N002', extra='Conflicts: N001'), 'at least two')]
        for text, message in cases:
            with self.subTest(message=message):
                _, lint = self.check({'N001': done('N001'), 'N003': done('N003'), 'N002': text})
                self.assertTrue(any(message in m for _, _, m in lint.items), lint.items)

    def test_missing_targets_and_future_checks_are_errors(self):
        _, lint = self.check({'N001': done('N001', depends='N009', checked='N009@1'),
                              'N002': done('N002', depends='N001', checked='N001@4'),
                              'N003': node('N003', extra='Challenges: N004'), 'N004': node('N004')})
        messages = ' | '.join(m for _, _, m in lint.items)
        for expected in ('depends on N009, which does not exist', 'N001 is only at revision 1',
                         'examines N004, which has no result'):
            self.assertIn(expected, messages)

    def test_old_claims_warn(self):
        _, lint = self.check({'N001': node()}, cycle=20, claims={'N001': {'owner': 'x', 'cycle': 3, 'generation': 'g'}})
        self.assertTrue(any('--reclaim g' in m for _, _, m in lint.items))

    # ------------------------------------------------------------ synthesis

    def test_synthesis_tracks_top_level_results_and_the_question(self):
        (self.root / 'question.md').write_text('Q1')
        nodes, _ = self.check({'N001': done('N001', outcome='ASSUMED'), 'N002': done('N002')})
        views = tree.compute(nodes, None, self.root)
        self.assertIsNone(tree.synthesis_view(nodes, views, self.root))
        head = ('<!-- synthesis (written by node synthesize; do not edit this line): premises N001@1, N002@1; '
                f'question {tree.question_hash(self.root)} -->\n\nAnswer.\n')
        (self.root / 'synthesis.md').write_text(head)
        v = tree.synthesis_view(nodes, views, self.root)
        self.assertEqual((v.state, v.standing), ('RESOLVED', 'conditional on N001'))
        (self.root / 'question.md').write_text('Q2')
        self.assertEqual(tree.synthesis_view(nodes, views, self.root).reasons, ['question.md has changed'])

    # ------------------------------------------------------------ generated files

    def test_bootstrap_reuses_tree_heading_and_regeneration_is_idempotent(self):
        self.parse(node())
        p = self.root / 'map.md'
        p.write_text('# Map\n\n## Tree\n\n## Budget\n0 of 500 cycles used\n')
        first = self.cli()
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        generated = p.read_text()
        self.assertEqual(generated.count('## Tree'), 1)
        self.assertEqual(generated.count(tree.BEGIN), 1)
        self.assertIn('Synthesis: not written.', generated)
        self.assertIn('- **READY**: N001', generated)
        self.assertEqual(self.cli().returncode, 0)
        self.assertEqual(p.read_text(), generated)

    def test_ambiguous_markers_are_errors_and_leave_outputs_untouched(self):
        self.parse(node())
        graph = self.root / 'graph.md'
        graph.write_text('Keep prior graph.\n')
        for content in [tree.BEGIN, tree.END, tree.END + '\n' + tree.BEGIN,
                        tree.BEGIN + tree.BEGIN + tree.END, '## Tree\n\n## Tree\n']:
            with self.subTest(content=content):
                p = self.root / 'map.md'
                p.write_text(content)
                for args in [(), ('--check',)]:
                    result = self.cli(*args)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertEqual(p.read_text(), content)
                    self.assertEqual(graph.read_text(), 'Keep prior graph.\n')

    def test_invalid_node_does_not_overwrite_generated_files(self):
        self.parse(node().replace('Outcome: OPEN', 'Outcome: OPEN\nOutcome: DONE'))
        p = self.root / 'map.md'
        p.write_text('Keep manual map.\n')
        result = self.cli()
        self.assertEqual(result.returncode, 1)
        self.assertIn('generated files unchanged', result.stdout)
        self.assertEqual(p.read_text(), 'Keep manual map.\n')

    def test_check_only_never_writes(self):
        self.parse(node())
        self.assertEqual(self.cli('--check').returncode, 0)
        self.assertFalse((self.root / 'map.md').exists())
        self.assertFalse((self.root / 'graph.md').exists())


if __name__ == '__main__':
    unittest.main()
