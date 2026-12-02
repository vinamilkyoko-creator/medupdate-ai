import os
import json
import urllib.request
import urllib.parse
import datetime
import time
import uuid
from pathlib import Path

BASE = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
APP = '28017a7f-430b-4755-854b-9f13cb2f6da5'
URL = 'https://vinamilkyoko-creator.github.io/medupdate-ai/'
TOPICS = 'sepsis OR septic shock OR ARDS OR mechanical ventilation OR cardiac arrest OR resuscitation OR cardiovascular emergencies OR neurocritical care OR acute kidney injury OR CRRT OR trauma OR toxicology OR point of care ultrasound OR antibiotics OR fluid therapy OR electrolyte disorders OR critical care OR emergency medicine'


TOPIC_TERMS = {
    'sepsis': ['sepsis', 'septic shock'], 'respiratory': ['ards', 'respiratory distress syndrome', 'mechanical ventilation'],
    'resuscitation': ['cardiac arrest', 'resuscitation', 'cpr'], 'cardiovascular': ['myocardial infarction', 'cardiogenic shock', 'acute coronary', 'pulmonary embolism'],
    'neuro': ['stroke', 'neurocritical', 'intracranial', 'status epilepticus'], 'renal': ['acute kidney injury', 'crrt', 'renal replacement'],
    'infection': ['antibiotic', 'antimicrobial', 'infection'], 'trauma': ['trauma', 'hemorrhage'], 'toxicology': ['poisoning', 'toxicology', 'overdose'],
    'ultrasound': ['ultrasound', 'pocus'], 'fluids': ['fluid therapy', 'fluid resuscitation', 'electrolyte', 'hyponatremia', 'hyperkalemia']}


def select_notifications(articles, settings):
    mode = settings['mode']
    if mode not in ('priority', 'all', 'off'):
        raise ValueError('Invalid notification mode')
    if mode == 'off':
        return []
    if mode == 'all':
        return articles
    terms = [term for topic in settings['topics'] for term in TOPIC_TERMS[topic]]
    return [a for a in articles if a['priority'] in ('Cao', 'Quan trọng') and any(term in a['title'].lower() for term in terms)]


def get(endpoint, **params):
    time.sleep(0.4)
    query = urllib.parse.urlencode(dict(params, db='pubmed', retmode='json', tool='MedUpdatePersonal'))
    with urllib.request.urlopen(BASE + endpoint + '?' + query, timeout=60) as r:
        return json.load(r)


def search(term):
    for attempt in range(4):
        try:
            response = get('esearch.fcgi', term=term, retmax=200, sort='pub date')
            result = response.get('esearchresult', {})
            if not isinstance(result, dict) or 'count' not in result or not isinstance(result.get('idlist'), list) or result.get('ERROR') or response.get('error'):
                raise ValueError('Invalid PubMed response: ' + str(response)[:1000])
            count = int(result['count'])
            if count > 200:
                print('WARNING: query capped at 200')
            return result['idlist']
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            print(f'PubMed search attempt {attempt + 1}/4 failed: {exc}', flush=True)
            if attempt == 3:
                raise RuntimeError('PubMed search failed; existing feed and state preserved') from exc
            time.sleep(2 ** (attempt + 1))


def send(articles, settings):
    key = os.environ['ONESIGNAL_API_KEY']
    ids = ','.join(sorted(a['id'] for a in articles))
    body = dict(app_id=APP, included_segments=['Total Subscriptions'], target_channel='push', headings={'en': f'MedUpdate: {len(articles)} bài mới'}, contents={'en': ' | '.join(a['title'][:100] for a in articles[:max(1, min(3, int(settings['max_per_notification'])))])}, url=URL, idempotency_key=str(uuid.uuid5(uuid.NAMESPACE_URL, APP + ids)))
    req = urllib.request.Request('https://api.onesignal.com/notifications', data=json.dumps(body).encode(), headers={'Authorization': 'Key ' + key, 'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=30) as r:
        result = json.load(r)
    if not result.get('id') or result.get('errors'):
        raise RuntimeError('OneSignal did not accept notification: ' + str(result))
    print('Notification accepted:', result['id'])


def main():
    state = Path('seen_articles.json')
    old = json.loads(state.read_text(encoding='utf-8')) if state.exists() else None
    window = ' AND ("last 2 days"[edat])'
    critical = set(search('(' + TOPICS + ')' + window))
    general = set(search('(guideline[pt] OR randomized controlled trial[pt] OR meta-analysis[pt] OR systematic review[pt])' + window))
    ids = sorted(critical | general)
    articles = []
    for start in range(0, len(ids), 100):
        data = get('esummary.fcgi', id=','.join(ids[start:start+100]))['result']
        for i in data['uids']:
            a = data[i]
            types = ' '.join(a.get('pubtype', [])).lower()
            priority = 'Cao' if 'guideline' in types else 'Quan trọng' if any(t in types for t in ['randomized', 'meta-analysis', 'systematic review']) else 'Thông thường'
            articles.append(dict(id=i, title=a.get('title', ''), priority=priority, journal=a.get('source', ''), date=a.get('pubdate', '')))
    articles.sort(key=lambda a: ({'Cao': 0, 'Quan trọng': 1, 'Thông thường': 2}[a['priority']], a['id'] not in critical, -int(a['id'])))
    fresh = [a for a in articles if old is not None and a['id'] not in old]
    settings = json.loads(Path('notification_settings.json').read_text(encoding='utf-8'))
    selected = select_notifications(fresh, settings)
    print('Selected for push:', len(selected))
    if selected:
        try:
            send(selected, settings)
        except Exception as e:
            print('WARNING: OneSignal notification failed:', e)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    Path('feed.json').write_text(json.dumps(dict(updated=now, articles=articles), ensure_ascii=False, indent=2), encoding='utf-8')
    state.write_text(json.dumps(sorted(set(old or []) | set(ids)), indent=2), encoding='utf-8')
    print('Found', len(ids), 'new', len(fresh), 'baseline', old is None)


if __name__ == '__main__':
    main()
