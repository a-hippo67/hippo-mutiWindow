"""Engine -- 多窗口管理核心。

- root 窗口自身隐藏, 所有游戏画面都开在 Toplevel 上
- zorder() / layout() / dump_layout(): 一行代码看清覆盖顺序与位置
"""

import tkinter as tk

from .bus import Bus


class GameWindow:
    """单个游戏窗口。实际 Tk 窗口在 self.win, 画布在 self.canvas。"""

    def __init__(self, engine, name, title="", size=(480, 360),
                 pos=None, bg="#101014"):
        self.engine = engine
        self.name = name
        self.win = tk.Toplevel(engine.root)
        self.win.title(title or name)
        w, h = size
        if pos is not None:
            self.win.geometry(f"{w}x{h}+{int(pos[0])}+{int(pos[1])}")
        else:
            self.win.geometry(f"{w}x{h}")
        self.canvas = tk.Canvas(self.win, bg=bg, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.win.protocol("WM_DELETE_WINDOW", lambda: engine.close(self.name))

    # ---------- 基本操作 ----------
    def set_title(self, text):
        self.win.title(text)

    def move(self, x, y):
        self.win.geometry(f"+{int(x)}+{int(y)}")

    def resize(self, w, h):
        self.win.geometry(f"{int(w)}x{int(h)}")

    def lift(self):
        """提到最上面。"""
        self.win.lift()

    def lower(self):
        """压到最下面。"""
        self.win.lower()

    def hide(self):
        self.win.withdraw()

    def show(self):
        self.win.deiconify()

    def close(self):
        self.engine.close(self.name)

    # ---------- 游戏循环 ----------
    def every(self, ms, fn):
        """周期回调: 每 ms 毫秒执行一次 fn。fn 内部可自行停止。"""
        def wrap():
            if self.name not in self.engine.windows:
                return  # 窗口已关, 停止循环
            fn()
            self.win.after(ms, wrap)
        self.win.after(ms, wrap)

    # ---------- 查询 ----------
    @property
    def rect(self):
        """自己的位置大小 {x, y, w, h}(屏幕坐标)。"""
        self.win.update_idletasks()
        return {
            "x": self.win.winfo_x(),
            "y": self.win.winfo_y(),
            "w": self.win.winfo_width(),
            "h": self.win.winfo_height(),
        }

    # ---------- 消息 ----------
    def send(self, channel, payload):
        self.engine.bus.send(channel, payload, sender=self.name)

    def emit(self, channel, payload):
        """同 send 的别名。"""
        self.send(channel, payload)


class Engine:
    """多窗口游戏引擎入口。

    用法:
        eng = Engine()
        play = eng.create_window("play", "主窗口", size=(480, 360))
        eng.run()
    """

    def __init__(self, title="multiwin"):
        self.root = tk.Tk()
        self.root.title(title)
        self.root.withdraw()          # 控制窗口不显示
        self.windows = {}             # name -> GameWindow
        self.bus = Bus()
        self._quit_when_empty = True  # 全部窗口关掉后自动退出

    # ---------- 窗口管理 ----------
    def create_window(self, name, title="", size=(480, 360), pos=None,
                      bg="#101014"):
        if name in self.windows:
            raise ValueError(f"窗口名已存在: {name!r}")
        gw = GameWindow(self, name, title, size, pos, bg)
        self.windows[name] = gw
        return gw

    def window(self, name):
        return self.windows[name]

    def close(self, name):
        gw = self.windows.pop(name, None)
        if gw is None:
            return
        try:
            gw.win.destroy()
        except tk.TclError:
            pass
        if self._quit_when_empty and not self.windows:
            self.root.quit()

    # ---------- 查看函数(核心卖点) ----------
    def zorder(self):
        """覆盖顺序, 从最上层到最下层, 返回窗口名列表。"""
        raw = self.root.tk.call("wm", "stackorder", self.root._w)
        # Python 3.14 的 _tkinter 返回 Tcl_Obj 元组, 统一转 str 再查表
        # Tk 返回的是从低到高, 这里转成"从最上层到最下层"
        path2name = {str(gw.win._w): n for n, gw in self.windows.items()}
        return [path2name[str(p)] for p in raw if str(p) in path2name][::-1]

    def layout(self):
        """所有窗口的位置大小: {name: {x, y, w, h}}。"""
        return {n: gw.rect for n, gw in self.windows.items()}

    def dump_layout(self):
        """人能直接看的字符串: 位置 + 覆盖顺序。"""
        lines = []
        for i, name in enumerate(self.zorder(), 1):
            r = self.windows[name].rect
            lines.append(f"  {i}. {name:<12} ({r['x']},{r['y']}) "
                         f"{r['w']}x{r['h']}")
        return "\n".join(lines) if lines else "  (没有窗口)"

    # ---------- 主循环 ----------
    def run(self):
        self.root.mainloop()

    def quit(self):
        self.root.quit()
