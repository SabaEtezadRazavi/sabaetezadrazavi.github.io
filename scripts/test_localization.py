"""Regression tests for matching English/Persian routes and shared publications."""
import unittest
from html.parser import HTMLParser
import build

class PageParser(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.html_attrs = {}
        self.feed(html)
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'html':
            self.html_attrs = attrs
        if tag == 'a' and 'hreflang' in attrs:
            self.links.append(attrs)

class LocalizationTests(unittest.TestCase):
    def tearDown(self):
        build.configure_language('en')

    def test_language_switch_matches_every_page(self):
        build.configure_language('en')
        keys = list(build.PAGES)
        paths = {key: build.PAGES[key][1] for key in keys}
        for language in ('en', 'fa'):
            build.configure_language(language)
            self.assertEqual(keys, list(build.PAGES))
            for key in keys:
                with self.subTest(language=language, key=key):
                    page = PageParser(build.document(key))
                    self.assertEqual(page.html_attrs['lang'], language)
                    self.assertEqual(page.html_attrs['dir'], 'rtl' if language == 'fa' else 'ltr')
                    self.assertEqual({a['hreflang']: a['href'] for a in page.links},
                                     {'en': paths[key], 'fa': '/fa'+paths[key]})
                    current = [a['hreflang'] for a in page.links if a.get('aria-current') == 'true']
                    self.assertEqual(current, [language])

    def test_localized_research_and_publications(self):
        build.configure_language('en')
        identifiers = [project['slug'] for project in build.PROJECTS]
        en_titles = [project['title'] for project in build.PROJECTS]
        en_html = build.document('publications')
        build.configure_language('fa')
        self.assertEqual(identifiers, [project['slug'] for project in build.PROJECTS])
        self.assertNotEqual(en_titles, [project['title'] for project in build.PROJECTS])
        fa_html = build.document('publications')
        for slug in identifiers:
            self.assertIn('data-tag-filter="'+slug+'"', en_html)
            self.assertIn('data-tag-filter="'+slug+'"', fa_html)
        for paper in build.PAPERS['papers']:
            self.assertIn(build.esc(paper['title']), fa_html)
        self.assertIn('جست‌وجوی مقاله‌ها',fa_html)
        self.assertIn('من یک عملیات‌گرا',build.document('research'))
        self.assertIn('من فیزیک‌دان نظری',build.document('home'))

if __name__ == '__main__':
    unittest.main()
