import { useCallback, useState } from 'react';
import { useFocusEffect } from 'expo-router';
import { api } from './api';
import { session } from './session';
import type { Evento, Pet } from './types';

// Cache em memória: as telas abrem na hora com os últimos dados e atualizam em segundo plano.
let cache: { token: string | null; pets: Pet[]; eventos: Evento[] } | null = null;

/* Carrega os pets e TODOS os eventos do tutor (2 chamadas em paralelo). Recarrega toda vez que a tela ganha foco. */
export function useDados() {
  const inicial = cache && cache.token === session.getToken() ? cache : null;

  const [pets, setPets] = useState<Pet[]>(inicial?.pets ?? []);
  const [eventos, setEventos] = useState<Evento[]>(inicial?.eventos ?? []);
  const [loading, setLoading] = useState(!inicial);
  const [refreshing, setRefreshing] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  const recarregar = useCallback(async () => {
    setErro(null);
    try {
      const [listaPets, listaEventos]: [Pet[], Evento[]] = await Promise.all([api.get('/api/pets'), api.get('/api/eventos?limite=1000')]);
      const nomes = new Map((listaPets || []).map((p) => [p.id, p.nome]));
      const todos = (listaEventos || []).map((e) => ({ ...e, petNome: e.pet_nome ?? nomes.get(e.pet_id) ?? '' }));
      cache = { token: session.getToken(), pets: listaPets || [], eventos: todos };
      setPets(listaPets || []);
      setEventos(todos);
    } catch (e: any) {
      setErro(e.message || 'Falha ao carregar os dados.');
    } finally {
      setLoading(false);
    }
  }, []);

  /* Usado pelo gesto de puxar a lista para atualizar. */
  const atualizar = useCallback(async () => {
    setRefreshing(true);
    await recarregar();
    setRefreshing(false);
  }, [recarregar]);

  useFocusEffect(
    useCallback(() => {
      recarregar();
    }, [recarregar])
  );

  return { pets, eventos, loading, refreshing, erro, recarregar, atualizar };
}
