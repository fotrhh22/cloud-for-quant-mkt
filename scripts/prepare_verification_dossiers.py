"""Prepare compact human-review excerpts; no classification or inclusion decisions."""
import json
import re
from pathlib import Path
from build_census_audit import norm,matches

ROOT=Path('data/collection/2026-12-10')
def main():
    out=ROOT/'verification';out.mkdir(exist_ok=True)
    nominations=json.loads((ROOT/'quant_review_names.json').read_text());rows=[]
    for p in sorted((ROOT/'profiles').glob('*.json')):
        d=json.loads(p.read_text());t=d.get('text','');s=d['school']
        if not t:continue
        titles=[h['text'] for h in d.get('headings',[]) if h['level']=='h1']
        title=next((h for h in titles if 1<len(h.split())<8 and not any(v in h.lower() for v in ['directory','leaving','faculty','marketing','department'])),None)
        name=title or d.get('listing_name','').split(' | ')[0]
        if s==18:name=t.splitlines()[0].split(' | ')[0]
        if s==24:name=name.replace(' Directory Page','')
        positions=[m.start() for m in re.finditer(re.escape('\n'+name+'\n'),t)] if name else []
        start=positions[0] if positions else 0
        section=t[start:start+6500]
        ranklines=[line for line in section.splitlines() if re.search(r'\bprofessor\b|lecturer|emerit|instructor|phd student',line,re.I) and len(line)<210]
        phrases=[]
        for line in section.splitlines():
            if len(line)>65 and re.search(r'research.{0,35}(focus|interest|stud|examin|use|develop|primar|integrat|appl)|\b(?:he|she) (?:studies|uses|develops)|\bquantitative marketing\b|empirical modeler',line,re.I):
                if not re.search('globally recognized faculty|research opportunities|Skip to',line,re.I):phrases.append(line)
        nominated=next((n for n in nominations[str(s)] if matches(n,name)),None)
        rows.append({'school':s,'name':name,'nomination':nominated,'file':str(p),'url':d['url'],'title_candidates':ranklines[:3],'research_candidates':phrases[:3],'section_excerpt':section[:1800]})
    (out/'dossiers.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    for s in range(1,36):
        entries=[r for r in rows if r['school']==s];lines=[]
        seen=set()
        for r in entries:
            key=norm(r['name'])
            if key in seen:continue
            seen.add(key)
            lines.append(f"{Path(r['file']).stem} | {r['name']} | {' / '.join(r['title_candidates'])[:300]} | {'NOM' if r['nomination'] else 'OTHER'}")
            lines.append((' / '.join(r['research_candidates']) or r['section_excerpt'])[:1100])
        (out/f'{s:02}.txt').write_text('\n'.join(lines)+'\n')
    print(f'Prepared {len(rows)} page dossiers; no approval decisions made.')
if __name__=='__main__':main()
