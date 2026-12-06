#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQLBot 标准 MCP 适配器（stdio 模式）
=====================================
作用：把 SQLBot 的自定义 HTTP 接口（/api/v1/mcp/*）包装成「标准 Model Context Protocol」，
     让支持 MCP 的客户端，能通过标准 MCP 直接调用 SQLBot 问数。

SQLBot 原接口不是标准 MCP（只是路径带 /mcp 字样的 HTTP REST），
本适配器补齐了 MCP 协议层（initialize / tools/list / tools/call / ping），
并把 SQLBot 的能力封装成 3 个 MCP 工具：
    1. sqlbot_ask              问数（核心）
    2. sqlbot_list_datasources 列出数据源
    3. sqlbot_list_models      列出可用模型

用法（在客户端的 mcp.json 里配，路径换成实际部署位置）：
{
  "mcpServers": {
    "sqlbot": {
      "command": "python3",
      "args": ["<项目路径>/sqlbot_mcp_server.py"]
    }
  }
}

运行前需设置以下环境变量（敏感信息不硬编码）：
  export SQLBOT_BASE=http://<服务器IP>:8000/api/v1/mcp
  export SQLBOT_USER=admin
  export SQLBOT_PWD=你的SQLBot密码
"""
import json
import os
import sys
import urllib.request

# ===== 配置（敏感信息从环境变量读取）=====
SQLBOT_BASE = os.environ.get("SQLBOT_BASE", "http://<服务器IP>:8000/api/v1/mcp")
SQLBOT_USER = os.environ.get("SQLBOT_USER", "admin")
SQLBOT_PWD = os.environ.get("SQLBOT_PWD", "")
SERVER_NAME = "sqlbot-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"


def log(*args):
    """日志写 stderr，避免污染 stdout 的 JSON-RPC 通道"""
    print("[sqlbot-mcp]", *args, file=sys.stderr, flush=True)


def http_post(path, data=None, timeout=180):
    url = SQLBOT_BASE + path
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def get_token():
    """登录 SQLBot，拿 access_token"""
    r = http_post("/access_token", {"username": SQLBOT_USER, "password": SQLBOT_PWD})
    data = r.get("data", r)
    return data.get("access_token")


# ===== 工具实现（内部调 SQLBot HTTP 接口）=====

def tool_ask(question, datasource_id=1):
    """问数：一句话问题 → SQL + 结果数据"""
    token = get_token()
    r = http_post("/mcp_start", {"token": token})
    chat = r.get("data", r)
    chat_id = chat.get("chat_id")
    r = http_post("/mcp_question", {
        "chat_id": chat_id,
        "question": question,
        "token": token,
        "stream": False,
        "datasource_id": datasource_id,
    })
    # mcp_question 返回顶层直接是 success/sql/data 结构
    success = r.get("success", False)
    sql = r.get("sql", "")
    payload = r.get("data") or {}
    fields = payload.get("fields", []) if isinstance(payload, dict) else []
    rows = payload.get("data", []) if isinstance(payload, dict) else []
    return {
        "success": success,
        "sql": sql,
        "fields": fields,
        "rows": rows,
    }


def tool_list_datasources():
    """列出数据源"""
    token = get_token()
    r = http_post("/mcp_ds_list", {"token": token, "oid": "1"})
    data = r.get("data", r)
    if not isinstance(data, list):
        data = []
    result = []
    for d in data:
        result.append({
            "id": d.get("id"),
            "name": d.get("name"),
            "type": d.get("type"),
            "num": d.get("num"),
        })
    return result


def tool_list_models():
    """列出可用模型"""
    r = http_post("/mcp_model_list", {"oid": "1"})
    data = r.get("data", [])
    return data if isinstance(data, list) else []


# ===== 工具 schema（供客户端 tools/list 展示）=====

TOOLS = [
    {
        "name": "sqlbot_ask",
        "description": "向 SQLBot 提问查询业务数据，返回生成的 SQL 和查询结果。"
                       "用于查询某制造企业物料部数据（物料、库存、BOM、采购单、供应商），"
                       "支持自然语言，例如『伺服电机的可用数量是多少』『各物料分类的库存金额』『GBX-100 齐套吗』。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "要查询的自然语言问题"},
                "datasource_id": {"type": "integer", "description": "数据源 ID，默认 1（物料库第一版）", "default": 1},
            },
            "required": ["question"],
        },
    },
    {
        "name": "sqlbot_list_datasources",
        "description": "列出 SQLBot 中当前用户可用的数据源（库）列表，含 id、名称、类型、表数量。",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "sqlbot_list_models",
        "description": "列出 SQLBot 中配置的可用大模型列表。",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def call_tool(name, arguments):
    if name == "sqlbot_ask":
        question = (arguments or {}).get("question", "")
        ds = (arguments or {}).get("datasource_id", 1) or 1
        if not question:
            return "错误：缺少 question 参数", True
        r = tool_ask(question, ds)
        return json.dumps(r, ensure_ascii=False, indent=2), not r.get("success")
    elif name == "sqlbot_list_datasources":
        return json.dumps(tool_list_datasources(), ensure_ascii=False, indent=2), False
    elif name == "sqlbot_list_models":
        return json.dumps(tool_list_models(), ensure_ascii=False, indent=2), False
    else:
        return f"未知工具：{name}", True


def handle_request(msg):
    method = msg.get("method")
    msg_id = msg.get("id")

    # 通知类（无 id），不响应
    if msg_id is None:
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0", "id": msg_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    elif method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    elif method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
    elif method == "tools/call":
        params = msg.get("params", {})
        name = params.get("name", "")
        arguments = params.get("arguments", {})
        try:
            text, is_error = call_tool(name, arguments)
            return {
                "jsonrpc": "2.0", "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": text}],
                    "isError": is_error,
                },
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0", "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": f"调用失败：{str(e)}"}],
                    "isError": True,
                },
            }
    else:
        return {
            "jsonrpc": "2.0", "id": msg_id,
            "error": {"code": -32601, "message": f"方法不存在：{method}"},
        }


def main():
    log(f"启动，连 SQLBot: {SQLBOT_BASE}")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        try:
            resp = handle_request(msg)
        except Exception as e:
            resp = {
                "jsonrpc": "2.0", "id": msg.get("id"),
                "error": {"code": -32603, "message": f"内部错误：{str(e)}"},
            }
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
