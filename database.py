import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import StaticPool

# Carrega as variáveis do arquivo .env
load_dotenv()

# Se DATABASE_URL existir (usado nos testes), ela manda; senão monta a URL do MySQL
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_HOST = os.getenv("DB_HOST")
    DB_PORT = os.getenv("DB_PORT")
    DB_NAME = os.getenv("DB_NAME")

    # Monta a "URL" de conexão com o MySQL
    DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Cria a conexão (engine) com o banco
if DATABASE_URL.startswith("sqlite"):
    # SQLite em memória (testes): uma única conexão compartilhada entre as threads
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    # pool_pre_ping testa a conexão antes de usar: evita erro quando o MySQL
    # (ex.: Aiven) derruba conexões ociosas
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# Cria as "sessões" - cada requisição da API vai usar uma sessão pra falar com o banco
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base que os "modelos" (tabelas em Python) vão herdar
Base = declarative_base()

# Função que a API vai usar para abrir e fechar conexões automaticamente
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()