"""Boundary obligations for a finite event clock model."""
import unittest

from clocks import classify, oracle_rows, sql_rows


class ClockTests(unittest.TestCase):
    def test_setup_consumes_attempt_budget(self):
        self.assertEqual(classify(12, 1, 1, 1, 1, "done"), ("TOTAL_TIMEOUT", 12))

    def test_header_drip_does_not_extend_absolute_deadline(self):
        self.assertEqual(classify(0, 3, 3, 1, 1, "done"), ("HEADER_TIMEOUT", 6))

    def test_header_idle_before_header_deadline(self):
        self.assertEqual(classify(0, 5, 1, 1, 1, "done"), ("HEADER_IDLE", 4))

    def test_body_idle_before_body_deadline(self):
        self.assertEqual(classify(0, 1, 1, 5, 1, "done"), ("BODY_IDLE", 5))

    def test_body_deadline_before_late_eof(self):
        self.assertEqual(classify(0, 1, 1, 3, 3, "eof"), ("BODY_TIMEOUT", 9))

    def test_header_time_is_not_refunded_to_total(self):
        self.assertEqual(classify(3, 1, 3, 3, 3, "done"), ("TOTAL_TIMEOUT", 12))

    def test_total_wins_exact_tie(self):
        self.assertEqual(classify(6, 3, 2, 1, 1, "done"), ("TOTAL_TIMEOUT", 12))

    def test_terminal_at_deadline_is_not_success(self):
        self.assertEqual(classify(0, 1, 1, 4, 1, "done"), ("BODY_IDLE", 5))

    def test_early_eof_never_complete(self):
        self.assertEqual(classify(0, 1, 1, 1, 1, "eof"), ("INCOMPLETE", 2))

    def test_valid_terminal(self):
        self.assertEqual(classify(0, 1, 1, 1, 1, "done"), ("COMPLETE", 2))

    def test_independent_relational_projection(self):
        self.assertEqual(oracle_rows(), sql_rows())
