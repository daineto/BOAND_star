"""One versioned AND/OR configuration shared by main and repeated launchers."""
import json
from pathlib import Path
from planner.osfond.heuristics import HEURISTIC_VERSIONS,lookahead_configuration
from experiment_support import osfond_matched as matched


def configuration(mode='adaptive',depth=None):
    if mode not in ('adaptive','fixed'):raise ValueError('Unknown AND/OR lookahead mode')
    return lookahead_configuration('andor-adaptive' if mode=='adaptive' else 'andor',depth)


def metadata(heuristic,setting):
    guidance='andor-adaptive' if heuristic=='andor' and setting['mode']=='adaptive' else heuristic
    depth=setting.get('max_depth',setting.get('depth')) if heuristic=='andor' else None
    result=dict(version=HEURISTIC_VERSIONS[guidance],lookahead_depth=depth)
    if heuristic=='andor':result['lookahead_configuration']=setting
    return result


def arguments(heuristic,setting):
    if heuristic!='andor':return []
    return ['--andor-lookahead',setting['mode'],'--lookahead-depth',str(setting.get('max_depth',setting.get('depth')))]


def collect(item):
    expected=item['guidance'];row=matched.collect(item,heuristic=expected['version'])
    path=Path(item['folder'])/'result.json';result=json.loads(path.read_text()) if path.exists() else {}
    if result.get('answers') or result.get('checkpoint_final'):
        if result.get('lookahead_depth')!=expected['lookahead_depth'] or result.get('lookahead_configuration')!=expected.get('lookahead_configuration'):
            raise ValueError('Worker AND/OR configuration differs from job manifest')
        if expected.get('lookahead_configuration',{}).get('mode')=='adaptive':
            cache=result.get('heuristic_cache',{})
            if cache.get('configuration')!='call-quota256-max6' or cache.get('quota')!=256 or cache.get('max_depth')!=6:
                raise ValueError('Adaptive work-quota provenance mismatch')
    row.update(lookahead_depth=result.get('lookahead_depth'),heuristic_cache=result.get('heuristic_cache'),
               lookahead_configuration=result.get('lookahead_configuration'))
    return row
