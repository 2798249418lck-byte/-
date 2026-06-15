#!/bin/bash
# ==========================================
# 《云计算与大数据处理》综合实验 - 环境一键安装脚本
# 学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
# ==========================================
# 前置条件: Windows 11 + Git Bash
# 执行方式: bash setup_environment.sh
# ==========================================

set -e

STUDENT_ID="2311351103"
PYTHON_PATH="/c/Users/lenovo/AppData/Local/Programs/Python/Python312"

echo "========================================"
echo "  大数据实验环境安装脚本"
echo "  学生: 刘成康  学号: $STUDENT_ID"
echo "========================================"
echo ""

# ---------- 1. Python ----------
echo "[1/5] 检查 Python 3.12 ..."
export PATH="$PYTHON_PATH:$PYTHON_PATH/Scripts:$PATH"
if python --version 2>&1 | grep -q "3.12"; then
    echo "  ✅ Python $(python --version)"
else
    echo "  ❌ Python 3.12 未安装，请先运行: winget install Python.Python.3.12"
    exit 1
fi

# ---------- 2. Python packages ----------
echo "[2/5] 安装 Python 依赖包 ..."
pip install kafka-python faker 2>&1 | tail -3
echo "  ✅ 依赖包安装完成"

# ---------- 3. Java ----------
echo "[3/5] 检查 Java 版本 ..."
if java -version 2>&1 | grep -qE "version \"(1[17]|[2-9])"; then
    echo "  ✅ Java $(java -version 2>&1 | head -1)"
elif [ -d "/c/Program Files/Eclipse Adoptium" ]; then
    echo "  ✅ 发现 Eclipse Temurin JDK 17"
else
    echo "  ⚠️  Java 17 未安装。建议使用 Dev Containers 方案（方案B）"
    echo "      或者手动安装: winget install EclipseAdoptium.Temurin.17.JDK"
fi

# ---------- 4. Flink JARs ----------
echo "[4/5] 验证 Flink 核心 Jar 包 ..."
JARS_DIR="./flink-jars"
JAR1="$JARS_DIR/flink-sql-connector-kafka-3.0.1-1.18.jar"
JAR2="$JARS_DIR/paimon-flink-1.18-0.8.0.jar"
JAR3="$JARS_DIR/flink-s3-fs-hadoop-1.18.0.jar"

for jar in "$JAR1" "$JAR2" "$JAR3"; do
    if [ -f "$jar" ]; then
        echo "  ✅ $(basename "$jar") ($(du -h "$jar" | cut -f1))"
    else
        echo "  ❌ $(basename "$jar") 缺失"
        echo "     执行: bash download_jars.sh"
    fi
done

# ---------- 5. Docker ----------
echo "[5/5] 检查 Docker Desktop ..."
if docker --version 2>&1 | grep -q "Docker version"; then
    echo "  ✅ $(docker --version)"
else
    echo "  ⚠️  Docker Desktop 未安装或未启动"
    echo "     下载地址: https://www.docker.com/products/docker-desktop/"
    echo "     安装后请确保 Docker Desktop 正在运行（任务栏有鲸鱼图标）"
fi

echo ""
echo "========================================"
echo "  环境检查完成！"
echo "  学生: 刘成康  学号: $STUDENT_ID"
echo "========================================"
echo ""
echo "下一步操作:"
echo "  1. 确保 Docker Desktop 已启动"
echo "  2. 执行: docker compose up -d --scale spark-worker=3"
echo "  3. 访问 Web UI 验证:"
echo "     - Flink:  http://localhost:8081"
echo "     - MinIO:  http://localhost:9001"
echo "     - Spark:  http://localhost:8080"
echo "     - Dinky:  http://localhost:8888"
echo "  4. 运行数据生成器: python mock_data_producer.py"
