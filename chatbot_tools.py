import json

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

import models

# Teto de resultados por consulta: evita respostas enormes (e gasto de tokens)
LIMITE_MAXIMO = 20


# ---------- FUNÇÕES QUE CONSULTAM O BANCO ----------

def buscar_produtos(
    db: Session,
    busca: str | None = None,
    categoria: str | None = None,
    apenas_em_estoque: bool = False,
    limite: int = 10,
) -> list[dict]:
    limite = max(1, min(int(limite), LIMITE_MAXIMO))

    consulta = db.query(models.Produto).outerjoin(models.Categoria)

    if busca:
        # Cada palavra digitada precisa aparecer no nome, na descrição ou na categoria
        for palavra in busca.lower().split():
            consulta = consulta.filter(
                or_(
                    func.lower(models.Produto.nome).contains(palavra, autoescape=True),
                    func.lower(models.Produto.descricao).contains(palavra, autoescape=True),
                    func.lower(models.Categoria.nome).contains(palavra, autoescape=True),
                )
            )
    if categoria:
        consulta = consulta.filter(
            func.lower(models.Categoria.nome).contains(categoria.lower(), autoescape=True)
        )
    if apenas_em_estoque:
        consulta = consulta.filter(models.Produto.quantidade_estoque > 0)

    produtos = consulta.order_by(models.Produto.nome).limit(limite).all()

    return [
        {
            "id": p.id,
            "nome": p.nome,
            "descricao": p.descricao,
            "preco": float(p.preco),  # DECIMAL não vira JSON; converte para float
            "quantidade_estoque": p.quantidade_estoque,
            "categoria": p.categoria.nome if p.categoria else None,
        }
        for p in produtos
    ]


def listar_categorias(db: Session) -> list[dict]:
    categorias = db.query(models.Categoria).order_by(models.Categoria.nome).all()
    return [{"id": c.id, "nome": c.nome} for c in categorias]


# ---------- DESCRIÇÃO DAS FERRAMENTAS (o que o modelo "enxerga") ----------

FERRAMENTAS = [
    {
        "type": "function",
        "function": {
            "name": "buscar_produtos",
            "description": (
                "Busca produtos da loja de chás. Retorna nome, descrição, preço em reais, "
                "quantidade em estoque e categoria. Use para perguntas sobre preço, "
                "disponibilidade ou para encontrar produtos. Sem filtros, lista todos. "
                "Se nada for encontrado, a lista vem vazia."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "busca": {
                        "type": "string",
                        "description": (
                            "Palavras-chave procuradas no nome, na descrição e na categoria, "
                            "ex.: 'chá verde', 'camomila', 'sem cafeína'."
                        ),
                    },
                    "categoria": {
                        "type": "string",
                        "description": "Parte do nome da categoria, ex.: 'ervas'.",
                    },
                    "apenas_em_estoque": {
                        "type": "boolean",
                        "description": "Se true, retorna só produtos com estoque maior que zero.",
                    },
                    "limite": {
                        "type": "integer",
                        "description": f"Máximo de resultados (1 a {LIMITE_MAXIMO}). Padrão 10.",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "listar_categorias",
            "description": "Lista todas as categorias de produtos disponíveis na loja.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


# ---------- EXECUTOR ----------

# Lista de funções permitidas: o modelo só consegue chamar o que está aqui
FUNCOES = {
    "buscar_produtos": buscar_produtos,
    "listar_categorias": listar_categorias,
}


def executar_ferramenta(db: Session, nome: str, argumentos_json: str) -> str:
    """Executa a ferramenta pedida pelo modelo e devolve o resultado como texto JSON."""
    funcao = FUNCOES.get(nome)
    if funcao is None:
        return json.dumps({"erro": f"Ferramenta '{nome}' não existe."}, ensure_ascii=False)

    try:
        argumentos = json.loads(argumentos_json) if argumentos_json else {}
        resultado = funcao(db, **argumentos)
    except (TypeError, ValueError) as erro:
        return json.dumps({"erro": f"Argumentos inválidos: {erro}"}, ensure_ascii=False)

    return json.dumps(resultado, ensure_ascii=False)