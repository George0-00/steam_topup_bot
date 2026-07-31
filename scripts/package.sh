#!/usr/bin/env bash
# Создаёт архив для передачи заказчику (без venv, секретов, БД и логов).

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NAME="steam_topup_bot_delivery"
OUTPUT="${ROOT}/../${NAME}.zip"

cd "$ROOT"

echo "Сборка архива: $OUTPUT"

zip -r "$OUTPUT" . \
  -x "venv/*" \
  -x ".venv/*" \
  -x "__pycache__/*" \
  -x "*__pycache__/*" \
  -x "*.py[cod]" \
  -x ".env" \
  -x "*.db" \
  -x "logs/*" \
  -x "*.log" \
  -x ".DS_Store" \
  -x ".git/*" \
  -x "../${NAME}.zip"

echo ""
echo "Готово: $OUTPUT"
echo "Размер: $(du -h "$OUTPUT" | cut -f1)"
echo ""
echo "Перед отправкой проверьте, что в архиве нет:"
echo "  - .env"
echo "  - venv/"
echo "  - *.db, logs/"
