import base64, gzip, hashlib, io, json, tarfile, unittest
from cotejar_fuentes_web import webr_expected, compare, info, sri_matches, notices

def tar(rows):
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w:gz') as t:
        for path, data in rows.items():
            h=tarfile.TarInfo('webr-0.6.1/'+path)
            h.size=len(data)
            t.addfile(h,io.BytesIO(data))
    return buf.getvalue()

class TestCompare(unittest.TestCase):
    def test_transformation_and_mismatch(self):
        raw=tar({'R.wasm':b'wasm','R.js':b'js','webr.mjs':b'mjs','webr-worker.js':b'worker',
                 'vfs/a.data.gz':gzip.compress(b'example'),'vfs/a.js.metadata':b'{"gzip":true}','libRblas.so':b'blas','ignored.txt':b'no'})
        f=webr_expected(raw)
        self.assertEqual(f['vfs/a.data'],b'example')
        self.assertEqual(json.loads(f['vfs/a.js.metadata']),{'gzip':False})
        self.assertNotIn('vfs/a.data.gz',f)
        self.assertNotIn('ignored.txt',f)
        manifest={'apk_sha256':'test','files':{k:info(v) for k,v in f.items()}}
        self.assertEqual(len(compare(manifest,raw)['identical']),len(f))
        manifest['files']['R.wasm']=info(b'changed')
        self.assertEqual(compare(manifest,raw)['different'][0]['path'],'R.wasm')

    def test_integrity_and_avisos(self):
        b=b'archive'
        i='sha512-'+base64.b64encode(hashlib.sha512(b).digest()).decode()
        self.assertTrue(sri_matches(b,i))
        self.assertFalse(sri_matches(b'other',i))
        self.assertEqual(len(notices({'fonts/OFL.txt':b'yes','README.md':b'not automatically classified'})),1)

if __name__=='__main__':
    unittest.main()
