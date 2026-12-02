"""Server-side personal PubMed monitor. No patient data."""
import json, datetime
from pathlib import Path
from check_updates import search, get, send

def read(p, default):
    return json.loads(p.read_text()) if p.exists() else default

def write(p, value):
    tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)); tmp.replace(p)

def main():
    cfg=read(Path('monitor_settings.json'), {'enabled':False})
    result=Path('monitor_results.json'); state=Path('monitor_seen.json')
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    if cfg.get('enabled') is not True:
        write(result,dict(enabled=False,updated=now,groups=[])); return
    topics=cfg['topics']
    if not isinstance(topics,list) or not 1<=len(topics)<=10: raise ValueError('1–10 topics required')
    groups=[]; unique={}
    for t in topics:
        name,q=t['name'],t['query']
        if not isinstance(name,str) or not isinstance(q,str) or not name.strip() or not 1<=len(q.strip())<=500: raise ValueError('Invalid topic')
        ids=search('('+q+') AND ("last 7 days"[edat])')
        articles=[]
        for i in range(0,len(ids),100):
            data=get('esummary.fcgi',id=','.join(ids[i:i+100]))['result']
            for uid in data['uids']:
                a=dict(id=uid,title=data[uid].get('title','')); articles.append(a); unique[uid]=a
        groups.append(dict(name=name,articles=articles))
    old=set(read(state,[])); fresh=[a for uid,a in unique.items() if uid not in old]
    write(result,dict(enabled=True,updated=now,groups=groups))
    if old and fresh and cfg.get('push') is True:
        send(fresh,{'max_per_notification':3})
    write(state,sorted(old|set(unique)))
    print('Monitor:',len(unique),'articles;',len(fresh),'new')
if __name__=='__main__': main()
