import { Alert, Linking, Platform } from 'react-native';
import * as Notifications from 'expo-notifications';
import AsyncStorage from '@react-native-async-storage/async-storage';

const CHAVE = 'petcare:notificacoes';

export type ConfigNotificacao = { ativas: boolean; antecedenciaDias: number };
const PADRAO: ConfigNotificacao = { ativas: true, antecedenciaDias: 1 };

try {
  Notifications.setNotificationHandler({
    handleNotification: async () =>
      ({
        shouldShowAlert: true,
        shouldShowBanner: true,
        shouldShowList: true,
        shouldPlaySound: false,
        shouldSetBadge: false,
      }) as any,
  });
} catch {
  // ambiente sem suporte (ex.: web) — ignora
}

export async function lerConfig(): Promise<ConfigNotificacao> {
  try {
    const raw = await AsyncStorage.getItem(CHAVE);
    return raw ? { ...PADRAO, ...JSON.parse(raw) } : PADRAO;
  } catch {
    return PADRAO;
  }
}

export async function salvarConfig(c: ConfigNotificacao) {
  try {
    await AsyncStorage.setItem(CHAVE, JSON.stringify(c));
  } catch {}
}

export async function pedirPermissao(): Promise<boolean> {
  try {
    if (Platform.OS === 'web') return false;
    if (Platform.OS === 'android') {
      // o canal precisa existir ANTES de pedir a permissão (Android 13+)
      await Notifications.setNotificationChannelAsync('default', {
        name: 'Lembretes PetCare',
        importance: Notifications.AndroidImportance.HIGH,
      });
    }
    const atual = await Notifications.getPermissionsAsync();
    if (atual.granted) return true;
    if (atual.canAskAgain === false) return false; // já negou e marcou "não perguntar de novo": só nas configurações
    const pedido = await Notifications.requestPermissionsAsync();
    return pedido.granted;
  } catch (e) {
    console.warn('[notificações] falha ao pedir permissão:', e);
    return false;
  }
}

/* Explica o que fazer quando o Android/iOS bloqueou as notificações e leva o tutor direto às configurações do app. */
export function avisarPermissaoNegada(aoFechar?: () => void) {
  Alert.alert(
    'Notificações desativadas',
    'Para receber os lembretes, ative as notificações do PetCare nas configurações do aparelho.' +
      (Platform.OS === 'android' ? '\n\nEm alguns celulares (Xiaomi, Samsung...) também é preciso permitir que o app rode em segundo plano / sem economia de bateria.' : ''),
    [
      { text: 'Abrir configurações', onPress: () => { Linking.openSettings(); aoFechar?.(); } },
      { text: 'Agora não', style: 'cancel', onPress: () => aoFechar?.() },
    ]
  );
}

function gatilho(date: Date): any {
  const tipo = (Notifications as any).SchedulableTriggerInputTypes;
  return tipo ? { type: tipo.DATE, date } : date;
}

/* Notificação imediata (em ~2s) só para testar. */
export async function notificacaoTeste() {
  const ok = await pedirPermissao();
  if (!ok) return false;
  await Notifications.scheduleNotificationAsync({
    content: { title: 'PetCare', body: 'Tudo certo! Os lembretes estão funcionando.' },
    trigger: gatilho(new Date(Date.now() + 2000)),
  });
  return true;
}

/* Quando o aviso deve tocar: às 9h, "antecedenciaDias" antes da data. Se esse horário já passou, avisa em 1 minuto. */
export function calcularDisparo(quando: Date, antecedenciaDias: number): Date {
  const d = new Date(quando);
  d.setDate(d.getDate() - antecedenciaDias);
  d.setHours(9, 0, 0, 0);
  if (d.getTime() <= Date.now()) d.setTime(Date.now() + 60 * 1000);
  return d;
}

export type ResultadoLembrete = {
  agendado: boolean;
  motivo?: 'desativado' | 'sem-permissao' | 'passado' | 'erro';
  disparo: Date;
};

/* Agenda o lembrete de um evento neste aparelho e diz se deu certo (ou por que não deu). */
export async function agendarLembrete(ev: { id: number; titulo: string; petNome?: string; quando: Date }): Promise<ResultadoLembrete> {
  const cfg = await lerConfig();
  const disparo = calcularDisparo(ev.quando, cfg.antecedenciaDias);

  const hoje = new Date();
  hoje.setHours(0, 0, 0, 0);
  if (ev.quando.getTime() < hoje.getTime()) return { agendado: false, motivo: 'passado', disparo };
  if (!cfg.ativas) return { agendado: false, motivo: 'desativado', disparo };
  if (!(await pedirPermissao())) return { agendado: false, motivo: 'sem-permissao', disparo };

  const identifier = `evento-${ev.id}`;
  try {
    try {
      await Notifications.cancelScheduledNotificationAsync(identifier);
    } catch {}
    await Notifications.scheduleNotificationAsync({
      identifier,
      content: {
        title: `Lembrete: ${ev.titulo}`,
        body: `${ev.petNome ? ev.petNome + ' — ' : ''}${ev.quando.toLocaleDateString('pt-BR')}`,
      },
      trigger: gatilho(disparo),
    });
    return { agendado: true, disparo };
  } catch (e) {
    console.warn('[notificações] falha ao agendar:', e);
    return { agendado: false, motivo: 'erro', disparo };
  }
}

export async function cancelarLembrete(eventoId: number) {
  try {
    await Notifications.cancelScheduledNotificationAsync(`evento-${eventoId}`);
  } catch {}
}

export async function cancelarTodos() {
  try {
    await Notifications.cancelAllScheduledNotificationsAsync();
  } catch {}
}

/* "Lida" (Notificacao.marcarComoLida do diagrama) guardado localmente */
const CHAVE_LIDAS = 'petcare:lidas';
export async function lerLidas(): Promise<string[]> {
  try {
    const raw = await AsyncStorage.getItem(CHAVE_LIDAS);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}
export async function marcarLida(id: string) {
  const l = await lerLidas();
  if (!l.includes(id)) await AsyncStorage.setItem(CHAVE_LIDAS, JSON.stringify([...l, id]));
}
