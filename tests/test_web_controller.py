from __future__ import annotations

import time
import unittest

from monitor.web_controller import WebController


class WebControllerTests(unittest.TestCase):
    def test_simulation_controller_lifecycle(self):
        controller = WebController()
        result = controller.start_experiment(
            {
                "source": "simulation",
                "experiment": "回用+PCM+按需控制",
                "sample_name": "unit-test",
                "interval_s": 0.2,
            }
        )
        self.assertTrue(result["ok"])
        time.sleep(0.55)
        state = controller.get_state()
        self.assertTrue(state["running"])
        self.assertIsNotNone(state["current"])
        self.assertGreaterEqual(len(state["series"]["elapsed_s"]), 2)
        self.assertGreater(state["current"]["temp_reduction_k"], 0)
        stopped = controller.stop_experiment()
        self.assertTrue(stopped["ok"])
        self.assertFalse(controller.get_state()["running"])


if __name__ == "__main__":
    unittest.main()
