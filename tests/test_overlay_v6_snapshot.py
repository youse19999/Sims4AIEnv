"""Fixtures for the self-authored read-only Phase 3 snapshot adapter."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from sims4_overlay.telemetry import active_sim_snapshot


class Hunger:
    pass

Hunger.__name__ = 'motive_Hunger'


class Statistic:
    stat_type = Hunger

    def get_value(self):
        return 42.5


class Tracker:
    def get_all(self):
        return [Statistic()]


class SimInfo:
    id = 987654321012345678
    full_name = 'Fixture Sim'

    def get_mood(self):
        return 'Fixture mood'


class Sim:
    sim_info = SimInfo()
    commodity_tracker = Tracker()


class Services:
    @staticmethod
    def get_active_sim():
        return Sim()


class MissingServices:
    @staticmethod
    def get_active_sim():
        return None


class SnapshotTests(unittest.TestCase):
    def test_snapshot_keeps_id_as_string_and_reads_fixture_values(self):
        snapshot = active_sim_snapshot(Services)
        self.assertEqual(snapshot['sim_id'], '987654321012345678')
        self.assertEqual(snapshot['name'], 'Fixture Sim')
        self.assertEqual(snapshot['mood'], 'Fixture mood')
        self.assertEqual(snapshot['needs'], {'motive_Hunger': 42.5})

    def test_missing_sim_is_none(self):
        self.assertIsNone(active_sim_snapshot(MissingServices))


if __name__ == '__main__':
    unittest.main()
