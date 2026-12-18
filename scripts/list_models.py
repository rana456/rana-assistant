"""List the on-demand text models and inference profiles available in your Region.

Usage: python scripts/list_models.py
"""
import os
import sys

import boto3
from dotenv import load_dotenv

load_dotenv()
region = os.getenv("AWS_REGION", "us-west-2")
bedrock = boto3.client("bedrock", region_name=region)

OPEN = ("qwen", "openai", "deepseek", "mistral", "meta", "google", "nvidia", "moonshot", "minimax")
show_all = "--all" in sys.argv

print(f"\nOn-demand text models in {region}:")
for m in bedrock.list_foundation_models(byOutputModality="TEXT", byInferenceType="ON_DEMAND")["modelSummaries"]:
    if show_all or any(p in m["modelId"].lower() for p in OPEN):
        print(f"  {m['modelId']:<55} {m.get('providerName', '')}")

print("\nInference profiles (use these IDs if a model says on-demand isn't supported):")
try:
    for p in bedrock.list_inference_profiles()["inferenceProfileSummaries"]:
        if show_all or any(k in p["inferenceProfileId"].lower() for k in OPEN):
            print(f"  {p['inferenceProfileId']}")
except Exception as exc:
    print(f"  (could not list: {exc})")
print("\nTip: run with --all to see every provider.")
