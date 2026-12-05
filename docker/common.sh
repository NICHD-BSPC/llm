# Sourced by the docker/install-*.sh scripts, which the Dockerfile runs one
# per RUN layer. Inline RUN commands get /bin/sh (buildah ignores SHELL for
# OCI-format images), so running scripts under bash is what gives us pipefail.
# xtrace makes a failed build log show the exact command that failed.
set -euxo pipefail

# Optional enterprise TLS-interception bundle (see build.py --certs)
MITM_CA=/run/secrets/mitm_ca_bundle.pem
APT_OPTS=(-o Acquire::Retries=5)
if [ -f "${MITM_CA}" ]; then
  APT_OPTS+=(-o "Acquire::https::CaInfo=${MITM_CA}")
  export CURL_CA_BUNDLE="${MITM_CA}"
fi

export npm_config_fetch_retries=5

case "${TARGETARCH}" in
  amd64) AWS_ARCH=x86_64; NODE_ARCH=x64 ;;
  arm64) AWS_ARCH=aarch64; NODE_ARCH=arm64 ;;
  *) echo "Unsupported architecture: ${TARGETARCH}" >&2; exit 1 ;;
esac

# --retry-all-errors also retries HTTP errors (e.g. a 502 from a CDN), which
# plain --retry does not
fetch() {
  curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 --connect-timeout 20 "$@"
}

# Downloads go in a scratch dir that is removed even if the script fails
WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT

# Subsequent scripts will start here once this file is sourced...so we can
# treat any relative paths in those scripts as temp files that will get removed
# on exit.
cd "${WORK}"
