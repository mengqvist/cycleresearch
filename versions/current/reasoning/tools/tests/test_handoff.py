"""Exercise the shipped commands in separate processes sharing one directory."""
import concurrent.futures
import json
import os
from pathlib import Path
import random
import re
import signal
import subprocess
import sys
import tempfile
import unittest

from test_tree import TOOL
import tree

CLI = TOOL.with_name('node')
BODY = ('## Task and local context\nCheck one claim.\n\n## Done when\nThe claim is settled.\n\n'
        '## Next operation\nRead the source.\n\n## Required context\nNone.\n')


class Investigation:
    """A scratch investigation driven through the real command line."""

    def __init__(self, root):
        self.root = Path(root)
        (self.root / 'nodes').mkdir(parents=True, exist_ok=True)
        (self.root / 'question.md').write_text('The root question.\n')
        (self.root / 'map.md').write_text('# Map\n\n## Tree\n\n## Budget\n0 of 500 cycles used; last structural review: cycle 0\n')
        self.drafts = self.root.parent / (self.root.name + '-drafts')
        self.drafts.mkdir(exist_ok=True)
        self.count = 0

    def run(self, *args):
        return subprocess.run([CLI, '--root', self.root, *map(str, args)], capture_output=True, text=True)

    def draft(self, text):
        self.count += 1
        p = self.drafts / f'd{self.count}.md'
        p.write_text(text)
        return p

    def nodes(self):
        lint = tree.Lint()
        return {p.stem: tree.parse_node(p, lint) for p in sorted((self.root / 'nodes').glob('N*.md'))}

    def views(self, claims=True):
        return tree.compute(self.nodes(), tree.load_claims(self.root) if claims else None, self.root)

    def state(self, nid):
        return self.views()[nid].state

    def text(self, nid):
        return (self.root / f'nodes/{nid}.md').read_text()


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.inv = Investigation(Path(tmp.name) / 'reasoning')
        self.root = self.inv.root

    def ok(self, *args):
        p = self.inv.run(*args)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout.strip()

    def refused(self, *args):
        p = self.inv.run(*args)
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertTrue(p.stderr.startswith('node: '), p.stderr)
        return p.stderr

    def new(self, parent='root', *args, body=BODY, title='A question'):
        return self.ok('new', '--title', title, '--parent', parent, '--draft', self.inv.draft(body), *args).split()[0]

    def claim(self, nid, *args):
        return self.ok('claim', nid, '--owner', 'tester', *args)

    def finish(self, nid, token, result='A result.', *args):
        return self.ok('finish', nid, '--claim', token, '--draft', self.inv.draft(result), *args)

    def work(self, nid, result='A result.', *args, reopen=False):
        return self.finish(nid, self.claim(nid, *(['--reopen'] if reopen else [])), result, *args)

    def review(self, nid, reason='Checked; the result stands.', *args):
        return self.ok('finish', nid, '--claim', self.claim(nid), '--review', reason, *args)

    def states(self, *ids):
        views = self.inv.views()
        return tuple(views[i].state for i in ids)

    # ------------------------------------------------------------ creating nodes

    def test_new_writes_the_header_and_issues_unique_ids(self):
        archive = self.root / '.handoff/history'
        archive.mkdir(parents=True)
        (archive / 'N009@1.md').write_text('# N009 — Removed node\n')
        self.assertEqual(self.new(), 'N010')
        self.assertTrue(self.inv.text('N010').startswith(
            '# N010 — A question\nOutcome: OPEN\nRevision: 0\nParent: root\nDepends on: none\n\n## Task'))
        draft = self.inv.draft(BODY)

        def create(_):
            return self.inv.run('new', '--title', 'Parallel', '--parent', 'root', '--draft', draft)
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            results = list(pool.map(create, range(6)))
        self.assertTrue(all(r.returncode == 0 for r in results), [r.stderr for r in results])
        self.assertEqual(sorted(r.stdout.strip() for r in results), [f'N{i:03d}' for i in range(11, 17)])

    def test_new_refuses_bad_requests_without_using_an_id(self):
        self.new()
        self.assertIn('body only', self.refused('new', '--title', 'x', '--parent', 'root', '--draft', self.inv.draft('# N002 — x\n')))
        self.assertIn('does not exist', self.refused('new', '--title', 'x', '--parent', 'N009', '--draft', self.inv.draft(BODY)))
        self.assertIn('Done when', self.refused('new', '--title', 'x', '--parent', 'root',
                                                '--draft', self.inv.draft('## Task and local context\nOnly this.\n')))
        self.assertIn('no result to examine', self.refused('new', '--title', 'x', '--parent', 'root', '--challenges', 'N001',
                                                           '--draft', self.inv.draft(BODY)))
        self.assertIn('at least two', self.refused('new', '--title', 'x', '--parent', 'root', '--conflicts', 'N001',
                                                   '--draft', self.inv.draft(BODY)))
        self.assertEqual(self.new(), 'N002')

    def test_new_with_a_result_starts_at_revision_one_and_can_claim(self):
        nid = self.new(body=BODY + '\n## Result\nA provisional answer.\n')
        self.assertIn('Revision: 1', self.inv.text(nid))
        nid, token = self.ok('new', '--title', 'Mine', '--parent', 'root', '--draft', self.inv.draft(BODY),
                             '--claim', 'claude-abc').split()
        self.assertEqual(self.inv.state(nid), 'IN_FLIGHT')
        self.assertIn('claimed', self.refused('set', nid, '--outcome', 'RETIRED', '--reason', 'x'))
        self.assertIn(f'{nid}@1 DONE (cycle 1)', self.finish(nid, token))

    def test_a_fresh_investigation_starts_at_n001(self):
        self.assertEqual(self.new(), 'N001')

    # ------------------------------------------------------------ decompose and integrate

    def test_parent_waits_for_what_it_needs_then_integrates_its_children(self):
        p = self.new()
        a, b = self.new(p), self.new(p)
        token = self.claim(p)
        self.finish(p, token, BODY, '--outcome', 'OPEN', '--depends', f'{a}, {b}', '--summary', 'Split into two.')
        self.assertEqual(self.inv.state(p), 'WAITING')
        self.work(a)
        self.assertEqual(self.inv.state(p), 'WAITING')
        self.assertIn('N001 READY', self.work(b))
        self.assertIn(f'{p}@1 DONE', self.work(p, 'Both hold, so the answer is yes.'))
        self.assertIn(f'Checked: {a}@1, {b}@1', self.inv.text(p))
        self.assertEqual(self.states(p, a, b), ('RESOLVED',) * 3)
        log = (self.root / 'log.md').read_text()
        self.assertIn('1. N001@0: Split into two.', log)
        self.assertIn('3. N003@1: A result. → N001 READY', log)

    def test_a_parent_cannot_finish_on_unsettled_children(self):
        p = self.new()
        c = self.new(p)
        token = self.claim(p)
        message = self.refused('finish', p, '--claim', token, '--draft', self.inv.draft('Answer.'))
        self.assertIn(f'child {c} is OPEN', message)
        self.assertIn('Finish it OPEN', message)
        self.finish(p, token, 'Provisional answer.', '--outcome', 'OPEN')  # keep the provisional result
        self.assertEqual(self.states(p), ('READY',))
        self.work(c)
        self.work(p, 'Answer.')
        self.assertEqual(self.states(p), ('RESOLVED',))

    def test_a_new_child_under_a_finished_parent_holds_it_and_says_so(self):
        p = self.new()
        self.work(p, 'Answer.')
        draft = self.inv.draft(BODY)
        out = self.inv.run('new', '--title', 'More', '--parent', p, '--draft', draft)
        self.assertIn('put the node beside it', out.stderr)
        self.assertIn('N002 created → N001 HELD', out.stderr)
        self.assertEqual(self.states(p), ('HELD',))
        self.work('N002')
        self.assertEqual(self.states(p), ('NEEDS_REVIEW',))
        self.assertIn('not checked', self.inv.views()[p].reasons[0])

    # ------------------------------------------------------------ change and early cutoff

    def test_revision_holds_consumers_and_a_review_releases_them(self):
        p = self.new()
        a = self.new(p)
        self.work(a)
        self.work(p, 'Integrated.')
        x = self.new('root', '--depends', p)
        self.work(x, 'Built on P.')
        self.assertIn('N002@2 DONE (cycle 4) → N001 NEEDS_REVIEW, N003 HELD', self.work(a, 'Revised.', reopen=True))
        self.assertTrue((self.root / '.handoff/history/N002@1.md').exists())
        self.assertIn('nothing here can be done until those settle', self.refused('claim', x, '--owner', 't'))
        self.assertIn('N001@1 reviewed (cycle 5) → N003 RESOLVED', self.review(p, 'The revision does not change it'))
        text = self.inv.text(p)
        self.assertIn('Revision: 1', text)
        self.assertIn('## Review (cycle 5)\nN002 r1 → r2. The revision does not change it', text)
        self.assertEqual(self.states(p, x), ('RESOLVED', 'RESOLVED'))

    def test_review_is_refused_for_unfinished_nodes_and_on_unsettled_premises(self):
        a = self.new()
        token = self.claim(a)
        self.assertIn('no finished result', self.refused('finish', a, '--claim', token, '--review', 'fine'))
        self.ok('release', a, '--claim', token, '--reason', 'Wrong command.')
        self.work(a)
        x = self.new('root', '--depends', a)
        self.work(x)
        self.work(a, 'Not settled after all.', '--outcome', 'OPEN', reopen=True)
        self.assertEqual(self.states(x), ('HELD',))
        message = self.refused('finish', x, '--claim', self.claim(x, '--reopen'), '--review', 'fine')
        self.assertIn('premise N001 is OPEN', message)

    def test_editorial_and_material_finishes(self):
        a = self.new()
        self.work(a, 'Answer.')
        self.work(a, 'Answer, reworded.', '--editorial', reopen=True)
        self.assertIn('Revision: 1', self.inv.text(a))
        self.work(a, 'Answer, reworded.', '--material', reopen=True)
        self.assertIn('Revision: 2', self.inv.text(a))
        self.assertIn('drops the result', self.refused('finish', a, '--claim', self.claim(a, '--reopen'),
                                                        '--draft', self.inv.draft(BODY)))

    def test_checked_means_seen(self):
        p = self.new()
        c = self.new(p)
        token = self.claim(p)
        self.work(c)  # resolved by someone else during the parent's claim
        message = self.refused('finish', p, '--claim', token, '--draft', self.inv.draft('Answer.'))
        self.assertIn(f'{c} changed from r0 to r1 during your claim', message)
        self.assertIn('Snapshot refreshed: N002 r0 → r1', self.ok('refresh', p, '--claim', token))
        self.finish(p, token, 'Answer.')
        self.assertEqual(self.inv.state(p), 'RESOLVED')

    def test_a_child_cannot_use_its_parents_result(self):
        p = self.new()
        self.work(p)
        message = self.refused('new', '--title', 'Audit', '--parent', p, '--depends', p, '--draft', self.inv.draft(BODY))
        self.assertIn('goes beside the parent', message)
        self.new('root', '--depends', p)  # beside it is fine

    def test_a_premise_declared_at_finish_is_checked_at_its_current_revision(self):
        a = self.new()
        self.work(a)
        x = self.new()
        self.finish(x, self.claim(x), 'Uses A.', '--depends', a)
        self.assertIn('Checked: N001@1', self.inv.text(x))

    def test_retired_checked_child_sends_parent_to_review_and_the_review_drops_it(self):
        p = self.new()
        a, b = self.new(p), self.new(p)
        self.work(a), self.work(b), self.work(p, 'Both.')
        out = self.ok('set', b, '--outcome', 'RETIRED', '--reason', 'Out of scope.')
        self.assertIn('N001 NEEDS_REVIEW', out)
        self.review(p, 'A alone carries it')
        self.assertIn('Checked: N002@1\n', self.inv.text(p))
        self.assertEqual(self.inv.state(p), 'RESOLVED')

    # ------------------------------------------------------------ challenges

    def test_upheld_challenge_defeats_until_the_result_is_revised(self):
        h = self.new()
        self.work(h, 'H holds.')
        x = self.new('root', '--depends', h)
        self.work(x)
        self.assertIn('circular support', self.refused('new', '--title', 'c', '--parent', 'root', '--challenges', h,
                                                       '--depends', h, '--draft', self.inv.draft(BODY)))
        c = self.new('root', '--challenges', h)
        token = self.claim(c)
        self.assertIn('needs --verdict', self.refused('finish', c, '--claim', token, '--draft', self.inv.draft('H fails.')))
        self.assertIn('N001 NEEDS_REVIEW, N002 HELD', self.finish(c, token, 'H fails on case 3.', '--verdict', 'upheld'))
        token = self.claim(h)
        self.assertIn('cannot overrule', self.refused('finish', h, '--claim', token, '--review', 'I disagree'))
        self.assertIn('stays defeated', self.refused('finish', h, '--claim', token, '--draft', self.inv.draft('H holds.')))
        self.assertIn('N001@2 DONE', self.finish(h, token, 'H holds except case 3.'))
        self.assertEqual(self.states(h, x), ('RESOLVED', 'NEEDS_REVIEW'))
        self.assertIn('answered by r2', (self.root / 'map.md').read_text())

    def test_rejected_challenge_is_scrutiny_on_record(self):
        h = self.new()
        self.work(h)
        c = self.new('root', '--challenges', h)
        self.work(c, 'The objection fails.', '--verdict', 'REJECTED')
        self.assertEqual(self.inv.state(h), 'RESOLVED')
        self.assertIn('Withstood: N002', self.ok('show', h))

    def test_a_challenge_to_a_challenge(self):
        h = self.new()
        self.work(h)
        c = self.new('root', '--challenges', h)
        self.work(c, 'H fails.', '--verdict', 'UPHELD')
        d = self.new('root', '--challenges', c)
        self.assertIn('N001 HELD, N002 NEEDS_REVIEW', self.work(d, 'The objection misreads H.', '--verdict', 'UPHELD'))
        self.work(c, 'On reflection, H stands.', '--verdict', 'REJECTED')
        self.assertEqual(self.states(h, c), ('RESOLVED', 'RESOLVED'))

    # ------------------------------------------------------------ conflicts

    def test_conflict_contests_until_settled_and_can_find_a_party_wrong(self):
        a, b = self.new(), self.new()
        self.work(a, 'A says 4.'), self.work(b, 'B says 5.')
        x = self.new('root', '--depends', b)
        self.work(x)
        k = self.new('root', '--conflicts', f'{a}, {b}', '--outcome', 'BLOCKED',
                     body=BODY.replace('Read the source.', 'Rerun when the new data arrives.'))
        self.assertEqual(self.states(a, b, x, k), ('RESOLVED', 'RESOLVED', 'RESOLVED', 'BLOCKED'))
        found = self.ok('related', x, '--foundations')
        self.assertIn('Standing: contested by N004', found)
        self.assertIn('N002 — A question (RESOLVED, r1) [contested by N004]', found)
        self.assertIn('Unresolved conflicts**: N004 over N001, N002 (BLOCKED)', (self.root / 'map.md').read_text())
        self.ok('set', k, '--outcome', 'OPEN', '--reason', 'The data arrived.')
        token = self.claim(k)
        self.assertIn('RECONCILED or some of its parties', self.refused('finish', k, '--claim', token, '--draft',
                                                                         self.inv.draft('x'), '--verdict', 'N003'))
        self.assertIn('N002 NEEDS_REVIEW, N003 HELD', self.finish(k, token, 'The new data favour A.', '--verdict', b))
        self.assertEqual(self.inv.views()[x].contested, [])

    # ------------------------------------------------------------ assumptions, evidence, synthesis

    def test_assumptions_and_the_synthesis(self):
        h = self.new()
        self.work(h, 'Assume the sample is representative.', '--outcome', 'ASSUMED')
        x = self.new()
        self.assertIn('not settled', self.refused('synthesize', '--draft', self.inv.draft('Answer.')))
        self.assertIn('PROVISIONAL', self.ok('synthesize', '--draft', self.inv.draft('Answer.'), '--provisional'))
        self.finish(x, self.claim(x), 'Uses H.', '--depends', h)
        self.assertIn('Synthesis: NEEDS_REVIEW (N002 is now r1; synthesis covered r0)', (self.root / 'map.md').read_text())
        out = self.ok('synthesize', '--draft', self.inv.draft('The answer, conditional on N001.'))
        self.assertEqual(out, 'synthesis.md written: RESOLVED; standing: conditional on N001')
        self.assertIn('Synthesis: RESOLVED. Standing: conditional on N001.', (self.root / 'map.md').read_text())
        (self.root / 'question.md').write_text('A sharper question.\n')
        self.assertEqual(tree.synthesis_view(self.inv.nodes(), self.inv.views(), self.root).reasons,
                         ['question.md has changed'])
        self.work(x, 'Uses H, revised.', reopen=True)
        self.assertIn('Synthesis: NEEDS_REVIEW (question.md has changed; N002 is now r2',
                      (self.root / 'map.md').read_text())

    def test_evidence_is_hashed_and_tracked(self):
        a = self.new()
        token = self.claim(a)
        result = 'See [the run](../evidence/run.txt).'
        self.assertIn('evidence/run.txt, which does not exist', self.refused('finish', a, '--claim', token,
                                                                             '--draft', self.inv.draft(result)))
        (self.root / 'evidence').mkdir()
        (self.root / 'evidence/run.txt').write_text('42\n')
        self.finish(a, token, result)
        self.assertIn('Evidence: evidence/run.txt (', self.inv.text(a))
        (self.root / 'evidence/run.txt').write_text('43\n')
        self.assertEqual(self.inv.views()[a].reasons, ['evidence evidence/run.txt has changed'])
        self.review(a, 'The rerun only changed a seed')
        self.assertIn('evidence evidence/run.txt changed. The rerun', self.inv.text(a))
        self.assertEqual(self.inv.state(a), 'RESOLVED')

    # ------------------------------------------------------------ claims and outcomes

    def test_claims_need_reopen_for_settled_or_stuck_nodes_and_never_hold_consumers(self):
        a = self.new()
        self.work(a)
        x = self.new('root', '--depends', a)
        self.work(x)
        self.assertIn('its result stands', self.refused('claim', a, '--owner', 't'))
        token = self.claim(a, '--reopen')
        self.assertEqual(self.states(a, x), ('IN_FLIGHT', 'RESOLVED'))
        self.assertIn('released', self.ok('release', a, '--claim', token, '--reason', 'Nothing to change.'))
        self.assertIn('- N001 released by tester: Nothing to change.', (self.root / 'log.md').read_text())
        self.assertIn('2 of 500 cycles used', (self.root / 'map.md').read_text())  # a release spends no cycle

    def test_set_blocks_unblocks_retires_and_moves_but_never_reworks(self):
        a, b = self.new(), self.new()
        self.ok('set', a, '--outcome', 'BLOCKED', '--reason', 'Awaiting data.')
        self.assertIn('Outcome OPEN → BLOCKED. Awaiting data.', self.inv.text(a))
        self.ok('set', a, '--outcome', 'OPEN', '--reason', 'Data arrived.')
        self.work(b)
        self.assertIn('claim it with --reopen', self.refused('set', b, '--outcome', 'OPEN', '--reason', 'x'))
        self.ok('set', b, '--parent', a, '--reason', 'Same sub-question.')
        self.assertIn('parent cycle', self.refused('set', a, '--parent', b, '--reason', 'x'))
        self.ok('set', b, '--outcome', 'RETIRED', '--reason', 'Superseded.')
        self.assertIn('0 of 500 cycles used', (self.root / 'map.md').read_text().replace('1 of 500', '0 of 500'))

    def test_takeover_of_an_abandoned_claim_fences_the_old_token(self):
        a = self.new()

        def compete(i):
            return self.inv.run('claim', a, '--owner', f'agent-{i}')
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            results = list(pool.map(compete, range(4)))
        winners = [r.stdout.strip() for r in results if r.returncode == 0]
        self.assertEqual(len(winners), 1)
        generation = self.ok('show', a).split('generation ')[1].splitlines()[0]
        newer = self.claim(a, '--reclaim', generation)
        self.refused('finish', a, '--claim', winners[0], '--draft', self.inv.draft('x'))
        self.finish(a, newer)

    # ------------------------------------------------------------ robustness carried over from v0.3

    def test_outside_edits_block_changes_until_restored(self):
        a, b = self.new(), self.new()
        p = self.root / f'nodes/{a}.md'
        p.write_text(p.read_text().replace('Outcome: OPEN', 'Outcome: DONE') + 'Edited by hand.\n')
        message = self.refused('claim', b, '--owner', 't')
        self.assertIn(f'{a} was changed outside', message)
        self.assertIn(f'ERROR {a}: changed outside', subprocess.run([sys.executable, TOOL, '--root', self.root, '--check'],
                                                                    capture_output=True, text=True).stdout)
        self.assertIn(f'Warning: {a} was changed outside', self.inv.run('show', b).stderr)
        self.ok('restore')
        self.assertIn('Outcome: OPEN', p.read_text())
        self.assertIn('Edited by hand.', (self.root / f'.handoff/outside/{a}.1.md').read_text())
        self.claim(b)

    def test_the_tool_keeps_the_cycle_count_when_the_map_is_overwritten(self):
        stale = (self.root / 'map.md').read_text()
        a, b = self.new(), self.new()
        self.work(a)
        (self.root / 'map.md').write_text(stale)
        self.ok('set', b, '--outcome', 'BLOCKED', '--reason', 'Awaiting data.')
        self.assertIn('1 of 500 cycles used', (self.root / 'map.md').read_text())

    def test_process_kill_recovery_and_retry(self):
        a = self.new()
        token = self.claim(a)
        draft = self.inv.draft('A conclusion.')
        args = ['finish', a, '--claim', token, '--draft', str(draft)]
        script = """
import os, runpy, signal, sys
from pathlib import Path
tool, root, *args = sys.argv[1:]
sys.path.insert(0, str(Path(tool).parent))
import handoff_store
original = handoff_store.replace
def crash(path, data):
    original(path, data)
    if path == Path(root)/'nodes/N001.md':
        os.kill(os.getpid(), signal.SIGKILL)
handoff_store.replace = crash
sys.argv = [tool, '--root', root, *args]
runpy.run_path(tool, run_name='__main__')
"""
        p = subprocess.run([sys.executable, '-c', script, str(CLI), str(self.root), *args])
        self.assertEqual(p.returncode, -signal.SIGKILL)
        self.assertTrue((self.root / '.handoff/journal.json').exists())
        self.ok('show', a)  # recovers the interrupted write
        self.assertIn('A conclusion.', self.inv.text(a))
        self.assertIn('N001@1 DONE', self.ok(*args))  # the retry reports the recorded finish
        self.assertEqual((self.root / 'log.md').read_text().count('1. N001@1'), 1)
        self.assertFalse((self.root / '.handoff/journal.json').exists())

    def test_parallel_finishes_and_the_last_budget_slot(self):
        a, b = self.new(), self.new()
        pairs = [(a, self.claim(a)), (b, self.claim(b))]
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            messages = list(pool.map(lambda item: self.finish(*item), pairs))
        self.assertEqual(sorted(m.split('(cycle ')[1][0] for m in messages), ['1', '2'])
        m = self.root / 'map.md'
        m.write_text(m.read_text().replace('2 of 500', '499 of 500'))
        (self.root / '.handoff/cycles.json').write_text('{"used": 499}\n')
        c, d = self.new(), self.new()
        token = self.claim(c)
        self.assertIn('already claimed', self.refused('claim', d, '--owner', 'other'))
        self.finish(c, token)
        self.assertIn('500 of 500 cycles used', m.read_text())


class RandomSequenceTests(unittest.TestCase):
    """Long random command sequences, checked against the design's invariants after every step."""

    STEPS = int(os.environ.get('NODE_RANDOM_STEPS', '60'))
    SEEDS = tuple(int(s) for s in os.environ.get('NODE_RANDOM_SEEDS', '1,2,3').split(','))

    def test_invariants_hold_under_random_commands(self):
        for seed in self.SEEDS:
            with self.subTest(seed=seed), tempfile.TemporaryDirectory() as tmp:
                self.walk(random.Random(seed), Investigation(Path(tmp) / 'reasoning'))

    def snapshot(self, inv):
        files = {}
        for p in sorted(inv.root.rglob('*')):
            if p.is_file() and 'receipts' not in p.parts:
                files[p.relative_to(inv.root).as_posix()] = p.read_bytes()
        return files

    def walk(self, rnd, inv):
        tokens = {}
        for step in range(self.STEPS):
            nodes = inv.nodes()
            live = [k for k, n in nodes.items() if n.outcome != 'RETIRED']
            with_result = [k for k in live if nodes[k].revision]
            views = inv.views(claims=False)
            by_state = lambda *states: [k for k in live if views[k].state in states]
            action = rnd.choice(['new', 'new', 'work', 'work', 'work', 'work', 'review', 'review', 'set', 'refresh'])
            args = None
            if action == 'new' or not nodes:
                args = ['new', '--title', f'Step {step}', '--parent', rnd.choice(['root', 'root', *live]),
                        '--draft', inv.draft(BODY + (f'\n## Result\nProvisional {step}.\n' if rnd.random() < 0.2 else ''))]
                if live and rnd.random() < 0.4:
                    args += ['--depends', ', '.join(rnd.sample(live, min(len(live), rnd.randint(1, 2))))]
                if with_result and rnd.random() < 0.2:
                    args += ['--challenges', rnd.choice(with_result)]
                elif len(with_result) > 1 and rnd.random() < 0.15:
                    args += ['--conflicts', ', '.join(rnd.sample(with_result, 2))]
                    if rnd.random() < 0.5:
                        args += ['--outcome', 'BLOCKED']
            elif action == 'set':
                nid = rnd.choice(list(nodes))
                args = ['set', nid, '--reason', f'Step {step}.']
                args += (['--outcome', rnd.choice(['RETIRED', 'BLOCKED', 'OPEN', 'OPEN'])] if rnd.random() < 0.7
                         else ['--parent', rnd.choice(['root', *nodes])])
            elif action == 'refresh' and tokens:
                nid = rnd.choice(list(tokens))
                args = ['refresh', nid, '--claim', tokens[nid]]
            else:
                # Mostly act where the state invites it, sometimes anywhere.
                fitting = by_state('NEEDS_REVIEW') if action == 'review' else by_state('READY', 'NEEDS_REVIEW')
                nid = rnd.choice(fitting) if fitting and rnd.random() < 0.85 else rnd.choice(list(nodes))
                if nid not in tokens:
                    p = inv.run('claim', nid, '--owner', 'r', *(['--reopen'] if rnd.random() < 0.3 else []))
                    self.assertEqual(p.stderr[:6] if p.returncode else 'node: ', 'node: ', p.stderr)
                    if p.returncode:
                        continue
                    tokens[nid] = p.stdout.strip()
                elif rnd.random() < 0.7:
                    inv.run('refresh', nid, '--claim', tokens[nid])
                n = nodes[nid]
                if action == 'review':
                    args = ['finish', nid, '--claim', tokens[nid], '--review', f'Step {step} checked it.']
                else:
                    same = n.sections.get('result') if n.revision and rnd.random() < 0.3 else None
                    outcome = rnd.choice(['DONE', 'DONE', 'DONE', 'ASSUMED', 'OPEN'])
                    args = ['finish', nid, '--claim', tokens[nid], '--draft', inv.draft(same or f'Result at step {step}.'),
                            '--outcome', outcome]
                    if n.kind == 'challenge' and outcome == 'DONE':
                        args += ['--verdict', rnd.choice(['UPHELD', 'REJECTED'])]
                    elif n.kind == 'conflict' and outcome == 'DONE':
                        args += ['--verdict', rnd.choice(['RECONCILED', *n.conflicts])]
                    if rnd.random() < 0.2 and live:
                        args += ['--depends', rnd.choice(live)]
            before_files = self.snapshot(inv)
            before = inv.views(claims=False)
            p = inv.run(*args)
            if p.returncode:
                self.assertTrue(p.stderr.startswith('node: '), f'{args}\n{p.stderr}')
                self.assertEqual(self.snapshot(inv), before_files, f'a refused command changed files: {args}')
                if 'absent or has been replaced' in p.stderr and args[0] in ('finish', 'refresh'):
                    tokens.pop(args[1], None)
                elif args[0] == 'finish' and rnd.random() < 0.5:
                    inv.run('release', args[1], '--claim', tokens.pop(args[1]), '--reason', 'Gave up.')
                continue
            if args[0] == 'finish':
                tokens.pop(args[1], None)
            self.check_invariants(inv, before, args, p.stderr if args[0] == 'new' else p.stdout)

    def check_invariants(self, inv, before, args, out):
        nodes = inv.nodes()
        views = tree.compute(nodes, None, inv.root)
        where = f'after {args[:2]}'
        lint = tree.Lint()
        tree.check(nodes, lint, None, tree.load_claims(inv.root))
        self.assertEqual(lint.errors, 0, f'{where}: {lint.items}')
        tree.link(nodes)
        for k, v in views.items():
            n = nodes[k]
            if v.state == 'RESOLVED' and n.outcome in tree.SETTLING:
                # Settled means every premise is settled and checked at its current revision.
                for p in tree.premises(n, nodes):
                    self.assertTrue(views[p].settled, f'{where}: {k} RESOLVED on unsettled {p}')
                    self.assertEqual(n.checked.get(p), nodes[p].revision, f'{where}: {k} RESOLVED on stale {p}')
            if v.state in ('WAITING', 'HELD'):
                self.assertTrue(self.can_progress(k, views, set()), f'{where}: {k} is {v.state} with no way forward')
        if args[0] == 'finish' and args[3] == '--review':
            for k, v in views.items():
                if k != args[1] and k in before and before[k].state == 'RESOLVED':
                    self.assertEqual(v.state, 'RESOLVED', f'{where}: a review made {k} worse')
        # A command reports the state changes it caused at the end of its first line: '... → N004 HELD, N005 READY'.
        tail = out.split('\n')[0].rsplit(' → ', 1)[-1].split(', ')
        state = re.compile(r'(N\d{3,}|synthesis) [A-Z_]+')
        reported = tail if ' → ' in out.split('\n')[0] and all(state.fullmatch(t) for t in tail) else []
        acted = args[1] if args[0] != 'new' else None
        actual = [f'{k} {v.state}' for k, v in sorted(views.items())
                  if k in before and k != acted and before[k].state != v.state]
        self.assertEqual(sorted(r for r in reported if not r.startswith('synthesis')), sorted(actual), where)
        # State is a function of the stored records: regenerating the map changes nothing.
        text = (inv.root / 'map.md').read_text()
        subprocess.run([sys.executable, TOOL, '--root', inv.root], capture_output=True, check=True)
        self.assertEqual((inv.root / 'map.md').read_text(), text, where)

    def can_progress(self, nid, views, seen):
        if nid in seen:
            return False
        seen.add(nid)
        v = views[nid]
        if v.state in ('READY', 'NEEDS_REVIEW', 'IN_FLIGHT', 'BLOCKED'):
            return True
        if v.state in ('WAITING', 'HELD'):
            return any(self.can_progress(b, views, seen) for b in v.blockers)
        return False


if __name__ == '__main__':
    unittest.main()
