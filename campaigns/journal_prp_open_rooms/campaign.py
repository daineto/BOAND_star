"""Definition 1: seed-zero PRP on six independently verified open-room cases."""
from pathlib import Path
from experiment_support.models import Campaign,Profile
from campaigns.journal_prp_comparison.campaign import ExternalConfiguration

A=('frozenlake','open-followup-A')
REST=tuple(('frozenlake',name) for name in ('open-rooms-k02-p3','open-rooms-k03-p3',
                                         'open-followup-AAAA','open-followup-B','open-followup-AB'))
CAMPAIGN=Campaign(campaign_id='journal_prp_open_rooms',version='1',
    configurations={'PRP':ExternalConfiguration()},
    profiles={'smoke':Profile(('PRP',),instances=(A,)),'probe':Profile(('PRP',),instances=REST)},
    instance_manifest=Path(__file__).with_name('instances.json'),
    timeout_seconds=600,memory_kb=6000000,default_workers=4,
    analysis_module='campaigns.journal_prp_open_rooms.analysis')
