import unittest
from cotejar_dependencias_r import dcf,deps,satisfies
from inventariar_recetas_webr import inventory

class Tests(unittest.TestCase):
    def test_dcf_and_constraints(self):
        row=dcf(b"Package: demo\nImports: stats,\n  Rcpp (>= 1.0.2)\n\n")[0]
        self.assertEqual(deps(row,"Imports"),[("Rcpp",">=","1.0.2"),("stats",None,None)])
        self.assertTrue(satisfies("0.5.5",">=","0.5.2"))
        self.assertTrue(satisfies("1.2-0","==","1.2"))
        self.assertFalse(satisfies("1.2.2",">=","1.2.3"))
    def test_bad_dependency(self):
        with self.assertRaises(ValueError):deps({"Imports":"pkg (not valid)"},"Imports")
        with self.assertRaises(ValueError):dcf(b"Package: demo\nPackage: other\n")
    def test_wrong_archive(self):
        with self.assertRaisesRegex(ValueError,"Unexpected source archive"):
            inventory(b"wrong")

if __name__=="__main__":unittest.main()
