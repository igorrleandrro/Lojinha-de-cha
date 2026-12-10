import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

chave = os.getenv("LLM_API_KEY")
url = os.getenv("LLM_BASE_URL")
modelo = os.getenv("LLM_MODEL")

# Confere o que foi lido do .env (sem mostrar a chave inteira)
print("Modelo:", repr(modelo))
print("URL:", repr(url))
print("Chave lida:", bool(chave), "| tamanho:", len(chave) if chave else 0)
print("Chave começa com:", chave[:4] if chave else None)
print("-" * 40)

client = OpenAI(api_key=chave, base_url=url)

try:
    resposta = client.chat.completions.create(
        model=modelo,
        messages=[{"role": "user", "content": "Responda em uma frase: o que é chá verde?"}],
    )
    print(resposta.choices[0].message.content)
except Exception as erro:
    print("Falhou:", erro)
    corpo = getattr(erro, "body", None)
    print("Detalhe:", corpo)