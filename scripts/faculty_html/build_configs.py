"""Materialize the 27 reviewed HTML adapter configurations, without network calls."""
import json
from pathlib import Path
BASE=Path(__file__).resolve().parents[2]
AUDIT=BASE/'data/collection/2026-12-11/page_structure_audit'
# Scope, biography, education, research interests, research-entry selectors.
SETTINGS={
1:('main','#biography',None,None,None),
2:('main','.wfp-tabbed-navigation-section--overview',None,None,'.wfp-list--research'),
3:('.faculty-bio','.faculty-bio__overview',None,None,None),
4:('main','.bio-content',None,None,'.c-node-faculty__publications-content'),
5:('.page-profile-detail','.page-profile-detail__biography-body-copy',None,None,'.publication'),
7:('main','.ckeditor',None,None,'.node-teaser--publications'),
8:('#block-fuqua-content','.field--name-field-bio',None,None,None),
9:('main',None,'#section-academic-background','#section-research-interests',None),
10:('main',None,None,None,None),
12:('main','#pane-tab-biography',None,None,'.pub-wrap'),
15:('main',None,None,None,None),
16:('main',None,None,'.field--name-field-dm-research-interests','.paragraph--type--dm-publications'),
18:('.faculty-profile',None,'.faculty-profile__education-list','.faculty-profile-expertise',None),
19:('main','.wysiwyg-content',None,None,None),
20:('main',None,None,None,'.research-list li.module'),
22:('main',None,None,None,None),
24:('main','.profile-bio',None,None,None),
25:('main','#bio',None,None,None),
26:('main',None,None,None,None),
27:('main',None,None,None,None),
29:('main','.FacultyProfile__biography',None,None,None),
30:('#block-fcob-content',None,None,'.faculty-profile-expertise',None),
31:('main',None,None,None,'.details--publication'),
32:('ilw-profile',None,None,None,None),
33:('main','#extendedBio','#education',None,None),
34:('main','.field--name-field-az-body','.field--name-field-az-degrees',None,None),
35:('main','.wp-block-amp-profile-bio',None,None,None),
}

def main():
 out=BASE/'scripts/faculty_html/schools';out.mkdir(exist_ok=True)
 for s in json.loads((AUDIT/'classification.json').read_text())['schools']:
  if s['family']!='html':continue
  scope,bio,edu,interest,works=SETTINGS[s['school']]
  d={'school':s['school'],'school_name':s['university_school'],'example_name':s['example_name'],
     'example_url':s['analysis_url'],'scope':scope,'about':bio,'education':edu,
     'research_interests':interest,'work_cards':works,'work_region':{5:'#publications-chapter',12:'#pane-tab-publications',20:'.research-list',30:None}.get(s['school']),'photo_selector':{3:'.faculty-bio__headshot img',9:'picture img',19:'.bound-extrawide .image img',34:'.field--name-field-az-media-image img'}.get(s['school']),'review_notes':s['implementation_notes']}
  (out/f"{s['school']:02}.json").write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
 print('27 HTML school configurations written')
if __name__=='__main__':main()
