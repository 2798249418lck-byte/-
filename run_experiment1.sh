#!/bin/bash
# ==========================================
# 实验1: 现代流批一体数据湖 - 一键运行脚本
# 学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
# ==========================================
set -e

STUDENT_ID="2311351103"
DOCKER_PATH="/c/Program Files/Docker/Docker/resources/bin"
PYTHON_PATH="/c/Users/lenovo/AppData/Local/Programs/Python/Python312"
export PATH="$DOCKER_PATH:$PYTHON_PATH:$PYTHON_PATH/Scripts:$PATH"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "============================================"
echo "  实验1: 现代流批一体数据湖 综合实验"
echo "  学生: 刘成康  学号: $STUDENT_ID"
echo "  班级: 23计科师资1班"
echo "============================================"
echo ""

# ---------- Phase 1: 启动集群 ----------
echo -e "${YELLOW}[Phase 1/5] 启动 Docker 集群...${NC}"
docker compose up -d --scale spark-worker=3
echo -e "${GREEN}集群启动命令已执行，等待服务就绪...${NC}"
sleep 15

echo "检查容器状态:"
docker ps --format "table {{.Names}}\t{{.Status}}" 2>/dev/null || echo "等待Docker就绪..."

# ---------- Phase 2: Kafka 主题 ----------
echo ""
echo -e "${YELLOW}[Phase 2/5] 创建 Kafka 主题...${NC}"
TOPIC="ecommerce_orders_${STUDENT_ID}"

docker exec -it bigdata-kafka /opt/kafka/bin/kafka-topics.sh \
  --create --if-not-exists \
  --topic "$TOPIC" \
  --bootstrap-server localhost:9092 \
  --partitions 3 \
  --replication-factor 1 2>/dev/null

echo -e "${GREEN}Kafka 主题创建完成: $TOPIC${NC}"

# 验证主题
docker exec -it bigdata-kafka /opt/kafka/bin/kafka-topics.sh \
  --list --bootstrap-server localhost:9092

# ---------- Phase 3: 数据生产 ----------
echo ""
echo -e "${YELLOW}[Phase 3/5] 启动数据生产者 (后台运行)...${NC}"
echo "执行: python mock_data_producer.py"
echo -e "${GREEN}请在另一个终端手动运行: python mock_data_producer.py${NC}"

# ---------- Phase 4: Flink 入湖 ----------
echo ""
echo -e "${YELLOW}[Phase 4/5] Flink 流式入湖...${NC}"
echo ""
echo "方式A: 通过 Dinky Web UI (http://localhost:8888)"
echo "  1. 登录 (admin/admin)"
echo "  2. 注册 Flink 集群 (jobmanager:8081)"
echo "  3. 执行 Flink SQL (见下方)"
echo ""
echo "--- Flink SQL (复制到 Dinky 执行) ---"
cat << 'SQLEOF'
CREATE TEMPORARY TABLE kafka_source (
    order_id STRING, product_name STRING, amount DOUBLE,
    status STRING, create_time STRING
) WITH (
    'connector' = 'kafka',
    'topic' = 'ecommerce_orders_2311351103',
    'properties.bootstrap.servers' = 'kafka:29092',
    'scan.startup.mode' = 'latest-offset',
    'format' = 'json'
);

CREATE CATALOG paimon_catalog_2311351103 WITH (
    'type' = 'paimon',
    'warehouse' = 's3://paimon-data/warehouse',
    's3.endpoint' = 'http://minio:9000',
    's3.access-key' = 'admin',
    's3.secret-key' = 'password123',
    's3.path.style.access' = 'true'
);
USE CATALOG paimon_catalog_2311351103;

CREATE TABLE IF NOT EXISTS ods_orders_2311351103 (
    order_id STRING PRIMARY KEY NOT ENFORCED,
    product_name STRING, amount DOUBLE, status STRING
);

CREATE TABLE IF NOT EXISTS dws_product_sales_2311351103 (
    product_name STRING PRIMARY KEY NOT ENFORCED,
    total_amount DOUBLE
);

EXECUTE STATEMENT SET BEGIN
  INSERT INTO ods_orders_2311351103
    SELECT order_id, product_name, amount, status
    FROM default_catalog.default_database.kafka_source;
  INSERT INTO dws_product_sales_2311351103
    SELECT product_name, SUM(amount) as total_amount
    FROM default_catalog.default_database.kafka_source
    WHERE status = 'PAID' GROUP BY product_name;
END;
SQLEOF
echo ""

# ---------- Phase 5: Spark 分析 ----------
echo -e "${YELLOW}[Phase 5/5] Spark 离线分析...${NC}"
echo "执行命令:"
echo "  docker exec -it bigdata-spark-master /opt/spark/bin/spark-submit \\"
echo "    --master spark://spark-master:7077 \\"
echo "    /opt/spark-apps/spark_offline_analysis.py"
echo ""

# ---------- Summary ----------
echo "============================================"
echo "  Web UI 访问地址:"
echo "  - Flink:  http://localhost:8081"
echo "  - MinIO:  http://localhost:9001"
echo "  - Spark:  http://localhost:8080"
echo "  - Dinky:  http://localhost:8888"
echo ""
echo "  学号: $STUDENT_ID"
echo "  学生: 刘成康"
echo "============================================"
