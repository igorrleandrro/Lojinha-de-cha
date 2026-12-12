import pytest

import models

# Dados pessoais (nome, e-mail, telefone): todas as rotas exigem login
ROTAS_DE_CLIENTES = [
    ("POST", "/clientes", {"nome": "Ana", "email": "ana@teste.com"}),
    ("GET", "/clientes", None),
    ("GET", "/clientes/1", None),
    ("DELETE", "/clientes/1", None),
]


@pytest.mark.parametrize("metodo,rota,corpo", ROTAS_DE_CLIENTES)
def test_rotas_de_clientes_recusam_quem_nao_esta_logado(client, metodo, rota, corpo):
    resposta = client.request(metodo, rota, json=corpo)
    # Versões diferentes do FastAPI devolvem 401 ou 403 quando falta o token
    assert resposta.status_code in (401, 403)


@pytest.mark.parametrize("metodo,rota,corpo", ROTAS_DE_CLIENTES)
def test_rotas_de_clientes_recusam_token_invalido(client, metodo, rota, corpo):
    resposta = client.request(metodo, rota, json=corpo, headers={"Authorization": "Bearer token-falso"})
    assert resposta.status_code == 401


def test_cadastro_sem_login_nao_grava_nada(client, db):
    client.post("/clientes", json={"nome": "Ana", "email": "ana@teste.com"})

    assert db.query(models.Cliente).count() == 0


def test_remocao_sem_login_nao_apaga_o_cliente(client, db):
    db.add(models.Cliente(nome="Ana", email="ana@teste.com"))
    db.commit()
    cliente = db.query(models.Cliente).first()

    client.delete(f"/clientes/{cliente.id}")

    db.expire_all()
    assert db.query(models.Cliente).count() == 1


def test_cadastrar_listar_buscar_e_remover_cliente_logado(client, auth_headers):
    criado = client.post(
        "/clientes",
        json={"nome": "Ana", "email": "ana@teste.com", "telefone": "11999990000"},
        headers=auth_headers,
    )
    assert criado.status_code == 200
    cliente_id = criado.json()["id"]

    lista = client.get("/clientes", headers=auth_headers).json()
    assert [c["id"] for c in lista] == [cliente_id]

    unico = client.get(f"/clientes/{cliente_id}", headers=auth_headers).json()
    assert unico["nome"] == "Ana"
    assert unico["email"] == "ana@teste.com"

    assert client.delete(f"/clientes/{cliente_id}", headers=auth_headers).status_code == 200
    assert client.get(f"/clientes/{cliente_id}", headers=auth_headers).status_code == 404


def test_cliente_inexistente_devolve_404(client, auth_headers):
    assert client.get("/clientes/9999", headers=auth_headers).status_code == 404
    assert client.delete("/clientes/9999", headers=auth_headers).status_code == 404