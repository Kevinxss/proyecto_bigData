#!/usr/bin/env bash
set -euo pipefail
BASE="https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/resolve/main/raw"
CAT="${1:-Cell_Phones_and_Accessories}"
mkdir -p data/raw && cd data/raw
wget -c -O "$CAT.jsonl"      "$BASE/review_categories/$CAT.jsonl"
wget -c -O "meta_$CAT.jsonl" "$BASE/meta_categories/meta_$CAT.jsonl"
du -ch *.jsonl