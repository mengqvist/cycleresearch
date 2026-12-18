"""Exercise the shipped commands in separate processes sharing one directory."""
import concurrent.futures
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest

from test_tree import node, TOOL

CLI = TOOL.with_name('node')


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'nodes').mkdir()
        self.put('N001', status='RESOLVED', result='Original evidence.')
        self.put('N002', depends='N001@1')
        self.put('N003', depends='N001@1')
        self.put('N004', status='RESOLVED', depends='N002@1', result='Combined result.')
        self.put('N005')
        (self.root / 'question.md').write_text('The root question.')
        (self.root / 'map.md').write_text('# Map\n\n## Budget\n0 of 500 cycles used; last structural review: cycle 0\n')

    def put(self, nid, **kwargs):
        body = node(nid, **kwargs).replace('## Required context\nNone.', '## Required context\n[N001 result](N001.md#result)')
        (self.root / f'nodes/{nid}.md').write_text(body)

    def run_cli(self, *args, ok=True):
        p = subprocess.run([CLI, '--root', self.root, *args], capture_output=True, text=True)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return p.stdout.strip()
        self.assertNotEqual(p.returncode, 0)
        return p.stderr

    def claim(self, nid, *args):
        return self.run_cli('claim', nid, '--owner', 'tester', *args)

    def draft(self, name, text):
        p = self.root / name
        p.write_text(text)
        return p

    BODY = ('## Task and local context\nCheck one claim.\n\n## Done when\nThe claim is settled.\n\n'
            '## Next operation\nRead the source.\n\n## Required context\nNone.\n')

    def new(self, *args, ok=True, body=BODY):
        draft = self.draft('body.md', body)
        return self.run_cli('new', '--title', 'A new question', '--draft', draft, *args, ok=ok)

    def test_new_writes_the_header_and_issues_unique_ids(self):
        archive = self.root / '.handoff/history'
        archive.mkdir(parents=True)
        (archive / 'N009@1.md').write_text('# N009 — Removed node\n')
        nid = self.new('--parent', 'N005', '--depends', 'N001@1')
        self.assertEqual(nid, 'N010')
        text = (self.root / 'nodes/N010.md').read_text()
        self.assertTrue(text.startswith('# N010 — A new question\nStatus: READY\nRevision: 1\nParent: N005\nDepends on: N001@1\n'))
        self.assertIn('N010', (self.root / 'map.md').read_text())

        draft = self.draft('body.md', self.BODY)
        def create(_):
            return subprocess.run([CLI, '--root', self.root, 'new', '--title', 'Parallel', '--parent', 'root',
                                   '--draft', draft], capture_output=True, text=True)
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            results = list(pool.map(create, range(6)))
        self.assertTrue(all(r.returncode == 0 for r in results), [r.stderr for r in results])
        self.assertEqual(sorted(r.stdout.strip() for r in results), [f'N{i:03d}' for i in range(11, 17)])

    def test_new_can_claim_the_node_it_creates(self):
        nid, token = self.new('--parent', 'root', '--claim', 'claude-abc123').split()
        self.assertEqual(nid, 'N006')
        self.assertIn('Status: IN_FLIGHT', (self.root/'nodes/N006.md').read_text())
        self.assertIn('N006 is claimed', self.run_cli('set', 'N006', '--status', 'RETIRED', '--reason', 'x', ok=False))
        self.assertIn('N006@2 RESOLVED (cycle 1)', self.run_cli('finish', 'N006', '--claim', token, '--draft',
                                                            self.draft('r.md', 'Answered.')))
        self.assertIn('leave out --status', self.new('--parent', 'root', '--claim', 'x', '--status', 'WAITING', ok=False))

    def test_new_refuses_headers_bad_parents_stale_pins_and_incomplete_bodies(self):
        self.assertIn('body only', self.new('--parent', 'root', ok=False, body='# N006 — Mine\nStatus: READY\n'))
        self.assertIn('does not exist', self.new('--parent', 'N999', ok=False))
        self.assertIn('current revision is 1', self.new('--parent', 'root', '--depends', 'N001@2', ok=False))
        self.assertIn('Done when', self.new('--parent', 'root', ok=False, body='## Task and local context\nOnly this.\n'))
        self.assertFalse((self.root / 'nodes/N006.md').exists())
        self.assertEqual(self.new('--parent', 'root'), 'N006')  # refused requests used no ID

    def test_new_starts_a_fresh_investigation_at_n001(self):
        with tempfile.TemporaryDirectory() as fresh:
            (Path(fresh) / 'map.md').write_text('# Map\n\n## Tree\n')
            draft = self.draft('body.md', self.BODY)
            p = subprocess.run([CLI, '--root', fresh, 'new', '--title', 'First', '--parent', 'root', '--draft', draft],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip(), 'N001')

    def test_set_changes_unclaimed_nodes_and_records_why(self):
        self.run_cli('set', 'N005', '--status', 'RETIRED', '--reason', 'Superseded by N003.')
        text = (self.root / 'nodes/N005.md').read_text()
        self.assertIn('Status: RETIRED', text)
        self.assertIn('Status READY → RETIRED. Superseded by N003.', text)
        self.run_cli('set', 'N003', '--parent', 'N002', '--reason', 'Same sub-question.')
        self.assertIn('Parent: N002', (self.root / 'nodes/N003.md').read_text())
        out = self.run_cli('set', 'N001', '--status', 'NEEDS_REVIEW', '--reason', 'The question changed.')
        self.assertIn('check N002, N003, N004', out)  # the flag is carried downstream
        self.assertIn('Status: NEEDS_REVIEW', (self.root / 'nodes/N004.md').read_text())
        flagged = (self.root / 'nodes/N001.md').read_text()
        self.assertIn('Status: NEEDS_REVIEW', flagged)
        self.assertIn('## Next operation', flagged)  # review sections added so the flagged node stays valid
        self.assertIn('0 of 500 cycles used', (self.root / 'map.md').read_text())  # no cycle spent

    def test_set_refuses_claimed_nodes_finished_rework_and_parent_loops(self):
        self.claim('N002')
        self.assertIn('claimed', self.run_cli('set', 'N002', '--status', 'BLOCKED', '--reason', 'x', ok=False))
        self.run_cli('set', 'N005', '--status', 'RETIRED', '--reason', 'Not needed.')
        self.assertIn('--reopen', self.run_cli('set', 'N005', '--status', 'READY', '--reason', 'x', ok=False))
        self.run_cli('set', 'N003', '--parent', 'N005', '--reason', 'Group.')
        self.assertIn('cycle', self.run_cli('set', 'N005', '--parent', 'N003', '--reason', 'Loop.', ok=False))
        self.assertIn('Parent: root', (self.root / 'nodes/N005.md').read_text())

    def test_related_lists_parent_children_premises_and_consumers(self):
        self.run_cli('set', 'N003', '--parent', 'N002', '--reason', 'Group.')
        out = self.run_cli('related', 'N002')
        self.assertIn('Parent: root', out)
        self.assertIn('Children:\n  N003', out)
        self.assertIn('Premises:\n  N001', out)
        self.assertIn('Consumers:\n  N004', out)

    def test_outside_edits_block_changes_until_restored(self):
        self.run_cli('related', 'N001')  # the tool's first run takes the existing nodes as its own
        n2 = self.root/'nodes/N002.md'
        n2.write_text(n2.read_text().replace('Status: READY', 'Status: RESOLVED') + 'Edited by hand.\n')
        (self.root/'nodes/N004.md').unlink()
        self.draft('nodes/N006.md', node('N006'))
        refused = self.claim_refused('N005')
        for line in ('N002 was changed outside', 'N004 was deleted outside', 'N006 was created outside', 'node restore'):
            self.assertIn(line, refused)
        self.assertIn('node restore', self.run_cli('new', '--title', 'x', '--parent', 'root', '--draft', n2, ok=False))
        self.assertIn('ERROR N002: changed outside', subprocess.run([sys.executable, TOOL, '--root', self.root, '--check'],
                                                                 capture_output=True, text=True).stdout)
        p = subprocess.run([CLI, '--root', self.root, 'show', 'N001'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)  # reading still works, with a warning
        self.assertIn('Warning: N002 was changed outside', p.stderr)
        out = self.run_cli('restore')
        self.assertIn('N006: was not created by the tool; moved to .handoff/outside/N006.1.md', out)
        restored = n2.read_text()
        self.assertIn('Status: READY', restored)
        self.assertNotIn('Edited by hand.', restored)
        self.assertIn('Edited by hand.', (self.root/'.handoff/outside/N002.1.md').read_text())
        self.assertIn('deleted outside the node tool and has been restored', (self.root/'nodes/N004.md').read_text())
        self.assertFalse((self.root/'nodes/N006.md').exists())
        self.claim('N005')
        self.assertEqual(self.new('--parent', 'root'), 'N006')  # a moved-out node's ID was never issued

    def claim_refused(self, nid):
        return self.run_cli('claim', nid, '--owner', 'tester', ok=False)

    def test_tool_keeps_the_cycle_count_when_the_map_is_overwritten(self):
        stale = (self.root/'map.md').read_text()
        token = self.claim('N005')
        self.run_cli('finish', 'N005', '--claim', token, '--draft', self.draft('r.md', 'Done.'))
        (self.root/'map.md').write_text(stale)  # an agent saves an old copy of the map
        self.run_cli('set', 'N003', '--status', 'BLOCKED', '--reason', 'Awaiting data.')
        self.assertIn('1 of 500 cycles used', (self.root/'map.md').read_text())
        token = self.claim('N002')
        self.assertIn('(cycle 2)', self.run_cli('finish', 'N002', '--claim', token, '--draft', self.draft('r.md', 'Done.')))

    def test_finish_takes_a_body_draft_like_new(self):
        token = self.claim('N005')
        body = self.BODY + '\n## Result\nThe claim holds.\n'
        self.run_cli('finish', 'N005', '--claim', token, '--draft', self.draft('body.md', body))
        text = (self.root/'nodes/N005.md').read_text()
        self.assertTrue(text.startswith('# N005 — A bounded question\nStatus: RESOLVED\nRevision: 2\n'))
        self.assertIn('Check one claim.', text)
        self.assertIn('The claim holds.', text)
        token = self.claim('N002')
        self.assertIn('start with one', self.run_cli('finish', 'N002', '--claim', token, '--draft',
                                                     self.draft('mixed.md', 'Prose.\n\n## Result\nX.\n'), ok=False))

    def test_process_race_takeover_and_fenced_token(self):
        def compete(i):
            return subprocess.run([CLI, '--root', self.root, 'claim', 'N002', '--owner', f'agent-{i}'],
                                  capture_output=True, text=True)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            results = list(pool.map(compete, range(4)))
        winners = [r.stdout.strip() for r in results if r.returncode == 0]
        self.assertEqual(len(winners), 1)
        generation = self.run_cli('show', 'N002').split('generation ')[1].splitlines()[0]
        self.claim('N003')
        new = self.claim('N002', '--reclaim', generation)
        draft = self.draft('draft.md', 'The measurement holds.')
        self.run_cli('finish', 'N002', '--claim', winners[0], '--draft', draft, ok=False)
        self.run_cli('finish', 'N002', '--claim', new, '--draft', draft)
        self.assertEqual(draft.read_text(), 'The measurement holds.')
        self.assertIn('IN_FLIGHT', (self.root/'nodes/N003.md').read_text())

    def test_moving_premise_and_pinned_context(self):
        tokens = {n: self.claim(n) for n in ('N002', 'N003')}
        origin = self.claim('N001', '--reopen')
        draft = self.draft('evidence.md', 'Corrected evidence.')
        self.run_cli('finish', 'N001', '--claim', origin, '--draft', draft)
        self.assertIn('Status: NEEDS_REVIEW', (self.root/'nodes/N004.md').read_text())
        packet = self.run_cli('show', 'N002')
        self.assertIn('Pinned @1; current @2', packet)
        self.assertIn('Original evidence.', packet)
        for n, token in tokens.items():
            args = ('finish', n, '--claim', token, '--draft', draft)
            self.assertIn('premises changed', self.run_cli(*args, ok=False))
            self.assertIn('current revision is 2', self.run_cli(*args, '--reconciled', ok=False))
            self.run_cli(*args, '--reconciled', '--depends', 'N001@2')
        self.assertEqual(draft.read_text(), 'Corrected evidence.')

    def test_new_pin_manual_edit_and_editorial_revision(self):
        token = self.claim('N005')
        draft = self.draft('conclusion.md', 'Additional result.')
        args = ('finish', 'N005', '--claim', token, '--draft', draft)
        self.run_cli(*args, '--depends', 'N001@99', ok=False)
        p = self.root/'nodes/N005.md'
        p.write_text(p.read_text()+'\nA concurrent manual edit.\n')
        self.assertIn('edited directly during the claim', self.run_cli(*args, ok=False))
        check = subprocess.run([sys.executable, TOOL, '--root', self.root, '--check'], capture_output=True, text=True)
        self.assertEqual(check.returncode, 0)  # only the claimant has to act on it
        self.assertIn('WARN  N005: changed outside the node tool; its claimant should run node restore N005', check.stdout)
        self.claim('N003')  # a claimant's direct edit does not block other agents
        self.assertIn('restored; the edited file is saved at .handoff/outside/N005.1.md', self.run_cli('restore', 'N005'))
        self.run_cli('finish', 'N005', '--claim', token, '--draft', self.root/'.handoff/outside/N005.1.md')
        self.assertIn('A concurrent manual edit.', (self.root/'nodes/N005.md').read_text())
        t = self.claim('N001', '--reopen')
        self.assertIn('N001@1 ', self.run_cli('finish', 'N001', '--claim', t, '--draft', draft, '--editorial'))
        self.assertIn('Status: READY', (self.root/'nodes/N002.md').read_text())

    def test_review_updates_pins_without_revising_result_or_adding_a_second_notice(self):
        self.put('N002', status='RESOLVED', depends='N001@1', result='Finding survives.')
        downstream = self.claim('N004', '--reopen')
        upstream = self.claim('N001', '--reopen')
        self.run_cli('finish', 'N001', '--claim', upstream, '--draft',
                     self.draft('source.md', 'Corrected an unrelated range.'))
        notice = self.run_cli('show', 'N004')
        self.assertIn('Changed premise: N001@1 -> @2', notice)
        review = self.claim('N002')
        reason = 'Only the range in the introduction changed.'
        args = ('finish', 'N002', '--claim', review, '--repin', reason, '--depends', 'N001@2')
        self.assertIn('N002@1 RESOLVED (cycle 2)', self.run_cli(*args))
        self.assertIn('N002@1 RESOLVED (cycle 2)', self.run_cli(*args))
        self.assertIn('different submission', self.run_cli(*args[:5], 'Another reason.', *args[6:], ok=False))
        stored = (self.root/'nodes/N002.md').read_text()
        self.assertIn('Depends on: N001@2', stored)
        self.assertIn('## Result\nFinding survives.\n', stored)
        self.assertEqual(stored.count('N001@1 → @2. ' + reason), 1)
        self.assertEqual((self.root/'log.md').read_text().count('2. N002@1:'), 1)
        self.assertFalse((self.root/'.handoff/history/N002@1.md').exists())
        packet = self.run_cli('show', 'N004')
        self.assertIn('Changed premise: N001@1 -> @2', packet)
        self.assertNotIn('Changed premise: N002', packet)
        self.run_cli('finish', 'N004', '--claim', downstream, '--reconciled', '--editorial',
                     '--draft', self.draft('same.md', 'Combined result.'))

    def test_review_guards_and_default_material_repin(self):
        self.put('N002', status='RESOLVED', depends='N001@1', result='Prior finding.')
        token = self.claim('N002', '--reopen')
        args = ('finish', 'N002', '--claim', token)
        self.assertIn('at least one changed', self.run_cli(*args, '--repin', 'Checked.', '--depends', 'N001@1', ok=False))
        origin = self.claim('N001', '--reopen')
        self.run_cli('finish', 'N001', '--claim', origin, '--draft', self.draft('basis.md', 'New basis.'))
        self.assertIn('changed during claim', self.run_cli(*args, '--repin', 'Checked.', '--depends', 'N001@2', ok=False))
        for deps, note in [('none', 'Checked.'), ('N001@2, N005@1', 'Checked.'),
                           ('N001@9', 'Checked.'), ('N001@2', ' ')]:
            with self.subTest(deps=deps, note=note):
                self.run_cli(*args, '--reconciled', '--repin', note, '--depends', deps, ok=False)
        # Same finding with a materially different basis still takes the ordinary path.
        self.assertIn('N002@2', self.run_cli(*args, '--reconciled', '--depends', 'N001@2',
                                             '--draft', self.draft('same.md', 'Prior finding.')))
        self.assertTrue((self.root/'.handoff/history/N002@1.md').is_file())

    def test_process_kill_recovery_retry_and_unchanged_draft(self):
        token = self.claim('N001', '--reopen')
        draft = self.draft('result.md', 'A corrected conclusion.')
        args = ['finish','N001','--claim',token,'--draft',str(draft)]
        # Instrument the real subprocess at its file replacement boundary.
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
        self.assertTrue((self.root/'.handoff/journal.json').exists())
        self.assertFalse((self.root/'log.md').exists())
        packet = self.run_cli('show', 'N002')
        self.assertIn('Pinned @1; current @2', packet)
        self.assertIn('Original evidence.', packet)
        self.assertIn('A corrected conclusion.', (self.root/'nodes/N001.md').read_text())
        self.assertIn('Status: NEEDS_REVIEW', (self.root/'nodes/N002.md').read_text())
        self.assertIn('N001@2', self.run_cli(*args))
        self.assertEqual((self.root/'log.md').read_text().count('1. N001@2'), 1)
        self.assertEqual(draft.read_text(), 'A corrected conclusion.')
        self.assertFalse((self.root/'.handoff/journal.json').exists())
        self.assertEqual(subprocess.run([sys.executable, TOOL,'--root',self.root,'--check'],capture_output=True).returncode,0)

    def test_unfinished_draft_and_size_limit(self):
        t = self.claim('N005')
        p = self.root/'nodes/N005.md'
        blob = self.draft('big.txt','OMIT_THIS'*5000)
        draft = self.draft('partial.md',p.read_text().replace('[N001 result](N001.md#result)', f'[raw](../{blob.name})'))
        self.run_cli('finish','N005','--claim',t,'--draft',draft,'--status','BLOCKED','--summary','Awaiting field observations.')
        packet = self.run_cli('show','N005')
        self.assertIn(str(blob),packet)
        self.assertNotIn('OMIT_THIS',packet)
        self.assertIn('Status: BLOCKED',packet)

    def test_parallel_finishes_preserve_both_log_entries_and_cycle_budget(self):
        tids = [(n, self.claim(n)) for n in ('N002', 'N003')]
        draft = self.draft('both.md', 'Result from observations.')
        def submit(item):
            n, token = item
            return self.run_cli('finish', n, '--claim', token, '--draft', draft)
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            messages = list(pool.map(submit, tids))
        self.assertTrue(any('cycle 1' in message for message in messages))
        self.assertTrue(any('cycle 2' in message for message in messages))
        self.assertIn('2 of 500 cycles used', (self.root/'map.md').read_text())
        log = (self.root/'log.md').read_text()
        for n, _ in tids:
            self.assertEqual(log.count(f'{n}@2'), 1)

    def test_last_budget_slot_is_reserved_for_claimant(self):
        p = self.root/'map.md'
        p.write_text(p.read_text().replace('0 of 500', '499 of 500'))
        token = self.claim('N005')
        self.assertIn('already claimed', self.run_cli('claim', 'N002', '--owner', 'other', ok=False))
        self.run_cli('finish', 'N005', '--claim', token, '--draft', self.draft('last.md', 'Inconclusive.'))
        self.assertIn('500 of 500 cycles used', p.read_text())
