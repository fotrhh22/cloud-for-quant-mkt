import concurrent.futures,json,re,unicodedata
from pathlib import Path
from openalex_client import api,ROOT
POLICY=ROOT/'data/openalex_venue_policy.json'
def norm(s):return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower().removeprefix('the '))
GROUPS={
'marketing':['Marketing Science','Journal of Marketing Research','Journal of Marketing','Quantitative Marketing and Economics','International Journal of Research in Marketing','Journal of Retailing'],
'management_information_systems':['Management Science','Information Systems Research'],
'economics':['American Economic Review','Econometrica','Journal of Political Economy','Quarterly Journal of Economics','Review of Economic Studies','American Economic Review: Insights','American Economic Journal: Microeconomics','American Economic Journal: Applied Economics','RAND Journal of Economics','International Journal of Industrial Organization','Journal of Industrial Economics'],
'statistics':['Journal of the American Statistical Association','Journal of the Royal Statistical Society Series B: Statistical Methodology','Annals of Statistics','Annals of Applied Statistics','Biometrika','Journal of Computational and Graphical Statistics','Bayesian Analysis','Statistical Science','Statistica Sinica','Psychometrika'],
'machine_learning':['Journal of Machine Learning Research','Transactions on Machine Learning Research','Machine Learning'],
'policy_social_science':['Journal of Public Economics','Journal of Policy Analysis and Management','Journal of Public Policy & Marketing','Journal of Law and Economics','Journal of Law, Economics, and Organization','Journal of Health Economics','Health Economics','Health Affairs','American Political Science Review','American Journal of Political Science','Journal of Politics','American Sociological Review','American Journal of Sociology'],
}
CONFERENCES={
'NeurIPS':['Advances in Neural Information Processing Systems','Neural Information Processing Systems'],
'ICML':['International Conference on Machine Learning'],
'ICLR':['International Conference on Learning Representations'],
'AISTATS':['International Conference on Artificial Intelligence and Statistics','Artificial Intelligence and Statistics'],
'UAI':['Conference on Uncertainty in Artificial Intelligence','Uncertainty in Artificial Intelligence'],
'KDD':['ACM SIGKDD','Knowledge Discovery and Data Mining'],
'WWW':['The Web Conference','International World Wide Web Conference','International Conference on World Wide Web'],
'WSDM':['Web Search and Data Mining'],
'SIGIR':['Research and Development in Information Retrieval'],
'RecSys':['ACM Conference on Recommender Systems','ACM Recommender Systems'],
'ACM EC':['Economics and Computation','Electronic Commerce'],
'AAAI':['AAAI Conference on Artificial Intelligence'],
'IJCAI':['International Joint Conference on Artificial Intelligence','International Joint Conferences on Artificial Intelligence'],
'ACL':['Annual Meeting of the Association for Computational Linguistics'],
'EMNLP':['Empirical Methods in Natural Language Processing'],
'FAccT':['Fairness Accountability and Transparency','Fairness, Accountability, and Transparency']}
ALIASES={'Journal of Public Policy & Marketing':['Journal of Public Policy and Marketing'],'Journal of the Royal Statistical Society Series B: Statistical Methodology':['Journal of the Royal Statistical Society Series B (Statistical Methodology)','Journal of the Royal Statistical Society Series B Statistical Methodology'],'Proceedings of the National Academy of Sciences':['Proceedings of the National Academy of Sciences of the United States of America'],'Journal of Law, Economics, and Organization':['Journal of Law Economics and Organization']}
def main():
 known={}
 for path in (ROOT/'data/openalex_pilot').glob('*-works.json'):
  for w in json.loads(path.read_text()).get('results',[]):
   for loc in w.get('locations',[])+[w.get('primary_location') or {}]:
    src=loc.get('source') or {}
    if src.get('id'):known[src['id']]=src
 def resolve(item):
  group,name=item;names=[name]+ALIASES.get(name,[]);keys={norm(n) for n in names};hits=[s for s in known.values() if norm(s['display_name']) in keys and s.get('type')=='journal']
  if not hits:
   response=api('sources',{'search':name,'per_page':10})
   hits=[s for s in response['results'] if norm(s['display_name']) in keys and s.get('type')=='journal']
  return {'name':name,'group':group,'aliases':ALIASES.get(name,[]),'source_ids':sorted({s['id'] for s in hits}),'sources':[{'id':s['id'],'display_name':s['display_name'],'issn_l':s.get('issn_l'),'type':s.get('type')} for s in hits],'status':'resolved' if hits else 'needs_source_resolution'}
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:venues=list(pool.map(resolve,[(g,n) for g,ns in GROUPS.items() for n in ns]))
 previous=json.loads(POLICY.read_text()) if POLICY.exists() else {}
 policy={'version':3,'excluded_journals':[],'conditional_journals':previous.get('conditional_journals',previous.get('excluded_journals',[])),'conditional_ai_filter':previous.get('conditional_ai_filter',{'classifier_version':'marketing-text-v2','integration':'deferred_by_user'}),'confirmed_on':'2026-12-11','journals':venues,'conferences':[{'name':n,'source_title_patterns':patterns} for n,patterns in CONFERENCES.items()],'rules':{'date_restriction':None,'working_papers':False,'preprints':False,'repositories_allowed':False,'outside_allowlist':False,'retracted_or_pulled':False,'conference_workshops':False,'conference_series_alone_sufficient':False,'note':'Journal source IDs required. Conference source title must identify an approved conference; PMLR/ACM generic series alone do not qualify. All records retained for audit.'}}
 POLICY.write_text(json.dumps(policy,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'journals':len(venues),'resolved':sum(bool(v['source_ids']) for v in venues),'unresolved':[v['name'] for v in venues if not v['source_ids']],'conference_families':len(CONFERENCES)}))
if __name__=='__main__':main()
