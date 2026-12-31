import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tcy import run
from tcy.tcy import main


class ColumnFilterTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tsv = Path(tmp.name) / 'packages.tsv'
        self.yml = self.tsv.with_name('environment.yml')
        self.tsv.write_text(
            'package_name\tversion\tpackage_manager\tconda_channel\tinclude\tlanguage\tbug_flag\ttier\tteam\n'
            'one\t\tconda\tdefaults\ttrue\tpython\t\tcore\t01\n'
            'two\t\tconda\tdefaults\ttrue\tpython\t\tdev\t01\n'
            'other\t\tconda\tdefaults\ttrue\tpython\t\tcore\t02\n'
            'unused\t\tconda\tdefaults\ttrue\tpython\t\textra\t01\n'
            'disabled\t\tconda\tdefaults\tfalse\tpython\t\tcore\t01\n'
            'incompatible\t\tconda\tdefaults\ttrue\tpython\tlinux\tcore\t01\n',
            encoding='utf-8')

    def test_filters(self):
        run('linux', tsv_path=self.tsv, yml_dir=self.tsv.parent,
            tier=['core', 'dev'], team='01', languages='python')
        self.assertEqual(self.yml.read_text().split('dependencies:\n')[1], '- one\n- two\n')

    def test_cli(self):
        args = ['tcy', 'linux', '--tsv_path', str(self.tsv), '--yml_dir', str(self.tsv.parent),
                '--tier', 'core', 'dev', '--team', '01', '--languages', 'all']
        with patch.object(sys, 'argv', args):
            main()
        self.assertEqual(self.yml.read_text().split('dependencies:\n')[1], '- one\n- two\n')

    def test_default_filters(self):
        run('linux', tsv_path=self.tsv, yml_dir=self.tsv.parent)
        self.assertEqual(self.yml.read_text().split('dependencies:\n')[1],
                         '- one\n- two\n- other\n- unused\n')

    def test_no_rows(self):
        run('linux', tsv_path=self.tsv, yml_dir=self.tsv.parent, tier='unknown')
        self.assertEqual(self.yml.read_text().split('dependencies:\n')[1], '')

    def test_unknown_column(self):
        with self.assertRaisesRegex(ValueError, 'typo'):
            run('linux', tsv_path=self.tsv, yml_dir=self.tsv.parent, typo='core')
        self.assertFalse(self.yml.exists())
