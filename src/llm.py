import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

from .embeddings import location

GEN = "google/flan-t5-small"
FALLBACK = "I could not find this information in the provided dataset."


class LanguageModel:
    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(location(GEN), use_fast=True)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(location(GEN)).eval()

    @torch.inference_mode()
    def generate(self, q, answer):
        prompt = (f"{q}\nCopy the correct answer from the options. "
                  f"Use only the given text. If missing choose unknown.\n"
                  f"OPTIONS:\n- {answer}\n- unknown")
        inputs = self.tokenizer(prompt, return_tensors="pt")
        output = self.model.generate(**inputs, max_new_tokens=70, do_sample=False)
        draft = self.tokenizer.decode(output[0], skip_special_tokens=True).strip()
        if draft.lower().strip(".") == "unknown":
            return FALLBACK, "model abstained"
        if draft.rstrip(".") == answer.rstrip("."):
            return draft.rstrip(".") + ".", "verified generation"
        return FALLBACK, "unverified generation"
