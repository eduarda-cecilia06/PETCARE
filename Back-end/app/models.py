from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import expression, func

from .database import Base


class Usuario(Base):
    """Tutor."""
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    papel = Column(String(20), nullable=False, server_default="TUTOR")  # RBAC: TUTOR | ADMIN
    data_cadastro = Column(DateTime, server_default=func.now())

    pets = relationship("Pet", back_populates="tutor", cascade="all, delete-orphan")
    notificacoes = relationship("Notificacao", back_populates="usuario", cascade="all, delete-orphan")
    relatorios = relationship("Relatorio", back_populates="usuario", cascade="all, delete-orphan")
    codigos_recuperacao = relationship("CodigoRecuperacao", back_populates="usuario", cascade="all, delete-orphan")


class Pet(Base):
    __tablename__ = "pets"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    nome = Column(String(50), nullable=False)
    especie = Column(String(30), nullable=False)
    raca = Column(String(50))
    data_nascimento = Column(Date)
    genero = Column(String(20))
    peso = Column(Numeric(5, 2))
    foto = Column(Text)
    data_cadastro = Column(DateTime, server_default=func.now())

    tutor = relationship("Usuario", back_populates="pets")
    eventos = relationship("Evento", back_populates="pet", cascade="all, delete-orphan")
    fotos = relationship("FotoPet", back_populates="pet", cascade="all, delete-orphan")
    relatorios = relationship("Relatorio", back_populates="pet", cascade="all, delete-orphan")


class Evento(Base):
    __tablename__ = "eventos"

    id = Column(Integer, primary_key=True, index=True)
    pet_id = Column(Integer, ForeignKey("pets.id", ondelete="CASCADE"), nullable=False, index=True)
    tipo = Column(String(30), nullable=False)
    nome = Column(String(100), nullable=False)
    data = Column(DateTime, nullable=False)
    descricao = Column(Text)
    custo = Column(Numeric(10, 2))
    proxima_dose = Column(DateTime)
    notificacao_ativa = Column(Boolean, nullable=False, server_default=expression.false())
    anexo_url = Column(Text)
    data_criacao = Column(DateTime, server_default=func.now())

    pet = relationship("Pet", back_populates="eventos")
    notificacoes = relationship("Notificacao", back_populates="evento", cascade="all, delete-orphan")

    @property
    def pet_nome(self):
        return self.pet.nome if self.pet else None


class FotoPet(Base):
    """UC9/UC10 — galeria de fotos do pet."""
    __tablename__ = "fotos_pet"

    id = Column(Integer, primary_key=True, index=True)
    pet_id = Column(Integer, ForeignKey("pets.id", ondelete="CASCADE"), nullable=False, index=True)
    url_imagem = Column(Text, nullable=False)
    descricao = Column(String(255))
    data_upload = Column(DateTime, server_default=func.now())

    pet = relationship("Pet", back_populates="fotos")


class Notificacao(Base):
    """UC15 — lembretes vinculados a um evento."""
    __tablename__ = "notificacoes"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.id", ondelete="CASCADE"), index=True)
    mensagem = Column(String(255), nullable=False)
    data_agendada = Column(DateTime, nullable=False)  # UTC
    lida = Column(Boolean, nullable=False, server_default=expression.false())

    usuario = relationship("Usuario", back_populates="notificacoes")
    evento = relationship("Evento", back_populates="notificacoes")


class Relatorio(Base):
    """UC18/UC19 — registro dos relatórios PDF gerados e com quem foram compartilhados."""
    __tablename__ = "relatorios"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    pet_id = Column(Integer, ForeignKey("pets.id", ondelete="CASCADE"), nullable=False, index=True)
    titulo = Column(String(150), nullable=False)
    periodo_inicio = Column(Date)
    periodo_fim = Column(Date)
    arquivo_url = Column(Text)
    compartilhado_com = Column(String(100))
    data_geracao = Column(DateTime, server_default=func.now())

    usuario = relationship("Usuario", back_populates="relatorios")
    pet = relationship("Pet", back_populates="relatorios")


class CodigoRecuperacao(Base):
    """UC5 — código de 6 dígitos (guardado só como hash) para redefinir a senha."""
    __tablename__ = "codigos_recuperacao"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    codigo_hash = Column(String(64), nullable=False)
    expira_em = Column(DateTime, nullable=False)
    tentativas = Column(Integer, nullable=False, server_default="0")
    criado_em = Column(DateTime, server_default=func.now())

    usuario = relationship("Usuario", back_populates="codigos_recuperacao")
