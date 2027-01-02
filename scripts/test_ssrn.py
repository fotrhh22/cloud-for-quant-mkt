import unittest
from unittest.mock import patch
import ssrn_dates
from refresh_ssrn import prepare, authors_match

def sample(i='W1',doi='10.2139/ssrn.1',aid='A1'):
    return dict(id=i,doi=doi,title='A Paper',publication_year=2024,
                authorships=[{'author':dict(id=aid,display_name='Ada Smith',orcid='O1')}],
                locations=[dict(doi=doi)],topics=[],keywords=[])

class SSRN(unittest.TestCase):
    def setUp(self):
        self.db=dict(faculty=[dict(id='prof',ids=['A1'])],
                     papers=[dict(id='W2',doi='10.1000/p',title='A paper!',journal='Journal',year=2025,
                                  authors=[dict(id='A1',orcid='O1')])])

    def test_posted_only(self):
        self.assertEqual(ssrn_dates.posted({'posted':{'date-parts':[[2021,7,9]]}}),2021)
        self.assertIsNone(ssrn_dates.posted({'issued':{'date-parts':[[2025]]}}))

    def test_cached_missing_year_is_not_requested_again(self):
        with patch.object(ssrn_dates,'query',side_effect=['t','{"a":2019,"b":null}']), \
             patch.object(ssrn_dates,'lookup',return_value={'c':2024}) as lookup:
            self.assertEqual(ssrn_dates.resolve({'a','b','c'}),{'c':2024})
            lookup.assert_called_once_with({'c'})

    def test_title_and_id(self):
        r=prepare([sample()],self.db,[])[0]
        self.assertEqual(r['publication']['method'],'title_authors')
        self.assertEqual(r['faculty'],['prof'])
        self.assertFalse(prepare([sample(aid='A2')],self.db,[])[0]['publication'])

    def test_orcid(self):
        self.assertTrue(authors_match([dict(id=None,orcid='a')],[dict(id='b',orcid='a')]))
        self.assertFalse(authors_match([dict(id=None,orcid='')],[dict(id=None,orcid='')]))

    def test_versions(self):
        rows=prepare([sample(),sample('W3','10.2139/ssrn.2')],self.db,[])
        visible=[r for r in rows if r['id']==r['representative']]
        self.assertEqual(len(visible),1)
        self.assertEqual(len(visible[0]['dois']),2)

    def test_new_location_and_year(self):
        w=sample()
        w['title']='Unpublished'
        old=prepare([w],self.db,[])
        self.assertIsNone(old[0]['publication'])
        w.update(id='W9',publication_year=2026,doi='10.1000/pub')
        w['locations'].append(dict(source=dict(type='journal',display_name='Journal'),doi=w['doi'],
                                   raw_type='journal-article',is_published=True))
        new=prepare([w],self.db,old)
        self.assertEqual(new[0]['publication']['year'],2026)
        self.assertEqual(new[0]['dois'],old[0]['dois'])
        w['locations'].pop()
        w['id']='W10'
        self.assertEqual(prepare([w],self.db,new)[0]['publication'],new[0]['publication'])

if __name__=='__main__':unittest.main()
