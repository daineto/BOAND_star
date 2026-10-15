import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class TimingEvents(unittest.TestCase):
    def test_first_certification_is_retained_and_missing_stays_null(self):
        for lines in (['3. Running search','Marking policy strong cyclic.','Marking policy strong cyclic.','Running the simulation...','BOAND first proper policy'],[]):
            with tempfile.TemporaryDirectory() as tmp:
                folder=Path(tmp)
                request={'folder':tmp,'command':[sys.executable,'-u','-c',f'for line in {lines!r}: print(line, flush=True)'],'memory_kb':6000000,'timeout_seconds':5}
                (folder/'request.json').write_text(json.dumps(request))
                subprocess.run([sys.executable,'-m','experiment_support.external_job',str(folder/'request.json'),str(folder/'result.json')],check=True)
                result=json.loads((folder/'result.json').read_text())
                if lines:
                    self.assertLessEqual(result['first_strong_cyclic_certification_wall_seconds'],result['construction_finished_wall_seconds'])
                    self.assertGreaterEqual(result['first_strong_cyclic_certification_search_seconds'],0)
                    self.assertIsNotNone(result['boand_first_proper_policy_wall_seconds'])
                else:
                    self.assertIsNone(result['first_strong_cyclic_certification_wall_seconds'])
                    self.assertIsNone(result['boand_first_proper_policy_wall_seconds'])

if __name__=='__main__':unittest.main()
