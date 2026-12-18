import io
import pathlib
import tarfile
import tempfile
import subprocess
import unittest
from unittest.mock import patch
import recolectar_llvm_apk as audit

class ArchiveTests(unittest.TestCase):
    def test_root_directory_and_blobs(self):
        root="llvm-project-"+audit.REV
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"source.tar.gz"
            with tarfile.open(p,"w:gz") as t:
                d=tarfile.TarInfo(root);d.type=tarfile.DIRTYPE;t.addfile(d)
                data=b"expected content"
                m=tarfile.TarInfo(root+"/libcxx/LICENSE.TXT");m.size=len(data)
                t.addfile(m,io.BytesIO(data))
            with patch.object(audit,"BLOBS",{"libcxx/LICENSE.TXT":audit.blob_sha(data)}):
                self.assertEqual(len(audit.verify(p)),1)
            with patch.object(audit,"BLOBS",{"libcxx/LICENSE.TXT":audit.blob_sha(b"wrong")}):
                with self.assertRaisesRegex(ValueError,"Blob mismatch"):
                    audit.verify(p)
    def test_git_source_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo=pathlib.Path(tmp)/"repo";repo.mkdir()
            def git(*args):
                return subprocess.check_output(["git","-C",str(repo),*args])
            git("init","--quiet");git("config","user.email","fixture@example.invalid")
            git("config","user.name","Fixture")
            data=b"fixture source"
            (repo/"LICENSE").write_bytes(data)
            git("add","LICENSE");git("commit","--quiet","-m","fixture")
            rev=git("rev-parse","HEAD").decode().strip()
            tree=git("rev-parse","HEAD^{tree}").decode().strip()
            out=pathlib.Path(tmp)/"archive.tar.gz"
            with patch.multiple(audit,REV=rev,TREE=tree,GIT_URL=repo.as_uri(),
                                BLOBS={"LICENSE":audit.blob_sha(data)}):
                audit.download_git(out)
                self.assertEqual(len(audit.verify(out)),1)

    def test_reject_other_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"bad.tar.gz"
            with tarfile.open(p,"w:gz") as t:
                d=tarfile.TarInfo("wrong");d.type=tarfile.DIRTYPE;t.addfile(d)
            with self.assertRaisesRegex(ValueError,"Unexpected archive root"):
                audit.verify(p)

if __name__=="__main__":
    unittest.main()
