"""Base de dados (SQLAlchemy): SQLite nos testes, PostgreSQL na UE em produção (spec 9, 12)."""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, LargeBinary, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


def agora() -> datetime:
    return datetime.now(timezone.utc)


class AtletaDB(Base):
    __tablename__ = "atletas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    perfil: Mapped[dict] = mapped_column(JSON)
    criado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class ContaDB(Base):
    """Conta de utilizador (D-078). A palavra-passe só existe como resumo scrypt com sal; o email não sai do servidor."""
    __tablename__ = "contas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(200))
    atleta_id: Mapped[int | None] = mapped_column(ForeignKey("atletas.id", ondelete="SET NULL"), nullable=True, unique=True)
    criada: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class ConviteDB(Base):
    """Convite do treinador para um atleta criar a conta ligada ao perfil que já existe (D-091). Uso único."""
    __tablename__ = "convites"
    codigo_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), index=True)
    expira: Mapped[date] = mapped_column(Date)


class CodigoGratisDB(Base):
    """Código de acesso grátis criado pelo treinador (D-123). Procura-se pelo resumo; o texto fica cifrado para o painel."""
    __tablename__ = "codigos_gratis"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    codigo_cifrado: Mapped[str] = mapped_column(String(300))
    maximo: Mapped[int | None] = mapped_column(Integer, nullable=True)
    valido_ate: Mapped[date | None] = mapped_column(Date, nullable=True)
    anulado: Mapped[bool] = mapped_column(Boolean, default=False)
    criado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class IsencaoDB(Base):
    """Conta que usou um código grátis (D-123). Retirada: volta a ter os dias grátis a contar dessa data e depois paga."""
    __tablename__ = "isencoes"
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id", ondelete="CASCADE"), primary_key=True)
    codigo_id: Mapped[int | None] = mapped_column(ForeignKey("codigos_gratis.id", ondelete="SET NULL"), nullable=True, index=True)
    desde: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    retirada: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SessaoDB(Base):
    """Sessão aberta ao entrar. Guarda-se só o resumo SHA-256 do código, nunca o código."""
    __tablename__ = "sessoes"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id", ondelete="CASCADE"), index=True)
    expira: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class RecuperacaoDB(Base):
    """Pedido de nova palavra-passe por email: código de uso único, guardado só como resumo."""
    __tablename__ = "recuperacoes"
    codigo_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id", ondelete="CASCADE"), index=True)
    expira: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ConsentimentoDB(Base):
    """Consentimento explícito e separado para dados de saúde (spec 9)."""
    __tablename__ = "consentimentos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"))
    tipo: Mapped[str] = mapped_column(String(40))
    versao_texto: Mapped[str] = mapped_column(String(20))
    quando: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class AtividadeDB(Base):
    __tablename__ = "atividades"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), index=True)
    inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    data: Mapped[date] = mapped_column(Date, index=True)
    duracao_s: Mapped[int] = mapped_column(Integer)
    origem: Mapped[str] = mapped_column(String(20))
    carga: Mapped[float | None] = mapped_column(Float, nullable=True)
    resumo: Mapped[dict] = mapped_column(JSON)
    # FIT original, nunca alterado. `deferred`: só é lido quando se pede (as listas de voltas não o carregam;
    # carregar todos os FIT em cada pedido esgotou a memória do servidor, D-094)
    ficheiro: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True, deferred=True)
    id_externo: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)  # ex.: id no Intervals.icu
    principal: Mapped[bool] = mapped_column(default=True)                        # deduplicação (D-030)


class OutraAtividadeDB(Base):
    """Corrida e ginásio vindos do Intervals (D-119): só tipo, duração e a carga do Intervals, para a Fadiga."""
    __tablename__ = "outras_atividades"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), index=True)
    id_externo: Mapped[str] = mapped_column(String(40), index=True)
    data: Mapped[date] = mapped_column(Date, index=True)
    tipo: Mapped[str] = mapped_column(String(40))
    duracao_s: Mapped[int] = mapped_column(Integer)
    carga: Mapped[float] = mapped_column(Float)


class LigacaoIntervalsDB(Base):
    """Atleta da Wattwise ↔ atleta no Intervals.icu (D-074). A chave é a do treinador, não fica aqui."""
    __tablename__ = "ligacoes_intervals"
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), primary_key=True)
    atleta_intervals: Mapped[str] = mapped_column(String(20))
    ligado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ultima_sincronizacao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # forma de partida (D-075): Condição e Fadiga do Intervals na véspera do primeiro dia importado
    forma_dia: Mapped[date | None] = mapped_column(Date, nullable=True)
    forma_condicao: Mapped[float | None] = mapped_column(Float, nullable=True)
    forma_fadiga: Mapped[float | None] = mapped_column(Float, nullable=True)


class TokenIntervalsDB(Base):
    """Token OAuth do próprio atleta no Intervals.icu (D-080), guardado cifrado (Fernet, chave WATTWISE_CHAVE_CIFRA)."""
    __tablename__ = "tokens_intervals"
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), primary_key=True)
    token_cifrado: Mapped[str] = mapped_column(String(500))
    ambitos: Mapped[str] = mapped_column(String(200))


class SubscricaoPushDB(Base):
    """Um telemóvel/navegador que recebe a notificação de manhã (D-110). O endpoint é do serviço de notificações."""
    __tablename__ = "subscricoes_push"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), index=True)
    endpoint: Mapped[str] = mapped_column(String(2048), unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    criada: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class ChaveServidorDB(Base):
    """Chaves geradas pelo servidor (ex.: VAPID das notificações, D-110), guardadas cifradas com WATTWISE_CHAVE_CIFRA."""
    __tablename__ = "chaves_servidor"
    nome: Mapped[str] = mapped_column(String(50), primary_key=True)
    valor_cifrado: Mapped[str] = mapped_column(String(1000))


class BemEstarDB(Base):
    __tablename__ = "bem_estar"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), index=True)
    data: Mapped[date] = mapped_column(Date, index=True)
    dados: Mapped[dict] = mapped_column(JSON)       # sono, VFC, FC repouso, questionário


class SubscricaoDB(Base):
    """Estado da subscrição Stripe de uma conta, atualizado pelos avisos (webhooks) do Stripe (D-085)."""
    __tablename__ = "subscricoes"
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id", ondelete="CASCADE"), primary_key=True)
    cliente: Mapped[str] = mapped_column(String(100))
    subscricao: Mapped[str | None] = mapped_column(String(100), nullable=True)
    estado: Mapped[str] = mapped_column(String(30))
    fim_periodo: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    renova: Mapped[bool] = mapped_column(Boolean, default=True)
    atualizada: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class TrocaDB(Base):
    """O atleta trocou o treino proposto de um dia por outro da galeria (D-081)."""
    __tablename__ = "trocas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), index=True)
    data: Mapped[date] = mapped_column(Date, index=True)
    treino_id: Mapped[str] = mapped_column(String(60))
    quando: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class SessaoAvaliadaDB(Base):
    """Sessão de qualidade classificada (fácil, bem, duro, falhou) para ajustar a dificuldade (D-103)."""
    __tablename__ = "sessoes_avaliadas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), index=True)
    data: Mapped[date] = mapped_column(Date, index=True)
    tipo: Mapped[str] = mapped_column(String(20))
    resultado: Mapped[str] = mapped_column(String(10))
    no_alvo: Mapped[int] = mapped_column(Integer)
    intervalos: Mapped[int] = mapped_column(Integer)
    rpe: Mapped[int | None] = mapped_column(Integer, nullable=True)


class DecisaoDB(Base):
    """Registo de auditoria de todas as decisões do motor (spec 7.1, 7.6)."""
    __tablename__ = "decisoes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    atleta_id: Mapped[int] = mapped_column(ForeignKey("atletas.id", ondelete="CASCADE"), index=True)
    data: Mapped[date] = mapped_column(Date, index=True)
    registo: Mapped[dict] = mapped_column(JSON)
    escolha: Mapped[str | None] = mapped_column(String(10), nullable=True)   # indoor / outdoor (D-059)
    quando: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


def normalizar_url(url: str) -> str:
    """Os serviços de alojamento dão "postgres://…"; o SQLAlchemy com psycopg 3 quer "postgresql+psycopg://…"."""
    for prefixo in ("postgres://", "postgresql://"):
        if url.startswith(prefixo):
            return "postgresql+psycopg://" + url[len(prefixo):]
    return url


def criar_sessoes(url: str = "sqlite:///:memory:"):  # type: ignore[no-untyped-def]
    url = normalizar_url(url)
    kw = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {}
    if url == "sqlite:///:memory:":
        from sqlalchemy.pool import StaticPool
        kw["poolclass"] = StaticPool
    motor = create_engine(url, **kw)
    if url.startswith("sqlite"):
        from sqlalchemy import event

        @event.listens_for(motor, "connect")
        def _fk(dbapi, _):  # type: ignore[no-untyped-def]
            dbapi.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(motor)
    return sessionmaker(motor, expire_on_commit=False)
