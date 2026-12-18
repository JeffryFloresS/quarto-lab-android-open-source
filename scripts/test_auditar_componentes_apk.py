import hashlib
import io
import json
import pathlib
import tempfile
import unittest
import zipfile
from auditar_componentes_apk import scan

class TestScan(unittest.TestCase):
    def test_manifest_consistency(self):
        root=pathlib.Path(__file__).resolve().parent.parent
        data=json.loads((root/'docs/componentes-apk-0.2.0.json').read_text())
        self.assertEqual(data['apk_sha256'],'51afadabc67ed7bb15ff2c881db8c03e0c79c3d4ddef1d20fe620cd83f794384')
        self.assertEqual(data['npm_lock_sha256'],hashlib.sha256((root/'web/package-lock.json').read_bytes()).hexdigest())
        summary=data['summary']
        self.assertEqual(sum(summary['native_by_format'].values()),len(data['native_files']))
        self.assertEqual(summary['notice_candidates'],len(data['notice_candidates']))
        self.assertEqual(summary['fonts'],len(data['font_files']))
        self.assertEqual(summary['android_markers'],len(data['android_version_markers']))
        self.assertEqual(summary['npm_runtime_candidates']+summary['npm_dev_only_candidates'],len(data['npm_lock_candidates']))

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
