#!/bin/bash
# ==========================================
# BDP实验1 - 恢复构建脚本
# 检查下载进度并提交Docker镜像
# 学生: 刘成康 2311351103
# ==========================================
set -e

export PATH="/c/Program Files/Docker/Docker/resources/bin:$PATH"
export MSYS_NO_PATHCONV=1

echo "=========================================="
echo "BDP实验1 - 恢复构建"
echo "=========================================="

# Check Docker
echo "[1/5] 检查Docker状态..."
if ! docker ps > /dev/null 2>&1; then
    echo "ERROR: Docker未运行! 请先启动Docker Desktop"
    exit 1
fi
echo "  Docker OK"

# Check containers
echo "[2/5] 检查构建容器..."
BUILDERS="kafka-builder flink-builder spark-builder"
ALL_DONE=true
for c in $BUILDERS; do
    if docker ps --format '{{.Names}}' | grep -q "^${c}$"; then
        echo "  $c: 运行中"
        # Check if download finished
        TGZ=$(docker exec $c //bin//ls //opt//*.tgz 2>/dev/null || echo "")
        if [ -z "$TGZ" ]; then
            echo "    -> 下载已完成 (无.tgz文件)"
        else
            SIZE=$(docker exec $c //bin//ls -lh //opt//*.tgz 2>/dev/null | awk '{print $5}')
            echo "    -> 下载中: $SIZE"
            ALL_DONE=false
        fi
    else
        echo "  $c: 不存在"
        ALL_DONE=false
    fi
done

# Build images if downloads complete
echo "[3/5] 构建镜像..."
declare -A IMG_MAP
IMG_MAP["kafka-builder"]="apache/kafka:3.7.0"
IMG_MAP["flink-builder"]="flink:1.18.0-scala_2.12-java11"
IMG_MAP["spark-builder"]="apache/spark:3.5.8"

declare -A TAR_MAP
TAR_MAP["kafka-builder"]="kafka_2.13-3.7.0"
TAR_MAP["flink-builder"]="flink-1.18.0"
TAR_MAP["spark-builder"]="spark-3.5.8"

for c in $BUILDERS; do
    IMG="${IMG_MAP[$c]}"
    TAR_PREFIX="${TAR_MAP[$c]}"

    # Skip if image already exists
    if docker image inspect "$IMG" > /dev/null 2>&1; then
        echo "  $IMG: 已存在, 跳过"
        docker rm -f $c 2>/dev/null || true
        continue
    fi

    # Check if download done
    if docker exec $c //bin//ls //opt//*.tgz 2>/dev/null; then
        echo "  $c: 还在下载中, 等待..."
        # Wait for download (check every 60s, timeout 2h)
        for i in $(seq 1 120); do
            sleep 60
            if ! docker exec $c //bin//ls //opt//*.tgz 2>/dev/null; then
                echo "  $c: 下载完成!"
                break
            fi
            SZ=$(docker exec $c //bin//ls -lh //opt//*.tgz 2>/dev/null | awk '{print $5}')
            echo "  $c: 等待中... 当前大小: $SZ ($i min)"
        done
    fi

    # Extract
    echo "  $c: 解压和配置..."
    docker exec $c //bin//bash -c "
        cd /opt
        tgz=\$(ls *.tgz 2>/dev/null | head -1)
        if [ -n \"\$tgz\" ]; then
            tar xzf \"\$tgz\" && rm \"\$tgz\"
        fi
        mv ${TAR_PREFIX}* service 2>/dev/null || true
        echo 'Service installed at /opt/service'
    "

    # Commit
    echo "  $c: 提交镜像 $IMG..."
    docker commit $c "$IMG"
    docker rm -f $c
    echo "  $IMG: 完成!"
done

# Show images
echo "[4/5] 当前镜像列表:"
docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}"

# Done
echo "[5/5] 完成!"
echo ""
echo "下一步: 处理Dinky镜像, 然后运行实验1"
echo "  docker compose up -d --scale spark-worker=3"
echo "=========================================="
