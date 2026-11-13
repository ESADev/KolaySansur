"""KolaySansur: anime için İslami hassasiyete göre karakter/sahne sansürü."""
import warnings

warnings.filterwarnings("ignore", category=SyntaxWarning)

try:  # "unauthenticated requests to the HF Hub" uyarısı arayüzü kirletmesin
    from huggingface_hub.utils import logging as _hf_logging

    _hf_logging.set_verbosity_error()
except Exception:
    pass

try:  # pip ile gelen CUDA/cuDNN kütüphanelerini onnxruntime'dan önce yükle
    import onnxruntime as _ort

    _ort.preload_dlls()
except Exception:  # CPU'da da çalışsın
    pass
