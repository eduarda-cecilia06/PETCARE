import { session } from './session';

/* Aceita "192.168.0.5", "192.168.0.5:8000" ou "https://minha-api.com": completa http:// e a porta 8000 em IP/localhost. */
function normalizarBaseUrl(raw?: string) {
  let url = (raw || '').trim().replace(/\/+$/, '');
  if (!url) return 'http://localhost:8000';
  if (!/^https?:\/\//i.test(url)) url = `http://${url}`;
  if (/^http:\/\/(\d{1,3}(\.\d{1,3}){3}|localhost)$/i.test(url)) url += ':8000';
  return url;
}

export const API_BASE_URL = normalizarBaseUrl(process.env.EXPO_PUBLIC_API_URL);

/* Foto guardada no servidor vem como caminho relativo ("/api/imagens/<id>"): completa com o endereço da API.
   Também aceita data URI / http(s) / file (foto recém-escolhida, ainda não enviada). */
export function urlImagem(u?: string | null): string | null {
  if (!u) return null;
  if (u.startsWith('/')) return `${API_BASE_URL}${u}`;
  if (/^(data:|https?:|file:|content:)/i.test(u)) return u;
  return null;
}

const TIMEOUT_MS = 60000; // o banco (Neon) e hospedagens gratuitas podem demorar para "acordar"

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

/*true quando o endpoint ainda não existe no back-end (404/405) */
export function endpointIndisponivel(e: unknown) {
  return e instanceof ApiError && (e.status === 404 || e.status === 405) && /not found|method not allowed/i.test(e.message);
}

function mensagemDeErro(data: any, status: number) {
  const d = data?.detail ?? data?.message;
  if (typeof d === 'string') return d;
  if (Array.isArray(d)) {
    // erro de validação do FastAPI (422)
    return d.map((x: any) => `${(x.loc || []).slice(1).join('.') || 'campo'}: ${x.msg}`).join('\n');
  }
  if (status === 401) return 'Sessão expirada. Entre novamente.';
  return 'Erro ao comunicar com o servidor.';
}

export async function apiFetch(endpoint: string, options: RequestInit = {}) {
  const { headers, ...rest } = options;
  const token = session.getToken();
  let response: Response;
  const controle = new AbortController();
  const timer = setTimeout(() => controle.abort(), TIMEOUT_MS);

  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...rest,
      signal: controle.signal,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(headers as Record<string, string> | undefined),
      },
    });
  } catch (e: any) {
    if (e?.name === 'AbortError') {
      throw new ApiError('O servidor demorou para responder (ele pode estar iniciando). Tente novamente em alguns segundos.', 0);
    }
    throw new ApiError(
      `Não foi possível conectar ao servidor (${API_BASE_URL}). Confira se a API está rodando, se o celular está na mesma rede Wi-Fi e se EXPO_PUBLIC_API_URL está correta no arquivo .env.`,
      0
    );
  } finally {
    clearTimeout(timer);
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401 && token && !endpoint.includes('/login') && !session.isRestaurando()) {
      session.notifyUnauthorized();
    }
    throw new ApiError(mensagemDeErro(data, response.status), response.status);
  }

  return data;
}

export const api = {
  get: (url: string) => apiFetch(url, { method: 'GET' }),
  post: (url: string, body?: unknown) => apiFetch(url, { method: 'POST', body: JSON.stringify(body ?? {}) }),
  put: (url: string, body?: unknown) => apiFetch(url, { method: 'PUT', body: JSON.stringify(body ?? {}) }),
  patch: (url: string, body?: unknown) => apiFetch(url, { method: 'PATCH', body: JSON.stringify(body ?? {}) }),
  del: (url: string) => apiFetch(url, { method: 'DELETE' }),
};
