import unittest
from audit import decisions,score,pattern_witness

class ScoringTests(unittest.TestCase):
    def test_missing_delivery_not_abstention(self):
        with self.assertRaises(ValueError):decisions([],{'q':{}})
    def test_duplicate_query_rejected(self):
        row=dict(id='q',decision='SUPPORTED',evidence=[])
        with self.assertRaises(ValueError):decisions([row,row],{'q':{},'r':{}})
    def test_all_abstentions_not_success(self):
        r=score({'p':True,'n':False},{'p':'INCONCLUSIVE','n':'INCONCLUSIVE'})
        self.assertEqual(r['recall'],0);self.assertIsNone(r['precision']);self.assertEqual(r['accuracy'],.5)
    def test_shared_join_variable(self):
        pattern=[('edgeFrom',('E','X')),('edgeTo',('E','Y'))]
        self.assertFalse(pattern_witness(pattern,['a','b'],{('edgeFrom',('e1','a')),('edgeTo',('e2','b'))}))
        self.assertTrue(pattern_witness(pattern,['a','b'],{('edgeFrom',('e1','a')),('edgeTo',('e1','b'))}))

if __name__=='__main__':unittest.main()
