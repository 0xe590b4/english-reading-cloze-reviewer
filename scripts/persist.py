#!/usr/bin/env python3
"""落盘自动化：一条命令写三张表（log / actions / vocab）。

批改完不用手动开 CSV。把该记的记进去，下次开批前 status 一读就能结算。

子命令：
  persist.py init [--dir progress]
      第一次用：建 log.csv / actions.csv / vocab.csv 三张空表（表头见 references/progress.md）。

  persist.py log items.csv --test TestN --calib 初一·星级训练 [--strict] [--note ...]
      按逐题表算五维数字，追加 log.csv 一行（复用 tally.py 的算法，不另造口径）。
      items.csv 表头：题号,题型,学生答案,标准答案,判定,痕迹,错因类型[,动作]

  persist.py actions "A1|动作内容" "A2|动作内容" ["A3|动作内容"]
      登记新一批动作，结果留空待下套结算。

  persist.py settle A1 做到 "Test9 第3题卷面有预判词"
      结算上期某条动作。结果取：做到 / 部分 / 没做。

  persist.py vocab museum "museum→museum's，漏所有格"
      记错词。同一个词再错自动复现 +1；连续两套不再错才由人改"已消灭"。

  persist.py status [--dir progress]
      打印三张表摘要 + 待结算动作 + 未消灭错词。

只依赖标准库（log 部分复用同目录 tally.py）。
"""

import argparse
import csv
import os
import sys
from datetime import date as _date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tally  # noqa: E402  复用 load / tally / render_md / append_log / LOG_HEADER

LOG_HEADER = tally.LOG_HEADER
ACTIONS_HEADER = ["编号", "登记日期", "动作", "结算日期", "结果", "证据", "备注"]
VOCAB_HEADER = ["词", "错法", "首次日期", "复现次数", "最近日期", "状态"]


def table_path(d, name):
    return os.path.join(d, name)


def _write_rows(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


def _read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def cmd_init(d):
    os.makedirs(d, exist_ok=True)
    for name, header in [("log.csv", LOG_HEADER), ("actions.csv", ACTIONS_HEADER),
                         ("vocab.csv", VOCAB_HEADER)]:
        p = table_path(d, name)
        if os.path.exists(p):
            print(f"已存在，跳过：{p}")
        else:
            _write_rows(p, header, [])
            print(f"建表：{p}")


def cmd_log(d, items_csv, test, calib, strict, note):
    if not os.path.exists(items_csv):
        sys.exit(f"找不到逐题表：{items_csv}")
    rows = tally.load(items_csv)
    s = tally.tally(rows, strict=strict, with_part=True)
    os.makedirs(d, exist_ok=True)
    p = table_path(d, "log.csv")
    tally.append_log(p, s, test, calib, note)
    print(tally.render_md(s))
    print(f"\n已追加 log.csv：{p}")


def cmd_actions(d, specs):
    os.makedirs(d, exist_ok=True)
    p = table_path(d, "actions.csv")
    new = not os.path.exists(p)
    today = _date.today().isoformat()
    with open(p, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(ACTIONS_HEADER)
        for spec in specs:
            if "|" in spec:
                aid, act = spec.split("|", 1)
            else:
                aid, act = "", spec
            w.writerow([aid, today, act, "", "", "", ""])
    print(f"登记 {len(specs)} 条动作到 {p}（结果留空，待下套结算）")


def cmd_settle(d, aid, result, evidence):
    p = table_path(d, "actions.csv")
    if not os.path.exists(p):
        sys.exit(f"找不到 {p}，先 init 再登记动作")
    rows = _read_rows(p)
    header = rows[0].keys() if rows else ACTIONS_HEADER
    target = None
    for r in rows:
        if (r.get("编号") or "").strip() == aid and not (r.get("结果") or "").strip():
            target = r  # 取最近一条待结算的（列表顺序即登记顺序，最后一次覆盖）
    if target is None:
        sys.exit(f"没有待结算的动作 {aid}（可能已结算，或编号不匹配）")
    target["结算日期"] = _date.today().isoformat()
    target["结果"] = result
    target["证据"] = evidence
    _write_rows(p, header, rows)
    print(f"已结算 {aid}：{result}（证据：{evidence}）")


def cmd_vocab(d, word, err):
    os.makedirs(d, exist_ok=True)
    p = table_path(d, "vocab.csv")
    rows = _read_rows(p) if os.path.exists(p) else []
    header = rows[0].keys() if rows else VOCAB_HEADER
    today = _date.today().isoformat()
    found = None
    for r in rows:
        if (r.get("词") or "").strip() == word:
            found = r
            break
    if found:
        found["复现次数"] = str(int(found.get("复现次数") or 0) + 1)
        found["最近日期"] = today
        found["状态"] = "未消灭"
        print(f"{word} 复现 +1（第 {found['复现次数']} 次），状态改回未消灭")
    else:
        rows.append({"词": word, "错法": err, "首次日期": today,
                     "复现次数": "1", "最近日期": today, "状态": "未消灭"})
        print(f"新记错词：{word}")
    _write_rows(p, header, rows)


def cmd_status(d):
    for name in ("log.csv", "actions.csv", "vocab.csv"):
        p = table_path(d, name)
        if not os.path.exists(p):
            print(f"{name}: 不存在（先 init）")
            continue
        rows = _read_rows(p)
        print(f"{name}: {len(rows)} 行")
        if name == "actions.csv":
            pending = [r for r in rows if not (r.get("结果") or "").strip()]
            if pending:
                print("  待结算：" + "；".join(
                    f"{r.get('编号')} {r.get('动作')}" for r in pending))
        if name == "vocab.csv":
            alive = [r for r in rows if (r.get("状态") or "") != "已消灭"]
            if alive:
                print("  未消灭：" + "、".join(
                    f"{r.get('词')}×{r.get('复现次数')}" for r in alive))


def main():
    ap = argparse.ArgumentParser(description="英语批改 Skill 落盘自动化", add_help=True)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="建三张空表")
    p_init.add_argument("--dir", default="progress")

    p_log = sub.add_parser("log", help="算五维数字并追加 log.csv")
    p_log.add_argument("items_csv")
    p_log.add_argument("--dir", default="progress")
    p_log.add_argument("--test", required=True)
    p_log.add_argument("--calib", default="未标口径")
    p_log.add_argument("--strict", action="store_true")
    p_log.add_argument("--note", default="")

    p_actions = sub.add_parser("actions", help="登记新动作")
    p_actions.add_argument("--dir", default="progress")
    p_actions.add_argument("specs", nargs="+")

    p_settle = sub.add_parser("settle", help="结算上期动作")
    p_settle.add_argument("--dir", default="progress")
    p_settle.add_argument("aid")
    p_settle.add_argument("result", choices=["做到", "部分", "没做"])
    p_settle.add_argument("evidence")

    p_vocab = sub.add_parser("vocab", help="记错词")
    p_vocab.add_argument("--dir", default="progress")
    p_vocab.add_argument("word")
    p_vocab.add_argument("err")

    p_status = sub.add_parser("status", help="三张表摘要")
    p_status.add_argument("--dir", default="progress")

    a = ap.parse_args()
    d = a.dir

    if a.cmd == "init":
        cmd_init(d)
    elif a.cmd == "log":
        cmd_log(d, a.items_csv, a.test, a.calib, a.strict, a.note)
    elif a.cmd == "actions":
        cmd_actions(d, a.specs)
    elif a.cmd == "settle":
        cmd_settle(d, a.aid, a.result, a.evidence)
    elif a.cmd == "vocab":
        cmd_vocab(d, a.word, a.err)
    elif a.cmd == "status":
        cmd_status(d)


if __name__ == "__main__":
    main()
