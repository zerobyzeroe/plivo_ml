#!/usr/bin/env bash
set -e

# 1) Export and quantize DistilBERT to ONNX (first run only)
python3 -m src.export_onnx --model distilbert-base-uncased --max_length 64 --out models/distilbert-base-uncased.onnx --quant_out models/distilbert-base-uncased.int8.onnx

# 2) Run pipeline
python3 run_pipeline.py --onnx models/distilbert-base-uncased.int8.onnx

# 3) Evaluate metrics
python3 evaluate.py --pred out/corrected.jsonl --gold data/gold.jsonl --names data/names_lexicon.txt

# 4) Measure latency
python3 measure_latency.py --onnx models/distilbert-base-uncased.int8.onnx --runs 100 --warmup 50
