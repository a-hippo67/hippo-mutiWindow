"""Portal Ball 游戏逻辑回归测试(手动驱动 tick, 不进 mainloop)。

跑法: python tests/test_portal_game.py
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from multiwin import Engine
from demo_portal_ball import PortalBallGame


class TestPortalBall(unittest.TestCase):
    def setUp(self):
        self.eng = Engine()
        self.addCleanup(self.eng.root.destroy)
        self.game = PortalBallGame(self.eng)
        self.eng.root.update()

    def _run(self, max_ticks):
        """跑 tick 直到条件满足或超时, 返回实际帧数。"""
        n = 0
        while n < max_ticks:
            self.game.tick()
            n += 1
            if self.stopped():
                break
        self.eng.root.update()
        return n

    def stopped(self):
        return self.game.st["over"]

    def test_aligned_ball_passes_and_scores(self):
        # 默认三窗口同一 Y, 球应该连续穿墙得分, 不扣命
        self._run(800)
        s = self.game.st
        self.assertGreaterEqual(s["score"], 3, f"3分都没拿到: {s}")
        self.assertEqual(s["lives"], 3, f"对齐状态下不该扣命: {s}")
        self.assertFalse(s["over"])

    def test_misaligned_ball_bounces_and_loses_life(self):
        # 把 lane2 拖到与 lane1(200~400) 完全无重叠的高度
        self.game.lanes[1].move(420, 600)
        self.eng.root.update()
        self._run(600)
        s = self.game.st
        self.assertLess(s["lives"], 3, "错位状态下球必须撞墙扣命")
        self.assertEqual(s["score"], 0, "错位状态下不该有得分")

    def test_game_over_after_three_misses(self):
        for i in (1, 2):
            self.game.lanes[i].move(420 + i * 340, 600 + i * 300)
        self.eng.root.update()
        self._run(2000)
        s = self.game.st
        self.assertTrue(s["over"], "三命全扣后必须 game over")
        self.assertEqual(s["lives"], 0)
        self.assertGreaterEqual(s["score"], 0)

    def test_bus_receives_score_events(self):
        got = []
        self.eng.bus.subscribe("score", lambda p, snd: got.append(p))
        self._run(800)
        self.assertGreaterEqual(len(got), 3)
        # 事件载荷是递增分数
        self.assertEqual([p["score"] for p in got],
                         list(range(1, len(got) + 1)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
