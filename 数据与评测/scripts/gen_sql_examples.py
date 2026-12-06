# -*- coding: utf-8 -*-
# 生成 SQLBot 示例 SQL 导入文件（某制造企业物料部）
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
]

for e in examples:
    ws.append(list(e))

widths = [40, 80, 16, 12]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

out = "../SQL示例库_已填.xlsx"
wb.save(out)
print("已生成:", out, "| 示例条数:", len(examples))
