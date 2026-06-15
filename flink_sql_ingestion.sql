-- ==========================================
-- 实验1: 流批一体数据湖 - Flink SQL 入湖脚本
-- 学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
-- ==========================================

-- 1. 创建 Kafka 源表
CREATE TEMPORARY TABLE kafka_source (
    order_id STRING,
    product_name STRING,
    amount DOUBLE,
    status STRING,
    create_time STRING,
    ts AS PROCTIME()
) WITH (
    'connector' = 'kafka',
    'topic' = 'ecommerce_orders_2311351103',
    'properties.bootstrap.servers' = 'kafka:29092',
    'properties.group.id' = 'flink_consumer_2311351103',
    'scan.startup.mode' = 'earliest-offset',
    'format' = 'json',
    'json.fail-on-missing-field' = 'false',
    'json.ignore-parse-errors' = 'true'
);

-- 2. 创建 Paimon Catalog (共享卷存储，MinIO可见)
CREATE CATALOG paimon_catalog_2311351103 WITH (
    'type' = 'paimon',
    'warehouse' = 'file:///opt/paimon-data/warehouse'
);

USE CATALOG paimon_catalog_2311351103;

-- 3. 创建 ODS 层表 (贴源层)
CREATE TABLE IF NOT EXISTS ods_orders_2311351103 (
    order_id STRING,
    product_name STRING,
    amount DOUBLE,
    status STRING,
    create_time STRING,
    PRIMARY KEY (order_id) NOT ENFORCED
) WITH (
    'bucket' = '4',
    'changelog-producer' = 'input'
);

-- 4. 创建 DWS 层表 (汇总层)
CREATE TABLE IF NOT EXISTS dws_product_sales_2311351103 (
    product_name STRING,
    total_amount DOUBLE,
    order_count BIGINT,
    PRIMARY KEY (product_name) NOT ENFORCED
) WITH (
    'bucket' = '2',
    'changelog-producer' = 'input'
);

-- 5. 配置 Checkpoint (Paimon 需要 checkpoint 提交数据)
SET 'execution.checkpointing.interval' = '10s';
SET 'execution.checkpointing.mode' = 'EXACTLY_ONCE';
SET 'execution.checkpointing.timeout' = '60s';

-- 6. 执行流式入湖
EXECUTE STATEMENT SET
BEGIN
    INSERT INTO ods_orders_2311351103
        SELECT order_id, product_name, amount, status, create_time
        FROM default_catalog.default_database.kafka_source;
    INSERT INTO dws_product_sales_2311351103
        SELECT
            product_name,
            SUM(amount) as total_amount,
            COUNT(*) as order_count
        FROM default_catalog.default_database.kafka_source
        WHERE status = 'PAID'
        GROUP BY product_name;
END;
