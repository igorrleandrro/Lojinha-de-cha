import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class LimitadorSimples:
    """Permite no máximo N requisições por janela de tempo, por IP (guardado em memória)."""

    def __init__(self, max_requisicoes: int, janela_segundos: int):
        self.max_requisicoes = max_requisicoes
        self.janela_segundos = janela_segundos
        self._historico: dict[str, deque] = defaultdict(deque)
        self._trava = threading.Lock()  # as rotas rodam em várias threads

    def __call__(self, request: Request) -> None:
        chave = request.client.host if request.client else "desconhecido"
        agora = time.monotonic()

        with self._trava:
            fila = self._historico[chave]
            # Descarta registros que já saíram da janela
            while fila and agora - fila[0] > self.janela_segundos:
                fila.popleft()

            if len(fila) >= self.max_requisicoes:
                raise HTTPException(
                    status_code=429,
                    detail="Muitas perguntas em pouco tempo. Aguarde um minuto e tente de novo.",
                )
            fila.append(agora)