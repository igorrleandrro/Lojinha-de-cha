import os

# IMPORTANTE: estas variáveis precisam ser definidas ANTES de importar o projeto.
# Assim os testes usam um SQLite em memória e NUNCA encostam no MySQL (local ou Aiven),
# nem chamam a IA de verdade.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "chave-somente-para-testes"
os.environ["LLM_API_KEY"] = "chave-falsa"
os.environ["LLM_BASE_URL"] = "http://localhost:9/falso"
os.environ["LLM_MODEL"] = "modelo-falso"

from decimal import Decimal  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import auth  # noqa: E402
import models  # noqa: E402
from database import Base, SessionLocal, engine  # noqa: E402
from main import app, limitador_chat  # noqa: E402


@pytest.fixture(autouse=True)
def banco_limpo():
    """Antes de cada teste: tabelas vazias e limitador zerado (testes independentes)."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    limitador_chat._historico.clear()
    yield


@pytest.fixture
def db():
    sessao = SessionLocal()
    try:
        yield sessao
    finally:
        sessao.close()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Cabeçalho com um token JWT válido, sem precisar passar pelo /login."""
    token = auth.criar_token({"sub": "teste@teste.com"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def catalogo():
    """Cria um catálogo pequeno e devolve os ids, para os testes consultarem."""
    sessao = SessionLocal()
    try:
        verdes = models.Categoria(nome="Chás verdes")
        ervas = models.Categoria(nome="Ervas e infusões")
        sessao.add_all([verdes, ervas])
        sessao.flush()

        sencha = models.Produto(nome="Chá Verde Sencha", descricao="Folhas inteiras, sabor fresco",
                                preco=Decimal("24.90"), quantidade_estoque=40, categoria_id=verdes.id)
        matcha = models.Produto(nome="Matcha Cerimonial", descricao="Pó fino de chá verde japonês",
                                preco=Decimal("89.90"), quantidade_estoque=12, categoria_id=verdes.id)
        jasmim = models.Produto(nome="Chá Verde com Jasmim", descricao="Aromatizado com flores de jasmim",
                                preco=Decimal("27.50"), quantidade_estoque=0, categoria_id=verdes.id)
        camomila = models.Produto(nome="Camomila", descricao="Flores secas, sem cafeína",
                                  preco=Decimal("15.90"), quantidade_estoque=50, categoria_id=ervas.id)
        sessao.add_all([sencha, matcha, jasmim, camomila])
        sessao.commit()

        return {
            "sencha": sencha.id,
            "matcha": matcha.id,
            "jasmim": jasmim.id,
            "camomila": camomila.id,
        }
    finally:
        sessao.close()