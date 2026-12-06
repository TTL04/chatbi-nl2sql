# -*- coding: utf-8 -*-
# SQLBot 自动化评测脚本：批量问 60 条问题，自动记录 SQL / 结果 / 耗时，写回评测记录表
# 用法：python3 run_eval.py   （在本地跑，连服务器上的 SQLBot）
# 运行前设置环境变量：export SQLBOT_BASE=http://<服务器IP>:8000/api/v1/mcp SQLBOT_PWD=你的密码
import json
import os
import time
import urllib.request
import openpyxl

BASE = os.environ.get("SQLBOT_BASE", "http://<服务器IP>:8000/api/v1/mcp")
DS_ID = 1  # 物料库第一版
USERNAME = "admin"
PASSWORD = os.environ.get("SQLBOT_PWD", "")

# 60 条评测问题（与 05_评测记录表.xlsx 一一对应）
QUESTIONS = [
    "物料总共有多少种？",
    "现存数量最多的是哪个物料编码？现存多少？",
    "物料有哪些分类？",
    "伺服电机 750W 的规格型号是什么？",
    "采购单总共有多少条？",
    "状态为\"在途\"的采购单有多少条？",
    "供应商总共有几家？",
    "齿轮箱总成的参考单价是多少？",
    "线边仓有哪些物料？",
    "深沟球轴承 6204 在原料仓现存多少？",
    "成品类物料有哪些？",
    "库存表一共有多少条记录？",
    "提升机总成的参考单价是多少？",
    "采购单里\"部分到货\"的有多少条？",
    "BOM 表里有多少条记录？",
    "变频器 2.2kW 属于哪个分类？",
    "哪些物料属于\"标准件\"分类？",
    "触摸屏 7 寸的参考单价是多少？",
    "采购单 PO-20261117 采购了多少数量？",
    "仓库有哪些？",
    "伺服电机 750W 的可用数量是多少？",
    "现存数量最多的物料，名称是什么？",
    "采购单 PO-20261101 采购的是什么物料？",
    "苏州精工机电供应哪些物料？",
    "GBX-100 的 BOM 有哪些子件？",
    "齿轮箱壳体在哪些仓库、各存了多少？",
    "无锡轴承集团的采购量是多少？",
    "各供应商分别有几条采购单？",
    "成品类物料各库存多少？",
    "电机类物料的平均单价是多少？",
    "提升机总成 LFT-500 的 BOM 有哪些子件？",
    "接近开关 NPN 在哪些仓库有库存？",
    "采购单 PO-20261109 采购的物料名称是什么？",
    "铝型材 7075 的参考单价是多少？",
    "哪些供应商供应\"电气件\"？",
    "同步带 HTD5M 的可用数量是多少？",
    "深沟球轴承 6205 关联哪些采购单？",
    "同时在原料仓和线边仓的物料有多少种？",
    "齿轮 Z=40 由哪个供应商供货？",
    "各仓库的库存记录数分别是多少？",
    "GBX-100 齐套吗？能生产多少台？",
    "生产 50 台 GBX-100 缺哪些料、各缺多少？",
    "哪些非成品物料可用库存低于 20？",
    "各物料分类的库存金额是多少？",
    "各供应商还有多少采购没到货？",
    "GBX-100 每个子件的齐套率明细？",
    "哪个物料\"现存减可用\"差额最大？",
    "采购完成率最高的供应商是谁？",
    "库存总金额是多少？",
    "库存金额最高的物料分类是哪个？",
    "LFT-500 提升机齐套吗？能生产多少台？",
    "CVY-200 输送机齐套吗？能生产多少台？",
    "生产 20 台 CVY-200 缺哪些料、各缺多少？",
    "RDC-50 减速机齐套吗？能生产多少台？",
    "哪些物料有在途数量？",
    "库存金额最高的单个物料是哪个？",
    "在途数量最多的物料是哪个？",
    "采购单里未到货数量最多的是哪一单？",
    "全部成品齐套各能生产多少台？",
    "把 GBX-100 产能从 30 台提到 100 台，需补哪些料？",
]


def post(path, data, timeout=180):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        return json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    except Exception as e:
        return {"__error__": str(e)}


def fmt_result(data):
    """把返回的数据行格式化成可读字符串"""
    if not data:
        return "(空)"
    parts = []
    for row in data[:3]:  # 最多显示 3 行
        parts.append(", ".join(f"{k}={v}" for k, v in row.items()))
    if len(data) > 3:
        parts.append(f"...共 {len(data)} 行")
    return " | ".join(parts)


def main():
    # 1. 登录
    r = post("/access_token", {"username": USERNAME, "password": PASSWORD})
    if "__error__" in r or not r.get("data", {}).get("access_token"):
        print("❌ 登录失败:", r)
        return
    token = r["data"]["access_token"]
    print(f"✅ 登录成功，开始跑 {len(QUESTIONS)} 条...\n")

    # 2. 打开评测记录表
    wb = openpyxl.load_workbook("../05_评测记录表.xlsx")
    ws = wb.active

    ok = 0
    for idx, q in enumerate(QUESTIONS, start=1):
        row = idx + 1  # 第 1 行是表头
        try:
            # 每条新建对话，避免多轮上下文干扰
            chat = post("/mcp_start", {"token": token})
            if "__error__" in chat:
                raise Exception(chat["__error__"])
            chat_id = chat["data"]["chat_id"]

            t0 = time.time()
            r = post("/mcp_question", {
                "chat_id": chat_id,
                "question": q,
                "token": token,
                "stream": False,
                "datasource_id": DS_ID,
            })
            elapsed = round(time.time() - t0, 2)

            if "__error__" in r:
                ws.cell(row=row, column=9, value="❌ 异常")
                print(f"[{idx:2d}] ❌ 异常 | {q} | {r['__error__'][:50]}")
                time.sleep(0.5)
                continue

            success = r.get("success", False)
            sql = r.get("sql", "")
            data = r.get("data", {}).get("data", [])
            result_str = fmt_result(data)

            # 填表：实际SQL(5) / 返回结果(6) / 耗时(7) / SQL可执行(9)
            ws.cell(row=row, column=5, value=sql)
            ws.cell(row=row, column=6, value=result_str[:500])
            ws.cell(row=row, column=7, value=elapsed)
            ws.cell(row=row, column=9, value="✅" if success else "❌")

            if success:
                ok += 1
            print(f"[{idx:2d}] {'✅' if success else '❌'} {q} | {elapsed}s | {result_str[:55]}")

        except Exception as e:
            ws.cell(row=row, column=9, value="❌ 异常")
            print(f"[{idx:2d}] ❌ 异常 | {q} | {str(e)[:50]}")

        time.sleep(0.5)  # 避免打太快

    # 3. 保存
    wb.save("../05_评测记录表.xlsx")
    print(f"\n🎯 跑完 {len(QUESTIONS)} 条：SQL 可执行 {ok} 条，失败 {len(QUESTIONS) - ok} 条")
    print("已写回 05_评测记录表.xlsx（检索、结果正确两列留空，需人工判定）")


if __name__ == "__main__":
    main()
