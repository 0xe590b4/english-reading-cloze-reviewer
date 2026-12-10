#!/usr/bin/env python3
"""由逐题表算出五维报告里的数字，避免手算出错。

用法:
    python3 tally.py items.csv                 # 易读文本
    python3 tally.py items.csv --md            # 可直接粘进报告的 Markdown
    python3 tally.py items.csv --part          # 追加按题型的交叉表
    python3 tally.py items.csv --strict        # 填空类：◐ 按 0 分算
    python3 tally.py items.csv --log progress/log.csv --test Test9 --calib 初一·星级训练

CSV 表头（顺序固定，题型可留空）:
    题号,题型,学生答案,标准答案,判定,痕迹,错因类型

判定:     ✓ 对  ◐ 半对  ✗ 错  ？ 待定
痕迹:     有效 | 形式化 | 跳步     （兼容旧值：完整＝有效）
错因类型: 知识 | 习惯 | —（答对时填 —）
动作(可选): 是 | 否 | 空   标记该题是否出现"示范动作"，用于算动作出现率

只依赖标准库。
"""

import csv
import os
import sys
from collections import Counter, OrderedDict
from datetime import date as _date

OK, HALF, BAD, UNSURE = "✓", "◐", "✗", "？"
VALID, FORMAL, JUMP = "有效", "形式化", "跳步"
LOG_HEADER = ["日期", "卷号", "范围", "口径", "题数", "得分", "含待定正确率",
              "不含待定正确率", "有效", "形式化", "跳步", "A组正确率", "B组正确率", "动作出现率", "备注"]


def norm_trace(v):
    v = (v or "").strip()
    return VALID if v in ("完整", "有效") else v


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = [r for r in csv.DictReader(fh) if (r.get("题号") or "").strip()]
    if not rows:
        sys.exit("CSV 里没有有效数据行")
    missing = {"题号", "学生答案", "标准答案", "判定", "痕迹", "错因类型"} - set(rows[0])
    if missing:
        sys.exit(f"CSV 缺列: {', '.join(sorted(missing))}")
    for r in rows:
        r["痕迹"] = norm_trace(r.get("痕迹"))
        r["判定"] = (r.get("判定") or "").strip()
        r["题型"] = (r.get("题型") or "").strip()
        r["动作"] = (r.get("动作") or "").strip()
        if r["痕迹"] not in (VALID, FORMAL, JUMP, ""):
            sys.exit(f"第 {r['题号']} 题痕迹取值非法：{r['痕迹']}（有效 / 形式化 / 跳步）")
    return rows


def score_of(verdict, strict=False):
    verdict = verdict.strip()
    if verdict in (OK, UNSURE):
        return 1.0
    if verdict == HALF:
        return 0.0 if strict else 0.5
    return 0.0


def pct(a, b):
    return "—" if b == 0 else f"{a / b * 100:.0f}%"


def rate(a, b):
    return None if b == 0 else a / b


def group_stats(rows, pred):
    """正确率口径与得分一致：✓ 与 ？ 都算对（？按参考答案给分）。"""
    sub = [r for r in rows if pred(r)]
    right = sum(1 for r in sub if r["判定"] in (OK, UNSURE))
    return right, len(sub)


def tally(rows, strict=False, with_part=False):
    total = len(rows)
    got = sum(score_of(r["判定"], strict) for r in rows)
    lost = sum(1 - score_of(r["判定"], strict) for r in rows)

    sure = [r for r in rows if r["判定"] != UNSURE]
    got_sure = sum(score_of(r["判定"], strict) for r in sure)

    traces = Counter(r["痕迹"] for r in rows)
    stable = sum(1 for r in rows if r["痕迹"] == VALID and r["判定"] == OK)

    a = group_stats(rows, lambda r: r["痕迹"] == VALID)
    b = group_stats(rows, lambda r: r["痕迹"] in (FORMAL, JUMP))
    cause = Counter(r["错因类型"].strip() for r in rows
                    if score_of(r["判定"], strict) < 1.0
                    and r["错因类型"].strip() not in ("", "—"))

    action_rows = [r for r in rows if r.get("动作") not in ("", None)]
    action_hit = sum(1 for r in action_rows if r["动作"] == "是")

    parts = OrderedDict()
    if with_part:
        for r in rows:
            key = r["题型"] or "未标题型"
            p = parts.setdefault(key, {"n": 0, "right": 0, "valid": 0})
            p["n"] += 1
            p["right"] += 1 if r["判定"] in (OK, UNSURE) else 0
            p["valid"] += 1 if r["痕迹"] == VALID else 0

    return {
        "total": total, "got": got, "got_sure": got_sure, "n_sure": len(sure),
        "lost": lost, "traces": traces, "stable": stable,
        "a": a, "b": b, "cause": cause, "parts": parts,
        "jumps": [r["题号"] for r in rows if r["痕迹"] == JUMP],
        "formals": [r["题号"] for r in rows if r["痕迹"] == FORMAL],
        "unsure": [r["题号"] for r in rows if r["判定"] == UNSURE],
        "action_hit": action_hit, "action_n": len(action_rows),
    }


def ties(s):
    return bool(s["a"][1] and s["b"][1] and rate(*s["a"]) == rate(*s["b"]))


def render_text(s):
    out = [
        f"【硬核得分】{s['got']:g}/{s['total']}（{pct(s['got'], s['total'])}），失分 {s['lost']:g} 分",
        f"  含待定 {s['got']:g}/{s['total']}  |  不含待定 {s['got_sure']:g}/{s['n_sure']}",
        f"  稳定得分 {s['stable']}/{s['total']}（痕迹有效且答对）",
        "",
        "【过程合规】"
        f"有效 {s['traces'].get(VALID, 0)}  ·  形式化 {s['traces'].get(FORMAL, 0)}"
        f"  ·  跳步 {s['traces'].get(JUMP, 0)}  / 共 {s['total']}",
        "  形式化题号  " + ("、".join(s["formals"]) if s["formals"] else "无"),
        "  跳步题号    " + ("、".join(s["jumps"]) if s["jumps"] else "无"),
        "",
        "【相关性】",
        f"  A 组（痕迹有效）{s['a'][0]}/{s['a'][1]}  {pct(*s['a'])}",
        f"  B 组（形式化+跳步）{s['b'][0]}/{s['b'][1]}  {pct(*s['b'])}",
    ]
    for key, p in s["parts"].items():
        out.append(f"  · {key}  {p['right']}/{p['n']}  {pct(p['right'], p['n'])}")
    out.append("")
    if s["action_n"]:
        out.append(f"【动作出现率】{s['action_hit']}/{s['action_n']}  {pct(s['action_hit'], s['action_n'])}"
                   "（示范动作在卷面出现的题数占比，和正确率分开看）")
    out.append("【错因】" + ("  ".join(f"{k} {v} 项" for k, v in s["cause"].items()) or "无失分"))
    if s["unsure"]:
        out.append(f"  待定题号 {'、'.join(s['unsure'])}：两个正确率都要写进报告")
    if ties(s):
        out.append("  两组打平，本次数据说明不了差别，报告里必须写清并引用上一次对照。")
    return "\n".join(out)


def render_md(s):
    lines = [
        f"得分 **{s['got']:g}/{s['total']}**（{pct(s['got'], s['total'])}），失分 {s['lost']:g} 分；"
        f"含待定 {s['got']:g}/{s['total']}，不含待定 {s['got_sure']:g}/{s['n_sure']}；"
        f"稳定得分 **{s['stable']}/{s['total']}**。",
        "",
        "| 分组 | 题数 | 正确 | 正确率 |",
        "|---|---|---|---|",
        f"| A 组（痕迹有效） | {s['a'][1]} | {s['a'][0]} | {pct(*s['a'])} |",
        f"| B 组（形式化+跳步） | {s['b'][1]} | {s['b'][0]} | {pct(*s['b'])} |",
        "",
    ]
    if s["action_n"]:
        lines.append(f"动作出现率：**{s['action_hit']}/{s['action_n']}**"
                     f"（{pct(s['action_hit'], s['action_n'])}）——示范动作在卷面出现的占比，和正确率分开看。")
    lines += [
        "过程合规："
        f"有效 {s['traces'].get(VALID, 0)}、形式化 {s['traces'].get(FORMAL, 0)}、"
        f"跳步 {s['traces'].get(JUMP, 0)}（共 {s['total']} 题）"
        + (f"；形式化 {'、'.join(s['formals'])}" if s["formals"] else "")
        + (f"；跳步 {'、'.join(s['jumps'])}" if s["jumps"] else ""),
        "",
        "错因：" + ("，".join(f"{k}缺口 {v} 项" for k, v in s["cause"].items()) or "无失分"),
    ]
    if s["parts"]:
        lines += ["", "| 题型 | 题数 | 正确 | 正确率 | 有效题占比 |", "|---|---|---|---|---|"]
        for key, p in s["parts"].items():
            lines.append(f"| {key} | {p['n']} | {p['right']} | {pct(p['right'], p['n'])} | "
                         f"{p['valid']}/{p['n']} |")
    if ties(s):
        lines += ["", "注：两组打平，本次数据说明不了差别，须引用上一套对照。"]
    return "\n".join(lines)


def append_log(path, s, test, calib, note):
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(LOG_HEADER)
        w.writerow([
            _date.today().isoformat(), test, "ALL", calib, s["total"],
            f"{s['got']:g}", pct(s["got"], s["total"]), pct(s["got_sure"], s["n_sure"]),
            s["traces"].get(VALID, 0), s["traces"].get(FORMAL, 0), s["traces"].get(JUMP, 0),
            pct(*s["a"]), pct(*s["b"]), pct(s["action_hit"], s["action_n"]), note,
        ])
    return path


def main():
    args = sys.argv[1:]
    opts, rest, i = {}, [], 0
    while i < len(args):
        a = args[i]
        if a.startswith("--"):
            key = a[2:]
            if key in ("log", "test", "calib", "note"):
                opts[key] = args[i + 1] if i + 1 < len(args) else ""
                i += 2
                continue
            opts[key] = True
        else:
            rest.append(a)
        i += 1

    if not rest:
        sys.exit(__doc__)

    strict = bool(opts.get("strict"))
    stats = tally(load(rest[0]), strict=strict, with_part=bool(opts.get("part")))
    print(render_md(stats) if opts.get("md") else render_text(stats))

    if opts.get("log"):
        if not opts.get("test"):
            sys.exit("用 --log 时必须给 --test TestN，否则台账里分不清哪套卷")
        p = append_log(opts["log"], stats, opts["test"],
                       opts.get("calib", "未标口径"), opts.get("note", ""))
        print(f"\n已追加台账：{p}")


if __name__ == "__main__":
    main()