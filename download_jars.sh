#!/bin/bash
# ==========================================
# 下载核心 Jar 包到 flink-jars 目录
# 学生: 刘成康  学号: 2311351103
# ==========================================

JARS_DIR="./flink-jars"
MAVEN_BASE="https://repo1.maven.org/maven2"

echo "========================================"
echo " 下载大数据实验核心 Jar 包"
echo " 学生: 刘成康  学号: 2311351103"
echo "========================================"
echo ""

# 1. Flink Kafka Connector
echo "[1/3] 下载 flink-sql-connector-kafka-3.0.1-1.18.jar ..."
curl -L -o "$JARS_DIR/flink-sql-connector-kafka-3.0.1-1.18.jar" \
  "$MAVEN_BASE/org/apache/flink/flink-sql-connector-kafka/3.0.1-1.18/flink-sql-connector-kafka-3.0.1-1.18.jar" \
  --progress-bar -C -
echo " ✅ 完成"

# 2. Paimon Flink Connector
echo "[2/3] 下载 paimon-flink-1.18-0.8.0.jar ..."
curl -L -o "$JARS_DIR/paimon-flink-1.18-0.8.0.jar" \
  "$MAVEN_BASE/org/apache/paimon/paimon-flink-1.18/0.8.0/paimon-flink-1.18-0.8.0.jar" \
  --progress-bar -C -
echo " ✅ 完成"

# 3. Flink S3 Hadoop FS
echo "[3/3] 下载 flink-s3-fs-hadoop-1.18.0.jar ..."
curl -L -o "$JARS_DIR/flink-s3-fs-hadoop-1.18.0.jar" \
  "$MAVEN_BASE/org/apache/flink/flink-s3-fs-hadoop/1.18.0/flink-s3-fs-hadoop-1.18.0.jar" \
  --progress-bar -C -
echo " ✅ 完成"

echo ""
echo "========================================"
echo " 验证下载结果:"
echo "========================================"
ls -lh "$JARS_DIR/"
echo ""
echo "📊 文件总数: $(ls -1 "$JARS_DIR"/*.jar 2>/dev/null | wc -l)"
echo "🎉 下载完成！"
