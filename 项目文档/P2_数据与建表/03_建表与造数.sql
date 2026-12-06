-- ============================================================
-- 某制造企业 · 物料部  ChatBI 演示库（PostgreSQL）
-- 用途：让 SQLBot 连库后做「多表关联 + 指标口径」演示
-- 用法：psql 连入目标库后，整段粘贴执行；可重复执行（先 DROP）
-- ============================================================

-- 说明：以下 4 张表对应物料部四个核心业务域
--   md_material  物料主数据（物料长什么样）
--   inv_stock    库存（每个物料在每个仓库存多少）
--   md_bom       物料清单 BOM（成品由哪些子件组成）
--   pur_order    采购单（在途/到货情况）
-- 关联键：所有表通过 material_code 关联

DROP TABLE IF EXISTS pur_order;
DROP TABLE IF EXISTS md_bom;
DROP TABLE IF EXISTS inv_stock;
DROP TABLE IF EXISTS md_material;

-- ------------------------------------------------------------
-- 1. 物料主数据
-- ------------------------------------------------------------
CREATE TABLE md_material (
    material_code  VARCHAR(32)  PRIMARY KEY,
    material_name  VARCHAR(64)  NOT NULL,
    category       VARCHAR(32),
    spec           VARCHAR(64),
    unit           VARCHAR(16),
    price          NUMERIC(12,2)
);

COMMENT ON TABLE  md_material IS '物料主数据表：记录物料的编码、名称、分类、规格、单位与参考单价（含税）';
COMMENT ON COLUMN md_material.material_code IS '物料编码（主键，全局唯一）';
COMMENT ON COLUMN md_material.material_name IS '物料名称';
COMMENT ON COLUMN md_material.category      IS '物料分类（轴承/紧固件/型材/传动件/电机/电气件/密封件/标准件/成品）';
COMMENT ON COLUMN md_material.spec          IS '规格型号';
COMMENT ON COLUMN md_material.unit          IS '计量单位';
COMMENT ON COLUMN md_material.price         IS '参考单价（元，含税）';

-- ------------------------------------------------------------
-- 2. 库存表
-- ------------------------------------------------------------
CREATE TABLE inv_stock (
    material_code    VARCHAR(32)  NOT NULL,
    warehouse        VARCHAR(32)  NOT NULL,
    on_hand_qty      INT          DEFAULT 0,
    allocated_qty    INT          DEFAULT 0,
    in_transit_qty   INT          DEFAULT 0,
    available_qty    INT          DEFAULT 0,
    PRIMARY KEY (material_code, warehouse)
);

COMMENT ON TABLE  inv_stock IS '库存表：记录每个物料在每个仓库的库存数量（核心表）';
COMMENT ON COLUMN inv_stock.material_code  IS '物料编码（外键，关联 md_material.material_code）';
COMMENT ON COLUMN inv_stock.warehouse      IS '仓库（原料仓/半成品仓/成品仓/线边仓）';
COMMENT ON COLUMN inv_stock.on_hand_qty    IS '现存数量（账面结存）';
COMMENT ON COLUMN inv_stock.allocated_qty  IS '已分配数量（已被订单占用，不可再分配）';
COMMENT ON COLUMN inv_stock.in_transit_qty IS '在途数量（采购/调拨中，尚未入库）';
COMMENT ON COLUMN inv_stock.available_qty  IS '可用数量 = 现存数量 - 已分配数量（口径：可用才能承诺给生产）';

-- ------------------------------------------------------------
-- 3. 物料清单 BOM
-- ------------------------------------------------------------
CREATE TABLE md_bom (
    parent_code  VARCHAR(32)  NOT NULL,
    child_code   VARCHAR(32)  NOT NULL,
    qty_per      NUMERIC(10,4) NOT NULL,
    PRIMARY KEY (parent_code, child_code)
);

COMMENT ON TABLE  md_bom IS '物料清单 BOM 表：成品（父件）由哪些子件组成、每个用多少';
COMMENT ON COLUMN md_bom.parent_code IS '父件编码（成品/半成品，关联 md_material.material_code）';
COMMENT ON COLUMN md_bom.child_code  IS '子件编码（原料/零件，关联 md_material.material_code）';
COMMENT ON COLUMN md_bom.qty_per     IS '单位用量（生产 1 个父件所需子件数量）';

-- ------------------------------------------------------------
-- 4. 采购单
-- ------------------------------------------------------------
CREATE TABLE pur_order (
    order_no       VARCHAR(32)  PRIMARY KEY,
    material_code  VARCHAR(32)  NOT NULL,
    supplier       VARCHAR(64),
    order_qty      INT,
    arrived_qty    INT          DEFAULT 0,
    status         VARCHAR(16)
);

COMMENT ON TABLE  pur_order IS '采购单表：物料采购下单与到货情况';
COMMENT ON COLUMN pur_order.order_no      IS '采购单号（主键）';
COMMENT ON COLUMN pur_order.material_code IS '物料编码（外键，关联 md_material.material_code）';
COMMENT ON COLUMN pur_order.supplier      IS '供应商';
COMMENT ON COLUMN pur_order.order_qty     IS '采购数量';
COMMENT ON COLUMN pur_order.arrived_qty   IS '已到货数量';
COMMENT ON COLUMN pur_order.status        IS '状态（在途/部分到货/已完成）';

-- ============================================================
-- 造数（模拟数据）
-- ============================================================

-- 物料主数据：40 条（含 4 个成品）
INSERT INTO md_material (material_code, material_name, category, spec, unit, price) VALUES
('BRG-6204','深沟球轴承 6204','轴承','6204','个',12.50),
('BRG-6205','深沟球轴承 6205','轴承','6205','个',15.80),
('BRG-6208','深沟球轴承 6208','轴承','6208','个',18.60),
('BRG-6308','深沟球轴承 6308','轴承','6308','个',28.50),
('BLT-M8X30','内六角螺栓 M8×30','紧固件','M8×30','个',0.35),
('BLT-M10X40','内六角螺栓 M10×40','紧固件','M10×40','个',0.55),
('BLT-M12X50','内六角螺栓 M12×50','紧固件','M12×50','个',0.85),
('NUT-M8','六角螺母 M8','紧固件','M8','个',0.15),
('ALU-6063','铝型材 6063-T5','型材','6063-T5','米',42.00),
('ALU-7075','铝型材 7075-T6','型材','7075-T6','米',58.00),
('STL-45','圆钢 45#','型材','Φ20','米',28.00),
('STL-40','方钢 40×40','型材','40×40','米',32.00),
('GR-Z40','减速机齿轮 Z=40','传动件','Z=40','个',85.00),
('GR-Z20','减速机齿轮 Z=20','传动件','Z=20','个',48.00),
('HSN-GBX','齿轮箱壳体','传动件','铸铝','个',120.00),
('CPL-MH','联轴器 梅花型','传动件','梅花型','个',45.00),
('CHN-08B','链条 08B','传动件','08B','米',25.00),
('BSH-30','铜套 Φ30','传动件','Φ30','个',32.00),
('BSH-50','铜套 Φ50','传动件','Φ50','个',48.00),
('TB-HTD5M','同步带 HTD5M','传动件','HTD5M','条',55.00),
('TB-HTD8M','同步带 HTD8M','传动件','HTD8M','条',78.00),
('SPR-CK','链轮 08B','传动件','08B','个',38.00),
('ORNG-25','O型密封圈 Φ25','密封件','Φ25','个',1.20),
('ORNG-50','O型密封圈 Φ50','密封件','Φ50','个',2.50),
('MTR-750W','伺服电机 750W','电机','750W','台',680.00),
('MTR-1.5KW','伺服电机 1.5kW','电机','1.5kW','台',1280.00),
('MTR-400W','伺服电机 400W','电机','400W','台',460.00),
('VFD-2.2','变频器 2.2kW','电机','2.2kW','台',420.00),
('SW-NPN','接近开关 NPN','电气件','NPN','个',18.00),
('HMI-7','触摸屏 7寸','电气件','7寸','台',380.00),
('ENC-INC','编码器 增量式','电气件','增量式','个',95.00),
('REL-24V','中间继电器 24V','电气件','24V','个',15.00),
('PLC-FX3U','PLC 控制器','电气件','FX3U','台',880.00),
('KEY-8X7','键条 8×7','标准件','8×7','根',6.50),
('PIN-8X50','销轴 8×50','标准件','8×50','个',3.20),
('WAS-M8','平垫圈 M8','标准件','M8','个',0.10),
('GBX-100','齿轮箱总成','成品','标准型','台',1500.00),
('CVY-200','输送机组件','成品','标准型','台',3200.00),
('RDC-50','减速机总成','成品','标准型','台',2400.00),
('LFT-500','提升机总成','成品','标准型','台',5200.00);

-- 库存：60 条（部分物料多仓库）
INSERT INTO inv_stock (material_code, warehouse, on_hand_qty, allocated_qty, in_transit_qty, available_qty) VALUES
('BRG-6204','原料仓',1500,800,300,700),
('BRG-6204','线边仓',200,50,0,150),
('BRG-6205','原料仓',800,600,200,200),
('BRG-6205','线边仓',150,50,0,100),
('BRG-6208','原料仓',450,250,150,200),
('BRG-6308','原料仓',600,300,0,300),
('BLT-M8X30','原料仓',5000,2000,1000,3000),
('BLT-M8X30','线边仓',300,100,0,200),
('BLT-M10X40','原料仓',2000,1500,0,500),
('BLT-M12X50','原料仓',3000,1200,0,1800),
('BLT-M12X50','线边仓',200,80,0,120),
('NUT-M8','原料仓',8000,3000,0,5000),
('ALU-6063','原料仓',600,400,0,200),
('ALU-6063','半成品仓',150,0,0,150),
('ALU-7075','原料仓',350,200,0,150),
('ALU-7075','半成品仓',100,0,0,100),
('STL-45','原料仓',300,100,500,200),
('STL-40','原料仓',500,150,300,350),
('STL-40','半成品仓',120,30,0,90),
('GR-Z40','半成品仓',120,100,0,20),
('GR-Z40','原料仓',40,30,0,10),
('GR-Z20','半成品仓',90,70,0,20),
('HSN-GBX','半成品仓',80,60,0,20),
('HSN-GBX','原料仓',30,20,0,10),
('CPL-MH','原料仓',90,70,0,20),
('CPL-MH','半成品仓',40,20,0,20),
('CHN-08B','原料仓',250,150,0,100),
('CHN-08B','线边仓',80,40,0,40),
('BSH-30','原料仓',60,50,0,10),
('BSH-30','半成品仓',25,15,0,10),
('BSH-50','原料仓',80,60,0,20),
('TB-HTD5M','原料仓',45,30,15,15),
('TB-HTD8M','原料仓',50,35,0,15),
('SPR-CK','原料仓',140,90,0,50),
('SPR-CK','线边仓',50,20,0,30),
('ORNG-25','原料仓',3000,500,0,2500),
('ORNG-50','原料仓',2000,600,0,1400),
('ORNG-50','线边仓',300,100,0,200),
('MTR-750W','原料仓',50,40,20,10),
('MTR-750W','线边仓',20,10,0,10),
('MTR-1.5KW','原料仓',40,25,15,15),
('MTR-1.5KW','半成品仓',15,5,0,10),
('MTR-400W','原料仓',60,35,10,25),
('VFD-2.2','原料仓',35,20,10,15),
('SW-NPN','原料仓',400,100,0,300),
('SW-NPN','线边仓',100,30,0,70),
('HMI-7','原料仓',28,20,0,8),
('ENC-INC','原料仓',75,40,0,35),
('ENC-INC','线边仓',30,15,0,15),
('REL-24V','原料仓',300,120,0,180),
('PLC-FX3U','原料仓',25,15,0,10),
('PLC-FX3U','线边仓',10,5,0,5),
('KEY-8X7','原料仓',800,200,0,600),
('KEY-8X7','线边仓',200,50,0,150),
('PIN-8X50','原料仓',600,100,0,500),
('WAS-M8','原料仓',5000,1500,0,3500),
('GBX-100','成品仓',30,25,0,5),
('CVY-200','成品仓',12,10,0,2),
('RDC-50','成品仓',18,15,0,3),
('LFT-500','成品仓',8,6,0,2);

-- BOM：4 个成品共 20 条
INSERT INTO md_bom (parent_code, child_code, qty_per) VALUES
('GBX-100','GR-Z40',1),
('GBX-100','HSN-GBX',1),
('GBX-100','BRG-6205',2),
('GBX-100','ORNG-25',3),
('CVY-200','MTR-750W',1),
('CVY-200','TB-HTD5M',2),
('CVY-200','CPL-MH',2),
('CVY-200','ALU-6063',10),
('RDC-50','HSN-GBX',1),
('RDC-50','BRG-6204',4),
('RDC-50','BLT-M8X30',16),
('RDC-50','KEY-8X7',2),
('LFT-500','MTR-1.5KW',1),
('LFT-500','TB-HTD8M',2),
('LFT-500','SPR-CK',2),
('LFT-500','BRG-6308',4),
('LFT-500','BLT-M12X50',24),
('LFT-500','CHN-08B',8),
('LFT-500','ALU-7075',6),
('LFT-500','HSN-GBX',1);

-- 采购单：20 条（三种状态）
INSERT INTO pur_order (order_no, material_code, supplier, order_qty, arrived_qty, status) VALUES
('PO-20261101','MTR-750W','苏州精工机电',100,40,'部分到货'),
('PO-20261102','VFD-2.2','深圳变频科技',50,20,'部分到货'),
('PO-20261103','BRG-6205','无锡轴承集团',1000,0,'在途'),
('PO-20261104','GR-Z40','常州齿轮厂',200,0,'在途'),
('PO-20261105','HMI-7','广州触控电子',60,0,'在途'),
('PO-20261106','CPL-MH','宁波传动机械',150,50,'部分到货'),
('PO-20261107','ALU-6063','佛山铝业',800,0,'在途'),
('PO-20261108','ENC-INC','上海传感器',120,120,'已完成'),
('PO-20261109','BRG-6204','无锡轴承集团',2000,0,'在途'),
('PO-20261110','BLT-M12X50','苏州紧固件',5000,0,'在途'),
('PO-20261111','MTR-1.5KW','苏州精工机电',80,30,'部分到货'),
('PO-20261112','REL-24V','深圳电气',500,200,'部分到货'),
('PO-20261113','PLC-FX3U','广州自动化',40,0,'在途'),
('PO-20261114','ORNG-50','上海密封件',3000,0,'在途'),
('PO-20261115','ALU-7075','佛山铝业',600,600,'已完成'),
('PO-20261116','SPR-CK','宁波传动机械',200,150,'部分到货'),
('PO-20261117','NUT-M8','苏州紧固件',10000,10000,'已完成'),
('PO-20261118','MTR-400W','苏州精工机电',100,0,'在途'),
('PO-20261119','BSH-50','常州铜业',150,100,'部分到货'),
('PO-20261120','TB-HTD8M','广州传动',120,0,'在途');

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
-- 只读账号（SQLBot 用它连库，防删库，安全最佳实践）
-- 把密码改成你自己的；若已创建可跳过
-- ============================================================
-- DO $$
-- BEGIN
--     IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'sqlbot_ro') THEN
--         CREATE ROLE sqlbot_ro LOGIN PASSWORD '改成你的密码';
--     END IF;
-- END $$;
-- GRANT CONNECT ON DATABASE current_database() TO sqlbot_ro;
-- GRANT USAGE ON SCHEMA public TO sqlbot_ro;
-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO sqlbot_ro;

-- ============================================================
-- 快速自检（执行完跑一遍）
-- ============================================================
-- SELECT 'md_material' t, count(*) n FROM md_material
-- UNION ALL SELECT 'inv_stock', count(*) FROM inv_stock
-- UNION ALL SELECT 'md_bom', count(*) FROM md_bom
-- UNION ALL SELECT 'pur_order', count(*) FROM pur_order;
-- 期望：物料 40 / 库存 60 / BOM 20 / 采购 20
