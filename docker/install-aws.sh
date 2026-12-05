#!/bin/bash
# Install AWS CLI v2, verifying AWS's PGP signature with the downloaded zip.
source /tmp/build/common.sh

# /tmp/aws-cli.asc is docker/aws-cli.asc in the repo, which is the "AWS CLI Team"
# key from the AWS CLI install docs. Here it is "dearmored" for gpgv's binary
# keyring format. The --status-fd output is checked for VALIDSIG with this
# exact fingerprint so a signature from any other key in the keyring can't
# pass.
AWS_CLI_KEY_FPR=FB5DB77FD5C118B80511ADA8A6310ACC4672475C
gpg --batch --yes --dearmor --output aws-cli.gpg /tmp/aws-cli.asc

fetch "https://awscli.amazonaws.com/awscli-exe-linux-${AWS_ARCH}.zip" -o awscliv2.zip
fetch "https://awscli.amazonaws.com/awscli-exe-linux-${AWS_ARCH}.zip.sig" -o awscliv2.zip.sig
gpgv --keyring ./aws-cli.gpg --status-fd 1 awscliv2.zip.sig awscliv2.zip > gpgv.status
if ! grep "^\[GNUPG:\] VALIDSIG ${AWS_CLI_KEY_FPR} " gpgv.status; then
  cat gpgv.status
  echo "AWS CLI zip is not signed by ${AWS_CLI_KEY_FPR}" >&2
  exit 1
fi

unzip -q awscliv2.zip
./aws/install --bin-dir /usr/local/bin --install-dir /usr/local/aws-cli --update
