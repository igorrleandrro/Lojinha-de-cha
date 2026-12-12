# 🍵 Lojinha de Chá - API de Gestão de Estoque com Chatbot de IA

[![Testes](https://github.com/igorrleandrro/Lojinha-de-cha/actions/workflows/tests.yml/badge.svg)](https://github.com/igorrleandro/Lojinha-de-cha/actions/workflows/tests.yml)

API RESTful para gerenciamento de estoque, pedidos e clientes de uma loja de chás, desenvolvida com FastAPI e MySQL, com um **chatbot de IA** que responde perguntas sobre produtos, preços e disponibilidade. Projeto construído do zero para praticar modelagem de banco de dados, autenticação, regras de negócio, integração segura com IA, testes automatizados e deploy em produção.

- 💬 **Chatbot (experimente):** [lojinha-de-cha.onrender.com/chat-site](https://lojinha-de-cha.onrender.com/chat-site)
- 📖 **Documentação da API (Swagger):** [lojinha-de-cha.onrender.com/docs](https://lojinha-de-cha.onrender.com/docs)

> ⚠️ A API está hospedada no plano gratuito do Render, que "dorme" após período de inatividade. A primeira requisição pode levar de 30 a 60 segundos para responder.

<p align="center">
  <img src="docs/chat.png" alt="Página do chatbot da Lojinha de Chá respondendo sobre o estoque" width="460">
</p>

## 📋 Sobre o projeto

O sistema permite gerenciar o catálogo de uma loja de chás (chás, xícaras, ingredientes para boba, bules e acessórios), controlar estoque, cadastrar clientes e registrar pedidos, com baixa automática de estoque e verificação de disponibilidade antes de confirmar uma venda. Sobre essa base, um assistente virtual consulta o catálogo em linguagem natural.

### Principais funcionalidades

- **CRUD** de categorias, produtos e clientes
- **Pedidos com regra de negócio real:** verificação de estoque de todos os itens antes de criar o pedido, registro do preço no momento da venda e baixa automática de estoque
- **Autenticação com JWT:** registro e login de usuários, com senhas criptografadas (bcrypt). As rotas que alteram o catálogo, criam pedidos ou acessam dados de clientes exigem token
- **Chatbot de IA** com *tool use* (function calling): responde perguntas como "tem chá verde em estoque?" consultando o banco de dados
- **Página de chat** em HTML, CSS e JavaScript puros, servida pela própria API
- **Testes automatizados** com Pytest, executados a cada push pelo GitHub Actions e sem depender de MySQL, de internet nem de chave de API
- **Documentação interativa** via Swagger UI (`/docs`)

## 🤖 Chatbot

### Como funciona

1. A pessoa envia uma pergunta pela página `/chat-site` (ou direto em `POST /chat`).
2. A API envia a pergunta ao modelo de linguagem (Gemini) junto com a descrição de algumas **ferramentas** de consulta: `buscar_produtos` e `listar_categorias`.
3. O modelo decide qual ferramenta precisa e **pede** a execução.
4. **O código da API executa** a consulta no banco (SQLAlchemy) e devolve o resultado ao modelo.
5. O modelo escreve a resposta final em português, com base nos dados reais do catálogo.

### Decisões de segurança e custo

- **A IA nunca acessa o banco diretamente.** Ela só pede funções que existem em uma lista de permissões; qualquer outro nome é recusado. Não há ferramenta que escreva, apague ou leia dados de clientes.
- **Apenas leitura do catálogo:** o chatbot não faz pedidos. Isso é uma escolha deliberada para a primeira versão.
- **Sem dados pessoais enviados à IA:** apenas informações de produtos, preços e estoque.
- **Validação da entrada:** mensagens vazias ou com mais de 500 caracteres são recusadas antes de qualquer chamada à IA.
- **Limite de uso:** no máximo 10 perguntas por minuto por IP, para proteger a cota gratuita do provedor.
- **Resiliência:** tentativas automáticas em falhas temporárias e erro amigável (HTTP 503) quando a IA está indisponível. Há também um teto de rodadas de ferramentas por pergunta, evitando loops e gasto desnecessário.
- **Frontend seguro contra XSS:** a resposta da IA é inserida na página como texto puro, nunca como HTML.
- **Provedor intercambiável:** modelo, URL e chave ficam em variáveis de ambiente (`LLM_*`). Como o código usa o formato compatível com a API da OpenAI, trocar de provedor é editar o `.env`, sem mexer no código.

## 🛠️ Tecnologias utilizadas

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.14 |
| Framework da API | FastAPI |
| Servidor ASGI | Uvicorn |
| ORM | SQLAlchemy |
| Banco de dados | MySQL |
| Autenticação | JWT (python-jose) + bcrypt (passlib) |
| Validação de dados | Pydantic |
| IA | Google Gemini (via SDK `openai`, endpoint compatível) |
| Interface do chat | HTML, CSS e JavaScript puros |
| Testes | Pytest + HTTPX (SQLite em memória) |
| CI | GitHub Actions |
| Hospedagem da API | Render |
| Hospedagem do banco | Aiven |

## 🗂️ Modelagem do banco de dados

- **Categoria** → agrupa os produtos (ex: Chás, Xícaras e Canecas)
- **Produto** → pertence a uma categoria, tem preço e estoque
- **Cliente** → quem realiza os pedidos
- **Pedido** → associado a um cliente, contém vários itens
- **ItemPedido** → liga produtos a um pedido, guardando quantidade e preço no momento da venda
- **Usuário** → conta de acesso ao sistema (login/senha), separada do Cliente

## 🔑 Endpoints principais

| Método | Rota | Descrição | Autenticação |
|---|---|---|---|
| GET | `/chat-site` | Página do chatbot | Não |
| POST | `/chat` | Envia uma pergunta ao chatbot | Não |
| POST | `/registro` | Cria um novo usuário do sistema | Não |
| POST | `/login` | Autentica e retorna um token JWT | Não |
| GET | `/categorias` | Lista todas as categorias | Não |
| POST | `/categorias` | Cria uma nova categoria | Sim |
| GET | `/produtos` | Lista todos os produtos | Não |
| POST | `/produtos` | Cria um novo produto | Sim |
| PUT | `/produtos/{id}` | Atualiza um produto | Sim |
| DELETE | `/produtos/{id}` | Remove um produto | Sim |
| GET | `/clientes` | Lista todos os clientes | Sim |
| POST | `/clientes` | Cadastra um novo cliente | Sim |
| DELETE | `/clientes/{id}` | Remove um cliente | Sim |
| POST | `/pedidos` | Cria um pedido (com verificação de estoque) | Sim |
| GET | `/pedidos` | Lista todos os pedidos | Não |

A lista completa e testável está disponível na documentação interativa (`/docs`).

<p align="center">
  <img src="docs/swagger.png" alt="Documentação interativa da API (Swagger UI)" width="520">
</p>

### Testando as rotas protegidas no Swagger

1. Em `POST /registro`, crie uma conta (nome, e-mail e senha).
2. Em `POST /login`, entre com o mesmo e-mail e senha e copie o `access_token` da resposta.
3. Clique em **Authorize** (o cadeado no topo da página) e cole **apenas o token**. Ele vale por 60 minutos.

## 📁 Estrutura do projeto

```
.
├── .github/workflows/
│   └── tests.yml        # CI: roda os testes a cada push
├── docs/                # Imagens usadas neste README
├── static/
│   └── index.html       # Página do chat
├── tests/               # Testes automatizados (Pytest)
├── main.py              # Rotas da API
├── models.py            # Tabelas (SQLAlchemy)
├── schemas.py           # Validação de entrada e saída (Pydantic)
├── database.py          # Conexão com o banco
├── auth.py              # Hash de senha e JWT
├── chatbot.py           # Loop de tool use com a IA
├── chatbot_tools.py     # Ferramentas de consulta ao catálogo
├── rate_limit.py        # Limite de requisições por IP
├── seed_dados.py        # Popula a API publicada com dados de exemplo
├── seed_local.py        # Popula o banco local com dados de exemplo
├── pytest.ini
├── requirements.txt
└── requirements-dev.txt
```

## 🚀 Como rodar localmente

### Pré-requisitos

- Python 3.11+
- MySQL rodando localmente (ou acesso a um banco remoto)
- Uma chave de API gratuita do Google Gemini (criada no [Google AI Studio](https://aistudio.google.com/apikey)), apenas para usar o chatbot

### Passo a passo

```bash
# Clone o repositório
git clone https://github.com/igorrleandro/Lojinha-de-cha.git
cd Lojinha-de-cha

# Crie e ative um ambiente virtual
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # Linux/Mac

# Instale as dependências
pip install -r requirements.txt
```

Crie um arquivo `.env` na raiz do projeto (ele **não** deve ser versionado):

```env
DB_USER=seu_usuario
DB_PASSWORD=sua_senha
DB_HOST=localhost
DB_PORT=3306
DB_NAME=estoque_db
SECRET_KEY=uma-chave-secreta-longa-e-aleatoria

LLM_API_KEY=sua_chave_do_gemini
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=um_modelo_flash_do_plano_gratuito
```

Para gerar uma `SECRET_KEY` forte:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Rode a aplicação:

```bash
uvicorn main:app --reload
```

- Chatbot: http://127.0.0.1:8000/chat-site
- Documentação: http://127.0.0.1:8000/docs

## 🧪 Testes

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Os testes usam um **SQLite em memória** e uma **IA simulada**, então não precisam de MySQL, de internet nem de chave de API, e não gastam cota. Eles também rodam automaticamente no **GitHub Actions** a cada push (veja o selo no topo). Eles cobrem:

- **Regras de estoque dos pedidos:** baixa de estoque, preço salvo no momento da venda e cancelamento do pedido inteiro quando um item não tem estoque
- **Autenticação:** registro, login, hash de senha e proteção de rotas, incluindo as de clientes (que guardam dados pessoais)
- **Ferramentas do chatbot:** busca, filtros, limites e recusa de ferramentas ou argumentos inválidos
- **Lógica do chatbot:** uso de ferramentas, teto de rodadas e conversão de erros do provedor de IA
- **Rota `/chat`:** validação da mensagem, limite por minuto e resposta 503 quando a IA está indisponível
- **Página do chat:** servida corretamente e sem inserção de HTML vindo da IA

<p align="center">
  <img src="docs/testes.png" alt="Testes automatizados passando no Pytest" width="700">
</p>

## 📦 Populando dados de exemplo

- `seed_dados.py` cadastra um conjunto de categorias e produtos de exemplo **via API**, útil para popular um ambiente publicado:

  ```bash
  pip install requests
  python seed_dados.py
  ```

- `seed_local.py` popula direto o **banco local** (e se recusa a rodar se o `DB_HOST` não for local, para nunca alterar a produção):

  ```bash
  python seed_local.py
  ```

## ⚠️ Limitações conhecidas

- O chatbot **não tem memória de conversa**: cada pergunta é independente.
- O chatbot **só consulta** o catálogo; não cria pedidos.
- O limite de requisições fica **em memória**: reinicia junto com o servidor e, atrás do proxy do Render, é compartilhado entre os visitantes.
- A busca de produtos é por texto (`LIKE`), sem busca semântica.
- O `/registro` é aberto: qualquer pessoa pode criar uma conta de acesso. As rotas de clientes, pedidos e edição do catálogo exigem login, mas não há controle de quem pode se registrar.
- As tabelas são criadas com `create_all`, sem migrations.

## 🔮 Possíveis melhorias futuras

- Memória de conversa no chatbot
- Pedidos feitos pelo chatbot, com autenticação e confirmação do cliente
- Controle de quem pode se registrar e validações mais rígidas nos dados (preço e quantidade positivos, e-mail validado)
- Cancelamento de pedido com devolução do estoque
- Paginação nos endpoints de listagem
- Migrations com Alembic
- Upload de imagens para os produtos
- Painel administrativo (frontend)
- Relatórios de vendas

## 👤 Autor

Desenvolvido por Igor Leandro como projeto de portfólio.
