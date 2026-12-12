"""Deterministic, permissive topic filter. No AI, author identity or network access."""
import re,unicodedata
VERSION='marketing-text-v2'
POSITIVE={
 'market':r'\b(?:advertis\w*|marketing|consumer\w*|retail\w*|e-?commerce|pricing|price discrimination|purchase\w*|shopping|shopper\w*|product adoption|customer\w*|brand\w*|market competition|digital advertising|ad revenue|ad spending|ad quality|ad performance|click-through|cost-per-click|online reviews?|fake reviews?)\b',
 'behavior_policy':r'\b(?:nudg\w*|reminders?|persuasi\w*|human behavio\w*|human responses|human-ai|human–ai|social influence|social media|social networks?|social ties?|social capital|peer effects?|peer encouragement|peer influence|homophily|misinformation|false news|economic mobility|economic prosperity|economic outcomes|negotiations?|personaliz\w*|personalise\w*|personalisation|program evaluation|policy spillovers?|policy-makers|food waste bans|voters?|electoral|democra\w*|political marketing|financial markets?|financial complaints|portfolio choices|computational social science|behavioural science|behavioral science|choice environments?|discrete choice|decision making|decision-making)\b',
 'general_method':r'\b(?:causal inference|causal identification|causal analysis|statistical significance|fix statistics|experimental designs?|randomi[sz]ation inference|conjoint|demand estimation|general framework for.{0,40}(?:choice|decision|causal)|social influence maximization)\b'
}
NEGATIVE={
 'molecular_biology':r'\b(?:bile acids?|bile salt hydrolase|apoptosis|caspase-?8|proteins?|antibod\w*|antigens?|ribosom\w*|amino acids?|microRNAs?|miRNAs?|gene expression|gene-encoded|genome|genomic|DNA|RNA|TCR|T cells?|cellular|subcellular|lymphocytes?|fibroblasts?|extracellular vesicles?|ion channels?|glycosylation|cholesterol|enzymes?|bioconjugation|immunogen|chemogenetics|hemagglutinin|Argonaute|gasdermin|interleukin|antiphage|nucleoporins?|RISC|AKT|EZH2|V-ATPase|TMEM175)\b',
 'biomedical_mechanism':r'\b(?:cryo-?EM|cryo-electron|X-ray|tomography|histology|histotomograms?|soft tissue|organ atlas|cardiomyocytes?|mitochondri\w*|electrophysiolog\w*|tumor cells?|tumour cells?|cancer diagnostics|cancer immunotherapy|mice|mouse|in vitro|in vivo|bone mechanoadaptation)\b',
 'natural_science':r'\b(?:superconduct\w*|fer(?:ri|ro)hydrite|nanocrystalline|vanadium|n-butane|catalysts?|alkane|magmatic|magma|basaltic|volcanic|phytoplankt\w*|alga[el]?|algal|subglacial|sulfur cycle|spermatozoa|hymenopter\w*|keyhole instability|laser welding|Seebeck|magnetohydrodynamics)\b'
}
def hits(patterns,text):
 return {k:sorted({m.group() for m in re.finditer(p,text,re.I)}) for k,p in patterns.items() if re.search(p,text,re.I)}
def classify(work):
 from publication_text_utils import text_abstract,input_hash
 title=unicodedata.normalize('NFKC',work.get('title') or '');abstract=text_abstract(work) or '';body=title+' '+abstract
 positive=hits(POSITIVE,body);negative=hits(NEGATIVE,body);title_negative=hits(NEGATIVE,title)
 if not abstract.strip():
  status='include' if positive else 'exclude';reason='title_positive_without_abstract' if positive else 'no_title_positive_without_abstract'
 elif positive:status='include';reason='marketing_behavior_or_method_signal'
 elif title_negative or sum(len(v) for v in negative.values())>=2:status='exclude';reason='explicit_unrelated_science_without_positive_signal'
 else:status='include';reason='ambiguous_pass'
 return {'status':status,'method':'deterministic_text_rules','classifier_version':VERSION,'input_hash':input_hash(work,VERSION),'reason':reason,'positive_matches':positive,'negative_matches':negative,'title_negative_matches':title_negative,'identity_checked':False}
