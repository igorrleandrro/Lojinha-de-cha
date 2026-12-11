import os
from decimal import Decimal

from dotenv import load_dotenv

load_dotenv()

# Trava de segurança: só roda contra o banco local, nunca contra a produção
if os.getenv("DB_HOST") not in ("localhost", "127.0.0.1"):
    raise SystemExit("Abortado: DB_HOST não é local. Este script só roda no banco local.")

from database import SessionLocal, engine, Base
import models

# Cria as tabelas que ainda não existem
Base.metadata.create_all(bind=engine)

CATALOGO = {
    "Chás verdes": [
        ("Chá Verde Sencha", "Folhas inteiras, sabor fresco e levemente adocicado", "24.90", 40),
        ("Matcha Cerimonial", "Pó fino de chá verde japonês", "89.90", 12),
        ("Chá Verde com Jasmim", "Chá verde aromatizado com flores de jasmim", "27.50", 0),
    ],
    "Chás pretos": [
        ("Earl Grey", "Chá preto com óleo de bergamota", "22.00", 35),
        ("Assam Tradicional", "Chá preto encorpado, ótimo com leite", "21.50", 18),
    ],
    "Ervas e infusões": [
        ("Camomila", "Flores secas de camomila, sem cafeína", "15.90", 50),
        ("Hortelã", "Folhas de hortelã desidratadas", "12.90", 0),
        ("Erva-doce", "Sementes de erva-doce para infusão", "13.50", 25),
    ],
}

db = SessionLocal()
try:
    for nome_categoria, produtos in CATALOGO.items():
        categoria = db.query(models.Categoria).filter_by(nome=nome_categoria).first()
        if not categoria:
            categoria = models.Categoria(nome=nome_categoria)
            db.add(categoria)
            db.flush()  # gera o id da categoria sem finalizar a transação

        for nome, descricao, preco, estoque in produtos:
            ja_existe = db.query(models.Produto).filter_by(nome=nome).first()
            if not ja_existe:
                db.add(models.Produto(
                    nome=nome,
                    descricao=descricao,
                    preco=Decimal(preco),
                    quantidade_estoque=estoque,
                    categoria_id=categoria.id,
                ))

    db.commit()
    print("Pronto! Categorias:", db.query(models.Categoria).count(),
          "| Produtos:", db.query(models.Produto).count())
finally:
    db.close()