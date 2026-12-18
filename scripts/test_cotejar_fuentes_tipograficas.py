import collections
import io
import tarfile
import unittest
from cotejar_fuentes_tipograficas import scan_tar, sha, is_font

class FontTests(unittest.TestCase):
    def test_hash_matches_not_filename(self):
        b=io.BytesIO()
        with tarfile.open(fileobj=b,mode="w:gz") as t:
            for name,data in [("fonts/a.ttf",b"font"),("fonts/b.ttf",b"other"),("LICENSE",b"notice")]:
                member=tarfile.TarInfo(name);member.size=len(data)
                t.addfile(member,io.BytesIO(data))
        index=collections.defaultdict(list); notices=[]
        scan_tar(b.getvalue(),"candidate",index,notices)
        self.assertEqual(index[sha(b"font")],[{"candidate":"candidate","path":"fonts/a.ttf"}])
        self.assertNotIn(sha(b"unmatched"),index)
        self.assertEqual(notices[0]["sha256"],sha(b"notice"))
        self.assertTrue(is_font("test.WOFF2"))
        self.assertFalse(is_font("test.txt"))

if __name__=="__main__":
    unittest.main()
