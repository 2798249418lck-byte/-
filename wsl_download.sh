#!/bin/bash
# WSL2 Ubuntu 下载 Docker 镜像 (OpenSSL curl)
set -e

PROXY="http://127.0.0.1:7890"
TMPDIR="/mnt/c/Users/lenovo/Desktop/BDP-main/docker_tmp"
mkdir -p "$TMPDIR"

download_image() {
    local REPO="$1"
    local TAG="$2"
    local IMAGE="${REPO}:${TAG}"

    echo "=== [IMAGE] $IMAGE ==="

    # Auth
    echo "  Auth..."
    TOKEN=$(curl -s --noproxy "*" --proxy "$PROXY" --max-time 30 \
        "https://auth.docker.io/token?service=registry.docker.io&scope=repository:${REPO}:pull" | \
        python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")
    echo "  Token: ${TOKEN:0:20}... (len=${#TOKEN})"

    # Manifest
    echo "  Manifest..."
    MANIFEST=$(curl -s --noproxy "*" --proxy "$PROXY" --max-time 30 \
        -H "Authorization: Bearer $TOKEN" \
        -H "Accept: application/vnd.docker.distribution.manifest.v2+json,application/vnd.docker.distribution.manifest.list.v2+json" \
        "https://registry-1.docker.io/v2/${REPO}/manifests/${TAG}")

    MEDIATYPE=$(echo "$MANIFEST" | python3 -c "import sys,json; print(json.load(sys.stdin).get('mediaType',''))" 2>/dev/null || echo "")

    if [[ "$MEDIATYPE" == *"list"* ]] || [[ "$MEDIATYPE" == *"index"* ]]; then
        echo "  Multi-arch, resolving amd64..."
        AMD64_DIGEST=$(echo "$MANIFEST" | python3 -c "
import sys, json
m = json.load(sys.stdin)
for e in m.get('manifests', []):
    p = e.get('platform', {})
    if p.get('architecture') == 'amd64' and p.get('os') == 'linux':
        print(e['digest'])
        break
" 2>/dev/null)
        if [ -z "$AMD64_DIGEST" ]; then
            AMD64_DIGEST=$(echo "$MANIFEST" | python3 -c "import sys,json; print(json.load(sys.stdin)['manifests'][0]['digest'])")
        fi
        MANIFEST=$(curl -s --noproxy "*" --proxy "$PROXY" --max-time 30 \
            -H "Authorization: Bearer $TOKEN" \
            -H "Accept: application/vnd.docker.distribution.manifest.v2+json" \
            "https://registry-1.docker.io/v2/${REPO}/manifests/${AMD64_DIGEST}")
    fi

    CONFIG_DIGEST=$(echo "$MANIFEST" | python3 -c "import sys,json; print(json.load(sys.stdin)['config']['digest'])")
    LAYERS=$(echo "$MANIFEST" | python3 -c "import sys,json; print('\n'.join(l['digest'] for l in json.load(sys.stdin)['layers']))")
    LAYER_COUNT=$(echo "$LAYERS" | wc -l)
    echo "  Config: ${CONFIG_DIGEST:0:19}..., Layers: $LAYER_COUNT"

    # Download directory
    BLOBDIR="$TMPDIR/${REPO//\//_}_${TAG}"
    mkdir -p "$BLOBDIR"

    # Download blobs
    download_blob() {
        local DIGEST="$1"
        local FNAME="${DIGEST//sha256:/}.gz"
        local FPATH="$BLOBDIR/$FNAME"
        if [ -f "$FPATH" ]; then
            echo "    skip: ${DIGEST:0:19}..."
            return
        fi
        curl -s --noproxy "*" --proxy "$PROXY" --max-time 600 \
            -H "Authorization: Bearer $TOKEN" \
            "https://registry-1.docker.io/v2/${REPO}/blobs/${DIGEST}" \
            -o "$FPATH"
        local SIZE=$(stat -c%s "$FPATH" 2>/dev/null || echo 0)
        echo "    done: ${DIGEST:0:19}... (${SIZE} bytes)"
    }

    echo "  Downloading config blob..."
    download_blob "$CONFIG_DIGEST"

    echo "  Downloading layer blobs..."
    local i=1
    echo "$LAYERS" | while read -r DIGEST; do
        [ -z "$DIGEST" ] && continue
        echo "    [$i/$LAYER_COUNT]"
        download_blob "$DIGEST"
        i=$((i+1))
    done

    echo "  DONE downloading $IMAGE"
    echo ""
}

echo "=========================================="
echo "BDP 实验1 - WSL2 Ubuntu Docker镜像下载"
echo "代理: $PROXY"
echo "=========================================="

# Test connectivity first
echo "=== Testing proxy connectivity ==="
curl -s --noproxy "*" --proxy "$PROXY" --max-time 10 "https://registry-1.docker.io/v2/" 2>&1
echo ""

download_image "apache/kafka" "3.7.0"
download_image "minio/minio" "latest"
download_image "library/flink" "1.18.0-scala_2.12-java11"
download_image "apache/spark" "3.5.8"
download_image "dinkydocker/dinky-standalone-server" "1.2.5-flink1.18"

echo "=========================================="
echo "全部下载完成!"
echo "文件在: $TMPDIR"
echo "=========================================="
