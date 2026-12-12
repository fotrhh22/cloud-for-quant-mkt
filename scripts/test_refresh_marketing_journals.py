import copy
import unittest
from datetime import date
from refresh_marketing_journals import window_start,merge_record,merge_snapshot,validate,import_sql
from collect_marketing_journals import normalize

class MonthlyJournalTests(unittest.TestCase):
    def old(self):
        return {'id':'old-id','doi':'10.example/paper','openalex_id':'W1','journal_id':'journal','abstract':'Stored abstract','abstract_source':'crossref','keywords':[{'id':'K1','name':'advertising'}],'authors':[{'name':'Author'}],'volume':'7','issue':'2','pages':'1-8','sources':['crossref','openalex'],'faculty_links':[{'faculty_id':'f','method':'existing_doi'}],'publication_date':'2023-01-04','publication_date_precision':'day','publication_date_basis':'published-online','publication_year':2023,'publication_month':1}
    def test_three_calendar_month_window(self):
        self.assertEqual(window_start(date(2026,12,12)),date(2026,9,12))
        self.assertEqual(window_start(date(2027,1,1)),date(2026,10,1))
        self.assertEqual(window_start(date(2026,5,31)),date(2026,2,28))
        self.assertEqual(window_start(date(2024,5,31)),date(2024,2,29))
    def test_missing_api_metadata_does_not_erase_neon(self):
        old=self.old();fresh=copy.deepcopy(old);fresh.update(abstract=None,abstract_source=None,keywords=[],authors=[],volume=None,issue=None,faculty_links=[])
        merged=merge_record(old,fresh)
        for key in ['abstract','abstract_source','keywords','authors','volume','issue','faculty_links']:self.assertEqual(merged[key],old[key])
    def test_new_metadata_updates_existing_fields(self):
        old=self.old();fresh=copy.deepcopy(old);fresh['abstract']='Updated abstract';fresh['issue']='3';self.assertEqual(merge_record(old,fresh)['abstract'],'Updated abstract');self.assertEqual(merge_record(old,fresh)['issue'],'3')
    def test_late_doi_keeps_stable_article_id(self):
        old=self.old();old['doi']=None;fresh=copy.deepcopy(old);fresh.update(id='new-derived-id',doi='10.example/paper')
        merged=merge_snapshot([fresh],[old]);self.assertEqual(merged[0]['id'],'old-id');self.assertEqual(merged[0]['doi'],'10.example/paper')
    def test_recent_print_does_not_relabel_old_online_month(self):
        cr={'DOI':'10.example/paper','title':['Research'],'type':'journal-article','published-online':{'date-parts':[[2023,1,4]]},'published-print':{'date-parts':[[2026,11,1]]}}
        r=normalize({'id':'j','name':'Journal'},cr,{},'2022-01-01','2026-12-12');self.assertEqual(r['publication_year'],2023);self.assertEqual(r['publication_month'],1)
    def test_incomplete_pagination_is_blocked(self):
        journals=[{'id':str(i)} for i in range(6)]
        results=[{'journal':j,'errors':[],'crossref_queries':[{'complete':True}]*3,'openalex_queries':[{'complete':True}]} for j in journals]
        validate(results,journals);results[0]['openalex_queries'][0]['complete']=False
        with self.assertRaises(ValueError):validate(results,journals)
    def test_import_has_single_transaction_and_rollback_validation(self):
        seed='BEGIN;\nSELECT 1;\nCOMMIT;\n'
        sql=import_sql(seed,False);self.assertEqual(sql.count('BEGIN;'),1);self.assertNotIn('COMMIT;',sql);self.assertTrue(sql.endswith('ROLLBACK;\n'));self.assertIn('pg_advisory_xact_lock',sql)
        self.assertTrue(import_sql(seed,True).endswith('COMMIT;\n'))

if __name__=='__main__':unittest.main()
