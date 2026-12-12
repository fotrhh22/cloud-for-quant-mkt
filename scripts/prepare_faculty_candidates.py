"""Extract profile URLs from collected official lists; no Quant inference here."""
import json
import hashlib
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path('data/collection/2026-12-10')
PATTERNS = {
    1:r'/faculty/directory/[a-z]/',2:r'marketing.wharton.upenn.edu/profile/',
    3:r'/academics-research/faculty/[^/]+',4:r'/faculty-research/faculty/(?!academic|awards|conferences|seminars|in-memoriam)[a-z][a-z-]+$',
    5:r'mitsloan.mit.edu/faculty/directory/',6:r'business.columbia.edu/faculty/people/',
    7:r'som.yale.edu/faculty-research/faculty-directory/[^/]+',8:r'fuqua.duke.edu/faculty/',
    9:r'stern.nyu.edu/faculty/bio/',10:r'haas.berkeley.edu/faculty/[^/]+',
    11:r'hbs.edu/faculty/Pages/profile.aspx',12:r'anderson.ucla.edu/faculty-and-research/marketing/faculty/',
    13:r'michiganross.umich.edu/faculty-research/faculty/',14:r'scholars.cmu.edu/[0-9]+-',
    15:r'business.cornell.edu/profiles/[^/]+',16:r'simon.rochester.edu/(faculty|people)/[^/]+',
    17:r'mccombs.utexas.edu/faculty-and-research/faculty-directory/profile',
    18:r'foster.uw.edu/faculty-research/directory/[^/?#]+',19:r'kenan-flagler.unc.edu/faculty/directory/[^/]+',
    20:r'marshall.usc.edu/(departments/marketing/)?personnel/[^/]+',
    21:r'carlsonschool.umn.edu/(faculty|people)/[^/]+',22:r'olin.washu.edu/faculty/[^/]+',
    23:r'(profiles.utdallas.edu|jindal.utdallas.edu/faculty)/',24:r'rhsmith.umd.edu/directory/[^/?#]+',
    25:r'(directory/bio.php|apps.it.purdue.edu/Directory|business.purdue.edu/faculty/[^/]+)',
    26:r'rady.ucsd.edu/faculty-research/faculty/[^/]+.html',27:r'(directory.smeal.psu.edu/[a-z0-9]+|smeal.psu.edu/directory/person/[^/]+)',
    28:r'business.wisc.edu/directory/profile/',29:r'warrington.ufl.edu/directory/[^/]+',
    30:r'fisher.osu.edu/people/',31:r'mays.tamu.edu/directory/[^/]+',32:r'giesbusiness.illinois.edu/profile/[^/]+',
    33:r'kelley.iu.edu/faculty-research/faculty-directory/profile.html\?id=',34:r'eller.arizona.edu/(people|person)/[^/]+',
    35:r'bu.edu/questrom/profiles/[^/]+',
}

def clean_url(url):
    u=urlsplit(url)
    return urlunsplit((u.scheme,u.netloc,u.path.rstrip('/'),u.query,''))

def name_from_url(url):
    return urlsplit(url).path.rstrip('/').rsplit('/',1)[-1].replace('-',' ').title()

def main():
    candidates={}
    # Preserve IDs already referenced by raw captures; append new discoveries stably.
    for filename in ('faculty_requests.json','faculty_extra_requests.json','last_profile_requests.json','rendered_requests.json','final_requests.json'):
        path=ROOT/filename
        if path.exists():
            for row in json.loads(path.read_text()):
                candidates.setdefault((row['school'],clean_url(row['url'])),row)
    def new_id(school,url):
        return f'{school:02}-url-'+hashlib.sha256(url.encode()).hexdigest()[:12]
    pages=list((ROOT/'directories').glob('*.json'))+list((ROOT/'supplements').glob('[0-9]*.json'))
    for path in pages:
        d=json.loads(path.read_text()); school=int(path.stem[:2]); text=d.get('text','')
        for link in d.get('links',[]):
            url=clean_url(link['url']); label=link['text'].strip()
            if not re.search(PATTERNS[school],url):continue
            if school==17 and 'Marketing' not in label:continue
            if school==19 and 'Marketing' not in label:continue
            guessed=name_from_url(url)
            name=label if label and label.lower() not in ('profile','view profile','read bio','learn more') else guessed
            if school==31:
                # Full business-school directory; only entries near an explicit Marketing title.
                headings=[h['text'] for h in d.get('headings',[]) if h['text'].lower().replace('.','').replace(' ','-') in url.lower()]
                if headings:
                    name=headings[-1]
                idx=text.find(name)
                if idx<0 or not re.search('Marketing',text[idx:idx+230]):continue
            key=(school,url)
            candidates.setdefault(key,{'id':new_id(school,url),'school':school,'url':url,'listing_name':name,'listing_sources':[]})
            if str(path) not in candidates[key]['listing_sources']:
                candidates[key]['listing_sources'].append(str(path))
    for row in json.loads((ROOT/'search_discoveries.json').read_text()):
        school=row['school'];url=clean_url(row['url'])
        if not re.search(PATTERNS[school],url):continue
        key=(school,url)
        candidates.setdefault(key,{'id':new_id(school,url),'school':school,'url':url,'listing_name':row['title'].split(' | ')[0].split(' - ')[0],'listing_sources':['search_discoveries.json']})
    rows=list(candidates.values())
    (ROOT/'faculty_requests.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    for i in range(1,36):print(i,sum(x['school']==i for x in rows))
    print('TOTAL',len(rows))

if __name__=='__main__':main()
