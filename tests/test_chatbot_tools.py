import json

import chatbot_tools


def nomes(produtos):
    return [p["nome"] for p in produtos]


def test_busca_acha_produto_pela_categoria_e_descricao(db, catalogo):
    # "Matcha Cerimonial" não tem "chá verde" no nome, mas tem na descrição e na categoria
    resultado = chatbot_tools.buscar_produtos(db, busca="chá verde")
    assert "Matcha Cerimonial" in nomes(resultado)
    assert "Camomila" not in nomes(resultado)


def test_filtro_apenas_em_estoque_remove_esgotados(db, catalogo):
    resultado = chatbot_tools.buscar_produtos(db, busca="chá verde", apenas_em_estoque=True)
    assert "Chá Verde com Jasmim" not in nomes(resultado)
    assert "Chá Verde Sencha" in nomes(resultado)


def test_filtro_por_categoria(db, catalogo):
    resultado = chatbot_tools.buscar_produtos(db, categoria="ervas")
    assert nomes(resultado) == ["Camomila"]


def test_sem_filtros_lista_todos(db, catalogo):
    assert len(chatbot_tools.buscar_produtos(db)) == 4


def test_preco_volta_como_numero(db, catalogo):
    resultado = chatbot_tools.buscar_produtos(db, busca="camomila")
    assert resultado[0]["preco"] == 15.9
    assert isinstance(resultado[0]["preco"], float)


def test_limite_e_respeitado(db, catalogo):
    assert len(chatbot_tools.buscar_produtos(db, limite=2)) == 2


def test_limite_invalido_e_corrigido(db, catalogo):
    # limite 0 ou negativo vira 1; acima do teto vira o teto
    assert len(chatbot_tools.buscar_produtos(db, limite=0)) == 1
    assert len(chatbot_tools.buscar_produtos(db, limite=-5)) == 1
    assert len(chatbot_tools.buscar_produtos(db, limite=9999)) == 4


def test_porcentagem_nao_funciona_como_curinga(db, catalogo):
    # Se o "%" virasse curinga do LIKE, esta busca traria todos os produtos
    assert chatbot_tools.buscar_produtos(db, busca="%") == []


def test_listar_categorias_em_ordem_alfabetica(db, catalogo):
    categorias = chatbot_tools.listar_categorias(db)
    assert [c["nome"] for c in categorias] == ["Chás verdes", "Ervas e infusões"]


def test_executor_devolve_json_valido(db, catalogo):
    saida = chatbot_tools.executar_ferramenta(db, "buscar_produtos", '{"busca": "matcha"}')
    dados = json.loads(saida)
    assert dados[0]["nome"] == "Matcha Cerimonial"


def test_executor_recusa_ferramenta_inexistente(db):
    saida = json.loads(chatbot_tools.executar_ferramenta(db, "apagar_tudo", "{}"))
    assert "erro" in saida


def test_executor_recusa_argumento_desconhecido(db):
    saida = json.loads(chatbot_tools.executar_ferramenta(db, "buscar_produtos", '{"sql": "DROP TABLE produtos"}'))
    assert "erro" in saida


def test_executor_recusa_argumento_com_tipo_errado(db):
    saida = json.loads(chatbot_tools.executar_ferramenta(db, "buscar_produtos", '{"limite": "abc"}'))
    assert "erro" in saida


def test_executor_aceita_argumentos_vazios(db, catalogo):
    saida = json.loads(chatbot_tools.executar_ferramenta(db, "buscar_produtos", ""))
    assert len(saida) == 4