import requests, pathlib,csv,re,concurrent.futures,time,json,datetime
d=next(pathlib.Path('.').glob('RSL*/Supplement*'));rows=list(csv.DictReader((d/'S02_included_provenance.csv').open(encoding='utf-8-sig')))
seed=[x for x in rows if x['Evidence_stratum'] in ('F','C')];assert len(seed)==45
p=pathlib.Path('D:/workspace/slr-45-openalex.json')
data=json.loads(p.read_text(encoding='utf8')) if p.exists() else {}
base='https://api.openalex.org/works'
def get(url,params):
 for i in range(3):
  try:
   r=requests.get(url,params=params,timeout=15)
   if r.status_code==404:return None
   r.raise_for_status();return r.json()
  except requests.RequestException as e:
   if i==2:raise
   time.sleep(i+1)
def run(x):
 doi=re.sub(r'^https?://(?:dx\.)?doi\.org/','',x['DOI / URL'].strip(),flags=re.I)
 if not doi.startswith('10.'):return {'error':'No DOI','input':doi}
 try:
  w=get(base+'/https://doi.org/'+doi,{'select':'id,doi,title,referenced_works,cited_by_count'})
  if not w:return {'error':'DOI not indexed','input':doi}
  id=w['id'].rsplit('/',1)[-1];cur='*';forward=[]
  while cur:
   f=get(base,{'filter':'cites:'+id,'select':'id,doi,title,publication_date','per_page':200,'cursor':cur})
   forward.extend(f['results'])
   cur=f['meta']['next_cursor'] if f['results'] else None
  return {'input':doi,'work':w,'forward':forward}
 except Exception as e:return {'error':str(e),'input':doi}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
 tasks={ex.submit(run,x):x['ID'] for x in seed if x['ID'] not in data or 'error' in data[x['ID']]}
 for f in concurrent.futures.as_completed(tasks):
  k=tasks[f];data[k]=f.result();p.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
  print(k,len(data[k].get('work',{}).get('referenced_works',[])),len(data[k].get('forward',[])),data[k].get('error',''),flush=True)
print(datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).isoformat())
