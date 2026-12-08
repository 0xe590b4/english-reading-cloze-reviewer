#!/usr/bin/env python3
"""由逐题表算出五维报告里的数字，避免手算出错。

用法:
    python3 tally.py items.csv            # 输出易读文本
    python3 tally.py items.csv --md       # 输出可直接粘进报告的 Markdown

CSV 表头（顺序固定）:
    题号,学生答案,标准答案,判定,痕迹,错因类型

判定:     ✓ 对  ◐ 半对  ✗ 错  ？ 待定
痕迹:     完整（四类痕迹齐全）| 跳步（至少缺一类）
错因类型: 知识 | 习惯 | —（答对时填 —）

只依赖标准库。题量小于 12 题也能用，只是脚本不会替你判断结论。
"""

import csv
import sys
from collections import Counter

OK, HALF, BAD, UNSURE = "✓", "◐", "✗", "？"
SIMPLE, JUMP = "完整", "跳步"


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = [r for r in csv.DictReader(fh) if (r.get("题号") or "").strip()]
    if not rows:
        sys.exit("CSV 里没有有效数据行")
    missing = {"题号", "学生答案", "标准答案", "判定", "痕迹", "错因类型"} - set(rows[0])
    if missing:
        sys.exit(f"CSV 缺列: {', '.join(sorted(missing))}")
    return rows


def score_of(verdict):
    return {OK: 1.0, HALF: 0.5, UNSURE: 1.0}.get(verdict.strip(), 0.0)


def pct(a, b):
    return "—" if b == 0 else f"{a / b * 100:.0f}%"


def tally(rows):
    total = len(rows)
    got = sum(score_of(r["判定"]) for r in rows)
    verdicts = Counter(r["判定"].strip() for r in rows)
    traced = sum(1 for r in rows if r["痕迹"].strip() == SIMPLE)
    jumps = [r["题号"].strip() for r in rows if r["痕迹"].strip() == JUMP]

    def acc(group):
        sub = [r for r in rows if r["痕迹"].strip() == group]
        right = sum(1 for r in sub if score_of(r["判定"]) == 1.0)
        return right, len(sub)

    a_right, a_all = acc(SIMPLE)
    b_right, b_all = acc(JUMP)

    cause = Counter(r["错因类型"].strip() for r in rows if score_of(r["判定"]) < 1.0)
    lost = sum(1 - score_of(r["判定"]) for r in rows)

    return {
        "total": total, "got": got, "verdicts": verdicts,
        "traced": traced, "jumps": jumps,
        "a": (a_right, a_all), "b": (b_right, b_all),
        "cause": cause, "lost": lost,
    }


def render_text(s):
    out = [
        f"【硬核得分】{s['got']:g}/{s['total']}（{pct(s['got'], s['total'])}）",
        "判定分布  " + "  ".join(f"{k}{v}" for k, v in s["verdicts"].items() if k),
        f"失分合计  {s['lost']:g} 分",
        "",
        f"【过程合规】痕迹齐全 {s['traced']}/{s['total']}（{pct(s['traced'], s['total'])}）",
        "跳步题号  " + ("、".join(s["jumps"]) if s["jumps"] else "无"),
        "",
        "【相关性】",
        f"  A 组（齐全）{s['a'][0]}/{s['a'][1]}  {pct(*s['a'])}",
        f"  B 组（跳步）{s['b'][0]}/{s['b'][1]}  {pct(*s['b'])}",
        "",
        "【错因】" + ("  ".join(f"{k} {v} 项" for k, v in s["cause"].items()) or "无失分"),
    ]
    if s["a"][1] and s["b"][1] and pct(*s["a"]) == pct(*s["b"]):
        out.append("  两组打平，本次数据说明不了差别，报告里必须写清并引用上一次对照。")
    return "\n".join(out)


def render_md(s):
    lines = [
        f"得分 **{s['got']:g}/{s['total']}**（{pct(s['got'], s['total'])}），失分 {s['lost']:g} 分。",
        "",
        "| 分组 | 题数 | 正确 | 正确率 |",
        "|---|---|---|---|",
        f"| A 组（痕迹齐全） | {s['a'][1]} | {s['a'][0]} | {pct(*s['a'])} |",
        f"| B 组（存在跳步） | {s['b'][1]} | {s['b'][0]} | {pct(*s['b'])} |",
        "",
        "过程合规：痕迹齐全 "
        f"{s['traced']}/{s['total']}（{pct(s['traced'], s['total'])}）"
        + (f"；跳步 {('、'.join(s['jumps']))}" if s["jumps"] else "；无跳步"),
        "",
        "错因："
        + ("，".join(f"{k}缺口 {v} 项" for k, v in s["cause"].items()) or "无失分"),
    ]
    return "\n".join(lines)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    stats = tally(load(args[0]))
    print(render_md(stats) if "--md" in sys.argv else render_text(stats))


if __name__ == "__main__":
    main()