-- ============================================================
-- 某制造企业 · 物料部  ChatBI 演示库 —— 补充：供应商主数据表
-- 用途：补全采购域，支撑「采购员只看自己供应商」的行级权限演示
-- 用法：psql 连入 jinjun_material 库后，整段粘贴执行（可重复执行，先 DROP）
-- 说明：md_supplier 通过 supplier_name 与 pur_order.supplier 名称对应
-- ============================================================

DROP TABLE IF EXISTS md_supplier;

CREATE TABLE md_supplier (
    supplier_code  VARCHAR(32)  PRIMARY KEY,
    supplier_name  VARCHAR(64)  NOT NULL,
    category       VARCHAR(32),
    contact        VARCHAR(32),
    phone          VARCHAR(32),
    is_active      VARCHAR(8)
);

COMMENT ON TABLE  md_supplier IS '供应商主数据表：记录供货方的编码、名称、供应品类、联系人、电话与状态';
COMMENT ON COLUMN md_supplier.supplier_code IS '供应商编码（主键）';
COMMENT ON COLUMN md_supplier.supplier_name IS '供应商名称（与采购单 pur_order.supplier 对应）';
COMMENT ON COLUMN md_supplier.category      IS '供应品类（电机/轴承/传动件/型材/电气件等）';
COMMENT ON COLUMN md_supplier.contact       IS '联系人';
COMMENT ON COLUMN md_supplier.phone         IS '联系电话（敏感字段，用于演示列级权限隐藏）';
COMMENT ON COLUMN md_supplier.is_active     IS '合作状态（合作中/暂停）';

-- 14 家供应商（对应 pur_order 里的 14 家）
INSERT INTO md_supplier (supplier_code, supplier_name, category, contact, phone, is_active) VALUES
('SUP-001','苏州精工机电','电机','张伟','13812340001','合作中'),
('SUP-002','深圳变频科技','电机','李娜','13812340002','合作中'),
('SUP-003','无锡轴承集团','轴承','王强','13812340003','合作中'),
('SUP-004','常州齿轮厂','传动件','赵敏','13812340004','合作中'),
('SUP-005','广州触控电子','电气件','陈杰','13812340005','合作中'),
('SUP-006','宁波传动机械','传动件','刘洋','13812340006','合作中'),
('SUP-007','佛山铝业','型材','黄丽','13812340007','合作中'),
('SUP-008','上海传感器','电气件','周涛','13812340008','合作中'),
('SUP-009','苏州紧固件','紧固件','吴刚','13812340009','合作中'),
('SUP-010','深圳电气','电气件','郑洁','13812340010','合作中'),
('SUP-011','广州自动化','电气件','孙磊','13812340011','合作中'),
('SUP-012','上海密封件','密封件','冯敏','13812340012','合作中'),
('SUP-013','常州铜业','传动件','蒋涛','13812340013','合作中'),
('SUP-014','广州传动','传动件','何军','13812340014','合作中');

-- ============================================================
-- 自检（执行完跑一遍，应返回 14）
-- ============================================================
-- SELECT count(*) FROM md_supplier;
