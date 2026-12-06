import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from hashlib import sha256

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import setup_windows as s

class SetupTests(unittest.TestCase):
    def test_hash_download(self):
        class Response(io.BytesIO):
            def geturl(self): return 'https://example.invalid/file'
        with tempfile.TemporaryDirectory() as d:
            data=b'synthetic'; path=Path(d)/'file'
            with patch.object(s.urllib.request,'urlopen',return_value=Response(data)):
                self.assertEqual(s.download('https://example.invalid/file',path,sha256(data).hexdigest(),100,len(data)),len(data))
            self.assertEqual(path.read_bytes(),data)
            with patch.object(s.urllib.request,'urlopen',return_value=Response(data)):
                with self.assertRaisesRegex(ValueError,'DOWNLOAD_HASH'):
                    s.download('https://example.invalid/file',Path(d)/'bad','0'*64,100)

    def test_zip_extraction_and_collision(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);dest=root/'dest';dest.mkdir()
            z=root/'good.zip'
            with zipfile.ZipFile(z,'w') as f:f.writestr('runtime/test.dll','fixture')
            s.extract(z,dest);s.extract(z,dest)
            self.assertEqual((dest/'runtime/test.dll').read_text(),'fixture')
            with zipfile.ZipFile(z,'w') as f:f.writestr('runtime/test.dll','different')
            with self.assertRaisesRegex(ValueError,'ZIP_COLLISION'):s.extract(z,dest)

    def test_zip_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);dest=root/'dest';dest.mkdir();z=root/'bad.zip'
            with zipfile.ZipFile(z,'w') as f:f.writestr('../outside','fixture')
            with self.assertRaisesRegex(ValueError,'ZIP_PATH'):s.extract(z,dest)
            self.assertFalse((root/'outside').exists())

if __name__=='__main__':unittest.main()
