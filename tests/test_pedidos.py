import pytest

import models


@pytest.fixture
def cliente_id(client, auth_headers):
    # Cadastrar cliente exige login
    resposta = client.post("/clientes", json={"nome": "Ana", "email": "ana@teste.com"}, headers=auth_headers)
    return resposta.json()["id"]


def estoque_de(db, produto_id):
    db.expire_all()  # força ler o valor atual do banco
    return db.get(models.Produto, produto_id).quantidade_estoque


def test_pedido_baixa_estoque_e_guarda_preco(client, db, catalogo, cliente_id, auth_headers):
    corpo = {"cliente_id": cliente_id, "itens": [{"produto_id": catalogo["camomila"], "quantidade": 3}]}

    resposta = client.post("/pedidos", json=corpo, headers=auth_headers)

    assert resposta.status_code == 200
    item = resposta.json()["itens"][0]
    assert item["quantidade"] == 3
    assert item["preco_unitario"] == pytest.approx(15.9)
    assert estoque_de(db, catalogo["camomila"]) == 47  # 50 - 3


def test_pedido_com_estoque_insuficiente_e_recusado(client, db, catalogo, cliente_id, auth_headers):
    corpo = {"cliente_id": cliente_id, "itens": [{"produto_id": catalogo["matcha"], "quantidade": 13}]}  # só há 12

    resposta = client.post("/pedidos", json=corpo, headers=auth_headers)

    assert resposta.status_code == 400
    assert "Estoque insuficiente" in resposta.json()["detail"]
    assert estoque_de(db, catalogo["matcha"]) == 12
    assert client.get("/pedidos").json() == []  # nenhum pedido foi gravado


def test_produto_esgotado_nao_pode_ser_pedido(client, catalogo, cliente_id, auth_headers):
    corpo = {"cliente_id": cliente_id, "itens": [{"produto_id": catalogo["jasmim"], "quantidade": 1}]}

    assert client.post("/pedidos", json=corpo, headers=auth_headers).status_code == 400


def test_um_item_sem_estoque_cancela_o_pedido_inteiro(client, db, catalogo, cliente_id, auth_headers):
    """Todos os itens são verificados ANTES de gravar: nada é baixado se um deles falhar."""
    corpo = {
        "cliente_id": cliente_id,
        "itens": [
            {"produto_id": catalogo["camomila"], "quantidade": 2},   # ok
            {"produto_id": catalogo["matcha"], "quantidade": 999},   # não há estoque
        ],
    }

    resposta = client.post("/pedidos", json=corpo, headers=auth_headers)

    assert resposta.status_code == 400
    assert estoque_de(db, catalogo["camomila"]) == 50  # o item válido NÃO foi baixado
    assert client.get("/pedidos").json() == []


def test_pedido_com_varios_itens_baixa_cada_estoque(client, db, catalogo, cliente_id, auth_headers):
    corpo = {
        "cliente_id": cliente_id,
        "itens": [
            {"produto_id": catalogo["camomila"], "quantidade": 5},
            {"produto_id": catalogo["sencha"], "quantidade": 10},
        ],
    }

    resposta = client.post("/pedidos", json=corpo, headers=auth_headers)

    assert resposta.status_code == 200
    assert estoque_de(db, catalogo["camomila"]) == 45
    assert estoque_de(db, catalogo["sencha"]) == 30


def test_pedido_com_cliente_inexistente(client, catalogo, auth_headers):
    corpo = {"cliente_id": 9999, "itens": [{"produto_id": catalogo["camomila"], "quantidade": 1}]}

    assert client.post("/pedidos", json=corpo, headers=auth_headers).status_code == 404


def test_pedido_com_produto_inexistente(client, cliente_id, auth_headers):
    corpo = {"cliente_id": cliente_id, "itens": [{"produto_id": 9999, "quantidade": 1}]}

    assert client.post("/pedidos", json=corpo, headers=auth_headers).status_code == 404


def test_pedido_exige_login(client, catalogo, cliente_id):
    corpo = {"cliente_id": cliente_id, "itens": [{"produto_id": catalogo["camomila"], "quantidade": 1}]}

    assert client.post("/pedidos", json=corpo).status_code in (401, 403)