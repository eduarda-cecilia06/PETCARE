from datetime import date, datetime, timezone
from typing import Annotated, Optional

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from .config import settings
from .normalizacao import normalizar_especie, normalizar_tipo


# ---------------------------------------------------------------- tipos reutilizáveis
def _strip(v):
    return v.strip() if isinstance(v, str) else v


def _vazio_para_none(v):
    v = _strip(v)
    return None if v == "" else v


def _naive_utc(v: datetime) -> datetime:
    """Datas com fuso (ex.: '...Z' do toISOString do app) viram UTC sem fuso, como no banco."""
    if v.tzinfo is not None:
        v = v.astimezone(timezone.utc).replace(tzinfo=None)
    return v


def _sanitizar_foto(v):
    """Aceita data URI de imagem ou URL http(s). Caminhos locais do celular (file://) são descartados."""
    v = _strip(v)
    if not v:
        return None
    if isinstance(v, str) and (v.startswith("data:image/") or v.startswith(("http://", "https://"))):
        if len(v) > settings.MAX_IMAGEM_CHARS:
            raise ValueError("Imagem muito grande (máximo ~6 MB)")
        return v
    return None


NaiveDT = Annotated[datetime, AfterValidator(_naive_utc)]
EmailLower = Annotated[EmailStr, AfterValidator(lambda v: v.lower())]
Texto = Annotated[str, BeforeValidator(_strip)]
TextoOpcional = Annotated[Optional[str], BeforeValidator(_vazio_para_none)]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Mensagem(BaseModel):
    detail: str
    codigo_dev: Optional[str] = None  # só preenchido com DEV_EXPOSE_RESET_CODE=true


# ===================================================================== Usuário
class UsuarioCreate(BaseModel):
    nome: Texto = Field(min_length=1, max_length=100)
    email: EmailLower
    senha: str = Field(min_length=6, max_length=64)


class UsuarioUpdate(BaseModel):
    nome: Texto = Field(min_length=1, max_length=100)
    email: EmailLower


class UsuarioResponse(ORM):
    id: int
    nome: str
    email: str
    papel: str = "TUTOR"
    data_cadastro: Optional[datetime] = None


class LoginRequest(BaseModel):
    email: EmailLower
    senha: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AlterarSenha(BaseModel):
    senha_atual: str
    nova_senha: str = Field(min_length=6, max_length=64)


class SolicitarRecuperacao(BaseModel):
    email: EmailLower


class RedefinirSenha(BaseModel):
    email: EmailLower
    codigo: str = Field(pattern=r"^\d{6}$")
    nova_senha: str = Field(min_length=6, max_length=64)


# ===================================================================== Pet
class PetCreate(BaseModel):
    nome: Texto = Field(min_length=1, max_length=50)
    especie: str
    raca: TextoOpcional = Field(default=None, max_length=50)
    data_nascimento: Optional[date] = None
    genero: TextoOpcional = Field(default=None, max_length=20)
    peso: Optional[float] = Field(default=None, gt=0, lt=1000)
    foto: Annotated[Optional[str], BeforeValidator(_sanitizar_foto)] = None

    @field_validator("especie", mode="before")
    @classmethod
    def _especie(cls, v):
        if not isinstance(v, str) or not v.strip():
            raise ValueError("Informe a espécie")
        return normalizar_especie(v)

    @field_validator("data_nascimento")
    @classmethod
    def _nasc(cls, v):
        if v and v > date.today():
            raise ValueError("A data de nascimento não pode ser no futuro")
        return v


class PetResponse(ORM):
    id: int
    nome: str
    especie: str
    raca: Optional[str] = None
    data_nascimento: Optional[date] = None
    genero: Optional[str] = None
    peso: Optional[float] = None
    foto: Optional[str] = None


# ===================================================================== Evento
class EventoCreate(BaseModel):
    tipo: str
    nome: Texto = Field(min_length=1, max_length=100)
    data: NaiveDT
    descricao: TextoOpcional = Field(default=None, max_length=2000)
    custo: Optional[float] = Field(default=None, ge=0, lt=100_000_000)
    proxima_dose: Optional[NaiveDT] = None
    notificacao_ativa: bool = False
    anexo_url: TextoOpcional = None

    @field_validator("tipo", mode="before")
    @classmethod
    def _tipo(cls, v):
        if not isinstance(v, str):
            raise ValueError("Informe o tipo do evento")
        return normalizar_tipo(v)

    @model_validator(mode="after")
    def _coerencia(self):
        if self.proxima_dose and self.proxima_dose < self.data:
            raise ValueError("A próxima dose deve ser depois da data do evento")
        if self.notificacao_ativa and not self.proxima_dose:
            raise ValueError("Para ativar o lembrete, informe a data da próxima dose/retorno")
        return self


class EventoResponse(ORM):
    id: int
    pet_id: int
    pet_nome: Optional[str] = None
    tipo: str
    nome: str
    data: datetime
    descricao: Optional[str] = None
    custo: Optional[float] = None
    proxima_dose: Optional[datetime] = None
    notificacao_ativa: bool = False
    anexo_url: Optional[str] = None


# ===================================================================== Fotos
class FotoCreate(BaseModel):
    url_imagem: str
    descricao: TextoOpcional = Field(default=None, max_length=255)

    @field_validator("url_imagem", mode="before")
    @classmethod
    def _img(cls, v):
        r = _sanitizar_foto(v)
        if r is None:
            raise ValueError("Imagem inválida (envie uma imagem em base64 ou uma URL)")
        return r


class FotoUpdate(BaseModel):
    descricao: TextoOpcional = Field(default=None, max_length=255)


class FotoResponse(ORM):
    id: int
    pet_id: int
    url_imagem: str
    descricao: Optional[str] = None
    data_upload: Optional[datetime] = None


# ===================================================================== Notificações
class NotificacaoCreate(BaseModel):
    mensagem: Texto = Field(min_length=1, max_length=255)
    data_agendada: NaiveDT
    evento_id: Optional[int] = None


class NotificacaoResponse(ORM):
    id: int
    mensagem: str
    data_agendada: datetime
    lida: bool
    evento_id: Optional[int] = None


# ===================================================================== Relatórios
class RelatorioCreate(BaseModel):
    titulo: Texto = Field(min_length=1, max_length=150)
    pet_id: int
    periodo_inicio: Optional[date] = None
    periodo_fim: Optional[date] = None
    arquivo_url: TextoOpcional = None

    @model_validator(mode="after")
    def _periodo(self):
        if self.periodo_inicio and self.periodo_fim and self.periodo_fim < self.periodo_inicio:
            raise ValueError("O fim do período deve ser depois do início")
        return self


class RelatorioCompartilhar(BaseModel):
    destinatario: Texto = Field(min_length=1, max_length=100)


class RelatorioResponse(ORM):
    id: int
    pet_id: int
    titulo: str
    periodo_inicio: Optional[date] = None
    periodo_fim: Optional[date] = None
    arquivo_url: Optional[str] = None
    compartilhado_com: Optional[str] = None
    data_geracao: Optional[datetime] = None


# ===================================================================== Administração (RBAC)
class AdminUsuarioResponse(ORM):
    id: int
    nome: str
    email: str
    papel: str
    data_cadastro: Optional[datetime] = None
    total_pets: int = 0


class AlterarPapel(BaseModel):
    papel: str = Field(pattern=r"^(TUTOR|ADMIN)$")
