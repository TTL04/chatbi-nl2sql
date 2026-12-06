# -*- coding: utf-8 -*-
"""
ChatBI 智能助手 —— 本地网站后端
功能：① 调 SQLBot 取数（客观）  ② 调 DeepSeek 分析（主观）  ③ 提供元数据面板（数据源/表/术语/示例/权限）
启动：python3 app.py  →  浏览器打开 http://localhost:8765

运行前需设置以下环境变量（敏感信息不硬编码在代码里）：
  export DEEPSEEK_API_KEY=sk-你的DeepSeek密钥
  export SQLBOT_BASE=http://<服务器IP>:8000/api/v1/mcp
  export SQLBOT_USER=admin
  export SQLBOT_PWD=你的SQLBot密码
"""
import json
import os
import urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler

# ===== 配置（敏感信息从环境变量读取）=====
PORT = 8765
SQLBOT_BASE = os.environ.get("SQLBOT_BASE", "http://<服务器IP>:8000/api/v1/mcp")
SQLBOT_USER = os.environ.get("SQLBOT_USER", "admin")
SQLBOT_PWD = os.environ.get("SQLBOT_PWD", "")
DS_ID = 1
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = "deepseek-chat"


def _check_config():
    """启动前校验关键配置，缺失则提示而非静默失败"""
    missing = []
    if not SQLBOT_PWD:
        missing.append("SQLBOT_PWD")
    if not DEEPSEEK_KEY:
        missing.append("DEEPSEEK_API_KEY")
    if "服务器IP" in SQLBOT_BASE:
        missing.append("SQLBOT_BASE")
    if missing:
        raise RuntimeError(
            "缺少环境变量：" + "、".join(missing) +
            "。请在启动前设置，例如：export DEEPSEEK_API_KEY=sk-xxx SQLBOT_PWD=xxx SQLBOT_BASE=http://IP:8000/api/v1/mcp"
        )


# ===== 元数据（供前端「数据源 / 表 / 术语 / 示例 / 权限」面板展示） =====
META = {
    "datasource": {
        "name": "物料库第一版",
        "db": "jinjun_material",
        "engine": "PostgreSQL 18",
        "host": "172.18.0.2",
        "port": 5432,
        "account": "sqlbot_ro（只读账号）",
        "tables": 5,
        "rows": 75,
        "desc": "某制造企业·物料部 ChatBI 演示库，5 张业务表通过物料编码关联，覆盖物料/库存/BOM/采购/供应商五个业务域。",
    },
    "relations": [
        ["inv_stock.material_code", "md_material.material_code", "库存→物料"],
        ["md_bom.parent_code", "md_material.material_code", "BOM父件→物料"],
        ["md_bom.child_code", "md_material.material_code", "BOM子件→物料"],
        ["pur_order.material_code", "md_material.material_code", "采购→物料"],
        ["pur_order.supplier", "md_supplier.supplier_name", "采购→供应商"],
    ],
    "tables": [
        {
            "name": "md_material", "title": "物料主数据", "rows": 22,
            "comment": "物料主数据表：记录物料的编码、名称、分类、规格、单位与参考单价（含税）",
            "columns": [
                ["material_code", "物料编码（主键，全局唯一）"],
                ["material_name", "物料名称"],
                ["category", "物料分类（轴承/紧固件/型材/传动件/电机/电气件/密封件/成品等）"],
                ["spec", "规格型号"],
                ["unit", "计量单位"],
                ["price", "参考单价（元，含税）"],
            ],
        },
        {
            "name": "inv_stock", "title": "库存（核心表）", "rows": 25,
            "comment": "库存表：记录每个物料在每个仓库的库存数量（核心表）",
            "columns": [
                ["material_code", "物料编码（外键，关联 md_material）"],
                ["warehouse", "仓库（原料仓/半成品仓/成品仓/线边仓）"],
                ["on_hand_qty", "现存数量（账面结存）"],
                ["allocated_qty", "已分配数量（已被订单占用）"],
                ["in_transit_qty", "在途数量（采购/调拨中，尚未入库）"],
                ["available_qty", "可用数量 = 现存 − 已分配（口径：可用才能承诺给生产）"],
            ],
        },
        {
            "name": "md_bom", "title": "物料清单 BOM", "rows": 12,
            "comment": "物料清单 BOM 表：成品（父件）由哪些子件组成、每个用多少",
            "columns": [
                ["parent_code", "父件编码（成品/半成品，关联 md_material）"],
                ["child_code", "子件编码（原料/零件，关联 md_material）"],
                ["qty_per", "单位用量（生产 1 个父件所需子件数量）"],
            ],
        },
        {
            "name": "pur_order", "title": "采购单", "rows": 8,
            "comment": "采购单表：物料采购下单与到货情况",
            "columns": [
                ["order_no", "采购单号（主键）"],
                ["material_code", "物料编码（外键，关联 md_material）"],
                ["supplier", "供应商"],
                ["order_qty", "采购数量"],
                ["arrived_qty", "已到货数量"],
                ["status", "状态（在途/部分到货/已完成）"],
            ],
        },
        {
            "name": "md_supplier", "title": "供应商主数据", "rows": 8,
            "comment": "供应商主数据表：记录供货方的编码、名称、供应品类、联系人、电话与状态",
            "columns": [
                ["supplier_code", "供应商编码（主键）"],
                ["supplier_name", "供应商名称（与采购单 supplier 对应）"],
                ["category", "供应品类（电机/轴承/传动件/型材/电气件等）"],
                ["contact", "联系人"],
                ["phone", "联系电话（敏感字段，用于演示列级权限隐藏）"],
                ["is_active", "合作状态（合作中/暂停）"],
            ],
        },
    ],
    "terms": [
        {"name": "可用库存", "syn": "能用的、还剩多少、可发量", "desc": "现存减去已分配后的可用量，对应 available_qty。问「还能用多少」答这个，不是现存。"},
        {"name": "现存数量", "syn": "现存量、账上有多少、库存数", "desc": "仓库账面结存，对应 on_hand_qty。与可用库存差一个已分配量。"},
        {"name": "在途", "syn": "路上、没到的、在途库存", "desc": "已下单未入库，对应 in_transit_qty。在途不能发料。"},
        {"name": "已分配", "syn": "占用、预留、被产线拿走了", "desc": "已被工单占用，对应 allocated_qty。账上有但发不出去。"},
        {"name": "料号", "syn": "编码、料编码、物料编码", "desc": "物料唯一标识，对应 material_code。"},
        {"name": "物料档案", "syn": "物料主数据、物料表", "desc": "一个物料一行，对应 md_material 表。"},
        {"name": "型号", "syn": "规格、规格型号", "desc": "物料具体规格，对应 spec 字段。"},
        {"name": "物料分类", "syn": "大类、品类、类别", "desc": "物料分类，对应 category 字段。"},
        {"name": "单价", "syn": "含税价、参考价、价格", "desc": "物料参考单价（含税），对应 price 字段。"},
        {"name": "BOM", "syn": "配方、物料清单、单机用量", "desc": "成品由哪些子件组成，对应 md_bom 表。"},
        {"name": "单位用量", "syn": "单耗、用量", "desc": "生产 1 个父件所需子件数，对应 qty_per。"},
        {"name": "仓库", "syn": "原料仓、线边仓、半成品仓、成品仓", "desc": "物料存放仓库，对应 warehouse 字段。"},
        {"name": "采购单", "syn": "PO、采购订单", "desc": "对供应商的正式采购订单，对应 pur_order 表。"},
        {"name": "供应商", "syn": "厂商、供货方", "desc": "物料供货方，对应 md_supplier 表。"},
        {"name": "到货量", "syn": "收货、到货、已到货", "desc": "采购单已到货数量，对应 arrived_qty。"},
        {"name": "采购状态", "syn": "在途状态、到货状态", "desc": "采购单执行状态，对应 status（在途/部分到货/已完成）。"},
        {"name": "齐套", "syn": "配套、配套齐不齐", "desc": "某成品所有 BOM 子件库存是否够开工，取最短板判断。"},
        {"name": "缺料", "syn": "短料、缺料了", "desc": "某成品开工时哪些子件不足、各缺多少。"},
    ],
    "examples": [
        {"q": "齿轮箱总成 GBX-100 齐套吗？能生产多少台？",
         "sql": "SELECT b.child_code, m.material_name, b.qty_per, COALESCE(SUM(s.available_qty),0) AS avail, FLOOR(COALESCE(SUM(s.available_qty),0)/b.qty_per) AS can_make FROM md_bom b JOIN md_material m ON m.material_code=b.child_code LEFT JOIN inv_stock s ON s.material_code=b.child_code WHERE b.parent_code='GBX-100' GROUP BY b.child_code, m.material_name, b.qty_per ORDER BY can_make ASC"},
        {"q": "要生产 50 台 GBX-100，缺哪些料、各缺多少？",
         "sql": "SELECT b.child_code, m.material_name, b.qty_per*50 AS need, COALESCE(SUM(s.available_qty),0) AS avail, b.qty_per*50 - COALESCE(SUM(s.available_qty),0) AS gap FROM md_bom b JOIN md_material m ON m.material_code=b.child_code LEFT JOIN inv_stock s ON s.material_code=b.child_code WHERE b.parent_code='GBX-100' GROUP BY b.child_code, m.material_name, b.qty_per HAVING b.qty_per*50 - COALESCE(SUM(s.available_qty),0) > 0 ORDER BY gap DESC"},
        {"q": "GBX-100 的 BOM 有哪些子件，各用多少？",
         "sql": "SELECT p.material_name AS parent_name, c.material_name AS child_name, b.qty_per FROM md_bom b JOIN md_material p ON p.material_code=b.parent_code JOIN md_material c ON c.material_code=b.child_code WHERE b.parent_code='GBX-100' ORDER BY b.child_code"},
        {"q": "哪些物料可用库存不足（低于 20），需要补货？",
         "sql": "SELECT m.material_code, m.material_name, m.category, COALESCE(SUM(s.available_qty),0) AS total_avail FROM md_material m LEFT JOIN inv_stock s ON s.material_code=m.material_code WHERE m.category NOT IN ('成品') GROUP BY m.material_code, m.material_name, m.category HAVING COALESCE(SUM(s.available_qty),0) < 20 ORDER BY total_avail ASC"},
        {"q": "各供应商还有多少采购量没到货（在途汇总）？",
         "sql": "SELECT supplier, SUM(order_qty) AS total_order, SUM(arrived_qty) AS total_arrived, SUM(order_qty - arrived_qty) AS not_arrived FROM pur_order GROUP BY supplier HAVING SUM(order_qty - arrived_qty) > 0 ORDER BY not_arrived DESC"},
        {"q": "各物料分类的库存金额是多少（可用量×单价）？",
         "sql": "SELECT m.category, ROUND(SUM(COALESCE(s.available_qty,0)*m.price),2) AS stock_value FROM md_material m LEFT JOIN inv_stock s ON s.material_code=m.material_code GROUP BY m.category ORDER BY stock_value DESC"},
    ],
    "roles": [
        {"name": "董事长", "account": "demo01", "tables": "全部 5 张表", "perm": "无限制（基准对照组）", "kind": "全量"},
        {"name": "采购员", "account": "demo02", "tables": "全部 5 张表", "perm": "列级：看不到物料单价 price、供应商电话 phone", "kind": "列级权限"},
        {"name": "仓管员", "account": "demo03", "tables": "物料 + 库存（2 张表）", "perm": "行级：只看原料仓（warehouse=原料仓）", "kind": "行级权限"},
        {"name": "计划员", "account": "demo04", "tables": "物料 + 库存 + BOM（3 张表）", "perm": "表级隔离：看不到采购单、供应商", "kind": "表级隔离"},
    ],
    "quick_questions": [
        "各物料分类的库存金额分别是多少？",
        "伺服电机的可用数量是多少？",
        "GBX-100 齐套吗？能生产多少台？",
        "哪些物料可用库存低于 20 需要补货？",
        "各供应商还有多少采购量没到货？",
    ],
}


def http_post(url, data, headers=None, timeout=180):
    req = urllib.request.Request(
        url, data=json.dumps(data).encode("utf-8"),
        headers=headers or {"Content-Type": "application/json"},
    )
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def sqlbot_ask(question):
    """第 1 步：调 SQLBot 取数，返回 {success, sql, fields, data}"""
    token = http_post(SQLBOT_BASE + "/access_token",
                      {"username": SQLBOT_USER, "password": SQLBOT_PWD})["data"]["access_token"]
    chat_id = http_post(SQLBOT_BASE + "/mcp_start", {"token": token})["data"]["chat_id"]
    r = http_post(SQLBOT_BASE + "/mcp_question", {
        "chat_id": chat_id, "question": question, "token": token,
        "stream": False, "datasource_id": DS_ID,
    })
    return {
        "success": r.get("success", False),
        "sql": r.get("sql", ""),
        "fields": r.get("data", {}).get("fields", []),
        "data": r.get("data", {}).get("data", []),
    }


def deepseek_analyze(question, sql, data):
    """第 2 步：调 DeepSeek 基于数据做主观分析/解读/建议"""
    rows = data[:10]
    prompt = f"""你是一个数据分析师。用户问了一个问题，系统已经用 SQL 查到了数据。

用户的问题：{question}

系统执行的 SQL：
{sql}

系统返回的数据（共 {len(data)} 行，展示前 {len(rows)} 行）：
{json.dumps(rows, ensure_ascii=False)}

请基于以上数据回答用户，要求：
1. 先直接、简洁地回答用户的问题（只用数据里有的信息，不要编造）
2. 如果问题是"为什么/怎么办/建议/分析"类，基于数据给出合理的解读或建议
3. 如果数据不足以回答，诚实说明"数据不足，还需要 XX 信息"，不要硬编
4. 用中文，3-5 句话，口语化一点"""
    body = {
        "model": DEEPSEEK_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": 800,
    }
    r = http_post(DEEPSEEK_URL, body, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DEEPSEEK_KEY}",
    })
    return r["choices"][0]["message"]["content"]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._serve_file("index.html", "text/html; charset=utf-8")
        elif self.path == "/echarts.min.js":
            self._serve_file("echarts.min.js", "application/javascript; charset=utf-8")
        elif self.path == "/meta":
            self._json(META)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/ask":
            try:
                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                question = (body.get("question") or "").strip()
            except Exception:
                self._json({"error": "请求格式错误"})
                return
            if not question:
                self._json({"error": "问题不能为空"})
                return
            try:
                result = sqlbot_ask(question)
                if result["success"]:
                    analysis = deepseek_analyze(question, result["sql"], result["data"])
                else:
                    analysis = "（SQLBot 未能查到数据，无法分析）"
                self._json({
                    "question": question,
                    "success": result["success"],
                    "sql": result["sql"],
                    "fields": result["fields"],
                    "data": result["data"],
                    "analysis": analysis,
                })
            except Exception as e:
                self._json({"error": f"出错了：{str(e)[:200]}"})

    def _serve_file(self, filename, content_type):
        try:
            with open(filename, "rb") as f:
                content = f.read()
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _json(self, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    _check_config()
    print(f"🚀 ChatBI 智能助手已启动：http://localhost:{PORT}")
    print("   按 Ctrl+C 停止")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
