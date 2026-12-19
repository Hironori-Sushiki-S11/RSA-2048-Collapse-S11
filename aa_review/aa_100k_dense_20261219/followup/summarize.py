"""Summarize a compare.py log. With a second file verify all non-resource observations."""
import json,sys,statistics
def read(f):return [json.loads(line) for line in open(f)]
rows=read(sys.argv[1])
if len(sys.argv)>2:
 def stable(data):
  return [{k:v for k,v in r.items() if not k.endswith('_s') and k not in ('rss_KiB','platform','python')} for r in data]
 if stable(rows)!=stable(read(sys.argv[2])):raise SystemExit('Different non-timing fields')
 print('Replay matched all non-resource fields excluding host and Python metadata.')
print('case method n reference passes median_total_ms median_process_ms median_peak_MiB')
for name in ['fresh','paired','public','single','duplicates']:
 meta,=[r for r in rows if r.get('case')==name and 'reference' in r]
 for m in ('aa','set','sort'):
  a=[r for r in rows if r.get('case')==name and r.get('method')==m]
  if sorted(x['trial'] for x in a)!=[1,2,3]:raise SystemExit('incomplete')
  def med(k):return statistics.median(x[k] for x in a)
  print(name,m,meta['n'],meta['reference'],sum(r['ok'] for r in a),round(med('total_s')*1000,4),round(med('process_s')*1000,4),round(med('rss_KiB')/1024,2))
