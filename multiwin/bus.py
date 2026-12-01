"""Bus -- 进程内窗口间消息总线(线程安全)。

两种用法:
  1. 订阅回调:  bus.subscribe(channel, fn)
  2. 信箱轮询:  bus.send("mailbox:player1", msg) / bus.poll("mailbox:player1")

channel 以 "mailbox:" 开头的走信箱(没人收也不丢, 攒着等 poll),
其余为广播(没有任何订阅者就直接丢弃)。
"""

import queue
import threading
import time


class Bus:
    def __init__(self):
        self._lock = threading.Lock()
        self._subs = {}     # channel -> [callable(payload, sender)]
        self._boxes = {}    # channel -> queue.Queue

    # ---------- 广播 ----------
    def subscribe(self, channel, fn):
        with self._lock:
            self._subs.setdefault(channel, []).append(fn)

    def unsubscribe_all(self, channel):
        with self._lock:
            self._subs.pop(channel, None)

    # ---------- 信箱 ----------
    def send(self, channel, payload, sender=None):
        """发消息。mailbox 通道进队列, 广播通道通知订阅者。"""
        if channel.startswith("mailbox:"):
            with self._lock:
                box = self._boxes.get(channel)
                if box is None:
                    box = queue.Queue()
                    self._boxes[channel] = box
            box.put({"from": sender, "channel": channel, "data": payload})
            return
        with self._lock:
            subs = list(self._subs.get(channel, ()))
        for fn in subs:
            try:
                fn(payload, sender)
            except Exception:
                # 一个订阅者出错不影响别人; 引擎层不吞业务逻辑
                import traceback
                traceback.print_exc()

    def poll(self, channel, timeout=0.0):
        """从信箱取一条消息, 没有则返回 None。

        信箱可能尚未被 send 创建(竞态), 用 deadline 循环等它出现。
        """
        deadline = time.monotonic() + timeout
        while True:
            with self._lock:
                box = self._boxes.get(channel)
            if box is None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return None
                time.sleep(0.005)
                continue
            remaining = deadline - time.monotonic()
            try:
                return box.get(timeout=max(0.0, remaining))
            except queue.Empty:
                return None

    # ---------- 调试 ----------
    def dump(self):
        """看一眼所有通道的状态。"""
        with self._lock:
            subs = {c: len(f) for c, f in self._subs.items()}
            boxes = {c: b.qsize() for c, b in self._boxes.items()}
        return {"subscribers": subs, "mailboxes": boxes}
