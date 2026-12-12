import unittest
from collect_marketing_journals import normalize,doi,cr_date,connect
from export_marketing_journal_sql import q,export
from collections import defaultdict

J={'id':'journal','name':'Marketing Science'}
class JournalTests(unittest.TestCase):
    def cr(self,title='Advertising effects'):
        return {'DOI':'https://doi.org/10.1234/EXAMPLE','type':'journal-article','title':[title],
                'published-online':{'date-parts':[[2023,1,4]]},'published-print':{'date-parts':[[2024,2]]},'author':[{'given':'Anna','family':'Tuchman'}]}
    def test_dates_keep_online_and_issue_separate(self):
        r=normalize(J,self.cr(),{},'2022-01-01','2026-12-12')
        self.assertEqual(r['doi'],'10.1234/example');self.assertEqual(r['publication_year'],2023)
        self.assertEqual(r['published_print'],{'date':'2024-02-01','precision':'month'})
    def test_older_online_new_issue_is_not_lost(self):
        c=self.cr();c['published-online']={'date-parts':[[2021,12,1]]}
        r=normalize(J,c,{},'2022-01-01','2026-12-12');self.assertEqual(r['publication_date_basis'],'published-print')
    def test_future_only_is_excluded(self):
        c=self.cr();c['published-online']={'date-parts':[[2027,1]]};c.pop('published-print')
        self.assertIsNone(normalize(J,c,{},'2022-01-01','2026-12-12'))
    def test_year_only_does_not_invent_month(self):
        c=self.cr();c.pop('published-print');c['published-online']={'date-parts':[[2023]]}
        r=normalize(J,c,{},'2022-01-01','2026-12-12');self.assertIsNone(r['publication_month'])
    def test_notices_preserved_but_labeled(self):
        for title in ['Editorial Board','Focus on Authors','2025 Marketing Science Service Awards','Expression of Concern: Paper','FM ii: Copyright/ ID Statement']:
            r=normalize(J,self.cr(title),{},'2022-01-01','2026-12-12');self.assertFalse(r['is_research'],title)
    def test_author_links_do_not_limit_paper_collection(self):
        r=normalize(J,self.cr(),{},'2022-01-01','2026-12-12')
        names=defaultdict(set,{'anna tuchman':{'f1'}});indexes=(defaultdict(set),defaultdict(set),names,{'f1':'Anna Tuchman'})
        connect(r,indexes,{})
        self.assertEqual(r['faculty_links'][0]['method'],'name_or_alias')
        r2=normalize(J,self.cr('Different paper'),{},'2022-01-01','2026-12-12');connect(r2,(defaultdict(set),defaultdict(set),defaultdict(set),{}),{})
        self.assertEqual(r2['faculty_links'],[]);self.assertTrue(r2['title'])
    def test_sql_quotes_and_partial_guard(self):
        self.assertEqual(q("Reader's choice"),"'Reader''s choice'")
        with self.assertRaises(ValueError):export({'journals':[],'summary':[]})

if __name__=='__main__':unittest.main()
