"""Portal Ball -- multiwin 引擎的多窗口游戏示例。

玩法(多窗口本身就是操作):
- 3 个"赛道"窗口一字排开, 弹球从左往右穿
- 球撞到赛道右边缘时, 会尝试穿进**下一个窗口**:
  只有下一个窗口的 Y 和球对齐(高度范围内)才穿得过去, 得 1 分并加速
- 对不齐 = 撞墙弹回, 扣 1 条命; 命没了 game over
- **你用手拖动窗口标题栏来对齐高度** —— HUD 窗口显示分数/命/速度
- 穿过最后一个窗口会绕回第一个(无视 X 位置, 只看 Y 对齐)

运行: python demo_portal_ball.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from multiwin import Engine

R = 10          # 球半径
BASE_VX = 4.0   # 基础横向速度(px/帧)
MARGIN = 6      # 穿墙判定的上下容差


class PortalBallGame:
    """逻辑和绘制都在 tick() 里, 不依赖 mainloop —— 测试可手动驱动。"""

    LANES = ("lane1", "lane2", "lane3")

    def __init__(self, eng):
        self.eng = eng
        self.lanes = []
        for i, name in enumerate(self.LANES):
            gw = eng.create_window(name, f"赛道 {i+1}/3 (拖标题栏对齐!)",
                                   size=(300, 200), pos=(80 + i * 340, 200))
            gw.canvas.create_text(150, 14, text="====> 传送方向",
                                  fill="#456", font=("Consolas", 10))
            gw.canvas.create_text(150, 186, text="上下边缘会反弹",
                                  fill="#345", font=("Consolas", 9))
            self.lanes.append(gw)

        self.hud = eng.create_window("hud", "HUD", size=(220, 130),
                                     pos=(80 + 3 * 340, 200), bg="#0a0f0a")
        self.hud.canvas.create_text(14, 20, anchor="nw", tag="score",
                                    text="", fill="#e6ffe6",
                                    font=("Consolas", 13, "bold"))
        self.hud.canvas.create_text(14, 50, anchor="nw", tag="lives",
                                    text="", fill="#ffd166",
                                    font=("Consolas", 13, "bold"))
        self.hud.canvas.create_text(14, 80, anchor="nw", tag="info",
                                    text="拖窗口对齐高度,\n让球穿墙!",
                                    fill="#6c6", font=("Consolas", 10))

        eng.bus.subscribe("score", lambda p, s: self._hud())
        eng.bus.subscribe("life", lambda p, s: self._hud())
        eng.bus.subscribe("over", lambda p, s: self._hud())

        self.st = dict(sx=0.0, sy=0.0, vx=0.0, vy=0.0, lane=0,
                       score=0, lives=3, speed=1.0, over=False)
        self.reset_ball()

    # ---------- 状态 ----------
    def reset_ball(self):
        r = self.lanes[0].rect
        self.st.update(sx=r["x"] + 40, sy=r["y"] + r["h"] / 2,
                       vx=BASE_VX, vy=1.6, lane=0)

    def _hud(self):
        s = self.st
        if s["over"]:
            self.hud.canvas.itemconfigure("score", text=f"GAME OVER  得分 {s['score']}")
            self.hud.canvas.itemconfigure("lives", text="点关闭退出")
            return
        self.hud.canvas.itemconfigure("score", text=f"得分 {s['score']}")
        self.hud.canvas.itemconfigure(
            "lives", text="命 " + "● " * s["lives"] + "○ " * (3 - s["lives"]))

    # ---------- 主逻辑(每帧) ----------
    def tick(self):
        s = self.st
        if s["over"]:
            return
        r = self.lanes[s["lane"]].rect
        s["sx"] += s["vx"]
        s["sy"] += s["vy"]

        # 上下边缘反弹(以当前窗口为准)
        if s["sy"] < r["y"] + R:
            s["sy"] = r["y"] + R
            s["vy"] = abs(s["vy"])
        elif s["sy"] > r["y"] + r["h"] - R:
            s["sy"] = r["y"] + r["h"] - R
            s["vy"] = -abs(s["vy"])

        # 左边缘: 无伤弹回
        if s["sx"] < r["x"] + R:
            s["sx"] = r["x"] + R
            s["vx"] = abs(s["vx"])

        # 右边缘: 尝试穿进下一个窗口
        if s["sx"] > r["x"] + r["w"] - R:
            nxt = (s["lane"] + 1) % len(self.lanes)
            nr = self.lanes[nxt].rect
            aligned = nr["y"] + MARGIN <= s["sy"] <= nr["y"] + nr["h"] - MARGIN
            if aligned:
                s["score"] += 1
                s["speed"] *= 1.06
                self.eng.bus.send("score", {"score": s["score"]})
                s["lane"] = nxt
                s["sx"] = nr["x"] + R + 1
                s["vx"] = BASE_VX * s["speed"]
            else:
                s["lives"] -= 1
                self.eng.bus.send("life", {"lives": s["lives"]})
                s["vx"] = -BASE_VX * s["speed"]
                if s["lives"] <= 0:
                    s["over"] = True
                    self.eng.bus.send("over", {"score": s["score"]})

        self.draw()

    def draw(self):
        s = self.st
        for i, gw in enumerate(self.lanes):
            gw.canvas.delete("ball")
            if i == s["lane"]:
                lx, ly = s["sx"] - gw.rect["x"], s["sy"] - gw.rect["y"]
                gw.canvas.create_oval(lx - R, ly - R, lx + R, ly + R,
                                      fill="#ffd166", outline="#fff", tag="ball")
        self._hud()


def main():
    eng = Engine(title="Portal Ball")
    game = PortalBallGame(eng)
    game._hud()
    game.lanes[0].every(16, game.tick)
    eng.run()


if __name__ == "__main__":
    main()
