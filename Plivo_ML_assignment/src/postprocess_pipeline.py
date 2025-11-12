import json, time
from typing import Dict, List
from .rules import generate_candidates
from .ranker_onnx import PseudoLikelihoodRanker
import re
EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
NUMBER_REGEX = r'\b[0-9]{5,}\b' # Example: check for any 5+ digit number

def has_valid_email(text: str) -> bool:
    return re.search(EMAIL_REGEX, text) is not None

def has_valid_number(text: str) -> bool:
    # This is a simple check. You could make it more robust.
    return re.search(NUMBER_REGEX, text) is not None
class PostProcessor:
    def __init__(self, names_lex_path: str, onnx_model_path: str = None, device: str = "cpu", max_length: int = 64):
        self.names_lex = [x.strip() for x in open(names_lex_path, 'r', encoding='utf-8').read().splitlines() if x.strip()]
        self.ranker = PseudoLikelihoodRanker(onnx_path=onnx_model_path, device=device, max_length=max_length)

    # In src/postprocess_pipeline.py (This is a guess, but the logic is what matters)

    def process_one(self, text: str) -> str:
        # 1. Generate candidates (FAST)
        candidates = generate_candidates(text, self.names_lex)

        # 2. Add short-circuit logic
        # Check if a candidate looks "perfect" (e.g., has a valid email or number)
        for cand in candidates:
            if has_valid_email(cand) or has_valid_number(cand):
                # If yes, trust the rule-based candidate.
                # This SKIPS the slow ONNX model entirely.
                return cand

                # 3. Rank with ONNX (SLOWER, but now used less)
        # If no "perfect" candidate, rank them with the model.
        best_candidate = self.ranker.choose_best(candidates)
        return best_candidate

def run_file(input_path: str, output_path: str, names_lex_path: str, onnx_model_path: str = None, device: str = "cpu", max_length: int = 64):
    pp = PostProcessor(names_lex_path, onnx_model_path=onnx_model_path, device=device, max_length=max_length)
    rows = [json.loads(line) for line in open(input_path, 'r', encoding='utf-8')]
    out = []
    for r in rows:
        pred = pp.process_one(r["text"])
        out.append({"id": r["id"], "text": pred})
    with open(output_path, 'w', encoding='utf-8') as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
