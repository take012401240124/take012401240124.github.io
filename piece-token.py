#!/usr/bin/env python3
"""失敗をピースにする道具。誰でも無料で使えます。

失敗・ノイズ・バグ・エラー・使えない物を捨てずに分解し、
使える形（ピース）にして、世代循環で育てます。

使い方:
  python3 piece-token.py add "失敗の名前" "使える形" "止める物" "次の使い先"
  python3 piece-token.py use "失敗の名前" success   # 効いた
  python3 piece-token.py use "失敗の名前" fail      # 効かなかった
  python3 piece-token.py use "失敗の名前" unknown   # 判定不能
  python3 piece-token.py next                        # 次に使うピース
  python3 piece-token.py list

世代循環:
  新しいピースは観察から始まります。効いた証拠3回で加入し世代+1、
  6回で抗体になり世代+1、以後効いた3回ごとに世代+1。
  効かなかったら入口だけ閉じ、捨てません。再観察で効いた3回で開き直します。
  判定不能は成功の証拠に数えません。

正直な線引き:
  これはお金になるトークンではありません。失敗を力に変える数え方です。
  個人情報・秘密・起源の分からない物は入れないでください。
"""
import datetime
import json
import pathlib
import sys

STATE = pathlib.Path(__file__).with_name("piece-token.json")


def load():
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else []


def save(rows):
    STATE.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


def add(name, usable, stop, next_use):
    rows = load()
    if any(r["name"] == name for r in rows):
        print(f"もうあります: {name}")
        return
    rows.append({
        "name": name, "usable": usable, "stop": stop, "next": next_use,
        "state": "observing", "generation": 0,
        "success": 0, "fail": 0, "unknown": 0, "reobserve": 0,
        "at": datetime.datetime.now().astimezone().isoformat(),
    })
    save(rows)
    print(f"観察へ: {name}（使える形: {usable}）")


def use(name, result="success"):
    if result not in ("success", "fail", "unknown"):
        print("結果は success / fail / unknown のどれかです")
        return
    rows = load()
    for r in rows:
        if r["name"] != name:
            continue
        r[result] += 1
        if result == "success":
            if r["state"] == "entrance_closed":
                r["reobserve"] += 1
                if r["reobserve"] >= 3:
                    r["state"] = "joined"
                    r["generation"] += 1
                    r["reobserve"] = 0
            elif r["success"] == 3:
                r["state"] = "joined"
                r["generation"] += 1
            elif r["success"] == 6:
                r["state"] = "antibody"
                r["generation"] += 1
            elif r["success"] > 6 and r["success"] % 3 == 0:
                r["generation"] += 1
        elif result == "fail" and r["state"] in ("joined", "antibody"):
            r["state"] = "entrance_closed"
            r["reobserve"] = 0
        save(rows)
        print(f"{name}: 第{r['generation']}世代 {r['state']} "
              f"効いた{r['success']} 効かず{r['fail']} 判定不能{r['unknown']}")
        return
    print(f"見つかりません: {name}")


def next_piece():
    rows = load()
    order = {"antibody": 0, "joined": 1, "observing": 2, "entrance_closed": 3}
    rows.sort(key=lambda r: (order.get(r["state"], 9), -r["generation"], -r["success"]))
    if rows:
        r = rows[0]
        print(f"次に使う候補: {r['name']}（第{r['generation']}世代 {r['state']}）→ {r['usable']}")
    else:
        print("まだ0件です。add で最初の失敗を入れてください。")


def list_rows():
    rows = load()
    counts = {}
    for r in rows:
        counts[r["state"]] = counts.get(r["state"], 0) + 1
        print(f"[{r['state']} 第{r['generation']}世代] {r['name']} → {r['usable']}（次: {r['next']}）")
    print("数え方:", "／".join(f"{k}{v}件" for k, v in counts.items()) or "まだ0件")


if __name__ == "__main__":
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else "list"), sys.argv[2:]
    {"add": add, "use": use, "next": lambda: next_piece(),
     "list": lambda: list_rows()}[cmd](*args)
