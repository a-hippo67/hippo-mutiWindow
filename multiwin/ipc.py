"""ipc -- 进程间管道互传(基于 multiprocessing.Pipe 的薄封装)。

    a, b = make_pair()          # 双端
    a.send({"hp": 99})
    msg = b.recv(timeout=2)     # {"hp": 99}

    proc = spawn(child_main, pipe=b)   # 起子进程并接上管道

配合 multiprocessing 建议用 spawn 上下文(Windows 默认就是)。
"""

import multiprocessing
import queue


class Pipe:
    """对 Connection 的封装: 带 timeout 的 recv, 不抛裸异常。"""

    def __init__(self, conn):
        self.conn = conn
        self._q = None  # 延迟创建的本地队列, 支持 poll 缓存

    def send(self, obj):
        self.conn.send(obj)

    def recv(self, timeout=None):
        """收一条消息; 超时/对端关闭返回 None。"""
        if self._q is not None and not self._q.empty():
            return self._q.get_nowait()
        if timeout is None:
            try:
                return self.conn.recv()
            except (EOFError, OSError):
                return None
        if timeout <= 0:
            if self.conn.poll():
                try:
                    return self.conn.recv()
                except (EOFError, OSError):
                    return None
            return None
        if self.conn.poll(timeout):
            try:
                return self.conn.recv()
            except (EOFError, OSError):
                return None
        return None

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass


def make_pair(ctx=None):
    """造一对互通的管道。返回 (a, b), a 发的 b 收, 反之亦然。"""
    if ctx is None:
        ctx = multiprocessing.get_context()
    left, right = ctx.Pipe(duplex=True)
    return Pipe(left), Pipe(right)


def spawn(target, pipe, args=(), ctx=None):
    """起一个子进程跑 target(pipe, *args), 返回 Process。

    注意: Windows spawn 模式下 target 必须是模块顶层函数。
    """
    if ctx is None:
        ctx = multiprocessing.get_context()
    p = ctx.Process(target=target, args=(pipe.conn, *args), daemon=True)
    p.start()
    return p
