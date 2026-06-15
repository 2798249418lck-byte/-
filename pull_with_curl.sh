#!/bin/bash
# Pull Docker images via Clash proxy using curl (proven to work)
# BDP Experiment 1 - Image Downloader
set -e

PROXY="http://127.0.0.1:7890"
TMPDIR="/tmp/docker_images_$$"
mkdir -p "$TMPDIR"

log() { echo "[$(date +%H:%M:%S)] $*"; }

pull_image() {
    local IMAGE="$1"
    local REPO="${IMAGE%%:*}"
    local TAG="${IMAGE##*:}"
    [[ "$REPO" == */* ]] || REPO="library/$REPO"

    log "Pulling $REPO:$TAG"

    # Step 1: Get auth token
    log "  Getting token..."
    TOKEN=$(curl -s --proxy "$PROXY" --max-time 30 \
        "https://auth.docker.io/token?service=registry.docker.io&scope=repository:${REPO}:pull" | \
        python -c "import sys,json; print(json.load(sys.stdin)['token'])")

    if [ -z "$TOKEN" ]; then
        log "  ERROR: Failed to get token"
        return 1
    fi

    # Step 2: Get manifest
    log "  Getting manifest..."
    MANIFEST_JSON=$(curl -s --proxy "$PROXY" --max-time 30 \
        -H "Authorization: Bearer $TOKEN" \
        -H "Accept: application/vnd.docker.distribution.manifest.v2+json,application/vnd.docker.distribution.manifest.list.v2+json,application/vnd.oci.image.manifest.v1+json,application/vnd.oci.image.index.v1+json" \
        "https://registry-1.docker.io/v2/${REPO}/manifests/${TAG}")

    # Check if we got a manifest list (multi-arch)
    MEDIATYPE=$(echo "$MANIFEST_JSON" | python -c "import sys,json; print(json.load(sys.stdin).get('mediaType',''))" 2>/dev/null || echo "")

    if [[ "$MEDIATYPE" == *"list"* ]] || [[ "$MEDIATYPE" == *"index"* ]]; then
        log "  Multi-arch manifest, getting amd64/linux..."
        AMD64_DIGEST=$(echo "$MANIFEST_JSON" | python -c "
import sys, json
m = json.load(sys.stdin)
for entry in m.get('manifests', []):
    p = entry.get('platform', {})
    if p.get('architecture') == 'amd64' and p.get('os') == 'linux':
        print(entry['digest'])
        break
")
        if [ -z "$AMD64_DIGEST" ]; then
            AMD64_DIGEST=$(echo "$MANIFEST_JSON" | python -c "import sys,json; print(json.load(sys.stdin)['manifests'][0]['digest'])")
        fi
        MANIFEST_JSON=$(curl -s --proxy "$PROXY" --max-time 30 \
            -H "Authorization: Bearer $TOKEN" \
            -H "Accept: application/vnd.docker.distribution.manifest.v2+json" \
            "https://registry-1.docker.io/v2/${REPO}/manifests/${AMD64_DIGEST}")
    fi

    # Get config digest and layers
    CONFIG_DIGEST=$(echo "$MANIFEST_JSON" | python -c "import sys,json; print(json.load(sys.stdin)['config']['digest'])")
    LAYERS=$(echo "$MANIFEST_JSON" | python -c "import sys,json; print('\n'.join(l['digest'] for l in json.load(sys.stdin)['layers']))")
    LAYER_COUNT=$(echo "$LAYERS" | wc -l)
    log "  Config: ${CONFIG_DIGEST:0:19}..."
    log "  Layers: $LAYER_COUNT"

    # Create temp dir for blobs
    BLOB_DIR="$TMPDIR/${REPO//\//_}_${TAG}"
    mkdir -p "$BLOB_DIR"

    # Download blobs
    download_blob() {
        local DIGEST="$1"
        local FILENAME="${DIGEST//sha256:/}.gz"
        local FILEPATH="$BLOB_DIR/$FILENAME"
        if [ -f "$FILEPATH" ]; then
            log "    skip: ${DIGEST:0:19}..."
            return
        fi
        curl -s --proxy "$PROXY" --max-time 600 \
            -H "Authorization: Bearer $TOKEN" \
            "https://registry-1.docker.io/v2/${REPO}/blobs/${DIGEST}" \
            -o "$FILEPATH"
        local SIZE=$(stat -c%s "$FILEPATH" 2>/dev/null || wc -c < "$FILEPATH")
        log "    ${DIGEST:0:19}... done ($SIZE bytes)"
    }

    log "  Downloading config..."
    download_blob "$CONFIG_DIGEST"

    log "  Downloading layers..."
    local i=1
    echo "$LAYERS" | while read -r DIGEST; do
        log "    [$i/$LAYER_COUNT]"
        download_blob "$DIGEST"
        i=$((i+1))
    done

    # Step 4: Build Docker tar and load
    log "  Building tar..."
    python -c "
import json, os, tarfile, io

blob_dir = '$BLOB_DIR'
repo = '$REPO'
tag = '$TAG'
tmpdir = '$TMPDIR'

# Read manifest
config_sha = '${CONFIG_DIGEST}'.replace('sha256:', '')
layers = [l.strip() for l in '''$LAYERS'''.strip().split('\n')]

tar_path = os.path.join('$TMPDIR', 'image.tar')
with tarfile.open(tar_path, 'w') as tar:
    # Config
    config_data = open(os.path.join(blob_dir, config_sha + '.gz'), 'rb').read()
    tar.addfile(tarfile.TarInfo(config_sha + '/'))
    ti = tarfile.TarInfo(config_sha + '/VERSION'); ti.size = 3; tar.addfile(ti, io.BytesIO(b'1.0'))
    ti = tarfile.TarInfo(config_sha + '/json'); ti.size = len(config_data); tar.addfile(ti, io.BytesIO(config_data))

    layer_dirs = []
    for ld in layers:
        sha = ld.replace('sha256:', '')
        fp = os.path.join(blob_dir, sha + '.gz')
        tar.addfile(tarfile.TarInfo(sha + '/'))
        ti = tarfile.TarInfo(sha + '/VERSION'); ti.size = 3; tar.addfile(ti, io.BytesIO(b'1.0'))
        ti = tarfile.TarInfo(sha + '/layer.tar'); ti.size = os.path.getsize(fp)
        with open(fp, 'rb') as f: tar.addfile(ti, f)
        lj = json.dumps({'id': sha, 'created': '1970-01-01T00:00:00Z', 'container_config': {'Hostname': '', 'Cmd': []}, 'config': {}}).encode()
        ti = tarfile.TarInfo(sha + '/json'); ti.size = len(lj); tar.addfile(ti, io.BytesIO(lj))
        layer_dirs.append(sha)

    me = [{'Config': config_sha + '.json', 'RepoTags': [f'{repo}:{tag}'], 'Layers': [f'{s}/layer.tar' for s in layer_dirs]}]
    mj = json.dumps(me).encode()
    ti = tarfile.TarInfo('manifest.json'); ti.size = len(mj); tar.addfile(ti, io.BytesIO(mj))
print(tar_path)
"

    TAR_PATH="$TMPDIR/image.tar"
    log "  Loading into Docker..."
    export PATH="/c/Program Files/Docker/Docker/resources/bin:\$PATH"
    docker load -i "$TAR_PATH"

    # Cleanup blobs
    rm -rf "$BLOB_DIR" "$TAR_PATH"
    log "  DONE: $IMAGE"
}

# Main
echo "=========================================="
echo "BDP 实验1 - curl镜像下载器"
echo "代理: $PROXY"
echo "=========================================="

IMAGES=(
    "apache/kafka:3.7.0"
    "minio/minio:latest"
    "flink:1.18.0-scala_2.12-java11"
    "apache/spark:3.5.8"
    "dinkydocker/dinky-standalone-server:1.2.5-flink1.18"
)

for img in "${IMAGES[@]}"; do
    pull_image "$img" || echo "FAILED: $img"
done

rm -rf "$TMPDIR"
echo "=========================================="
echo "全部完成!"
echo "=========================================="
