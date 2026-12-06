# -*- coding: utf-8 -*-
# 生成 SQLBot 示例 SQL 导入文件 v2（某制造企业物料部 · 6 条，SQL 均已在服务器实测）
import openpyxl

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Sheet1"

headers = ["问题描述（必填）", "示例 SQL（必填）", "生效数据源", "高级应用"]
ws.append(headers)

DS = "物料库第一版"

examples = [
    (
        "齿轮箱总成 GBX-100 齐套吗？能生产多少台？",
        "SELECT b.child_code, m.material_name, b.qty_per, COALESCE(SUM(s.available_qty),0) AS avail, FLOOR(COALESCE(SUM(s.available_qty),0)/b.qty_per) AS can_make FROM md_bom b JOIN md_material m ON m.material_code=b.child_code LEFT JOIN inv_stock s ON s.material_code=b.child_code WHERE b.parent_code='GBX-100' GROUP BY b.child_code, m.material_name, b.qty_per ORDER BY can_make ASC",
        DS, ""
    ),
    (
        "要生产 50 台齿轮箱总成 GBX-100，缺哪些料、各缺多少？",
        "SELECT b.child_code, m.material_name, b.qty_per*50 AS need, COALESCE(SUM(s.available_qty),0) AS avail, b.qty_per*50 - COALESCE(SUM(s.available_qty),0) AS gap FROM md_bom b JOIN md_material m ON m.material_code=b.child_code LEFT JOIN inv_stock s ON s.material_code=b.child_code WHERE b.parent_code='GBX-100' GROUP BY b.child_code, m.material_name, b.qty_per HAVING b.qty_per*50 - COALESCE(SUM(s.available_qty),0) > 0 ORDER BY gap DESC",
        DS, ""
    ),
    (
        "齿轮箱总成 GBX-100 的 BOM 有哪些子件，各用多少？",
        "SELECT p.material_name AS parent_name, c.material_name AS child_name, b.qty_per FROM md_bom b JOIN md_material p ON p.material_code=b.parent_code JOIN md_material c ON c.material_code=b.child_code WHERE b.parent_code='GBX-100' ORDER BY b.child_code",
        DS, ""
    ),
    (
        "哪些物料可用库存不足（低于 20），需要补货？",
        "SELECT m.material_code, m.material_name, m.category, COALESCE(SUM(s.available_qty),0) AS total_avail FROM md_material m LEFT JOIN inv_stock s ON s.material_code=m.material_code WHERE m.category NOT IN ('成品') GROUP BY m.material_code, m.material_name, m.category HAVING COALESCE(SUM(s.available_qty),0) < 20 ORDER BY total_avail ASC",
        DS, ""
    ),
    (
        "各供应商还有多少采购量没到货（在途采购汇总）？",
        "SELECT supplier, SUM(order_qty) AS total_order, SUM(arrived_qty) AS total_arrived, SUM(order_qty - arrived_qty) AS not_arrived FROM pur_order GROUP BY supplier HAVING SUM(order_qty - arrived_qty) > 0 ORDER BY not_arrived DESC",
        DS, ""
    ),
    (
        "各物料分类的库存金额是多少（按可用量×单价）？",
        "SELECT m.category, ROUND(SUM(COALESCE(s.available_qty,0)*m.price),2) AS stock_value FROM md_material m LEFT JOIN inv_stock s ON s.material_code=m.material_code GROUP BY m.category ORDER BY stock_value DESC",
        DS, ""
    ),
]

for e in examples:
    ws.append(list(e))

widths = [40, 80, 16, 12]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

out = "../SQL示例库_已填_v2.xlsx"
wb.save(out)
print("已生成:", out, "| 示例条数:", len(examples))
