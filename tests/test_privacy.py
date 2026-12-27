import unittest
from unittest.mock import patch

from privacy_check import check_file, check_identity, check_staged


class PrivacyChecks(unittest.TestCase):
    def test_sensitive_input_is_rejected_without_echoing_values(self):
        for value in (
            'D:' + r'\private\example.txt',
            '/home' + '/person/documents',
            'example' + '@mail.invalid',
            'https://www.doubao.com/' + 'thread/12345',
            'github_pat_' + 'A' * 40,
            'sk-' + 'a' * 40,
            '-----BEGIN ' + 'PRIVATE KEY-----',
            'password=' + '"sample-test-secret"',
        ):
            with self.subTest(kind=value[:2]), self.assertRaises(ValueError) as err:
                check_file('sample.txt', value.encode())
            self.assertNotIn(value, str(err.exception))

    def test_configuration_paths_are_rejected(self):
        for name in ('platforms.json', 'doubao.txt', '.env.local', 'sample.pfx',
                     'desktop-webview/Preferences', 'client-backups/sample.exe.bak',
                     'sample-links/record.txt', 'backups/123/target', 'a' * 20 + '.json'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_file(name, b'{}')

    def test_generic_paths_and_github_private_address(self):
        check_file('sample.md', b'C:/Users/Public C:/Windows %USERPROFILE% https://www.doubao.com/')
        check_file('sample.md', b'123+demo@users.noreply.github.com')

    def test_image_data_and_metadata(self):
        png = b'\x89PNG\r\n\x1a\n'
        check_file('image.png', png + b'IDAT' + b'D:' + b'/random')
        for data in (png + b'eXIf', png + b'iTXt', b'not an image'):
            with self.assertRaises(ValueError):
                check_file('image.png', data)

    def test_author_and_committer_checked_independently(self):
        allowed = b'Demo <123+demo@users.noreply.github.com> 123 +0000'
        private = b'Demo <example' + b'@mail.invalid> 123 +0000'
        for values in [(private, allowed), (allowed, private)]:
            with patch('privacy_check.git', side_effect=values), self.assertRaises(ValueError):
                check_identity()

    def test_index_checked_instead_of_working_copy(self):
        replies = [b'sample.txt\0', b'ghp_' + b'X' * 35]
        with patch('privacy_check.check_identity'), patch('privacy_check.git', side_effect=replies) as git:
            with self.assertRaises(ValueError):
                check_staged()
            git.assert_called_with('show', ':sample.txt')


if __name__ == '__main__':
    unittest.main()
