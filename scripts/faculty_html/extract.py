"""Deterministic source extraction. Missing fields remain null; no AI or degree inference."""
import re
import unicodedata
from urllib.parse import urljoin, urlparse
from .dom import DOM, Node, HIDDEN

CITATION=re.compile(r'\b(?:19|20)\d{2}\b|forthcoming|working paper|in press|journal|science|review|proceedings|doi',re.I)
DEGREE=re.compile(r'\b(?:Ph\s*\.?\s*D\.?|Philosophy|doctorate|bachelor|master[’\x27]?s|[BM]\.?[AS]\.?|MBA|MPhil|MSc|BSc)\b',re.I)
RANK=re.compile(r'\b(?:(?:assistant|associate|full|university|distinguished|emeritus|visiting|adjunct|teaching)\s+)?professor\b',re.I)
LABELS={
 'about':r'^(?:biography|bio|background|profile|overview|about(?: .*)?)$',
 'education':r'^(?:education|academic degrees|degrees|academic background|educational background)$',
 'research_interests':r'^(?:research interests?|teaching / research interests|expertise(?: and research interests)?|areas? of expertise|research areas|expertise and interest areas)$',
 'faculty_keywords':r'^keywords?$',
 'publications':r'^(?:publications|published papers|journal articles|articles|selected (?:papers and publications|publications)|recent publications|other publications|conference proceeding publications|journal article publications)$',
 'working_papers':r'^working papers?$',
}

def uniq(values):return list(dict.fromkeys(v for v in values if v))
def select(root,selector):return root.select(selector) if selector else []
def ancestors(n):
 while n:
  yield n;n=n.parent

def section(root,label):
 """Collect text in document order between semantic labels, excluding nested scripts/nav."""
 flat=list(root.walk()); result=[]
 for pos,n in enumerate(flat):
  if n.tag not in {'h2','h3','h4','h5','h6','button','div','span'}:continue
  if not re.fullmatch(LABELS[label],n.text(),re.I):continue
  if any(a.tag in {'nav','footer'} for a in ancestors(n)):continue
  if label=='faculty_keywords' and any(re.search(r'publication|paper|citation|research-desc',a.describe(),re.I) for a in ancestors(n)):continue
  # Prefer actual headings, field labels and accordion buttons over menu text.
  if n.tag in {'div','span'} and not re.search(r'label|title',n.describe(),re.I):continue
  if n.parent and re.fullmatch(LABELS[label],n.parent.text(),re.I) and n.parent.tag=='button':continue
  level=int(n.tag[1]) if re.fullmatch('h[2-6]',n.tag) else 3
  end=len(flat)
  container=n.parent
  if container and container is not root and len(container.text())>len(n.text())+10:
   contained=list(container.walk())
   end=min(end,max(flat.index(x) for x in contained if x in flat)+1)
  for j in range(pos+1,end):
   x=flat[j]
   if re.fullmatch('h[1-6]',x.tag) and int(x.tag[1])<=level:
    end=j;break
   if x.tag in {'button','div'} and ('field__label' in x.describe() or 'accordion__title' in x.describe()):
    end=j;break
  region=set(flat[pos+1:end]); nodes=[]
  for x in flat[pos+1:end]:
   if x.tag in HIDDEN or any(a.tag in HIDDEN|{'nav','footer'} for a in ancestors(x)):continue
   if not all(d in region for d in x.walk()): continue
   parent_complete=x.parent in region and all(d in region for d in x.parent.walk())
   if not parent_complete and x not in set(n.walk()): nodes.append(x)
  if nodes:result.append((n.text(),nodes))
 return result

def payload_nodes(nodes):
 """Deduplicate nested candidates; keep source blocks for later normalized mapping."""
 chosen=[]
 for n in nodes:
  if not n.text():continue
  if any(a in nodes for a in list(ancestors(n))[1:]):continue
  chosen.append(n)
 return chosen

def values(nodes):
 return uniq(n.text() for n in payload_nodes(nodes))

def extract(html,config,name,url):
 root=DOM(html).root
 scopes=select(root,config['scope'])
 scope=scopes[0] if scopes and scopes[0].text() else next((n for n in select(root,'main') if n.text()),root)
 # Never accept a department directory as a valid individual faculty profile.
 normalize=lambda v: ''.join(c for c in unicodedata.normalize('NFKD',v) if not unicodedata.combining(c)).lower()
 tokens=re.findall('[a-z]+',normalize(name)); surname=tokens[-1] if tokens else ''
 identity=[n for n in root.walk() if n.tag == 'h1' and surname in re.findall('[a-z]+',normalize(n.text())) and len(n.text())<100]
 identity=[n for n in identity if all(t in re.findall('[a-z]+',normalize(n.text())) for t in tokens if len(t)>1)] or identity
 if config['school']==35 and not identity:
  identity=[n for n in scope.select('.wp-block-post-title') if all(t in re.findall('[a-z]+',normalize(n.text())) for t in tokens)]
 display=identity[0].text() if identity else None
 # Foster uses a non-heading name. Match the exact name in a small semantic node.
 if config['school']==18 and not display:
  exact=[n for n in scope.walk() if len(n.text())<100 and all(t in re.findall('[a-z]+',normalize(n.text())) for t in tokens)]
  exact=sorted(exact,key=lambda n:len(n.text()),reverse=True)
  display=exact[-1].text() if exact else None
 fields={}; sections={}
 for field in ('about','education','research_interests','faculty_keywords'):
  direct=select(scope,config.get(field)); grouped=section(scope,field)
  if field=='about' and config['school']==7:direct=direct[:1]
  nodes=direct or [n for _,ns in grouped for n in ns]
  text=values(nodes)
  fields[field]=text or None
  sections[field]=[{'label':l,'text': ' '.join(values(ns))} for l,ns in grouped if values(ns)]
 # Unlabelled profile biographies are school-scoped, not arbitrary page text.
 if not fields['about']:
  ps=[n for n in scope.select('p') if len(n.text())>100 and (surname in n.text().lower() or re.search(r'^(?:His |Her |He |She |Prior |I am|Professor )',n.text()))]
  ps=[n for n in ps if not any(re.search(r'publication|news|award|course',a.describe(),re.I) for a in ancestors(n))]
  fields['about']=values(ps[:6]) or None
 # Work cards are extracted only inside explicit publication/working-paper sections.
 works=[]
 direct_works=select(scope,config.get('work_cards'))
 region_scope=select(scope,config.get('work_region'))
 work_scope=region_scope[0] if region_scope else scope
 for kind in ('publications','working_papers'):
  groups=section(work_scope,kind)
  if kind=='publications' and direct_works:groups=[('Publications',direct_works)]
  for label,nodes in groups:
   region=[n for top in nodes for n in top.walk()]
   cards=[n for n in region if config.get('work_cards') and n.matches(config['work_cards'])]
   if not cards:
    cards=[n for n in region if n.tag=='li' and len(n.text())>35 and CITATION.search(n.text())]
   if not cards:
    cards=[n for n in region if n.tag=='p' and len(n.text())>45 and CITATION.search(n.text())]
   if not cards:
    cards=payload_nodes(nodes)
   for n in payload_nodes(cards):
    raw=n.text()
    if len(raw)<35:continue
    if not CITATION.search(raw) and kind!='working_papers' and not direct_works:continue
    title_nodes=[x for x in n.walk() if x.tag in {'h3','h4','summary'}]
    title_nodes += select(n,'.field--name-field-dm-publication-title') + select(n,'.publication__main-title')
    links=[{'text':a.text(),'url':urljoin(url,a.attrs['href'])} for a in n.select('a') if a.attrs.get('href') and urlparse(urljoin(url,a.attrs['href'])).scheme in {'http','https'}]
    dois=uniq(re.findall(r'10\.\d{4,9}/[^\s<>"\x27]+',raw+' '+' '.join(a['url'] for a in links)))
    entry_kind=kind
    if direct_works:
     preceding=list(scope.walk()); stop=preceding.index(n)
     for prior in reversed(preceding[:stop]):
      if re.fullmatch('h[2-6]',prior.tag) and re.fullmatch(LABELS['working_papers'],prior.text(),re.I):entry_kind='working_papers';break
      if re.fullmatch('h[2-6]',prior.tag) and re.fullmatch(LABELS['publications'],prior.text(),re.I):break
    works.append({'section':entry_kind,'source_label':label,'title':title_nodes[0].text() if title_nodes else None,
      'citation_raw':raw,'links':links,'doi_candidates':dois,'source_url':url,'normalization_status':'raw_source_entry'})
 seen=set(); works=[w for w in works if not(w['citation_raw'] in seen or seen.add(w['citation_raw']))]
 # Education in biography is retained as evidence, never guessed into institutions/dates.
 about=' '.join(fields['about'] or [])
 sentences=re.split(r'(?<=[.!?])\s+(?=[A-Z])',about)
 edu_mentions=[t for t in sentences if DEGREE.search(t)]
 photos=[]
 for n in root.select('img'):
  alt=n.attrs.get('alt') or ''
  if surname and surname in normalize(alt):
   raw=n.attrs.get('data-src') or n.attrs.get('data-lazy-src') or n.attrs.get('src')
   if raw and not raw.startswith('data:'):photos.append({'url':urljoin(url,raw.strip()),'alt':alt})
 if not photos and display and config.get('photo_selector'):
  for n in scope.select(config['photo_selector'])[:1]:
   raw=n.attrs.get('data-src') or n.attrs.get('src')
   if raw and not raw.startswith('data:'):photos.append({'url':urljoin(url,raw.strip()),'alt':n.attrs.get('alt') or '', 'match_basis':'reviewed_profile_photo_selector'})
 if config['school']==31 and not photos:
  for n in root.select('img'):
   raw=n.attrs.get('src') or ''
   if surname in raw.lower():photos.append({'url':urljoin(url,raw),'alt':n.attrs.get('alt') or '', 'match_basis':'profile_image_filename'})
 links={k:[] for k in ['cv','personal','google_scholar','orcid']}
 for a in scope.select('a'):
  href=a.attrs.get('href') or '';text=a.text(); full=urljoin(url,href)
  if urlparse(full).scheme not in {'http','https'}:continue
  for k,ok in {
   'cv':bool(re.search(r'\bcv\b|curriculum|vita\b|vitae|resume',text,re.I)),
   'personal':bool(re.search(r'personal|homepage|website|visit website',text,re.I)),
   'google_scholar':'scholar.google.' in full,
   'orcid':'orcid.org/' in full}.items():
   if ok and full not in links[k]:links[k].append(full)
 title_candidates=[]
 for h in identity[:1]:
  for ancestor in list(ancestors(h))[1:4]:
   small=[x.text() for x in ancestor.walk() if x.tag in {'h2','h3','h4','p','div','li','span'} and len(x.text())<250 and RANK.search(x.text())]
   if small:title_candidates=uniq(small);break
 if config['school']==3:title_candidates=values(select(scope,'.faculty-bio__title'))
 if config['school']==35:title_candidates=values(select(scope,'.wp-block-amp-profile-position'))
 if config['school']==18:title_candidates=values(select(scope,'.faculty-profile__position-item'))
 issues=[]
 if not display:issues.append('identity_not_confirmed')
 if not fields['about']:issues.append('about_not_found')
 if not photos:issues.append('name_matched_photo_not_found')
 return {'name_expected':name,'name_on_page':display,'identity_confirmed':bool(display),
   'source_url':url,'school':config['school'],'title_candidates_raw':title_candidates,
   **fields,'education_mentions_in_about':edu_mentions,'education_normalization_status':'raw_evidence_not_degree_records',
   'works':works,'photo_urls':list({p['url']:p for p in photos}.values()),'links':links,
   'field_availability':{k:('extracted' if v else 'not_found_in_inspected_html') for k,v in fields.items()},
   'field_sections':sections,'issues':issues,'extraction_status':'needs_review' if issues else 'extracted',
   'scope_selector':config['scope'],'scope_matched':bool(scopes)}
