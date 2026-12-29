"""Run with python scripts/test_publication_tags.py (no dependencies)."""
import json
import unittest
from pathlib import Path
from publication_tags import classify, THEORY, OBSERVATION, FOUNDATIONS, UNCLASSIFIED
from sync_inspire import normalize

class TestTags(unittest.TestCase):
    def test_existing_papers(self):
        root=Path(__file__).resolve().parents[1]
        papers=json.loads((root/'data/papers.json').read_text())['papers']
        expected={3248009:THEORY,2867143:OBSERVATION,2661953:FOUNDATIONS,1998362:OBSERVATION}
        for p in papers:
            if p['id'] in expected:
                self.assertEqual(classify(p),[expected[p['id']]],p['title'])
    def test_new_papers(self):
        self.assertEqual(classify({'id':1,'title':'Cosmological correlators in Mellin space','category':'astro-ph.CO'}),[THEORY])
        self.assertEqual(classify({'id':2,'title':'Gravity-mediated entanglement in a local field theory','category':'gr-qc'}),[FOUNDATIONS])
        self.assertEqual(classify({'id':3,'title':'Gravitational wave observations of binary systems','category':'gr-qc'}),[OBSERVATION])
        self.assertEqual(classify({'id':4,'title':'An overview','category':'quant-ph'}),[FOUNDATIONS])
        self.assertEqual(classify({'id':5,'title':'An overview','category':'astro-ph.CO'}),[OBSERVATION])
        self.assertEqual(classify({'id':6,'title':'An overview','category':'hep-th'}),[THEORY])
        self.assertEqual(classify({'id':7,'title':'An overview'}),[UNCLASSIFIED])
    def test_override(self):
        self.assertEqual(classify({'id':1,'title':'An overview'},{'1':[FOUNDATIONS,THEORY]}),[FOUNDATIONS,THEORY])
        with self.assertRaises(ValueError): classify({'id':1},{'1':['bad']})
    def test_insipre_data_normalization(self):
        normalized=normalize({'id':12,'metadata':{'titles':[{'title':'Quantum foundations'}],'arxiv_eprints':[{'value':'1234.5678','categories':['quant-ph','gr-qc']}],'keywords':[{'value':'entanglement'}]}})
        self.assertEqual(normalized['categories'],['quant-ph','gr-qc'])
        self.assertEqual(normalized['keywords'],['entanglement'])
        self.assertEqual(classify(normalized),[FOUNDATIONS])

if __name__=='__main__':
    unittest.main()
