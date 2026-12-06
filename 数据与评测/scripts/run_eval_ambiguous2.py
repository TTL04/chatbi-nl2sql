# -*- coding: utf-8 -*-
# 更口语化/模糊问题评测：极简口语、省略、模糊指代
import json
import os
import time
import urllib.request

BASE = os.environ.get("SQLBOT_BASE", "http://<服务器IP>:8000/api/v1/mcp")
DS_ID = 1

QUESTIONS = [
    "螺栓还有多少？",        # 省略关键词：现存还是可用？
    "电机啥价？",            # 极简口语 + 两个电机
    "伺服电机还有货不？",    # 口语"有货不"：现存还是可用？
    "齿轮箱能做几个？",      # 口语化齐套
    "最贵的料是啥？",        # 口语"料""啥"
    "料够不够？",            # 极模糊：够不够什么？
    "最近买的到了没？",      # "最近""东西"都模糊
    "6204 还有多少？",       # 只说型号数字
    "缺料了没？",            # 缺什么料？哪个产品？
    "库存有多少东西？",      # "东西"指代模糊
]


def post(path, data, timeout=120):
    req = urllib.request.Request(
        BASE + path, data=json.dumps(data).encode("utf-8"),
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
