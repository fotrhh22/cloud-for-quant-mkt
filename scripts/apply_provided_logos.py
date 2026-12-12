"""Use user-provided brand images without changing the originals or fetching URLs."""
import hashlib,json,shutil
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
MAPPING={1:'booth.png',2:'Wharton-Logo-RGB.png',3:'images.png',4:'Stanford_GSB_Logo.png',5:'sloan.webp',6:'columbia.png',7:'Yale_School_of_Management_Logo.jpeg',8:'duke.png',9:'nyu.png',10:'Berkeley-Haas_School_of_Business_Logo.svg.webp',11:'hbs.jpg',12:'ucla.png',13:'mross.png',14:'carnegie.png',15:'cornell.png',16:'rochester.png',17:'utaustin.png',18:'foster.png',19:'unc.png',20:'marshall.png',21:'minn.jpeg',22:'olin.png',23:'dallas.png',24:'maryland.png',25:'purude.png',26:'sandiego.jpg',27:'penn state.png',28:'wisconsin.png',29:'florida.png',30:'ohio.png',31:'tamu.png',32:'uiuc.png',33:'indiana.png',34:'arizona.png',35:'bu.png'}
def main():
 path=BASE/'data/university_logos.json';rows=json.loads(path.read_text());out=BASE/'public/university-logos/provided';out.mkdir(parents=True,exist_ok=True)
 for r in rows:
  s=r['school']
  if s not in MAPPING:continue
  src=BASE/'pic'/MAPPING[s];data=src.read_bytes();dest=out/f'u{s}{src.suffix.lower()}';shutil.copyfile(src,dest)
  r.update(local_url='/university-logos/provided/'+dest.name,source_file=str(src.relative_to(BASE)),source_type='user_provided_file',source_url=None,source_page=None,alt=f'User-provided school logo {s}',kind='user_provided_brand_asset',dark_background=False,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),status='provided')
 path.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'provided_logos':len(MAPPING),'retained_existing':[],'original_files_changed':False}))
if __name__=='__main__':main()
