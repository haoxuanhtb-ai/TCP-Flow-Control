"""Đối chiếu từng bước với nhật ký và kiểm tra các điều kiện biên."""
import csv
import unittest
from pathlib import Path

from main import CASES
from simulation import Simulation, step

DATA = Path(__file__).parent / "Kiem_chung_T5" / "nhat_ky_145_buoc.csv"


class TestTCP(unittest.TestCase):
    def test_all_steps(self):
        with DATA.open(encoding="utf-8-sig") as f:
            ref = list(csv.DictReader(f))
        self.assertEqual(len(ref), 145)
        for k, params in CASES.items():
            with self.subTest(kb=k):
                sim = Simulation(*params)
                expected = [r for r in ref if int(r["KB"]) == k]
                for r in expected:
                    self.assertEqual(sim.sender.rwnd, int(r["W_start"]))
                    actual = step(sim)
                    vals = tuple(int(r[j]) for j in ("t", "S", "D", "B", "W_end", "ACK"))
                    self.assertEqual(actual[:6], vals)
                    self.assertEqual("Probe" in actual[6], r["probe"] == "1")
                    self.assertEqual(sim.sender.data_remaining, int(r["Q"]))
                    self.assertEqual(actual[3] + actual[4], params[0])
                self.assertEqual(sim.sender.data_remaining, 0)
                self.assertEqual(sim.sender.ack_number, 3001)
                self.assertEqual(sim.sender.probe_count, sum(int(r["probe"]) for r in expected))
                with self.assertRaises(StopIteration):
                    step(sim)

    def test_kb2_reopening(self):
        rows = list(Simulation(*CASES[2]).run())
        self.assertEqual(rows[0][:6], (1, 400, 100, 300, 700, 401))
        self.assertEqual(rows[3][:6], (4, 100, 0, 1000, 0, 1301))
        self.assertEqual(rows[7][:6], (8, 0, 100, 900, 100, 1301))
        self.assertEqual(rows[8][:6], (9, 100, 100, 900, 100, 1401))

    def test_small_buffer_and_last_chunk(self):
        self.assertEqual([row[1] for row in Simulation(60, 135, 400, 100).run()], [60, 60, 15])
        self.assertEqual(list(Simulation(1000, 80, 400, 100).run())[0][3], 0)

    def test_input(self):
        for value in [0, -1, 1.5, None, True]:
            with self.assertRaises(ValueError):
                Simulation(read_speed=value)
        r = Simulation().receiver
        with self.assertRaises(ValueError):
            r.receive_data(1001)

    def test_zero_window_without_probe(self):
        sim = Simulation(buffer_size=2500)
        rows = list(sim.run())
        self.assertEqual(rows[6][4], 0)
        self.assertEqual(rows[7][4], 100)
        self.assertEqual(sim.sender.probe_count, 0)


if __name__ == "__main__":
    unittest.main()
