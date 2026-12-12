"""Preserve indexed official-page captures separately from direct HTTP snapshots."""
import hashlib,json,re
from pathlib import Path

ROOT=Path('data/collection/2026-12-10')
def main():
    rows=[];files=list((ROOT/'verification').glob('*.txt'))+[ROOT/'web_fallback_details.txt',ROOT/'web_final_profiles.txt',ROOT/'web_directory_fallbacks.txt',ROOT/'web_extra_quant.txt']
    for file in files:
        raw=file.read_text()
        if not ('cite' in raw or '[wordlim:' in raw):continue
        for block in re.split(r'-{30,}\n',raw):
            block=block.strip()
            m=re.match(r'([^\n]*)\((https?://[^\n)]+)\)\n',block)
            if not m:continue
            title,url=m.groups()
            # Indexed PDF excerpts are evidence too; this does not download PDF bytes.
            lines=block.splitlines()[2:];body=[]
            for line in lines:
                if re.search('Source: (?:open|click)|URL .*not accessible|^Internal Error',line):continue
                line=re.sub(r'^L\d+: ?', '',line)
                line=re.sub(r'【\d+†([^】]+)】',r'\1',line)
                body.append(line)
            text='\n'.join(body).strip()
            if len(text)<150:continue
            title=title.strip() or next((l.lstrip('# ').strip() for l in text.splitlines() if l.startswith('#')),url)
            rows.append(dict(id='indexed-'+hashlib.sha256((str(file)+url).encode()).hexdigest()[:12],url=url,title=title,text=text,access_method='web_indexed_capture',raw_evidence_file=str(file),content_sha256=hashlib.sha256(text.encode()).hexdigest(),checked_on='2026-12-10',limitations='Search/indexed rendering may differ from live HTML; current role and dates require source comparison.'))
    (ROOT/'verification/web_profile_captures.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');print('Normalized',len(rows),'indexed page blocks; raw evidence retained separately.')
if __name__=='__main__':main()
