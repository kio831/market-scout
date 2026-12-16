#!/usr/bin/env python3
"""Regress release-loading failures without third-party dependencies."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from validate_skill import validate_frontmatter
from verify_source_sync import compare


def metadata(description: str) -> str:
    return '---\nname: market-scout\ndescription: ' + json.dumps(
        description, ensure_ascii=False
    ) + '\n---\n'


class ReleaseGuardTests(unittest.TestCase):
    def test_installed_metadata(self):
        root = Path(__file__).resolve().parents[1]
        validate_frontmatter((root / 'SKILL.md').read_text(encoding='utf-8'))

    def test_metadata_rejects_old_shape_or_empty_or_long_description(self):
        invalid = [
            '---\nname: market-scout\ndescription: old\nv5.0.0 第二行\n---\n',
            metadata(' '),
            metadata('证' * 1025),
            metadata('good').replace('market-scout', 'other'),
            metadata('good').replace('\n---\n', '\n'),
        ]
        for value in invalid:
            with self.subTest(value=value[:100]), self.assertRaises(ValueError):
                validate_frontmatter(value)
        validate_frontmatter(metadata('证' * 1024))

    def test_source_sync_ignores_git_but_catches_source_drift(self):
        for git_is_dir in (False, True):
            with self.subTest(git_is_dir=git_is_dir), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                git = root / '.git'
                if git_is_dir:
                    git.mkdir()
                    (git / 'HEAD').write_text('metadata', encoding='utf-8')
                else:
                    git.write_text('gitdir: somewhere', encoding='utf-8')
                (root / 'README.md').write_bytes(b'hello\n')
                releases = root / 'releases'
                releases.mkdir()
                package = releases / 'probe.zip'
                with zipfile.ZipFile(package, 'w') as archive:
                    archive.writestr('market-scout/README.md', b'hello\r\n')
                self.assertEqual((1, 1, []), compare(root, package))
                (root / 'README.md').write_text('modified', encoding='utf-8')
                self.assertEqual(['CONTENT DIFF: README.md'], compare(root, package)[2])


if __name__ == '__main__':
    unittest.main()
