GROQ_API_KEY = None  # se carga desde settings
CHROMA_DIR   = './chroma_db'


class CHRONOSIAChatbot:
    """
    OPTIMIZACIÓN — imports pesados diferidos:
    langchain_groq, langchain_chroma y fastembed (con onnxruntime, numpy,
    etc. como dependencias transitivas) NO se importan a nivel de módulo.
    Antes se importaban en el top del archivo, y como `chatbot/views.py`
    hace `from .services.chatbot_service import CHRONOSIAChatbot` a nivel
    de módulo, Django los cargaba en CADA arranque del proceso web —
    aumentando el uso de RAM base incluso si nadie usa el chatbot en esa
    sesión del proceso. En un plan gratuito con RAM limitada, esto puede
    ser la diferencia entre un proceso estable y uno que muere por OOM.
    Ahora esos imports solo ocurren la primera vez que se instancia
    CHRONOSIAChatbot() (ver chatbot/views.py: ya usa un singleton perezoso
    `_get_chatbot()`), es decir, solo cuando alguien de verdad usa el chat.
    """

    def __init__(self):
        import os
        from django.conf import settings
        from langchain_groq import ChatGroq
        from langchain_chroma import Chroma
        from .embeddings import FastEmbedEmbeddings

        api_key = getattr(settings, 'GROQ_API_KEY', None) or os.getenv('GROQ_API_KEY')

        self.llm = ChatGroq(
            model='llama-3.1-8b-instant',
            api_key=api_key,
            temperature=0.5,
        )

        # Embeddings locales livianos — ONNX vía fastembed, sin PyTorch.
        # Mismo modelo base que antes (multilingüe, apto para español),
        # pero sin la dependencia de torch/transformers en el proceso web.
        self.embeddings = FastEmbedEmbeddings(
            model_name='intfloat/multilingual-e5-small',
        )

        self.vectorstore = Chroma(
            embedding_function=self.embeddings,
            persist_directory=CHROMA_DIR,
            collection_name='planify',
        )

    def responder(
        self,
        pregunta: str,
        historial: list,
        contexto_rol: str = '',
    ) -> str:
        # ── RAG ──────────────────────────────────────────────────────────────
        try:
            retriever = self.vectorstore.as_retriever(
                search_type='similarity',
                search_kwargs={'k': 5},
            )
            docs      = retriever.invoke(pregunta)
            contexto_docs = '\n\n'.join(d.page_content for d in docs)
        except Exception:
            contexto_docs = ''

        # ── Historial ────────────────────────────────────────────────────────
        historial_txt = ''
        for msg in historial[-6:]:
            rol_label     = 'Usuario' if msg.get('role') == 'user' else 'Asistente'
            historial_txt += f"{rol_label}: {msg.get('content', '')}\n"

        # ── Prompt ───────────────────────────────────────────────────────────
        prompt = f"""Eres CHRONOSIA, el asistente inteligente del sistema académico PLANIFY.
Responde siempre en español, de forma clara, precisa y directa.
No inventes información; si no la tienes, dilo explícitamente.
No reveles datos de usuarios que no correspondan al rol del solicitante.

══════════════════════════════
CONTEXTO DEL USUARIO (datos en tiempo real)
══════════════════════════════
{contexto_rol}

══════════════════════════════
INFORMACIÓN ADICIONAL DEL SISTEMA
══════════════════════════════
{contexto_docs if contexto_docs else 'Sin documentos adicionales relevantes.'}

══════════════════════════════
HISTORIAL DE CONVERSACIÓN
══════════════════════════════
{historial_txt if historial_txt else 'Inicio de conversación.'}

══════════════════════════════
PREGUNTA ACTUAL
══════════════════════════════
{pregunta}

RESPUESTA:"""

        # ChatGroq devuelve un AIMessage, extraemos el texto
        response = self.llm.invoke(prompt)
        return response.content