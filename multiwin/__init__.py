"""multiwin -- 让多窗口小游戏更好写的极简引擎。

三个核心能力:
  1. Engine   : 批量创建/管理多个游戏窗口
  2. 查看函数 : zorder() 看覆盖顺序, layout() 看每个窗口的位置大小
  3. Bus/Pipe : 窗口间(进程内)与进程间的消息互传

用法见 demo/ 和 README.md。
"""

from .engine import Engine, GameWindow
from .bus import Bus
from .ipc import Pipe, make_pair, spawn

__all__ = ["Engine", "GameWindow", "Bus", "Pipe", "make_pair", "spawn"]
__version__ = "0.1.0"
