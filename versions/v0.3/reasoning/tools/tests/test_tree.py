"""Regression checks for node structure and permissive research handoffs.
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


def node(nid='N001', status='READY', revision=1, parent='root', depends='none', result=''):
    return f'''# {nid} — A bounded question
Status: {status}
Revision: {revision}
Parent: {parent}
Depends on: {depends}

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

    def check(self, specs, cycle=10):
        lint = tree.Lint()
        nodes = {}
        for nid, text in specs.items():
            p = self.root / 'nodes' / f'{nid}.md'
            p.write_text(text)
            nodes[nid] = tree.parse_node(p, lint)
        tree.check(nodes, lint, cycle)
        return nodes, lint

    def cli(self, *args):
        return subprocess.run([sys.executable, str(TOOL), '--root', str(self.root), *args],
                              text=True, capture_output=True)

    def test_each_header_is_unique(self):
        for key, value in [('Status', 'RESOLVED'), ('Revision', '2'), ('Parent', 'N002'),
                           ('Depends on', 'N002@1'), ('Cycles', '1'), ('Lease', 'cycle 1')]:
            with self.subTest(key=key):
                text = node().replace('\n## Task', f'\n{key}: {value}\n{key}: {value}\n\n## Task')
                _, lint = self.parse(text)
                self.assertTrue(any('duplicate' in message and key in message for _, _, message in lint.items))
        parsed, _ = self.parse(node().replace('Status: READY', 'Status: READY\nStatus: RESOLVED'))
        self.assertEqual(parsed.status, 'READY')  # no silent last-value-wins

    def test_each_required_header_is_required(self):
        for key in tree.REQUIRED_HEADERS:
            with self.subTest(key=key):
                text = '\n'.join(line for line in node().splitlines() if not line.startswith(key + ':'))
                _, lint = self.parse(text)
                self.assertTrue(any(f"missing '{key}:'" in message for _, _, message in lint.items))

    def test_optional_headers_and_unfinished_result_can_be_absent(self):
        parsed, lint = self.parse(node().split('## Result')[0])
        self.assertEqual(lint.items, [])
        self.assertEqual(parsed.cycles, [])
        self.assertIsNone(parsed.lease)

    def test_title_must_agree_with_filename(self):
        for text in [node().replace('# N001', '# N002'), node().split('\n', 1)[1]]:
            with self.subTest(text=text[:40]):
                _, lint = self.parse(text)
                self.assertTrue(any('title must identify' in message for _, _, message in lint.items))

    def test_invalid_revisions_and_duplicate_dependencies(self):
        for text in [node(revision=0), node(depends='N002@0'),
                     node(depends='N002@1, N002@2'), node(depends='N002@1, N002@1')]:
            with self.subTest(text=text[:100]):
                _, lint = self.parse(text)
                self.assertGreater(lint.errors, 0)

    def test_linked_references_remain_supported(self):
        parsed, lint = self.parse(node(parent='[N002](N002.md)', depends='[N003](N003.md)@2'))
        self.assertEqual(lint.items, [])
        self.assertEqual(parsed.parent, 'N002')
        self.assertEqual(parsed.depends, [('N003', 2)])

    def test_ready_requires_handoff_sections(self):
        for section in ['Task and local context', 'Done when', 'Next operation', 'Required context']:
            with self.subTest(section=section):
                text = node().replace('## ' + section, '## Different heading')
                _, lint = self.parse(text)
                self.assertTrue(any(section in message for _, _, message in lint.items))

    def test_resolved_requires_result_but_not_a_future_operation(self):
        text = '# N001 — A conclusion\nStatus: RESOLVED\nRevision: 1\nParent: root\nDepends on: none\n\n## Task and local context\nCompare sources.\n'
        _, lint = self.parse(text)
        self.assertTrue(any('Result' in message for _, _, message in lint.items))
        _, lint = self.parse(text + '\n## Result\nThe evidence is inconclusive because the sources disagree.\n')
        self.assertEqual(lint.items, [])

    def test_result_does_not_require_fixed_labels_or_certainty(self):
        for result in ['Inconclusive: no observation distinguishes the explanations.',
                       'The conjecture failed on input 4.', 'Finding: No effect observed.\nBasis: repeated measurements.']:
            with self.subTest(result=result):
                _, lint = self.parse(node(status='RESOLVED', result=result))
                self.assertEqual(lint.items, [])

    def test_empty_result_scaffolding_is_not_a_completed_result(self):
        for result in ['', '<!-- record result here -->', 'No finding yet.',
                       'Finding:\nBasis:\nScope and limitations:\nCould be wrong if:\nConsequence for the investigation:']:
            with self.subTest(result=result):
                _, lint = self.parse(node(status='RESOLVED', result=result))
                self.assertTrue(any('Result' in message for _, _, message in lint.items))

    def test_fenced_examples_do_not_create_sections(self):
        for fence in ['```', '~~~~']:
            with self.subTest(fence=fence):
                text = node(result='Provisional observation.') + f'\n{fence}markdown\n## Result\nexample\n{fence}\n'
                _, lint = self.parse(text)
                self.assertEqual(lint.items, [])
        _, lint = self.parse(node() + '\n## Next operation\nConflicting instruction.\n')
        self.assertTrue(any('duplicate' in message for _, _, message in lint.items))

    def test_optional_sections_and_case_variations_are_allowed(self):
        text = node().replace('## Next operation', '## NEXT OPERATION ###')
        text += '\n## Alternative representation\nA free-form sketch.\n'
        _, lint = self.parse(text)
        self.assertEqual(lint.items, [])

    def test_stale_ready_warns_but_resolved_fails(self):
        for status, errors in [('READY', False), ('RESOLVED', True), ('NEEDS_REVIEW', False)]:
            with self.subTest(status=status):
                nodes, lint = self.check({
                    'N001': node(status='RESOLVED', revision=2, result='Measured value.'),
                    'N002': node('N002', status=status, depends='N001@1', result='Derived value.'),
                })
                self.assertEqual(lint.errors > 0, errors)
                self.assertTrue(any('pin' in message for _, _, message in lint.items))
                if status == 'READY':
                    self.assertIn('check premises:', tree.render_block(nodes, lint, 10))

    def test_transitive_stale_pin_reaches_resolved_consumer(self):
        _, lint = self.check({
            'N001': node(status='RESOLVED', revision=2, result='Measured value.'),
            'N002': node('N002', status='NEEDS_REVIEW', depends='N001@1', result='Old value.'),
            'N003': node('N003', status='RESOLVED', depends='N002@1', result='Derived value.'),
        })
        self.assertTrue(any(level == 'ERROR' and 'N003 → N002 → N001' in message
                            for level, _, message in lint.items))

    def test_review_warning_reaches_ready_consumer(self):
        _, lint = self.check({
            'N001': node(status='NEEDS_REVIEW'),
            'N002': node('N002', depends='N001@1'),
            'N003': node('N003', depends='N002@1'),
        })
        self.assertEqual(lint.errors, 0)
        self.assertTrue(any('N003 → N002 → N001' in message for _, _, message in lint.items))

    def test_blocked_premise_warns_without_declaring_its_result_invalid(self):
        for result in ['', 'Partial finding supported; awaiting a separate measurement.']:
            with self.subTest(result=result):
                nodes, lint = self.check({
                    'N001': node(status='BLOCKED', result=result),
                    'N002': node('N002', depends='N001@1'),
                })
                self.assertEqual(lint.errors, 0)
                self.assertTrue(any('BLOCKED' in message for _, _, message in lint.items))
                self.assertIn('check premises:', tree.render_block(nodes, lint, 10))

    def test_missing_nodes_and_future_pins_are_errors(self):
        for deps in ['N003@1', 'N001@2']:
            with self.subTest(deps=deps):
                _, lint = self.check({'N001': node(status='RESOLVED', result='Value.'),
                                      'N002': node('N002', depends=deps)})
                self.assertGreater(lint.errors, 0)
        _, lint = self.check({'N001': node(parent='N999')})
        self.assertGreater(lint.errors, 0)

    def test_resolved_parent_warns_about_children_it_has_not_integrated(self):
        _, lint = self.check({
            'N001': node('N001', status='RESOLVED', depends='N002@1', result='Integrated.'),
            'N002': node('N002', status='RESOLVED', parent='N001', result='Declared child.'),
            'N003': node('N003', status='RESOLVED', parent='N001', result='Forgotten child.'),
            'N004': node('N004', status='RESOLVED', parent='N001', depends='N001@1', result='Audit of N001.'),
            'N005': node('N005', status='RETIRED', parent='N001'),
            'N006': node('N006', parent='N001'),
        })
        messages = [m for level, nid, m in lint.items if nid == 'N001']
        self.assertEqual(lint.errors, 0)  # warnings: older trees stay usable
        self.assertTrue(any('child N003 is RESOLVED and not a declared premise' in m for m in messages))
        self.assertTrue(any('child N004 uses N001' in m and '--parent root' in m for m in messages))
        self.assertTrue(any('unfinished children: N006' in m for m in messages))
        self.assertFalse(any('N002' in m or 'N005' in m for m in messages))
        self.assertEqual(sum('N006' in m for m in messages), 1)  # reported once

    def test_cycles_remain_errors_and_render_without_crashing(self):
        for kind in ['parent', 'depends']:
            with self.subTest(kind=kind):
                specs = {'N001': node(**{kind: 'N002' + ('@1' if kind == 'depends' else '')}),
                         'N002': node('N002', **{kind: 'N001' + ('@1' if kind == 'depends' else '')})}
                nodes, lint = self.check(specs)
                self.assertTrue(any('cycle:' in message for _, _, message in lint.items))
                text = '\n'.join(tree.render_tree(nodes))
                self.assertIn('N001', text)
                self.assertIn('N002', text)

    def test_lease_validation_and_inflight_snapshot_latitude(self):
        for lease in ['', 'Lease: cycle 11\n', 'Lease: tomorrow 3\n']:
            with self.subTest(lease=lease):
                text = node(status='IN_FLIGHT').replace('\n## Task', '\n' + lease + '\n## Task')
                _, lint = self.check({'N001': text})
                self.assertGreater(lint.errors, 0)
        text = node('N002', status='IN_FLIGHT', depends='N001@1').replace('\n## Task', '\nLease: cycle 1\n\n## Task')
        _, lint = self.check({'N001': node(status='RESOLVED', revision=2, result='Value.'), 'N002': text})
        self.assertEqual(lint.errors, 0)
        self.assertTrue(any('cycles old' in message for _, _, message in lint.items))

    def test_rechecking_does_not_duplicate_children(self):
        nodes, _ = self.check({'N001': node(), 'N002': node('N002', parent='N001')})
        tree.check(nodes, tree.Lint(), 10)
        self.assertEqual(nodes['N001'].children, ['N002'])

    def test_bootstrap_reuses_tree_heading_and_regeneration_is_idempotent(self):
        self.parse(node())
        p = self.root / 'map.md'
        p.write_text('# Map\n\n## Tree\n\n## Budget\n0 of 500 cycles used\n')
        first = self.cli()
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        generated = p.read_text()
        self.assertEqual(generated.count('## Tree'), 1)
        self.assertEqual(generated.count(tree.BEGIN), 1)
        self.assertIn('## Budget\n0 of 500 cycles used', generated)
        self.assertEqual(self.cli().returncode, 0)
        self.assertEqual(p.read_text(), generated)

    def test_ambiguous_markers_are_errors_and_leave_outputs_untouched(self):
        self.parse(node())
        graph = self.root / 'graph.md'
        graph.write_text('Keep prior graph.\n')
        for content in [tree.BEGIN, tree.END, tree.END + '\n' + tree.BEGIN,
                        tree.BEGIN + tree.BEGIN + tree.END,
                        '## Tree\n\n## Tree\n']:
            with self.subTest(content=content):
                p = self.root / 'map.md'
                p.write_text(content)
                for args in [(), ('--check',)]:
                    result = self.cli(*args)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertEqual(p.read_text(), content)
                    self.assertEqual(graph.read_text(), 'Keep prior graph.\n')

    def test_invalid_node_does_not_overwrite_generated_files(self):
        self.parse(node().replace('Status: READY', 'Status: READY\nStatus: BLOCKED'))
        p = self.root / 'map.md'
        p.write_text('Keep manual map.\n')
        graph = self.root / 'graph.md'
        graph.write_text('Keep prior graph.\n')
        result = self.cli()
        self.assertEqual(result.returncode, 1)
        self.assertIn('generated files unchanged', result.stdout)
        self.assertEqual(p.read_text(), 'Keep manual map.\n')
        self.assertEqual(graph.read_text(), 'Keep prior graph.\n')

    def test_check_only_never_writes(self):
        self.parse(node())
        self.assertEqual(self.cli('--check').returncode, 0)
        self.assertFalse((self.root / 'map.md').exists())
        self.assertFalse((self.root / 'graph.md').exists())


if __name__ == '__main__':
    unittest.main()
