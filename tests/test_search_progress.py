import json
from pathlib import Path
import tempfile
from unittest import TestCase
from functools import lru_cache
from planner.policy import Policy
from planner.progress import SearchProgress


class ProgressTests(TestCase):
    def test_counts_bounded_sample_and_failure_record(self):
        class Task:
            ids = {0:0}
        @lru_cache(maxsize=4)
        def cached(x):return x
        cached(0)
        policy=Policy({0:('a',())},{1},{2})
        queue=[((1,2,3),policy)]*1000
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'progress.jsonl';progress=SearchProgress(path)
            progress.write('progress',queue,20,10,30,1000,{'enqueued':1001},{'test':cached},Task())
            self.assertIsNotNone(progress.reserve)
            progress.write('memory_error',queue,21,11,31,1000,{'enqueued':1001},{'test':cached},Task())
            self.assertIsNone(progress.reserve)
            progress.close()
            rows=[json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual(rows[-1]['event'],'memory_error')
            self.assertEqual(rows[-1]['generations'],31)
            self.assertEqual(rows[-1]['open_policies'],1000)
            self.assertEqual(rows[-1]['sample_count'],64)
            self.assertEqual(rows[-1]['sample_mean_lengths']['strategy'],1)
            self.assertEqual(rows[-1]['cache_entries'],{'test':1})
            self.assertGreater(rows[-1]['estimated_queue_shallow_bytes'],1000)
            self.assertEqual(len(queue),1000)

    def test_empty_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'progress.jsonl';progress=SearchProgress(path)
            progress.write('complete',[],1,0,0,1,{}, {},object())
            progress.close()
            self.assertEqual(json.loads(path.read_text())['event'],'complete')
