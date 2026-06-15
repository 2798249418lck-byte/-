-- ==========================================
-- 实验2-1: 数据倾斜 - 问题复现
-- Flink SQL: 直接按item_id聚合 → 数据倾斜
-- 学生: 刘成康  学号: 2311351103
-- ==========================================

CREATE TEMPORARY TABLE click_stream_source (
    user_id STRING,
    item_id STRING,
    action STRING,
    click_count INT,
    ts BIGINT,
    proc_time AS PROCTIME()
) WITH (
    'connector' = 'kafka',
    'topic' = 'click_stream_2311351103',
    'properties.bootstrap.servers' = 'kafka:29092',
    'properties.group.id' = 'skew_demo_2311351103',
    'scan.startup.mode' = 'earliest-offset',
    'format' = 'json',
    'json.fail-on-missing-field' = 'false',
    'json.ignore-parse-errors' = 'true'
);

CREATE CATALOG paimon_catalog_2311351103 WITH (
    'type' = 'paimon',
    'warehouse' = 'file:///opt/paimon-data/warehouse'
);
USE CATALOG paimon_catalog_2311351103;

-- 直接聚合会导致数据倾斜（iPhone15占90%记录）
CREATE TABLE IF NOT EXISTS click_skew_result_2311351103 (
    item_id STRING PRIMARY KEY NOT ENFORCED,
    total_clicks BIGINT
) WITH ('bucket' = '4', 'changelog-producer' = 'input');

SET 'execution.checkpointing.interval' = '10s';
SET 'execution.checkpointing.mode' = 'EXACTLY_ONCE';
SET 'parallelism.default' = '4';

INSERT INTO click_skew_result_2311351103
SELECT item_id, SUM(click_count) as total_clicks
FROM default_catalog.default_database.click_stream_source
GROUP BY item_id;
