"""Unit tests for hecat.utils.to_kebab_case() and its callers"""
import unittest

from hecat.utils import to_kebab_case
from hecat.exporters.markdown_singlepage import render_markdown_toc
from hecat.exporters.markdown_multipage import render_markdown_toctree
from hecat.processors.awesome_lint import check_filename_is_kebab_case_software_name


class TestToKebabCase(unittest.TestCase):
    """to_kebab_case() should only keep letters, digits and single hyphens"""

    def test_issue_examples(self):
        """names from the bug report should be converted as expected"""
        expected = {
            "It's a Plan": 'its-a-plan',
            'Easy!Appointments': 'easy-appointments',
            '0 A.D.': '0-a-d',
            'Speed Test by OpenSpeedTest\u2122': 'speed-test-by-openspeedtest',
        }
        for value, result in expected.items():
            with self.subTest(value=value):
                self.assertEqual(to_kebab_case(value), result)

    def test_typographic_apostrophe(self):
        """curly apostrophes should be removed like plain ones"""
        self.assertEqual(to_kebab_case('It\u2019s a Plan'), 'its-a-plan')

    def test_separators_and_punctuation(self):
        """runs of punctuation/separators collapse into a single hyphen"""
        expected = {
            'Already-Kebab': 'already-kebab',
            'Foo Bar': 'foo-bar',
            'Foo: Bar': 'foo-bar',
            'Foo (Bar)': 'foo-bar',
            'Foo & Bar': 'foo-bar',
            'foo_bar': 'foo-bar',
            '  --Hello--  ': 'hello',
            'R&D / HR': 'r-d-hr',
        }
        for value, result in expected.items():
            with self.subTest(value=value):
                self.assertEqual(to_kebab_case(value), result)

    def test_unicode_letters_are_preserved(self):
        """non-ASCII letters should not be dropped"""
        self.assertEqual(to_kebab_case('Caf\u00e9'), 'caf\u00e9')

    def test_empty_result_raises(self):
        """strings without any letter or digit cannot be converted"""
        for value in ('', '!!!', '###', '   '):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    to_kebab_case(value)


class TestToKebabCaseCallSites(unittest.TestCase):
    """callers appending their own file extension or heading markers"""

    def test_markdown_toc_anchors(self):
        """table of contents anchors should not keep heading markers"""
        markdown = '## Something Else\n\n### Video Streaming\n'
        toc = render_markdown_toc(markdown)
        self.assertIn('- [Something Else](#something-else)', toc)
        self.assertIn('  - [Video Streaming](#video-streaming)', toc)

    def test_markdown_multipage_tag_filenames(self):
        """tag files should keep their .md extension"""
        toctree = render_markdown_toctree([{'name': 'Video Streaming'}])
        self.assertIn('tags/video-streaming.md', toctree)

    def test_awesome_lint_message_keeps_extension(self):
        """the expected filename in the lint message should end with .yml"""
        errors = []
        check_filename_is_kebab_case_software_name(
            'wrong-filename.yml', {'name': 'Easy!Appointments'}, errors)
        self.assertEqual(
            errors,
            ['wrong-filename.yml: file should be named easy-appointments.yml'])


if __name__ == '__main__':
    unittest.main()
