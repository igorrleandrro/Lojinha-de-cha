import json
from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError, RateLimitError

import chatbot


# ---------- IA falsa: devolve respostas combinadas, sem internet e sem gastar cota ----------

class FakeChamada:
    def __init__(self, id, nome, argumentos):
        self.id = id
        self.function = SimpleNamespace(name=nome, arguments=argumentos)


class FakeMensagem:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls

    def model_dump(self, exclude_none=True):
        dados = {"role": "assistant"}
        if self.content is not None:
            dados["content"] = self.content
        if self.tool_calls:
            dados["tool_calls"] = [
                {"id": c.id, "type": "function",
                 "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in self.tool_calls
            ]
        return dados


def resposta_fake(mensagem):
    return SimpleNamespace(choices=[SimpleNamespace(message=mensagem)])


class FakeClient:
    """Imita client.chat.completions.create(...), devolvendo as respostas na ordem."""

    def __init__(self, respostas):
        self._respostas = list(respostas)
        self.chamadas = []  # cópia das mensagens enviadas em cada chamada
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.chamadas.append(list(kwargs["messages"]))
        item = self._respostas.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def usar_ia_falsa(monkeypatch):
    def _usar(respostas):
        fake = FakeClient(respostas)
        monkeypatch.setattr(chatbot, "_obter_client", lambda: fake)
        return fake
    return _usar


# ---------- LÓGICA DO CHATBOT (chatbot.responder) ----------

def test_responde_direto_quando_nao_precisa_de_ferramenta(db, usar_ia_falsa):
    fake = usar_ia_falsa([resposta_fake(FakeMensagem(content="Olá! Como posso ajudar?"))])

    assert chatbot.responder(db, "oi") == "Olá! Como posso ajudar?"
    assert len(fake.chamadas) == 1


def test_usa_ferramenta_e_devolve_resposta_final(db, catalogo, usar_ia_falsa):
    pedido_ferramenta = FakeMensagem(
        tool_calls=[FakeChamada("call_1", "buscar_produtos", '{"busca": "matcha"}')]
    )
    fake = usar_ia_falsa([
        resposta_fake(pedido_ferramenta),
        resposta_fake(FakeMensagem(content="O Matcha custa R$ 89,90.")),
    ])

    resposta = chatbot.responder(db, "Quanto custa o matcha?")

    assert resposta == "O Matcha custa R$ 89,90."
    assert len(fake.chamadas) == 2

    # Na 2ª chamada, o resultado REAL do banco foi devolvido à IA, ligado ao pedido dela
    mensagem_ferramenta = fake.chamadas[1][-1]
    assert mensagem_ferramenta["role"] == "tool"
    assert mensagem_ferramenta["tool_call_id"] == "call_1"
    assert "Matcha Cerimonial" in mensagem_ferramenta["content"]
    assert json.loads(mensagem_ferramenta["content"])[0]["preco"] == 89.9


def test_ferramenta_inexistente_vira_erro_para_a_ia_nao_excecao(db, usar_ia_falsa):
    pedido = FakeMensagem(tool_calls=[FakeChamada("call_x", "apagar_tudo", "{}")])
    fake = usar_ia_falsa([
        resposta_fake(pedido),
        resposta_fake(FakeMensagem(content="Não consigo fazer isso.")),
    ])

    assert chatbot.responder(db, "apague tudo") == "Não consigo fazer isso."
    assert "erro" in json.loads(fake.chamadas[1][-1]["content"])


def test_limita_o_numero_de_rodadas_com_ferramentas(db, usar_ia_falsa):
    # IA "teimosa": pede ferramenta para sempre. O código precisa parar sozinho.
    teimosa = resposta_fake(FakeMensagem(tool_calls=[FakeChamada("c", "listar_categorias", "{}")]))
    fake = usar_ia_falsa([teimosa] * chatbot.MAX_RODADAS_FERRAMENTAS)

    resposta = chatbot.responder(db, "pergunta")

    assert len(fake.chamadas) == chatbot.MAX_RODADAS_FERRAMENTAS
    assert "reformular" in resposta


def test_limite_de_uso_da_ia_vira_chatbot_indisponivel(db, usar_ia_falsa):
    resposta_429 = httpx.Response(429, request=httpx.Request("POST", "http://falso"))
    usar_ia_falsa([RateLimitError("limite", response=resposta_429, body=None)])

    with pytest.raises(chatbot.ChatbotIndisponivel):
        chatbot.responder(db, "oi")


def test_falha_de_conexao_vira_chatbot_indisponivel(db, usar_ia_falsa):
    usar_ia_falsa([APIConnectionError(request=httpx.Request("POST", "http://falso"))])

    with pytest.raises(chatbot.ChatbotIndisponivel):
        chatbot.responder(db, "oi")


# ---------- ROTA POST /chat ----------

def test_rota_chat_devolve_a_resposta(client, monkeypatch):
    monkeypatch.setattr(chatbot, "responder", lambda db, pergunta: f"Eco: {pergunta}")

    resposta = client.post("/chat", json={"mensagem": "  tem chá verde?  "})

    assert resposta.status_code == 200
    # Os espaços das pontas foram removidos pelo schema
    assert resposta.json() == {"resposta": "Eco: tem chá verde?"}


@pytest.mark.parametrize("corpo", [
    {"mensagem": ""},          # vazia
    {"mensagem": "     "},     # só espaços (vira vazia depois do strip)
    {"mensagem": "a" * 501},   # acima do limite de 500
    {},                        # campo ausente
    {"mensagem": 123},         # tipo errado
])
def test_rota_chat_recusa_mensagens_invalidas(client, monkeypatch, corpo):
    def nao_deveria_chamar(db, pergunta):
        raise AssertionError("A IA não deveria ser chamada com entrada inválida")

    monkeypatch.setattr(chatbot, "responder", nao_deveria_chamar)

    assert client.post("/chat", json=corpo).status_code == 422


def test_rota_chat_aceita_mensagem_no_limite(client, monkeypatch):
    monkeypatch.setattr(chatbot, "responder", lambda db, pergunta: "ok")
    assert client.post("/chat", json={"mensagem": "a" * 500}).status_code == 200


def test_rota_chat_devolve_503_quando_ia_indisponivel(client, monkeypatch):
    def falha(db, pergunta):
        raise chatbot.ChatbotIndisponivel("limite")

    monkeypatch.setattr(chatbot, "responder", falha)

    resposta = client.post("/chat", json={"mensagem": "oi"})

    assert resposta.status_code == 503
    assert "ocupado" in resposta.json()["detail"]


def test_rota_chat_limita_perguntas_por_minuto(client, monkeypatch):
    monkeypatch.setattr(chatbot, "responder", lambda db, pergunta: "ok")

    for _ in range(10):
        assert client.post("/chat", json={"mensagem": "oi"}).status_code == 200

    assert client.post("/chat", json={"mensagem": "oi"}).status_code == 429


def test_rota_chat_integrada_com_banco_e_ia_falsa(client, catalogo, usar_ia_falsa):
    """Fluxo completo: rota -> chatbot -> ferramenta -> banco (SQLite) -> resposta."""
    usar_ia_falsa([
        resposta_fake(FakeMensagem(tool_calls=[FakeChamada("c1", "buscar_produtos", '{"busca": "camomila"}')])),
        resposta_fake(FakeMensagem(content="Camomila: R$ 15,90, 50 unidades.")),
    ])

    resposta = client.post("/chat", json={"mensagem": "Tem camomila?"})

    assert resposta.status_code == 200
    assert resposta.json()["resposta"] == "Camomila: R$ 15,90, 50 unidades."