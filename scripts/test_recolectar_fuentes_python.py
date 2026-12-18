import io, tarfile, zipfile, unittest
from recolectar_fuentes_python import metadata, canon
class TestSource(unittest.TestCase):
    def test_metadata(self):
        data=b'Name: demo_pkg\nVersion: 1.0\n\n'
        b=io.BytesIO()
        with tarfile.open(fileobj=b,mode='w:gz') as t:
            h=tarfile.TarInfo('demo/PKG-INFO');h.size=len(data);t.addfile(h,io.BytesIO(data))
        m=metadata(b.getvalue(),'demo.tar.gz')
        self.assertEqual(canon(m['Name']),'demo-pkg')
        self.assertEqual(m['Version'],'1.0')
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('demo/PKG-INFO',data)
        self.assertEqual(metadata(b.getvalue(),'demo.zip')['Version'],'1.0')
if __name__=='__main__':unittest.main()
