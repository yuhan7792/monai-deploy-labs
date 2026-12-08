#!/usr/bin/env bash
set -euo pipefail

PROJECT="$HOME/projects/monai-deploy-labs"
EVIDENCE="$PROJECT/evidence/lab3/mednist_map"

TEMPLATE="$PROJECT/.venv/lib/python3.12/site-packages/holoscan_cli/packager/templates/Dockerfile-cu12.jinja2"

ORIGINAL="$EVIDENCE/template_repair/Dockerfile-cu12.original.jinja2"
PATCHED="$EVIDENCE/template_repair/Dockerfile-cu12.patched.jinja2"

source "$PROJECT/.venv/bin/activate"

# Display available disk space.
df -h /mnt/c /mnt/d /

# Verify the original template.
cmp "$TEMPLATE" "$ORIGINAL"

# Restore the original template on exit.
restore_template() {
    cp "$ORIGINAL" "$TEMPLATE"
    cmp "$TEMPLATE" "$ORIGINAL" &&
        echo "Original template restored: PASS"
}

trap restore_template EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Apply the temporary patch.
cp "$PATCHED" "$TEMPLATE"
cmp "$TEMPLATE" "$PATCHED"

echo "Temporary template patch: PASS"

# Start packaging.
START=$(date +%s)

set +e

bash "$EVIDENCE/packaging_commands.txt" 2>&1 \
    | tee "$EVIDENCE/packaging_retry_execution.log"

RESULT=${PIPESTATUS[0]}

set -e

END=$(date +%s)

{
    echo "========== PACKAGING RETRY RESULT =========="
    echo "Exit Code: $RESULT"
    echo "Elapsed Time: $((END - START)) seconds"
    date
} | tee "$EVIDENCE/packaging_retry_result.txt"

exit "$RESULT"
