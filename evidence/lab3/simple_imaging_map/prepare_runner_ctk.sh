#!/usr/bin/env bash
set -euo pipefail
ev=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
project=$(cd -- "$ev/../../.." && pwd -P)
cache="$project/.cache/lab3/nvidia-ctk"
mkdir -p "$cache"
stage=$(mktemp -d "$cache/nvidia-package.XXXXXX")
cd "$stage"
base=https://nvidia.github.io/libnvidia-container
repo="$base/stable/deb/amd64"
set -x
curl --fail --silent --show-error --location --max-time 30 "$base/gpgkey" -o NVIDIA.gpg.asc
curl --fail --silent --show-error --location --max-time 30 "$repo/InRelease" -o InRelease
mkdir -m 700 gnupg
gpg --batch --homedir "$PWD/gnupg" --show-keys --with-fingerprint NVIDIA.gpg.asc
gpg --batch --homedir "$PWD/gnupg" --dearmor --output NVIDIA.gpg NVIDIA.gpg.asc
gpgv --keyring "$PWD/NVIDIA.gpg" --output Release InRelease
curl --fail --silent --show-error --location --max-time 30 "$repo/Packages.xz" -o Packages.xz
awk '/^SHA512:/{sha512=1; next} sha512 && /^[A-Z]/{exit} sha512 && $3=="Packages.xz"{print $1 "  " $3}' Release > packages.sha512
sha512sum -c packages.sha512
xz -dc Packages.xz > Packages
awk 'BEGIN { RS=""; FS="\n"; } /^Package: nvidia-container-toolkit-base\n/ {
    for (i=1;i<=NF;i++) {
        if ($i ~ /^Filename:/) filename=substr($i,11)
        if ($i ~ /^SHA256:/) sha=substr($i,9)
        if ($i ~ /^Version:/) version=substr($i,10)
    }
    print version, sha, filename
}' Packages | sort -Vr > ctk_available.txt
read -r version checksum filename < ctk_available.txt
test -n "$checksum" && test -n "$filename"
case "$filename" in ./nvidia-container-toolkit-base_*_amd64.deb) ;; *) exit 1 ;; esac
package="${filename#./}"
curl --fail --silent --show-error --location --max-time 60 "$repo/$package" -o "$package"
printf '%s  %s\n' "$checksum" "$package" > nvidia-toolkit.sha256
sha256sum -c nvidia-toolkit.sha256
printf 'Debian package %s\n' "$version"
dpkg-deb --extract "$package" extracted
mkdir -p "$cache/bin"
ln -s "$stage/extracted/usr/bin/nvidia-ctk" "$cache/bin/nvidia-ctk"
"$cache/bin/nvidia-ctk" --version
