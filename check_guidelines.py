"""MedUpdate V1.6: PubMed guideline monitor, standard library only."""
import json, os, time, uuid, datetime as dt, urllib.request, urllib.parse
from pathlib import Path
BASE='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
APP='28017a7f-430b-4755-854b-9f13cb2f6da5'
URL='https://vinamilkyoko-creator.github.io/medupdate-ai/medupdate-v1.6.html#monitor'
TOPICS={'Sepsis':'sepsis|septic shock','ARDS / Ventilation':'ards|ventilation|respiratory distress','CPR':'cardiac arrest|resuscitation','Cardiovascular':'cardiovascular|myocardial|acute coronary|heart failure','Neurocritical':'stroke|brain injury|neurocritical','AKI / CRRT':'kidney injury|renal replacement|crrt','Trauma':'trauma|hemorrhage','Toxicology':'poisoning|toxicology','POCUS':'ultrasound','Infection':'infection|antibiotic|antimicrobial','Fluids / Electrolytes':'fluid therapy|electrolyte|hyponatremia','Critical care':'critical care|intensive care|emergency medicine'}

def get(endpoint, **params):
    time.sleep(.4)
    url=BASE+endpoint+'?'+urllib.parse.urlencode(dict(params,db='pubmed',retmode='json',tool='MedUpdatePersonal'))
    with urllib.request.urlopen(url,timeout=45) as r: return json.load(r)

def write(path, data):
    p=Path(path); tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(p)

def classify(title):
    return [k for k,v in TOPICS.items() if any(x in title.lower() for x in v.split('|'))] or ['Other / Khác']

def send(items):
    key=os.environ['ONESIGNAL_API_KEY']
    body=dict(app_id=APP,included_segments=['Subscribed Users'],target_channel='push',headings={'en':f'MedUpdate Guideline: {len(items)} tài liệu mới'},contents={'en':items[0]['title'][:150]},url=URL,idempotency_key=str(uuid.uuid5(uuid.NAMESPACE_URL,APP+'guidelines:'+','.join(sorted(a['id'] for a in items)))))
    req=urllib.request.Request('https://api.onesignal.com/notifications',data=json.dumps(body).encode(),headers={'Authorization':'Key '+key,'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=45) as r: result=json.load(r)
    if not result.get('id') or result.get('errors'): raise RuntimeError('OneSignal did not accept guideline notification')

def main():
    state=Path('guideline_seen.json'); feed=Path('guidelines.json')
    old=set(json.loads(state.read_text())) if state.exists() else None
    history={a['id']:a for a in json.loads(feed.read_text()).get('articles',[])} if feed.exists() else {}
    term='(guideline[pt] OR practice guideline[pt] OR consensus development conference[pt] OR guideline[ti] OR consensus statement[ti]) AND ("last 14 days"[edat])'
    result=get('esearch.fcgi',term=term,retmax=0)['esearchresult']; count=int(result['count']); ids=[]
    if count>5000: raise RuntimeError('Search exceeds safety limit; narrow date window')
    for start in range(0,count,200):
        ids.extend(get('esearch.fcgi',term=term,retstart=start,retmax=200,sort='pub date')['esearchresult']['idlist'])
    for start in range(0,len(ids),100):
        data=get('esummary.fcgi',id=','.join(ids[start:start+100]))['result']
        for i in data['uids']:
            a=data[i]; title=a.get('title',''); topics=classify(title)
            history[i]=dict(id=i,title=title,topics=topics,priority='Cấp cứu – Hồi sức' if topics!=['Other / Khác'] else 'Khác',journal=a.get('source',''),date=a.get('pubdate',''),types=a.get('pubtype',[]))
    fresh=[history[i] for i in set(ids) if i in history and old is not None and i not in old]
    order=lambda a:(a['priority']=='Khác',-int(a['id']))
    fresh.sort(key=order)
    if fresh and os.getenv('GUIDELINE_PUSH','false').lower()=='true': send(fresh)
    write(feed,dict(updated=dt.datetime.now(dt.timezone.utc).isoformat(),articles=sorted(history.values(),key=lambda a:-int(a['id']))[:2000],new_count=len(fresh)))
    write(state,sorted((old or set())|set(ids)))
    print(f'Guidelines: {len(ids)} found, {len(fresh)} new; baseline={old is None}')
if __name__=='__main__': main()
