"""Fetch a complete publication snapshot from the public INSPIRE REST API."""
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ROOT / 'settings.json'
DEST = ROOT / 'data/papers.json'
API = 'https://inspirehep.net/api/literature'

def read_json(url):
    request = Request(url, headers={'Accept':'application/json','User-Agent':'AcademicPersonalSite/1.0'})
    with urlopen(request, timeout=45) as response:
        return json.load(response)

def name(fullname):
    if ',' in fullname:
        last, first = fullname.split(',', 1)
        return f'{first.strip()} {last.strip()}'
    return fullname

def normalize(hit):
    m = hit['metadata']
    titles = m.get('titles') or []
    if not titles or not titles[0].get('title'):
        raise ValueError('Missing title in INSPIRE record')
    date = m.get('earliest_date') or m.get('preprint_date') or ''
    pub = next((p for p in (m.get('publication_info') or []) if p.get('journal_title')), {})
    if not date and pub.get('year'):
        date = str(pub['year'])
    journal = pub.get('journal_title','')
    if journal:
        journal += (' ' + str(pub['journal_volume'])) if pub.get('journal_volume') else ''
        journal += (' (' + str(pub['year']) + ')') if pub.get('year') else ''
        location = pub.get('artid') or pub.get('page_start') or ''
        if pub.get('page_start') and pub.get('page_end') and not pub.get('artid'):
            location = f"{pub['page_start']}–{pub['page_end']}"
        journal += (', ' + str(location)) if location else ''
    arxiv = (m.get('arxiv_eprints') or [{}])[0]
    categories = arxiv.get('categories') or []
    dois = m.get('dois') or [{}]
    return {'id':int(hit['id']), 'title':titles[0]['title'],
            'authors':[name(a['full_name']) for a in m.get('authors',[]) if a.get('full_name')],
            'date':date, 'arxiv':arxiv.get('value',''), 'category':categories[0] if categories else '',
            'categories':categories, 'keywords':[k.get('value','') for k in (m.get('keywords') or []) if isinstance(k,dict) and k.get('value')],
            'journal':journal, 'doi':dois[0].get('value',''),
            'status':'Published' if journal else 'Preprint' if arxiv.get('value') else 'Record'}

def fetch(author):
    papers = {}
    page = 1
    while True:
        url = API + '?' + urlencode({'q':'a ' + author, 'sort':'mostrecent', 'size':100, 'page':page})
        data = read_json(url)
        h = data['hits']
        total = h.get('total')
        if isinstance(total,dict):
            total = total.get('value')
        batch = h['hits']
        for hit in batch:
            p = normalize(hit)
            papers[p['id']] = p
        if not batch or (isinstance(total,int) and len(papers)>=total) or len(batch)<100:
            break
        page += 1
        if page > 100:
            raise RuntimeError('Pagination did not finish')
    if not papers:
        raise RuntimeError('INSPIRE returned no records; refusing to overwrite the previous publication list.')
    return sorted(papers.values(), key=lambda p:p['date'], reverse=True)

def main():
    author = json.loads(SETTINGS.read_text())['inspire_author']
    papers = fetch(author)
    snapshot = {'source':'INSPIRE-HEP','updated':datetime.now(timezone.utc).date().isoformat(),'papers':papers}
    temp = DEST.with_suffix('.tmp')
    temp.write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    temp.replace(DEST)
    print(f'Synced {len(papers)} publication records for {author}.')

if __name__ == '__main__':
    main()
