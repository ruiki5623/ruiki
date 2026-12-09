import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from ruiki.source_atlas import build,render

class AtlasTests(TestCase):
    def test_fixture_exact_edges_and_stable_hash(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/'ruiki'
            p.mkdir()
            (p/'__init__.py').write_text('',encoding='utf8')
            (p/'chat.py').write_text('from . import core\nclass A:\n def run(self): pass\n',encoding='utf8')
            (p/'core.py').write_text('def verify(): pass\n',encoding='utf8')
            s=build(root)
            self.assertEqual(s,build(root))
            imports=[(e['from'],e['to']) for e in s['edges'] if e['kind']=='imports']
            self.assertIn(('ruiki.chat','ruiki.core'),imports)
            self.assertFalse(any(e['from']==e['to'] for e in s['edges']))
            ids={n['id'] for n in s['nodes']}
            self.assertEqual(len(ids),len(s['nodes']))
            self.assertTrue(all(e['from'] in ids and e['to'] in ids for e in s['edges']))
            self.assertTrue(any(n['label']=='run' for n in s['nodes']))
            (p/'core.py').write_text('def verify(): return 1\n',encoding='utf8')
            self.assertNotEqual(s['fingerprint'],build(root)['fingerprint'])
    def test_template_escapes_script_end(self):
        with TemporaryDirectory() as tmp:
            t=Path(tmp)/'t.html'
            t.write_text('<script type="application/json">__RUIKI_SCENE__</script>',encoding='utf8')
            out=render({'name':'</script><script>bad</script>'},t)
            self.assertEqual(out.count('</script>'),1)
            self.assertIn('\\u003c',out)
    def test_real_checkout_consistency(self):
        s=build()
        self.assertEqual(s['scope'],'STATIC_SOURCE_ONLY')
        ids={n['id'] for n in s['nodes']}
        self.assertEqual(len(ids),len(s['nodes']))
        self.assertTrue(all(e['from'] in ids and e['to'] in ids for e in s['edges']))
        self.assertTrue(any(e['kind']=='imports' for e in s['edges']))
        self.assertNotIn('__RUIKI_SCENE__',render(s))
