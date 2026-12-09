"""Schema and optional actual AES-GCM/Scrypt tests with synthetic data."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless,mock
from ruiki.session_knowledge_r27 import SessionKnowledge
from ruiki import session_checkpoint_r27 as s
from ruiki.product_runtime import ProductRuntime
import io

PASS=b'long synthetic passphrase only'


class CheckpointTests(TestCase):
    def test_revision_tombstone_and_exclusions(self):
        k=SessionKnowledge()
        k.set_fact('lab.code','OLD')
        k.set_fact('lab.code','NEW')
        k.set_fact('lab.gone','REMOVED')
        k.forget('lab.gone')
        k.remember_user('private synthetic utterance')
        ticket=k.preview_learning('NEXT',{'facts':[{'key':'lab.code','value':'NEXT'}]})
        data=k.checkpoint()
        self.assertNotIn('private synthetic utterance',str(data))
        self.assertNotIn('NEXT',str(data))
        self.assertNotIn('REMOVED',str(data))
        restored=SessionKnowledge()
        restored.restore_checkpoint(data)
        self.assertEqual(restored.checkpoint(),data)
        self.assertEqual(restored.set_fact('lab.gone','BACK')['revision'],3)
        with self.assertRaisesRegex(ValueError,'FACT_STALE'):
            restored.commit_learning(ticket)

    def test_malformed_import_atomic(self):
        k=SessionKnowledge()
        for row in ({'key':'lab.x','value':'X','revision':2,'turn':1},
                    {'key':'lab.x','value':'X','revision':True,'turn':1}):
            with self.assertRaises(ValueError):
                k.restore_checkpoint({'schema':1,'turn':1,'slots':[row]})
            self.assertEqual(k.checkpoint(),{'schema':1,'turn':0,'slots':[]})
        k.set_fact('lab.x','X')
        with self.assertRaisesRegex(ValueError,'CHECKPOINT_SESSION_NOT_EMPTY'):
            k.restore_checkpoint({'schema':1,'turn':0,'slots':[]})

    def test_missing_crypto_no_file(self):
        with TemporaryDirectory() as tmp,mock.patch.object(s,'derive',side_effect=ValueError('CRYPTO_BACKEND_REQUIRED')):
            path=Path(tmp)/'fixture.rks'
            with self.assertRaisesRegex(ValueError,'CRYPTO_BACKEND_REQUIRED'):
                s.save(SessionKnowledge(),path,PASS)
            self.assertFalse(path.exists())

    def test_callback_before_clear(self):
        r=ProductRuntime()
        observed=[]
        r.run(io.StringIO('/fact lab.code = NOVA-17\nquit\n'),io.StringIO(),
              on_complete=lambda k:observed.append(k.checkpoint()))
        self.assertEqual(observed[0]['slots'][0]['value'],'NOVA-17')
        self.assertEqual(r.session.knowledge.facts(),[])


@skipUnless(importlib.util.find_spec('cryptography'),'existing optional crypto unavailable')
class CryptoCheckpointTests(TestCase):
    def test_roundtrip_authentication_and_no_overwrite(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'fixture.rks'
            k=SessionKnowledge()
            k.set_fact('lab.code','SYNTHETIC-MARKER-17')
            s.save(k,p,PASS)
            blob=p.read_bytes()
            self.assertNotIn(b'SYNTHETIC-MARKER-17',blob)
            restored=SessionKnowledge()
            s.load(restored,p,PASS)
            self.assertEqual(restored.checkpoint(),k.checkpoint())
            with self.assertRaises(FileExistsError):s.save(k,p,PASS)
            self.assertEqual(p.read_bytes(),blob)
            for data,key in ((blob,b'other synthetic passphrase'),
                             (blob[:-1]+bytes([blob[-1]^1]),PASS)):
                bad=Path(tmp)/'bad.rks'
                bad.write_bytes(data)
                empty=SessionKnowledge()
                with self.assertRaisesRegex(ValueError,'CHECKPOINT_AUTH'):
                    s.load(empty,bad,key)
                self.assertEqual(empty.facts(),[])
