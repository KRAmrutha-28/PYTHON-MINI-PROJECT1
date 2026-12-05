-- Sample data. Dates are relative to today so warranty states (expired / expiring / valid) always show.
INSERT INTO departments (department_name) VALUES
 ('IT'),('HR'),('Finance'),('Sales'),('Operations'),('Marketing');

INSERT INTO brands (brand_name) VALUES
 ('Dell'),('HP'),('Lenovo'),('Apple'),('Asus'),('Logitech'),('Samsung'),('Cisco');

INSERT INTO employees (name,email,department_id) VALUES
 ('Ravi Kumar','ravi.kumar@company.com',1),
 ('Anita Sharma','anita.sharma@company.com',2),
 ('Suresh Patil','suresh.patil@company.com',3),
 ('Meena Rao','meena.rao@company.com',4),
 ('Arjun Reddy','arjun.reddy@company.com',5),
 ('Divya Nair','divya.nair@company.com',6),
 ('Kiran Gowda','kiran.gowda@company.com',1),
 ('Pooja Hegde','pooja.hegde@company.com',3),
 ('Manoj Shetty','manoj.shetty@company.com',4),
 ('Sneha Iyer','sneha.iyer@company.com',5);

INSERT INTO assets (asset_tag,category,model,serial_no,purchase_date,warranty_exp,status,brand_id,emp_id) VALUES
 ('AST-0001','Laptop','Latitude 5430','DL5430-0001',date('now','-900 days'),date('now','-35 days'),'Active',1,1),
 ('AST-0002','Laptop','ProBook 450 G9','HP450-0002',date('now','-600 days'),date('now','+130 days'),'Active',2,2),
 ('AST-0003','Laptop','ThinkPad E14','LN-E14-0003',date('now','-500 days'),date('now','+230 days'),'Active',3,3),
 ('AST-0004','Laptop','MacBook Air M2','APL-MBA-0004',date('now','-300 days'),date('now','+430 days'),'Active',4,6),
 ('AST-0005','Desktop','OptiPlex 7010','DL7010-0005',date('now','-700 days'),date('now','+10 days'),'Active',1,4),
 ('AST-0006','Desktop','ProDesk 400 G9','HP400-0006',date('now','-450 days'),date('now','+320 days'),'Available',2,NULL),
 ('AST-0007','Monitor','UltraSharp U2422H','DL-U2422-0007',date('now','-400 days'),date('now','+330 days'),'Active',1,1),
 ('AST-0008','Monitor','Samsung S24','SM-S24-0008',date('now','-380 days'),date('now','+350 days'),'Active',7,5),
 ('AST-0009','Monitor','P22v G5','HP-P22-0009',date('now','-800 days'),date('now','-20 days'),'Retired',2,NULL),
 ('AST-0010','Keyboard','K380','LG-K380-0010',date('now','-200 days'),date('now','+165 days'),'Active',6,2),
 ('AST-0011','Mouse','MX Master 3S','LG-MX3S-0011',date('now','-200 days'),date('now','+165 days'),'Active',6,3),
 ('AST-0012','Printer','LaserJet Pro M404','HP-LJ-0012',date('now','-1000 days'),date('now','-300 days'),'In Repair',2,NULL),
 ('AST-0013','Router','Catalyst 1000','CS-C1000-0013',date('now','-500 days'),date('now','+25 days'),'Available',8,NULL),
 ('AST-0014','Laptop','IdeaPad Slim 5','LN-IP5-0014',date('now','-100 days'),date('now','+630 days'),'Available',3,NULL),
 ('AST-0015','Laptop','VivoBook 15','AS-VB15-0015',date('now','-150 days'),date('now','+580 days'),'Active',5,8),
 ('AST-0016','Laptop','Latitude 7420','DL7420-0016',date('now','-1100 days'),date('now','-365 days'),'In Repair',1,NULL),
 ('AST-0017','Docking Station','Dell WD19','DL-WD19-0017',date('now','-300 days'),date('now','+430 days'),'Active',1,7),
 ('AST-0018','Scanner','ScanJet Pro 2000','HP-SJ-0018',date('now','-600 days'),date('now','+20 days'),'Available',2,NULL),
 ('AST-0019','Laptop','ThinkPad T14','LN-T14-0019',date('now','-250 days'),date('now','+480 days'),'Active',3,9),
 ('AST-0020','Monitor','Lenovo L24','LN-L24-0020',date('now','-250 days'),date('now','+480 days'),'Active',3,10),
 ('AST-0021','Headset','H390','LG-H390-0021',date('now','-120 days'),date('now','+245 days'),'Available',6,NULL),
 ('AST-0022','Tablet','Galaxy Tab S8','SM-TS8-0022',date('now','-500 days'),date('now','-100 days'),'Active',7,6),
 ('AST-0023','Desktop','iMac 24','APL-IM24-0023',date('now','-200 days'),date('now','+530 days'),'Active',4,4);

-- current assignments: one open assignment for every assigned asset
INSERT INTO asset_assignments (asset_id,emp_id,assigned_date)
 SELECT asset_id, emp_id, date(purchase_date,'+7 days') FROM assets WHERE emp_id IS NOT NULL;

-- returned (history) assignments
INSERT INTO asset_assignments (asset_id,emp_id,assigned_date,return_date) VALUES
 ((SELECT asset_id FROM assets WHERE asset_tag='AST-0006'),9,date('now','-400 days'),date('now','-120 days')),
 ((SELECT asset_id FROM assets WHERE asset_tag='AST-0014'),5,date('now','-90 days'),date('now','-30 days'));

INSERT INTO maintenance (asset_id,issue_description,maintenance_date,repair_status,cost) VALUES
 ((SELECT asset_id FROM assets WHERE asset_tag='AST-0012'),'Paper feed jam - roller replacement',date('now','-5 days'),'In Progress',2500),
 ((SELECT asset_id FROM assets WHERE asset_tag='AST-0016'),'Motherboard failure - not powering on',date('now','-2 days'),'Pending',0),
 ((SELECT asset_id FROM assets WHERE asset_tag='AST-0003'),'Battery replacement',date('now','-60 days'),'Completed',3200),
 ((SELECT asset_id FROM assets WHERE asset_tag='AST-0001'),'Screen flickering',date('now','-120 days'),'Completed',4500),
 ((SELECT asset_id FROM assets WHERE asset_tag='AST-0008'),'Stuck pixels - panel checked',date('now','-45 days'),'Completed',0);
