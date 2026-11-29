import { useCallback, useState } from 'react';
import { useFocusEffect } from 'expo-router';
import { api } from './api';
import { session } from './session';
import type { Evento, Pet } from './types';

// Cache em memória: as telas abrem na hora com os últimos dados e atualizam em segundo plano.
let cache: { token: string | null; pets: Pet[]; eventos: Evento[] } | null = null;

/* Carrega pets + eventos de todos os pets do tutor. Recarrega toda vez que a tela ganha foco. */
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
      const listaPets: Pet[] = (await api.get('/api/pets')) || [];
      const grupos = await Promise.all(
        listaPets.map(async (p) => {
          try {
            const evs: Evento[] = (await api.get(`/api/pets/${p.id}/eventos`)) || [];
            return evs.map((e) => ({ ...e, petNome: p.nome }));
          } catch {
            return [] as Evento[];
          }
        })
      );
      const todos = grupos.flat();
      cache = { token: session.getToken(), pets: listaPets, eventos: todos };
      setPets(listaPets);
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
