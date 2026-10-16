"""Opt-in, bounded search diagnostics; separate from solution/completion stats."""
import json
import resource
import sys
import time
from pathlib import Path


class SearchProgress:
    def __init__(self, path):
        self.stream = Path(path).open('w', buffering=1)
        # Release on failure so a diagnostic can usually be serialized under AS limits.
        self.reserve = bytearray(2*1024*1024)
        self.started = time.monotonic()
        self.next_sample = self.started

    def due(self):
        return time.monotonic() >= self.next_sample

    def write(self, event, open_list, iterations, expansions, generations, max_open,
              counters, caches, task):
        try:
            if event == 'memory_error':
                self.reserve = None
            now = time.monotonic()
            memory = {}
            for line in Path('/proc/self/status').read_text().splitlines():
                name, _, value = line.partition(':')
                if name in ('VmSize','VmRSS','VmPeak','VmHWM'):
                    memory[name+'_kb'] = int(value.split()[0])
            n = len(open_list)
            size = min(n,64)
            totals = {k:0 for k in ('strategy','pending','goal_states','best_costs','worst_costs')}
            byte_totals = dict.fromkeys(totals,0)
            objects = entries = 0
            # Deterministic, spaced heap samples; never reorder or scan the full queue.
            for i in range(size):
                entry = open_list[i*n//size]
                policy = entry[1]
                objects += sys.getsizeof(policy)
                entries += sys.getsizeof(entry)+sys.getsizeof(entry[0])
                for key in totals:
                    container = getattr(policy,key)
                    totals[key] += len(container)
                    byte_totals[key] += sys.getsizeof(container)
            row = {'schema_version':1,'event':event,'search_seconds':now-self.started,
                   'iterations':iterations,'expansions':expansions,'generations':generations,
                   'open_policies':n,'max_open':max(max_open,n),**counters,
                   'memory':memory,'peak_rss_kb':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                   'sample_count':size,'sample_mean_lengths':{k:v/size for k,v in totals.items()} if size else {},
                   'sample_mean_container_bytes':{k:v/size for k,v in byte_totals.items()} if size else {},
                   'estimated_queue_shallow_bytes':sys.getsizeof(open_list)+(objects+entries+sum(byte_totals.values()))*n/size if size else sys.getsizeof(open_list),
                   'cache_entries':{k:v.cache_info().currsize for k,v in caches.items()},
                   'interned_states':len(task.ids) if hasattr(task,'ids') else None}
            self.stream.write(json.dumps(row,allow_nan=False)+'\n')
            self.stream.flush()
            self.next_sample = now+1
        except (OSError, MemoryError):
            # Diagnostics must not replace the original search outcome/exception.
            pass

    def close(self):
        self.reserve = None
        self.stream.close()
