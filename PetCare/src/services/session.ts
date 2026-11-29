import AsyncStorage from '@react-native-async-storage/async-storage';

// Sessão do tutor logado. O token fica em memória (para o api.ts ler rápido)
// e também no armazenamento do aparelho, para o login continuar ao reabrir o app.
type Listener = () => void;
type Usuario = { id?: number; nome: string; email: string; foto?: string | null } | null;

const CHAVE = 'petcare:sessao';

let token: string | null = null;
let usuario: Usuario = null;
let restaurando = false;
let onUnauthorized: (() => void) | null = null;
const listeners = new Set<Listener>();

function notificar() {
  listeners.forEach((l) => l());
}

function salvar() {
  if (!token) return;
  AsyncStorage.setItem(CHAVE, JSON.stringify({ token, usuario })).catch(() => {});
}

export const session = {
  getToken: () => token,
  getUsuario: () => usuario,

  setToken(t: string | null) {
    token = t;
    if (t) salvar();
    notificar();
  },

  setUsuario(u: Usuario) {
    usuario = u;
    salvar();
    notificar();
  },

  /** Sai da conta: limpa a memória e o armazenamento do aparelho. */
  clear() {
    token = null;
    usuario = null;
    AsyncStorage.removeItem(CHAVE).catch(() => {});
    notificar();
  },

  /** Lê a sessão salva no aparelho. Retorna true se havia um token guardado. */
  async restaurar(): Promise<boolean> {
    try {
      const raw = await AsyncStorage.getItem(CHAVE);
      if (!raw) return false;
      const salvo = JSON.parse(raw);
      if (!salvo?.token) return false;
      token = salvo.token;
      usuario = salvo.usuario ?? null;
      notificar();
      return true;
    } catch {
      return false;
    }
  },

  /** Enquanto true, um 401 não dispara o aviso de "sessão expirada" (usado na verificação ao abrir o app). */
  setRestaurando(v: boolean) {
    restaurando = v;
  },
  isRestaurando: () => restaurando,

  subscribe(l: Listener) {
    listeners.add(l);
    return () => {
      listeners.delete(l);
    };
  },
  setUnauthorizedHandler(fn: (() => void) | null) {
    onUnauthorized = fn;
  },
  notifyUnauthorized() {
    onUnauthorized?.();
  },
};