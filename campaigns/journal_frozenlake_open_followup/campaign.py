"""Definition 1: one/four A rooms and wider B/AB controls."""
from pathlib import Path
from experiment_support.models import Campaign, Configuration, Profile

CONFIGURATIONS={f'FD {h}':Configuration('bw',h,'MinSum','MaxSum','Delta','largestg',
                                     timeout=600,backend='downward-direct') for h in ('hmax','lmcut')}
CAMPAIGN=Campaign(
    campaign_id='journal_frozenlake_open_followup',version='1',configurations=CONFIGURATIONS,
    profiles={p:Profile(tuple(CONFIGURATIONS),instances=(('frozenlake','open-followup-'+types),))
              for p,types in (('smoke','A'),('wider','B'),('mixed','AB'),('four','AAAA'))},
    instance_manifest=Path(__file__).with_name('instances.json'),
    timeout_seconds=600,memory_kb=6000000,default_workers=4,
    analysis_module='campaigns.journal_frozenlake_open_followup.analysis',
)
