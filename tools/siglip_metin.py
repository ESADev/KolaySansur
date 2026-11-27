"""SigLIP2-so400m metin kulesi (ONNX, CPU): istem → birim gömme. Görüntü gömmesiyle (gender.BodyGender.embed,
gercek_tara.py) aynı uzayda. Logit = exp(logit_scale)·cos + bias; sıralama için kosinüs yeter.
Model: models/gercek/siglip2_text (onnx-community/siglip2-so400m-patch14-224-ONNX). Ön işleme: küçük harf,
sonuna <eos>, 64'e <pad> ile doldurma (SiglipProcessor padding='max_length')."""
from functools import lru_cache
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parents[1] / "models/gercek/siglip2_text"


@lru_cache(1)
def _load():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(D / "tokenizer.json"))
    s = ort.InferenceSession(str(D / "text_model_fp16.onnx"), providers=["CPUExecutionProvider"])
    return tok, s


def encode(texts: list[str]) -> np.ndarray:
    tok, s = _load()
    pad, eos = tok.token_to_id("<pad>"), tok.token_to_id("<eos>")
    ids = []
    for t in texts:
        e = tok.encode(t.lower(), add_special_tokens=False).ids[:63] + [eos]
        ids.append(e + [pad] * (64 - len(e)))
    out = s.run(["pooler_output"], {"input_ids": np.array(ids, np.int64)})[0].astype(np.float32)
    return out / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-9)
