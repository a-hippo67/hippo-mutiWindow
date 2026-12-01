"""multiwin 引擎回归测试。

跑法:  python tests\test_multiwin.py
注意:  测试会短暂弹出几个真实 Tk 窗口(要真实的 stacking order),
       全绿后自动关闭。
"""

import contextlib
import io
import os
import sys
import threading
import time
import unittest
import multiprocessing

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from multiwin import Engine, Bus, make_pair, spawn


# ---------- 进程间测试用的子进程入口(必须模块顶层, spawn 模式要求) ----------
def _echo_child(conn):
    msg = conn.recv()
    conn.send({"echo": msg, "pid_ok": True})
    conn.recv()  # 等结束信号
    conn.send({"bye": True})


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.eng = Engine()
        self.addCleanup(self.eng.root.destroy)

    def _update(self):
        self.eng.root.update()

    def test_create_and_layout(self):
        a = self.eng.create_window("a", size=(300, 200), pos=(10, 20))
        b = self.eng.create_window("b", size=(400, 100), pos=(50, 60))
        self._update()
        lay = self.eng.layout()
        self.assertEqual(set(lay), {"a", "b"})
        self.assertEqual(lay["a"], {"x": 10, "y": 20, "w": 300, "h": 200})
        self.assertEqual(lay["b"], {"x": 50, "y": 60, "w": 400, "h": 100})
        self.assertEqual(a.rect["w"], 300)

    def test_zorder_lift_lower(self):
        for n in "abc":
            self.eng.create_window(n)
        self._update()
        order = self.eng.zorder()
        self.assertEqual(sorted(order), ["a", "b", "c"])
        self.eng.window("a").lift()
        self._update()
        self.assertEqual(self.eng.zorder()[0], "a")
        self.eng.window("a").lower()
        self._update()
        self.assertEqual(self.eng.zorder()[-1], "a")

    def test_close_and_auto_quit_flag(self):
        self.eng.create_window("a")
        self.eng.create_window("b")
        self.eng._quit_when_empty = False  # 测试里别真的退 mainloop
        self.eng.close("a")
        self._update()
        self.assertNotIn("a", self.eng.windows)
        self.assertIn("b", self.eng.windows)
        self.eng.close("b")
        self._update()
        self.assertEqual(self.eng.windows, {})

    def test_duplicate_name_rejected(self):
        self.eng.create_window("a")
        with self.assertRaises(ValueError):
            self.eng.create_window("a")

    def test_dump_layout_contains_names(self):
        self.eng.create_window("alpha", pos=(5, 6), size=(100, 50))
        self._update()
        s = self.eng.dump_layout()
        self.assertIn("alpha", s)
        self.assertIn("(5,6)", s)


class TestBus(unittest.TestCase):
    def setUp(self):
        self.bus = Bus()

    def test_broadcast_subscribe(self):
        got = []
        self.bus.subscribe("hit", lambda p, s: got.append((p, s)))
        self.bus.send("hit", {"dmg": 3}, sender="enemy")
        self.assertEqual(got, [({"dmg": 3}, "enemy")])

    def test_broadcast_multiple_subscribers(self):
        got = []
        self.bus.subscribe("x", lambda p, s: got.append(1))
        self.bus.subscribe("x", lambda p, s: got.append(2))
        self.bus.send("x", None)
        self.assertEqual(sorted(got), [1, 2])

    def test_subscriber_error_does_not_kill_others(self):
        got = []
        buf = io.StringIO()

        def bad(p, s):
            raise RuntimeError("boom")

        self.bus.subscribe("x", bad)
        self.bus.subscribe("x", lambda p, s: got.append("ok"))
        with contextlib.redirect_stderr(buf):  # 引擎会打印 bad 的 traceback
            self.bus.send("x", None)
        self.assertIn("boom", buf.getvalue())   # 错误确实被报告了
        self.assertEqual(got, ["ok"])           # 但不影响其他订阅者

    def test_mailbox_send_poll(self):
        self.assertIsNone(self.bus.poll("mailbox:p1"))
        self.bus.send("mailbox:p1", {"gold": 5}, sender="chest")
        msg = self.bus.poll("mailbox:p1", timeout=1)
        self.assertEqual(msg["data"], {"gold": 5})
        self.assertEqual(msg["from"], "chest")
        self.assertIsNone(self.bus.poll("mailbox:p1"))

    def test_mailbox_retains_before_poll(self):
        # 先发后开信箱也能收到(排队不丢)
        self.bus.send("mailbox:p2", "hello")
        msg = self.bus.poll("mailbox:p2", timeout=1)
        self.assertEqual(msg["data"], "hello")

    def test_mailbox_from_thread(self):
        def worker():
            time.sleep(0.05)
            self.bus.send("mailbox:q", 42)

        t = threading.Thread(target=worker)
        t.start()
        msg = self.bus.poll("mailbox:q", timeout=2.0)
        t.join()
        self.assertEqual(msg["data"], 42)

    def test_dump(self):
        self.bus.subscribe("a", lambda p, s: None)
        self.bus.send("mailbox:m", 1)
        d = self.bus.dump()
        self.assertEqual(d["subscribers"]["a"], 1)
        self.assertEqual(d["mailboxes"]["mailbox:m"], 1)


class TestIpc(unittest.TestCase):
    def test_pair_threads(self):
        a, b = make_pair()
        a.send({"n": 1})
        self.assertEqual(b.recv(timeout=2), {"n": 1})
        b.send("pong")
        self.assertEqual(a.recv(timeout=2), "pong")
        self.assertIsNone(b.recv(timeout=0))
        a.close(); b.close()

    def test_pair_recv_timeout_none_blocking_thread(self):
        a, b = make_pair()
        result = {}

        def reader():
            result["msg"] = b.recv(timeout=None)  # 阻塞等

        t = threading.Thread(target=reader, daemon=True)
        t.start()
        time.sleep(0.1)
        a.send("late")
        t.join(timeout=3)
        self.assertEqual(result["msg"], "late")
        a.close(); b.close()

    def test_real_process(self):
        ctx = multiprocessing.get_context("spawn")
        a, b = make_pair(ctx)
        p = spawn(_echo_child, b, ctx=ctx)
        try:
            a.send({"ping": 1})
            msg = a.recv(timeout=10)
            self.assertEqual(msg["echo"], {"ping": 1})
            self.assertTrue(msg["pid_ok"])
            a.send("stop")
            self.assertEqual(a.recv(timeout=10), {"bye": True})
        finally:
            p.join(timeout=5)
            a.close(); b.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
