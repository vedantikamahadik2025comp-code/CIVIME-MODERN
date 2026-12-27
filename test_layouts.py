from app import generate,export
from engine import build_one,signature
import unittest, zipfile, io
class Layouts(unittest.TestCase):
    def test_families(self):
        paths=set()
        for layout in ('classic','suite','gallery','villa'):
            a=generate('48x65 plot, 4 bedrooms, 3 bathrooms, 2 floors, kitchen, dining, study, balcony',use_ai=False,form=dict(layout=layout,ranked=True))
            self.assertIn('ml_score',a['summary'])
            paths.add(a['signature'])
            fs=build_one(a['spec'],a['variant'])
            self.assertEqual(signature(fs),a['signature'])
            rooms=[r for f in fs for r in f['rooms']]
            self.assertEqual(sum(r['type']=='bathroom' for r in rooms),3)
            self.assertEqual(sum(r['type'] in ('bedroom','master') for r in rooms),4)
            self.assertEqual(any(r['type']=='closet' for r in rooms),layout in ('suite','villa'))
            self.assertEqual(any(r['type']=='media' for r in rooms),layout in ('gallery','villa'))
            with zipfile.ZipFile(io.BytesIO(export(a['spec'],a['variant'],None,'zip')[0])) as z:
                self.assertIn('CIVIME-3D.html',z.namelist())
                self.assertEqual(z.read('Ground_floor.svg').decode(),a['floors'][0]['svg'])
        self.assertEqual(len(paths),4)
    def test_small_gallery(self):
        with self.assertRaisesRegex(ValueError,'Twin galleries'):
            generate('30x40 plot',use_ai=False,form=dict(layout='gallery',ranked=True))
