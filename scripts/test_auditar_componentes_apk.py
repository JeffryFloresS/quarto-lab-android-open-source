import io
import json
import pathlib
import tempfile
import unittest
import zipfile
from auditar_componentes_apk import scan

class TestScan(unittest.TestCase):
    def test_fixture_and_invalid_vfs(self):
        with tempfile.TemporaryDirectory() as directory:
            root=pathlib.Path(directory)
            lock=root/'package-lock.json'
            lock.write_text(json.dumps({'packages':{'':{},'node_modules/a':{'version':'1','license':'MIT'},'node_modules/b':{'version':'2','dev':True}}}))
            nested=io.BytesIO()
            with zipfile.ZipFile(nested,'w') as z:
                z.writestr('a.so.1',b'\x7fELFfixture')
                z.writestr('package.dist-info/licenses/text.txt',b'notice')
            apk=root/'fixture.apk'
            vfs='assets/web/webr/vfs/data'
            def build(end):
                with zipfile.ZipFile(apk,'w') as z:
                    z.writestr('assets/chaquopy/requirements-common.imy',nested.getvalue())
                    z.writestr(vfs+'.data',b'\x00asmfont')
                    z.writestr(vfs+'.js.metadata',json.dumps({'gzip':False,'files':[{'filename':'/a.so','start':0,'end':4},{'filename':'/a.ttf','start':4,'end':end}]}))
                    z.writestr('META-INF/a.version','1.2.3\n')
            build(8)
            result=scan(apk,lock)
            self.assertEqual(result['summary']['native_by_format'],{'ELF':1,'Wasm':1})
            self.assertEqual(result['summary']['notice_candidates'],1)
            self.assertEqual(result['summary']['fonts'],1)
            self.assertEqual(result['summary']['android_markers_version_like'],1)
            self.assertEqual(result['summary']['npm_runtime_candidates'],1)
            self.assertEqual(result['summary']['npm_dev_only_candidates'],1)
            build(9)
            with self.assertRaises(ValueError):
                scan(apk,lock)

if __name__=='__main__':
    unittest.main()
