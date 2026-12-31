"""Offline unit tests with synthetic metadata only."""
from pathlib import Path
import tempfile
import unittest
from audit_catalog import audit, identify_windows_build, main


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'catalog.xml'

    def tearDown(self):
        self.temp.cleanup()

    def write(self, text):
        self.path.write_text(text, encoding='utf-8')

    def test_missing_labels_and_invalid_ids(self):
        self.write('<KmsData><WinBuild DisplayName="Windows 11 24H2"/><SkuItem DisplayName="Test" Id="invalid"/></KmsData>')
        r = audit(self.path)
        self.assertEqual(r['counts']['SkuItem'], 1)
        self.assertEqual(r['malformed'], [('SkuItem', 'Test')])
        self.assertNotIn('Windows 11 24H2', r['missing_release_labels'])
        self.assertIn('Windows 11 26H2', r['missing_release_labels'])
        self.assertEqual(main([str(self.path)]), 1)

    def test_duplicate_groups_with_braces_and_case(self):
        self.write('<KmsData><SkuItem DisplayName="One" Id="{aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee}"/><SkuItem DisplayName="Two" Id="AAAAAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE"/></KmsData>')
        self.assertEqual(audit(self.path)['duplicate_groups'], [('SkuItem', ['One', 'Two'])])

    def test_comments_and_clean_catalog(self):
        self.write('<KmsData><!-- <SkuItem Id="bad"/> --><WinBuild DisplayName="Windows 11 24H2"/><WinBuild DisplayName="Windows 11 25H2"/><WinBuild DisplayName="Windows 11 26H1"/><WinBuild DisplayName="Windows 11 26H2"/></KmsData>')
        self.assertEqual(audit(self.path)['malformed'], [])
        self.assertEqual(main([str(self.path)]), 0)

    def test_invalid_xml(self):
        self.write('<KmsData>')
        self.assertEqual(main([str(self.path)]), 2)

    def test_modern_build_inventory(self):
        self.assertEqual(identify_windows_build("26200.1000"), "Windows 11 25H2")
        self.assertEqual(identify_windows_build("28000"), "Windows 11 26H1")
        self.assertEqual(identify_windows_build("26300"), "Windows 11 26H2")
        self.assertIn("Windows Server 2025", identify_windows_build("26100"))
        self.assertIsNone(identify_windows_build("99999"))
        with self.assertRaises(ValueError):
            identify_windows_build("bad")

    def test_wrong_root(self):
        self.write('<Other/>')
        self.assertEqual(main([str(self.path)]), 2)


if __name__ == '__main__':
    unittest.main()
