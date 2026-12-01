# multiwin

让「多窗口小游戏」好写的极简引擎(Python + Tkinter, 零第三方依赖)。

## 三个核心能力

### 1. 多窗口管理 (Engine)

```python
from multiwin import Engine

eng = Engine()
play  = eng.create_window("play",  "主窗口", size=(480, 360), pos=(80, 120))
hud   = eng.create_window("hud",   "HUD",    size=(200, 120), pos=(600, 120))
eng.run()
```

- `play.canvas` 是画布, 直接 `create_oval` / `bind` 随便画
- `play.every(16, tick)` 是游戏循环(窗口关了自动停)
- `lift()` / `lower()` / `hide()` / `show()` / `move()` / `resize()`
- 全部窗口关闭时自动退出 mainloop

### 2. 查看覆盖顺序和位置

```python
eng.zorder()        # ['hud', 'play']  从最上层到最下层
eng.layout()        # {'play': {'x':80,'y':120,'w':480,'h':360}, ...}
eng.dump_layout()   # 人能直接看的字符串
eng.window("hud").rect   # 单个窗口的 x/y/w/h
```

`dump_layout()` 输出长这样:

```
  1. hud    (320,0)   150x100
  2. main   (0,0)     300x200
  3. pause  (0,220)   200x150
```

demo 里的 monitor 窗口就是每 0.5s 把它画在画布上, 拖窗口能看到实时变化。

### 3. 消息互传

**进程内, 窗口之间** (`Bus`):

```python
# 广播 + 订阅
eng.bus.subscribe("score", lambda payload, sender: ...)
play.send("score", {"points": 1})

# 信箱轮询(没人收也不丢)
eng.bus.send("mailbox:p1", "hello")
msg = eng.bus.poll("mailbox:p1", timeout=1)   # {'from':..., 'channel':..., 'data':...}
```

**进程之间** (`ipc`, 基于 multiprocessing.Pipe):

```python
from multiwin import make_pair, spawn

a, b = make_pair()
p = spawn(child_main, b)   # child_main(conn) 必须是模块顶层函数
a.send({"hp": 99})
msg = a.recv(timeout=2)
```

## 运行

```bat
:: demo(弹球 + 记分板 + 窗口监视器)
python demo_ball_score.py

:: 回归测试(15 项, 会短暂弹窗, 全绿自动关)
python tests\test_multiwin.py
```

## 目录

```
multiwin/
  engine.py   Engine + GameWindow(窗口管理/查看函数/游戏循环)
  bus.py      进程内消息总线(广播订阅 + 信箱, 线程安全)
  ipc.py      进程间管道(multiprocessing.Pipe 封装, 带 timeout)
tests/test_multiwin.py   15 项回归
demo_ball_score.py       三窗口示例
```

## 踩过的坑(都已在代码里处理)

- Tk 8.6 的选项名是 `wm stackorder`, 不是 `stackingorder`
- `wm stackorder` 返回**从低到高**, 引擎已反转成"最上层在前"
- Python 3.14 的 `_tkinter.tk.call` 返回 `Tcl_Obj`(不可哈希), 查表前要 `str()`
- `Bus.poll` 和首次 `send` 有竞态(信箱可能还没建), poll 内部用 deadline 循环等待
