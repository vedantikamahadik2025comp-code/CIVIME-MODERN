import unittest,io,zipfile
from app import generate,export
from stairways import TYPES,geometry
from parser import understand
class Stairs(unittest.TestCase):
    def test_stairs(self):
        sig=set()
        for style,title in TYPES.items():
            a=generate('30x40 plot, 3 bedrooms, 2 bathrooms, 2 floors',use_ai=False,form=dict(staircase=style))
            sig.add(a['signature'])
            for f,p in zip(a['model'],a['floors']):
                r=next(r for r in f['rooms'] if r['type']=='stairs')
                self.assertEqual(r['staircase'],style)
                self.assertIn(title.upper(),p['svg'])
                self.assertIn(title.upper(),p['dxf'])
                g=geometry(r,style)
                self.assertEqual(len(g['treads']),18)
                self.assertTrue(all(0<=x<=r['w'] and 0<=y<=r['d'] for t in g['treads'] for x,y in t))
            with zipfile.ZipFile(io.BytesIO(export(a['spec'],a['variant'],None,'zip')[0])) as z:
                self.assertIn(title.upper(),z.read('Ground_floor.svg').decode())
                self.assertIn(title.upper(),z.read('Ground_floor.dxf').decode())
                self.assertTrue(z.read('civime_plans.pdf').startswith(b'%PDF'))
        self.assertEqual(len(sig),4)
    def test_words(self):
        a=understand('40x60 plot, 3 floors, round staircase',None,False)
        self.assertEqual(a['staircase'],'spiral')
        self.assertEqual(understand('L-shaped stairs',a,False)['staircase'],'quarter')
    def test_single(self):
        a=generate('30x40 plot, 1 floor, 2 bedrooms',use_ai=False,form={'staircase':'spiral'})
        self.assertNotIn('flights',a['model'][0])
