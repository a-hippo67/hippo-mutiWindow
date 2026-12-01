"""demo: 弹球 + 记分板 + 窗口监视器。

- play 窗口: 点画布 +1 分, 消息通过 Bus 发给 score 窗口
- score 窗口: 收到消息就刷新分数
- monitor 窗口: 每 0.5s 用 zorder()/dump_layout() 画一次所有窗口的
  覆盖顺序和位置(拖动窗口、点击窗口提到最前, 能看到监视器实时变化)

运行: python demo_ball_score.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from multiwin import Engine


def main():
    eng = Engine(title="multiwin demo")

    play = eng.create_window("play", "游戏主窗口(点击+1分)",
                             size=(480, 360), pos=(80, 120))
    score = eng.create_window("score", "记分板",
                              size=(220, 140), pos=(600, 120))
    monitor = eng.create_window("monitor", "窗口监视器",
                                size=(360, 260), pos=(600, 300), bg="#101418")

    # ---- score 窗口 ----
    score.canvas.create_text(110, 45, text="SCORE", fill="#8aa",
                             font=("Consolas", 12))
    score.canvas.create_text(110, 85, text="0", fill="#eee",
                             font=("Consolas", 36, "bold"), tags="num")

    def on_score(payload, sender):
        n = int(score.canvas.itemcget("num", "text")) + payload["points"]
        score.canvas.itemconfigure("num", text=str(n))

    eng.bus.subscribe("score", on_score)

    # ---- play 窗口: 弹球 ----
    ball = play.canvas.create_oval(225, 155, 255, 185, fill="#ffd166",
                                   outline="")
    st = {"x": 240.0, "y": 170.0, "vx": 3.2, "vy": 2.4}

    def on_click(e):
        play.send("score", {"points": 1})

    play.canvas.bind("<Button-1>", on_click)

    def tick_ball():
        st["x"] += st["vx"]; st["y"] += st["vy"]
        if st["x"] < 15 or st["x"] > play.rect["w"] - 15:
            st["vx"] = -st["vx"]; st["x"] = max(15, min(st["x"], play.rect["w"] - 15))
        if st["y"] < 15 or st["y"] > play.rect["h"] - 15:
            st["vy"] = -st["vy"]; st["y"] = max(15, min(st["y"], play.rect["h"] - 15))
        play.canvas.coords(ball, st["x"] - 15, st["y"] - 15,
                           st["x"] + 15, st["y"] + 15)

    play.every(16, tick_ball)

    # ---- monitor 窗口: 实时画布局和覆盖顺序 ----
    def tick_monitor():
        c = monitor.canvas
        c.delete("all")
        c.create_text(10, 14, anchor="nw", text="覆盖顺序(上->下) + 位置:",
                      fill="#9fd", font=("Consolas", 12, "bold"))
        c.create_text(10, 40, anchor="nw", text=eng.dump_layout(),
                      fill="#eee", font=("Consolas", 11))
        c.create_text(10, monitor.rect["h"] - 26, anchor="nw",
                      text="拖窗口试试, 这里会实时变", fill="#667",
                      font=("Consolas", 10))

    monitor.every(500, tick_monitor)
    tick_monitor()

    eng.run()


if __name__ == "__main__":
    main()
