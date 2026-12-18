import io, tarfile, unittest, struct
from auditar_elf_apk import android_note
from recolectar_fuentes_nativas import archive_index
from recolectar_fuentes_maven import coordinates, check_pom
class Tests(unittest.TestCase):
    def test_android_note(self):
        raw=struct.pack('<I',21)+b'r27d'.ljust(64,b'\0')+b'13750724'.ljust(64,b'\0')
        self.assertEqual(android_note(' Android 0x00000084 NT_VERSION (version)\t description data: '+raw.hex(' ')),
                         {'api_level':21,'ndk_revision':'r27d','ndk_build':'13750724'})
    def test_archive(self):
        b=io.BytesIO()
        with tarfile.open(fileobj=b,mode='w:gz') as t:
            h=tarfile.TarInfo('project-1/LICENSE');h.size=7;t.addfile(h,io.BytesIO(b'license'))
        d=archive_index(b.getvalue())
        self.assertEqual(d['roots'],['project-1'])
        self.assertEqual(len(d['notice_candidates']),1)
    def test_maven(self):
        d=coordinates({'path':'META-INF/androidx.compose.ui_ui.version','value':'1.7.6','looks_like_version':True})
        self.assertEqual(d[2],['ui-android','ui'])
        p=b'<project xmlns="http://maven.apache.org/POM/4.0.0"><groupId>g</groupId><artifactId>a</artifactId><version>1</version></project>'
        self.assertEqual(check_pom(p,'g','a','1'),[])
        with self.assertRaises(ValueError):check_pom(p,'g','wrong','1')
if __name__=='__main__':unittest.main()
