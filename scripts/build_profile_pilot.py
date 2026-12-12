"""Build a reviewed example from fetched official/personal HTML evidence.

Education mappings are explicit reviewer decisions, not a general-purpose parser.
No missing dates, faculty-level keywords, or research IDs are fabricated.
"""
import json
import re
from pathlib import Path

ROOT=Path('data/collection/2026-12-10')

def build():
    official=json.loads((ROOT/'supplements/pilot-official.json').read_text())
    personal=json.loads((ROOT/'supplements/pilot-personal.json').read_text())
    text=official['text']
    start=text.index('Giovanni Compiani’s research')
    about=text[start:text.index('Academic Areas',start)].strip()
    education_quote=next(line for line in text.splitlines() if line.startswith('Compiani earned PhD'))
    interests=next(line for line in personal['text'].splitlines() if line.startswith('A key objective'))
    photo=next(i['src'] for i in official['images'] if i.get('alt')=='Giovanni Compiani' and i.get('src'))
    cv=next(a['url'] for a in personal['links'] if a['text']=='View my CV')
    scholar=next(a['url'] for a in personal['links'] if 'scholar.google.com/citations' in a['url'])
    works=[a for a in personal['links'] if a['text'].startswith('"') and a['text'].endswith('"')]
    entries=[]
    for i,link in enumerate(works):
        start=personal['text'].index(link['text'])
        end=personal['text'].find(works[i+1]['text'],start+1) if i+1<len(works) else len(personal['text'])
        block=personal['text'][start:end].strip()
        # Avoid attaching the next section heading to the last working paper.
        block=block.split('\nPublications\n')[0]
        citation=block.split('[abstract]')[0].strip()
        keyword_match=re.search(r'Keywords[:.]\s*(.+)',block)
        before=personal['text'][:start]
        section='working_papers' if before.rfind('Working Papers')>before.rfind('Publications') else 'publications'
        # Conference acceptance is not the paper's release/publication date.
        years=re.findall(r'\b(?:19|20)\d{2}\b',citation) if section=='publications' else []
        abstract=block.split('[abstract]',1)[1].split('Keywords:',1)[0].strip() if '[abstract]' in block else None
        entries.append({'entry_key':f'work-{i+1:02}','title':link['text'].strip('"'),'url':link['url'],
            'section':section,'version_type':'working_paper' if section=='working_papers' else ('accepted' if 'Forthcoming' in citation else 'published'),
            'year':int(years[0]) if years else None,'date_precision':'year' if years else 'unknown',
            'citation_raw':citation,'abstract':abstract,
            'keywords_raw':[x.strip() for x in keyword_match.group(1).split(',')] if keyword_match else [],
            'keyword_scope':'research_work','source_url':personal['url']})
    education=[{'degree':degree,'degree_level':level,'institution':school,'field':'Economics','graduation_year':None,
        'extracted_from':'about','evidence':education_quote,'source_url':official['url']}
        for degree,level,school in [('PhD','doctorate','Yale University'),('MPhil','masters','Yale University'),
            ('MA','masters','Yale University'),('MSc','masters','Bocconi University'),('BSc','bachelors','Bocconi University')]]
    observations=[
        ('name','found','Official profile H1 and personal site agree.'),
        ('rank','found','Associate Professor of Marketing on the official profile; personal site agrees.'),
        ('about','found','Official Biography contains research overview, education and a former appointment.'),
        ('education','found','Five degrees explicitly listed in Biography; no Education section required.'),
        ('graduation_years','not_found_in_inspected_source','Not specified in the two inspected HTML pages; CV linked but not parsed.'),
        ('research_interests_section','not_found_in_inspected_source','No separately labeled Research Interests heading; research focus is described in prose.'),
        ('research_focus_prose','found','Personal introductory paragraph states quantitative marketing / industrial organization / unstructured data.'),
        ('faculty_keywords_section','not_found_in_inspected_source','No standalone faculty Keywords section. Paper-level keywords must not be copied as self-declared faculty interests.'),
        ('work_keywords','found','Keywords occur under individual working papers/publications.'),
        ('publications','found','Individual titles, coauthor text, publication labels, years where present and abstracts are in personal HTML.'),
        ('working_papers','found','Three Working Papers with abstract text; dates are not uniformly specified.'),
        ('photo_url','found','Official image alt matches the professor; URL collected, file not mirrored.'),
        ('cv','link_found_not_parsed','PDF link collected; PDF content is outside this HTML-only pilot.'),
        ('google_scholar','found','Public identifier link collected, Scholar not scraped.'),
        ('orcid_on_site','not_found_in_inspected_source','Not found on these two HTML pages; API candidate is a separate assertion.'),
        ('doi_on_site','not_found_in_inspected_source','No DOI extracted from inspected research entry metadata; Crossref used for a separate comparison.'),
    ]
    result={'checked_on':'2026-12-10','name':'Giovanni Compiani','university_scope_order':1,
        'rank':'Associate Professor of Marketing','research_class':'quant','classification_basis':'Official biography explicitly states quantitative marketing and industrial organization.',
        'official_profile':official['url'],'personal_site':personal['url'],'about':about,'education':education,
        'research_focus_prose':interests,'research_interests_raw':None,'faculty_keywords_raw':None,
        'photo_url':photo,'cv_url':cv,'google_scholar_url':scholar,'works':entries,
        'observations':[{'field':f,'status':s,'detail':d} for f,s,d in observations],
        'notes':['Availability is scoped to inspected sources, not proof the information is impossible to obtain.',
            'An extended abstract accepted at EC 2026 is not a verified publication date.',
            'Forthcoming inside Publications maps to accepted, not automatically published.',
            'One faculty profile can contain multiple masters-level degrees from the same institution.']}
    (ROOT/'pilot_compiani.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({'degrees':len(education),'works':len(entries),'working_papers':sum(x['section']=='working_papers' for x in entries),
        'works_with_keywords':sum(bool(x['keywords_raw']) for x in entries),'fields':len(observations)},indent=2))

if __name__=='__main__':build()
