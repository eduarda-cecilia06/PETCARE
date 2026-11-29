"""Valores válidos (enums do diagrama de classes) e normalização de textos vindos do app."""
import unicodedata

TIPOS_EVENTO = ("VACINA", "CONSULTA", "VERMIFUGO", "MEDICAMENTO", "EXAME", "CIRURGIA")
ESPECIES_PET = ("CACHORRO", "GATO", "PASSARO", "PEIXE", "ROEDOR", "REPTIL", "OUTRO")

_SINONIMOS_ESPECIE = {
    "CAO": "CACHORRO",
    "DOG": "CACHORRO",
    "CACHORRO": "CACHORRO",
    "PASSARINHO": "PASSARO",
    "AVE": "PASSARO",
    "COELHO": "ROEDOR",
    "HAMSTER": "ROEDOR",
}


def _chave(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode()
    return sem_acento.upper().strip()


def normalizar_tipo(valor: str) -> str:
    """'Vacina', 'vermífugo' -> 'VACINA', 'VERMIFUGO'. Levanta ValueError se não existir."""
    x = _chave(valor)
    if x not in TIPOS_EVENTO:
        raise ValueError("Tipo de evento inválido. Use: " + ", ".join(TIPOS_EVENTO))
    return x


def normalizar_especie(valor: str) -> str:
    """'Cão' -> 'CACHORRO', 'Passarinho' -> 'PASSARO'. O que não for reconhecido vira 'OUTRO'."""
    x = _chave(valor)
    if x in ESPECIES_PET:
        return x
    return _SINONIMOS_ESPECIE.get(x, "OUTRO")
