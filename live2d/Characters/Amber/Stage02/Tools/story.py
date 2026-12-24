"""24 Hz shot list for the stage-two proof. No retiming is written to the actions."""

from motion import clips, angle
from pathlib import Path
import csv, json

P = Path(__file__).resolve().parents[1]
C = P / "Review/Checks"
angles = {"L": "左视", "B": "正背", "R": "右视"}
ids = list(clips)
titles = [
    "左视绑定复核",
    "正背绑定复核",
    "右视绑定复核",
    "左视待机",
    "正背待机",
    "右视待机",
    "左视攻击",
    "正背攻击",
    "右视攻击",
    "左视与正背",
    "正背与右视",
    "左侧回摆",
    "右侧回摆",
    "慢移到左侧",
    "慢移到右侧",
    "快移到左侧",
    "快移到右侧",
]
outline = (
    ["定稿与实渲　/　关节极值与归位"] * 3
    + ["原速循环　/　呼吸、发束与腰包"] * 3
    + ["原速连播　/　F03–04 独立特效"] * 3
    + ["原速正放与反放　/　同一动作源"] * 2
    + ["原速一次　/　半速复查一次"] * 2
    + ["原速转场　/　直接接待机", "原速转场　/　直接接攻击"]
    + ["加速转场　/　同侧回摆后接攻击"] * 2
)
stages = ["04   绑定复核"] * 3 + ["05   独立动作"] * 10 + ["05   连续播放"] * 4


def tc(i):
    return f"{i // 1440:02d}:{i // 24 % 60:02d}.{i % 24:02d}"


def entry(i, f):
    if i < 3:
        v = "LBR"[i]
        first = "Idle_" + ["Left", "Back", "Right"][i]
        n = max(1, min(f - 18, 73))
        return (
            v,
            "Probe_" + v if 19 <= f < 92 else first,
            n if 19 <= f < 92 else 1,
            (
                "定稿对照"
                if f < 19
                else "回到定姿"
                if f >= 91
                else ["抬臂", "屈膝", "侧移骨盆", "转头", "衣摆和腰包", "发梢"][min(5, (n - 1) // 12)]
            ),
        )
    if i < 13:
        n = ids[i - 3]
        v = angle(n)
        end = clips[n]
        if n.startswith(("Fire", "Idle")):
            return v, n, f % end + 1, "第 %02d 轮" % (1 + f // end)
        if n.startswith("Turn"):
            start, stop = "LB" if v == "L" else "BR"
            if f < 55:
                return stop, n, f + 1, "正放"
            if f < 109:
                return start, n, 109 - f, "反放"
            return start, n, 1, "回到起点"
        if f < 35:
            return v, n, f + 1, "原速"
        if f < 42:
            return v, n, 35, "收稳"
        if f < 112:
            return v, n, 1 + (f - 42) // 2, "半速复查"
        return v, n, 35, "收稳"
    left = i in (13, 15)
    v = "L" if left else "R"
    s = "Left" if left else "Right"
    turn = "Turn_Left_Back" if left else "Turn_Back_Right"
    quick = i >= 15
    times = list(range(1, 56, 2)) if quick else list(range(1, 56))
    if f < len(times):
        return v, turn, 56 - times[f] if left else times[f], "快移" if quick else "慢移"
    # The landing sample also serves as F01 of the following clip.
    j = f - len(times)
    if quick and j < 34:
        return v, "Settle_" + s, j + 2, "同侧回摆"
    if quick:
        j -= 34
    follow = ("Idle_" if i == 13 else "Fire_") + s
    return (
        v,
        follow,
        (j + 1) % clips[follow] + 1,
        "直接待机" if i == 13 else ("直接攻击" if i == 14 else "收稳后攻击"),
    )


def catalog():
    rows = []
    transitions = []
    for i in range(17):
        prev = None
        for f in range(120):
            v, n, fr, tag = entry(i, f)
            row = [tc(120 * i + f), 120 * i + f + 1, i + 1, titles[i], v, n, fr, tag]
            rows.append(row)
            if prev and i >= 13 and prev[5] != n:
                transitions.append([row[0], row[3], prev[5], prev[6], n, 1, fr, "共用到位帧"])
            prev = row
    for name, cols, data in [
        (
            "播放索引",
            ["时分秒帧_mm_ss_ff", "合辑帧", "段落", "标题", "左栏锚点", "右栏来源", "本地帧", "节拍"],
            rows,
        ),
        (
            "衔接表",
            ["接入时间", "片段", "前动作", "末次采样", "后动作", "共用锚点", "下一采样", "处理"],
            transitions,
        ),
    ]:
        with (C / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(data)
    assert len(transitions) == 6 and len(rows) == 2040


if __name__ == "__main__":
    catalog()
