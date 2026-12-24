import csv
import math
import re
import sys
import unittest
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / '数据与测算沙盘'
sys.path.insert(0, str(DATA))
from poc_roi_calculator import PilotInputs, calculate, evaluate_pilot
from call_ledger import ledger


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


class PilotTest(unittest.TestCase):
    def test_unreviewed(self):
        r = calculate(PilotInputs())
        self.assertAlmostEqual(r['total'], 970.208)
        self.assertEqual(r['verdict'], 'ITERATE')

    def test_lead_breakpoint(self):
        for n, decision in [(24,'NO-GO'), (28,'ITERATE'), (29,'GO')]:
            with self.subTest(n=n):
                r = calculate(PilotInputs(review_confirmed=True, qualified_leads=n))
                self.assertEqual(r['verdict'], decision)

    def test_no_leads(self):
        x = PilotInputs(answer_rate=0, qualified_leads=0)
        self.assertIsNone(calculate(x)['ai_cpl'])
        self.assertIn('NO-GO', evaluate_pilot(x))

    def test_hard_stops(self):
        for key in ('unsafe_events','dnc_violations'):
            self.assertEqual(calculate(PilotInputs(review_confirmed=True, **{key:1}))['verdict'], 'NO-GO')

    def test_boundary(self):
        for options in [dict(failure_rate=.01),dict(p95_latency_sec=1.8),dict(avg_engaged_sec=59)]:
            self.assertEqual(calculate(PilotInputs(review_confirmed=True, **options))['verdict'], 'ITERATE')

    def test_invalid_data(self):
        for change in [dict(answer_rate=1.1),dict(calls=-1),dict(qualified_leads=601),
                       dict(human_baseline_leads=0),dict(human_baseline_total_cost=0),
                       dict(voice_llm_cost_per_min=math.nan),dict(avg_billable_min=.5)]:
            with self.assertRaises(ValueError):
                calculate(PilotInputs(**change))


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.rows = read_csv(ROOT / 'examples/calls.csv')

    def test_rounding(self):
        a, b = ledger(self.rows), ledger(self.rows, True)
        self.assertEqual((a['seconds'], a['tts_sec'], a['billed_min'], b['billed_min']), (304,143,9,10))
        self.assertEqual(a['buyer_service_cpl'], D('.675'))
        self.assertEqual(a['direct_cost'], b['direct_cost'])

    def test_invalid(self):
        for rows in [[], self.rows * 2, [dict(self.rows[1], dnc='1')],
                     [dict(self.rows[1],permission='0')], [dict(self.rows[1],seconds='-1')]]:
            with self.assertRaises(ValueError):
                ledger(rows)

    def test_zero_signed(self):
        self.assertIsNone(ledger(self.rows[:1])['buyer_service_cpl'])


class PublicationTest(unittest.TestCase):
    def test_blind_table(self):
        *rows, total = read_csv(DATA / 'pt_br_blind_eval_summary.csv')
        count = sum(int(r['sample_calls']) for r in rows)
        self.assertEqual(count, int(total['sample_calls']))
        for key in list(total)[3:-1]:
            weighted = sum(D(r[key])*int(r['sample_calls']) for r in rows)/count
            self.assertEqual(weighted.quantize(D(total[key]), rounding=ROUND_HALF_UP), D(total[key]))

    def test_cases(self):
        cases = read_csv(ROOT / 'examples/dialogue-cases.csv')
        self.assertEqual(len({c['id'] for c in cases}),14)
        self.assertTrue(all(all(c.values()) for c in cases))

    def test_links(self):
        for p in [*ROOT.glob('*.md'), *ROOT.glob('docs/*.md'), *DATA.glob('*.md')]:
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
                if '://' not in link:
                    self.assertTrue((p.parent / link.split('#')[0]).exists(), link)
