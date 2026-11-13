"""KolaySansur: anime için İslami hassasiyete göre karakter/sahne sansürü."""
import warnings

warnings.filterwarnings("ignore", category=SyntaxWarning)

try:  # pip ile gelen CUDA/cuDNN kütüphanelerini onnxruntime'dan önce yükle
    import onnxruntime as _ort

    _ort.preload_dlls()
except Exception:  # CPU'da da çalışsın
    pass
