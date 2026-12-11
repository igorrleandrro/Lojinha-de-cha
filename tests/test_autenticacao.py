import pytest


def test_registro_cria_usuario_sem_expor_a_senha(client):
    resposta = client.post("/registro", json={"nome": "Ana", "email": "ana@teste.com", "senha": "segredo123"})

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["email"] == "ana@teste.com"
    assert "senha" not in corpo
    assert "senha_hash" not in corpo


def test_registro_recusa_email_repetido(client):
    dados = {"nome": "Ana", "email": "ana@teste.com", "senha": "segredo123"}
    client.post("/registro", json=dados)

    assert client.post("/registro", json=dados).status_code == 400


def test_senha_e_guardada_com_hash(client, db):
    import models

    client.post("/registro", json={"nome": "Ana", "email": "ana@teste.com", "senha": "segredo123"})

    usuario = db.query(models.Usuario).filter_by(email="ana@teste.com").first()
    assert usuario.senha_hash != "segredo123"
    assert usuario.senha_hash.startswith("$2")  # formato do bcrypt


def test_login_correto_devolve_token_que_funciona(client):
    client.post("/registro", json={"nome": "Ana", "email": "ana@teste.com", "senha": "segredo123"})

    login = client.post("/login", json={"email": "ana@teste.com", "senha": "segredo123"})

    assert login.status_code == 200
    token = login.json()["access_token"]
    # O token recém-emitido abre uma rota protegida
    criada = client.post("/categorias", json={"nome": "Chás"}, headers={"Authorization": f"Bearer {token}"})
    assert criada.status_code == 200


@pytest.mark.parametrize("email,senha", [
    ("ana@teste.com", "senha-errada"),
    ("naoexiste@teste.com", "segredo123"),
])
def test_login_recusa_credenciais_invalidas(client, email, senha):
    client.post("/registro", json={"nome": "Ana", "email": "ana@teste.com", "senha": "segredo123"})

    assert client.post("/login", json={"email": email, "senha": senha}).status_code == 401


def test_rota_protegida_recusa_requisicao_sem_token(client):
    resposta = client.post("/categorias", json={"nome": "Chás"})
    # Versões diferentes do FastAPI devolvem 401 ou 403 quando falta o token
    assert resposta.status_code in (401, 403)


def test_rota_protegida_recusa_token_invalido(client):
    resposta = client.post("/categorias", json={"nome": "Chás"}, headers={"Authorization": "Bearer token-falso"})
    assert resposta.status_code == 401


def test_rota_protegida_aceita_token_valido(client, auth_headers):
    resposta = client.post("/categorias", json={"nome": "Chás"}, headers=auth_headers)
    assert resposta.status_code == 200


def test_consultas_sao_publicas(client, catalogo):
    assert client.get("/produtos").status_code == 200
    assert client.get("/categorias").status_code == 200