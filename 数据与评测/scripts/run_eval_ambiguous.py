# -*- coding: utf-8 -*-
# 模棱两可/口语化问题评测：跑 10 条刁钻问题，打印完整 SQL + 结果，看 SQLBot 真实水平
import json
import os
import time
import urllib.request

BASE = os.environ.get("SQLBOT_BASE", "http://<服务器IP>:8000/api/v1/mcp")
DS_ID = 1

# 10 条"模棱两可/口语化/有歧义"问题
QUESTIONS = [
    "螺栓还有多少能用？",          # 黑话"能用"=可用（不是现存）
    "还有多少料在路上？",          # 黑话"在路上"=在途
    "齿轮箱的料齐不齐？",          # 黑话"齐不齐"=齐套
    "伺服电机有多少库存？",        # 口径歧义：现存50 vs 可用10
    "电机多少钱一个？",            # 模糊指代：有伺服电机、变频器两个
    "哪些料需要补货？",            # 隐含条件缺失：没给阈值
    "为什么库存金额成品类最高？",  # 归因类（最容易瞎编）
    "苏州精工机电那边情况怎么样？", # 模糊综合
    "轴承还有货吗？",              # 模糊：6204、6205 两个轴承
    "采购单都到货了吗？",          # 口径：到货状态汇总
]


def post(path, data, timeout=120):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        return json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    except Exception as e:
        return {"__error__": str(e)}


def main():
    r = post("/access_token", {"username": "admin", "password": os.environ.get("SQLBOT_PWD", "")})
    token = r["data"]["access_token"]
    print("✅ 登录成功\n")

    for idx, q in enumerate(QUESTIONS, 1):
        chat = post("/mcp_start", {"token": token})
        chat_id = chat["data"]["chat_id"]
        r = post("/mcp_question", {
            "chat_id": chat_id, "question": q, "token": token,
            "stream": False, "datasource_id": DS_ID,
        })
        print(f"\n{'='*70}")
        print(f"[{idx}] 问题：{q}")
        if "__error__" in r:
            print(f"  ❌ 异常：{r['__error__']}")
            continue
        print(f"  成功：{r.get('success')}")
        print(f"  SQL：{r.get('sql', '')}")
        data = r.get("data", {}).get("data", [])
        if data:
            for row in data[:4]:
                print(f"  结果：{row}")
            if len(data) > 4:
                print(f"  ...共 {len(data)} 行")
        else:
            print(f"  结果：(空)")
        time.sleep(0.5)


if __name__ == "__main__":
    main()
