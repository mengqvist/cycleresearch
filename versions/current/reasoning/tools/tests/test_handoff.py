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

    def test_new_ids_are_unique_and_skip_existing_and_archived_nodes(self):
        archive = self.root / '.handoff/history'
        archive.mkdir(parents=True)
        (archive / 'N009@1.md').write_text('# N009 — Removed node\n')
        self.assertEqual(self.run_cli('new-id'), 'N010')
        self.assertEqual(self.run_cli('new-id'), 'N011')  # issued, even though no file was written

        def request(_):
            return subprocess.run([CLI, '--root', self.root, 'new-id'], capture_output=True, text=True)
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            results = list(pool.map(request, range(6)))
        self.assertTrue(all(r.returncode == 0 for r in results))
        self.assertEqual(sorted(r.stdout.strip() for r in results), [f'N{i:03d}' for i in range(12, 18)])

    def test_new_id_starts_a_fresh_investigation_at_n001(self):
        with tempfile.TemporaryDirectory() as fresh:
            p = subprocess.run([CLI, '--root', fresh, 'new-id'], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip(), 'N001')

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
        self.assertIn('edited since claim', self.run_cli(*args, ok=False))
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
