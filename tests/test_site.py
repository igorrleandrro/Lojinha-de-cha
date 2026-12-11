def test_pagina_do_chat_e_servida(client):
    resposta = client.get("/chat-site")

    assert resposta.status_code == 200
    assert "text/html" in resposta.headers["content-type"]
    assert "Lojinha de Chá" in resposta.text


def test_pagina_do_chat_nao_aparece_no_swagger(client):
    rotas = client.get("/openapi.json").json()["paths"]
    assert "/chat-site" not in rotas


def test_pagina_nao_insere_html_vindo_da_ia(client):
    """A resposta da IA deve entrar na página como texto puro (proteção contra XSS)."""
    pagina = client.get("/chat-site").text
    assert "innerHTML" not in pagina
    assert "document.write" not in pagina


def test_rota_raiz_continua_igual(client):
    assert client.get("/").json() == {"status": "API rodando"}