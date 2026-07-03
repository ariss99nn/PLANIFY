"""
Wrapper mínimo de fastembed (ONNX, sin PyTorch) que implementa la interfaz
`Embeddings` de langchain-core directamente, evitando la dependencia de
langchain-community — su versión más reciente (0.4.x) es incompatible con
langchain-core 1.x, que es lo que ya usa el resto del proyecto.

OPTIMIZACIÓN: `langchain_core.embeddings` se deja como import de módulo
(es liviano, sin numpy/onnxruntime detrás) para conservar la herencia
correcta de la interfaz `Embeddings` que `Chroma` espera. El import
realmente pesado (`fastembed`, que arrastra onnxruntime) se difiere a
__init__, para que solo se cargue cuando de verdad se instancia el
chatbot — no en cada arranque del proceso web.
"""
from langchain_core.embeddings import Embeddings

DEFAULT_MODEL = 'intfloat/multilingual-e5-small'


class FastEmbedEmbeddings(Embeddings):
    """Embeddings locales vía ONNX Runtime (sin torch/CUDA)."""

    def __init__(self, model_name: str = DEFAULT_MODEL):
        from fastembed import TextEmbedding
        self._model = TextEmbedding(model_name=model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self._model.embed(texts)]

    def embed_query(self, text: str) -> list[float]:
        return next(self._model.embed([text])).tolist()