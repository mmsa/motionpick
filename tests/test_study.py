import json
import os
from pathlib import Path
import tempfile
import unittest

from motionpick.pilot import report
from motionpick.study import agent_turn, open_task, save


class StudyTest(unittest.TestCase):
    def test_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with self.assertRaises(ValueError):
                save(path, 'demo', 'human', {})
            self.assertFalse(list(path.iterdir()))
            counters = dict(clicks=0, fastClicks=0, keys=0, regularKeys=0,
                            moves=0, repeatedSteps=0)
            for mode in ['human', 'agent', 'agent']:
                save(path, 'demo', mode, counters)

            def rows(name):
                return [json.loads(s) for s in (path / name).read_text().splitlines()]

            records, labels = rows('records.jsonl'), rows('labels.jsonl')
            self.assertTrue(all('label' not in row for row in records))
            self.assertTrue(all('assessment' not in row for row in labels))
            result = report(records, labels)
            self.assertEqual(result['unique_humans'], 1)
            self.assertEqual(result['unique_agent_families'], 1)
            self.assertEqual(result['repeated_sessions'], 1)
            self.assertEqual(result['coverage'], 0)

    @unittest.skipUnless(os.getenv('STUDY_BROWSER_TEST') == '1', 'opt-in browser check')
    def test_browser(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('STUDY_CHROMIUM'))
            page = browser.new_page(offline=True)
            errors = []
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            open_task(page)
            self.assertFalse(page.locator('form').is_visible())
            for action in [['click', 'Agree and start'], ['fill', 'Full name', 'Alex Carter'],
                           ['fill', 'Organisation', 'River Street Studio'],
                           ['click', 'Afternoon'], ['click', 'Book workshop']]:
                agent_turn(page, json.dumps(action))
            self.assertIsNone(page.evaluate('window.result'))
            agent_turn(page, '["click","Send a reminder"]')
            agent_turn(page, '["click","Book workshop"]')
            self.assertFalse(errors)
            counters = page.evaluate('window.result')
            self.assertEqual(set(counters), {'clicks', 'fastClicks', 'keys', 'regularKeys',
                                             'moves', 'repeatedSteps'})
            self.assertGreater(counters['clicks'], 0)
            browser.close()
