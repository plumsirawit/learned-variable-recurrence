#!/bin/bash
# Durable copies as single tarballs: checkpoints dir and driver bundle. Verify after copy.
set -euo pipefail; umask 077
cd "$PE_ROOT"
tar -cf "$PE_DURABLE/programme_c_fits.tar.part" programme_c_fits && mv "$PE_DURABLE/programme_c_fits.tar.part" "$PE_DURABLE/programme_c_fits.tar"
cp driver_bundle/driver_bundle.tar.gz driver_bundle/SHA256SUM "$PE_DURABLE/"
mkdir -p "$TMPDIR/chk" && tar -xf "$PE_DURABLE/programme_c_fits.tar" -C "$TMPDIR/chk" && (cd "$TMPDIR/chk/programme_c_fits" && sha256sum -c --quiet SHA256SUMS.zahedi && echo FITS_DURABLE_OK)
(cd "$PE_DURABLE" && sha256sum -c --quiet SHA256SUM && echo BUNDLE_DURABLE_OK)
(cd "$PE_DURABLE" && sha256sum programme_c_fits.tar > programme_c_fits.tar.sha256; ls -la)
