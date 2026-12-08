#!/usr/bin/env bash
# Starts or stops a local 3-member etcd cluster in Docker, with TLS on the
# client and peer ports and client certificates required, for the v1.5.0
# qualification's cluster window (results/v1.5.0-qualification/PLAN.md, C4).
# It follows knotrel's scripts/start-test-etcd.sh (one member) for the
# certificates and the checks, with three members on a private Docker network.
#
# Usage:
#   tools/etcd-cluster.sh start <directory> [etcd image tag]
#   tools/etcd-cluster.sh stop
#
# `start` writes a throwaway CA, one server/peer certificate (SANs: localhost,
# 127.0.0.1 and the member names) and a client certificate into <directory>,
# starts the containers knotrel-q-etcd1..3 on the Docker network
# knotrel-q-etcd, publishes their client ports on 127.0.0.1:23791-23793, waits
# until every member is healthy and the cluster has a leader, checks that a
# request without a client certificate is refused, and prints the
# KNOTREL_CLUSTER_ETCD_* values for the nodes. Each member keeps its data in
# the container (no volume), so `stop` removes everything it created except
# <directory>. The image must already be present: the script never pulls.
set -euo pipefail

prefix=knotrel-q-etcd
network=$prefix
members=(etcd1 etcd2 etcd3)

stop() {
    for m in "${members[@]}"; do
        docker rm -f "$prefix-${m#etcd}" >/dev/null 2>&1 || true
    done
    docker network rm "$network" >/dev/null 2>&1 || true
}

start() {
    local dir="${1:?usage: etcd-cluster.sh start <directory> [etcd image tag]}"
    local tag="${2:-v3.6.5}"
    local image="gcr.io/etcd-development/etcd:$tag"
    docker image inspect "$image" >/dev/null 2>&1 \
        || { echo "image $image is not present; this script never pulls" >&2; exit 1; }
    mkdir -p "$dir"
    dir="$(cd "$dir" && pwd)"
    cd "$dir"

    openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=knotrel-q-etcd-ca" \
        -keyout ca-key.pem -out ca.pem 2>/dev/null
    openssl req -newkey rsa:2048 -nodes -subj "/CN=etcd" \
        -keyout server-key.pem -out server.csr 2>/dev/null
    printf 'subjectAltName=DNS:localhost,IP:127.0.0.1,DNS:%s,DNS:%s,DNS:%s\nextendedKeyUsage=serverAuth,clientAuth\n' \
        "${members[@]}" > server.ext
    openssl x509 -req -in server.csr -CA ca.pem -CAkey ca-key.pem -CAcreateserial -days 2 \
        -extfile server.ext -out server.pem 2>/dev/null
    openssl ecparam -name prime256v1 -genkey -noout -out client-ec.pem
    openssl pkcs8 -topk8 -nocrypt -in client-ec.pem -out client-key.pem
    openssl req -new -key client-key.pem -subj "/CN=knotrel" -out client.csr
    printf 'extendedKeyUsage=clientAuth\n' > client.ext
    openssl x509 -req -in client.csr -CA ca.pem -CAkey ca-key.pem -CAcreateserial -days 2 \
        -extfile client.ext -out client.pem 2>/dev/null
    # The containers' user must read the server key; these files are throwaway.
    chmod 644 ./*.pem

    stop
    docker network create "$network" >/dev/null
    local initial="" i=0
    for m in "${members[@]}"; do
        initial+="${initial:+,}$m=https://$m:2380"
    done
    for m in "${members[@]}"; do
        i=$((i + 1))
        docker run -d --name "$prefix-$i" --hostname "$m" --network "$network" \
            --network-alias "$m" -p "127.0.0.1:$((23790 + i)):2379" -v "$dir:/tls:ro" \
            "$image" /usr/local/bin/etcd \
            --name "$m" --data-dir /tmp/etcd \
            --listen-client-urls https://0.0.0.0:2379 \
            --advertise-client-urls "https://$m:2379" \
            --listen-peer-urls https://0.0.0.0:2380 \
            --initial-advertise-peer-urls "https://$m:2380" \
            --initial-cluster "$initial" \
            --initial-cluster-token knotrel-q-etcd \
            --initial-cluster-state new \
            --cert-file /tls/server.pem --key-file /tls/server-key.pem \
            --client-cert-auth --trusted-ca-file /tls/ca.pem \
            --peer-cert-file /tls/server.pem --peer-key-file /tls/server-key.pem \
            --peer-client-cert-auth --peer-trusted-ca-file /tls/ca.pem >/dev/null
    done

    local endpoints="" port
    for i in 1 2 3; do
        port=$((23790 + i))
        endpoints+="${endpoints:+,}https://127.0.0.1:$port"
        local ready=""
        for _ in $(seq 1 60); do
            if curl -sf --cacert ca.pem --cert client.pem --key client-key.pem \
                "https://127.0.0.1:$port/health" | grep -q '"health":"true"'; then
                ready=yes
                break
            fi
            sleep 1
        done
        if [[ -z "$ready" ]]; then
            docker logs "$prefix-$i" >&2
            stop
            exit 1
        fi
    done

    # Three members and one leader, as seen from each member.
    for i in 1 2 3; do
        port=$((23790 + i))
        local members_json status
        members_json=$(curl -sf --cacert ca.pem --cert client.pem --key client-key.pem \
            "https://127.0.0.1:$port/v3/cluster/member/list" -d '{}')
        status=$(curl -sf --cacert ca.pem --cert client.pem --key client-key.pem \
            "https://127.0.0.1:$port/v3/maintenance/status" -d '{}')
        if [[ $(grep -o '"peerURLs"' <<<"$members_json" | wc -l) -ne 3 ]] \
            || ! grep -q '"leader":"[1-9]' <<<"$status"; then
            echo "member $i does not see a 3-member cluster with a leader" >&2
            echo "$members_json" >&2
            echo "$status" >&2
            stop
            exit 1
        fi
    done

    # A request without a client certificate must be refused.
    if curl -sf --cacert ca.pem https://127.0.0.1:23791/v3/kv/range -d '{"key":"AA=="}' >/dev/null; then
        echo "etcd answered a request without a client certificate" >&2
        stop
        exit 1
    fi

    echo "KNOTREL_CLUSTER_ETCD_ENDPOINTS=$endpoints"
    echo "KNOTREL_CLUSTER_ETCD_CA_FILE=$dir/ca.pem"
    echo "KNOTREL_CLUSTER_ETCD_CERT_FILE=$dir/client.pem"
    echo "KNOTREL_CLUSTER_ETCD_KEY_FILE=$dir/client-key.pem"
}

case "${1:-}" in
    start) shift; start "$@" ;;
    stop) stop ;;
    *) echo "usage: etcd-cluster.sh start <directory> [etcd image tag] | stop" >&2; exit 2 ;;
esac
