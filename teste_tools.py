from database import SessionLocal
import chatbot_tools

db = SessionLocal()
try:
    print("CATEGORIAS:")
    print(chatbot_tools.executar_ferramenta(db, "listar_categorias", "{}"))

    print("\nPRODUTOS (todos):")
    print(chatbot_tools.executar_ferramenta(db, "buscar_produtos", "{}"))

    print("\nPRODUTOS (nome contendo 'chá', só em estoque):")
    print(chatbot_tools.executar_ferramenta(
        db, "buscar_produtos", '{"nome": "chá", "apenas_em_estoque": true}'
    ))

    print("\nFERRAMENTA INEXISTENTE:")
    print(chatbot_tools.executar_ferramenta(db, "apagar_tudo", "{}"))
finally:
    db.close()