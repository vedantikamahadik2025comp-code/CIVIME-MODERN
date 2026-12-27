import unittest
from app import generate,export
from engine import build_one
from courtyard import outline
class Courts(unittest.TestCase):
    def test_terraces(self):
        for k,count in [('poolcourt',2),('gardenwing',1),('axis',2),('sky',2),('cedar',1),('terra',2)]:
            for n in (1,2,3):
                a=generate(f'60x72 plot, {n} floors, {n+1} bedrooms, {n+1} bathrooms, kitchen, dining',use_ai=False,form={'layout':k,'ranked':True})
                floors=build_one(a['spec'],a['variant'])
                sizes=[]
                for f,p in zip(floors,a['floors']):
                    s=f['court']
                    self.assertEqual(len(s['wings']),count)
                    path=outline(f['W'],f['D'],s)
                    size=abs(sum(x*v-y*u for (x,y),(u,v) in zip(path,path[1:]+path[:1])))/2
                    sizes.append(size)
                    self.assertAlmostEqual(size,sum(r['w']*r['d'] for r in f['rooms']),delta=.1)
                    self.assertIn('TERRACE' if f['level'] else 'POOL',p['dxf'])
                    self.assertEqual(sum(d.get('terrace',False) for d in f['doors']),count if f['level'] else 0)
                self.assertTrue(all(x>y for x,y in zip(sizes,sizes[1:])))
                self.assertTrue(export(a['spec'],a['variant'],None,'pdf')[0].startswith(b'%PDF'))
    def test_confirmation(self):
        with self.assertRaisesRegex(ValueError,'54 × 60'):
            generate('30x40 plot, 2 bedrooms, 1 bathroom',use_ai=False,form={'layout':'poolcourt'})
