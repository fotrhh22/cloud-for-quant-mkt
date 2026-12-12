import concurrent.futures,json,re
from openalex_client import api,ROOT
from collect_openalex_research import title_match,norm
OUT=ROOT/'data/openalex_resolution';W=OUT/'work_responses';W.mkdir(exist_ok=True)
SEEDS={
'Sanjay Dhar':['10.1287/mksc.2022.1362','10.1016/j.jretai.2022.02.006'],
'John Hauser':['Identifying Customer Needs from User-Generated Content','Recommending Products When Consumers Learn their Preferences'],
'Vishal Singh':['Market Structure and Competition in the Retail Discount Industry','Spatial competition with endogenous location choices'],
'Guangying Chen':['The Impact of a More Diversified Recommender System on Digital Platforms','A New Estimator for Encouragement Design in Randomized Controlled Trials'],
'Yingkang Xie':['High-Energy Ad Content: A Large-Scale Investigation of TV Commercials'],
'Behnam Mohammadi':['Regulating Explainable Artificial Intelligence XAI May Harm Consumers','Creativity Has Left the Chat: The Price of Debiasing Language Models'],
'Peter Lee':['Artificial Intelligence applications to customer feedback research'],
'Bingqing Li':['10.1177/00222429251355266','Predicting Behaviors with Large Language Model Powered Digital Twins of Consumers'],
'Jason Yujian Zhao':['Product Positioning and Polarization in the Demand for Local News','Limited Consideration and Physician Gifts'],
'Srini Vijayaraghavan':['Game On: The Interplay between Celebrity Endorsements and Peer Networks in the Video Game Industry','Cross-Channel Demand for Addictive Goods'],
'Weiqing Zhang':['From High Bar to Uneven Bars: The Impact of Information Granularity in Quality Certification','Customer Return Rate Evolution'],
'Qiaochu Wang':['Algorithmic Transparency with Strategic Users','Algorithms Artificial Intelligence and Simple Rule Based Pricing'],
'Shunyuan Zhang':['Reputation Burning: Analyzing the Impact of Brand Sponsorship on Social Influencers','Bias in the Metaverse Gender and Racial Price Disparities in the NFT Marketplace'],
'Ying Xie':['Is a Picture Worth a Thousand Words An Empirical Study of Image Content and Social Media Engagement','Word of Mouth Observed Adoptions and Anime Watching Decisions'],
}
def query(item):
 name,term=item
 if term.startswith('10.'):
  data=api('works/https://doi.org/'+term);works=[data]
 else:
  data=api('works',{'search':term,'per_page':3});works=data['results']
 for w in works:(W/(w['id'].rsplit('/',1)[-1]+'.json')).write_text(json.dumps(w,ensure_ascii=False))
 return {'name':name,'query':term,'matches':[{'id':w['id'],'title':w['title'],'doi':w.get('doi'),'authors':[{'id':a.get('author',{}).get('id'),'name':a.get('author',{}).get('display_name'),'institutions':[i['display_name'] for i in a.get('institutions',[])]} for a in w.get('authorships',[])]} for w in works]}
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(query,[(n,q) for n,qs in SEEDS.items() for q in qs]))
 (OUT/'title_lookup_results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
 for r in rows:
  print(r['name'],[(w['title'],[(a['name'],a['id']) for a in w['authors']]) for w in r['matches'][:1]],flush=True)
