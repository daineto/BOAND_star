"""Process-local experimental adapter; production sources/defaults are untouched."""
import argparse
import importlib
from unittest.mock import patch
from analysis.osfond_adaptive_depth import AdaptiveBounds, CONFIGURATIONS


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--configuration',choices=CONFIGURATIONS,required=True)
    args,remaining=parser.parse_known_args()
    from planner.osfond import matched_worker
    module=importlib.import_module('planner.osfond.search')
    actual_search=matched_worker.search;actual_record=matched_worker.result_record
    models=[]
    def make(task,heuristic,depth,expired):
        if heuristic!='andor':raise ValueError('Only AND/OR experimental guidance is supported')
        model=AdaptiveBounds(task,args.configuration,expired=expired);models.append(model);return model
    def search(task,query,**options):
        return actual_search(task,query,lookahead_depth=2 if args.configuration=='fixed2' else 6 if args.configuration in ('fixed6','call-quota32-max6','call-quota256-max6') else 4,**options)
    def record(*values):
        result=actual_record(*values)
        result.update(experimental_configuration=args.configuration,
                      adaptive_rule_version='completed-depth-selection-v1',
                      adaptive_statistics=models[-1].cache_statistics() if models else None)
        return result
    with patch.object(module,'_make_heuristic',side_effect=make),patch.object(matched_worker,'search',side_effect=search),patch.object(matched_worker,'result_record',side_effect=record):
        return matched_worker.main(remaining)


if __name__=='__main__':raise SystemExit(main())
