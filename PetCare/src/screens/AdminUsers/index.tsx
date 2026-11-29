import React, { useCallback, useState } from 'react';
import { Alert, StyleSheet, Text, View } from 'react-native';
import { useFocusEffect } from 'expo-router';
import { Screen, Card, Button, Badge, Empty, ErrorBox, Loading } from '@/ui/components';
import { colors } from '@/ui/theme';
import { api } from '@/services/api';

type UsuarioAdmin = { id: number; nome: string; email: string; papel: string; total_pets: number };

// RBAC: tela exclusiva do papel ADMIN (o back-end devolve 403 para qualquer tutor comum)
export function AdminUsers() {
  const [lista, setLista] = useState<UsuarioAdmin[]>([]);
  const [loading, setLoading] = useState(true);
  const [erro, setErro] = useState<string | null>(null);

  const carregar = useCallback(async () => {
    setErro(null);
    try {
      setLista((await api.get('/api/admin/usuarios')) || []);
    } catch (e: any) {
      setErro(e.message || 'Falha ao carregar os usuários.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      carregar();
    }, [carregar])
  );

  function alternarPapel(u: UsuarioAdmin) {
    const novo = u.papel === 'ADMIN' ? 'TUTOR' : 'ADMIN';
    Alert.alert('Alterar papel', `Tornar ${u.nome} ${novo === 'ADMIN' ? 'administrador' : 'tutor comum'}?`, [
      { text: 'Cancelar', style: 'cancel' },
      {
        text: 'Confirmar',
        onPress: async () => {
          try {
            await api.put(`/api/admin/usuarios/${u.id}/papel`, { papel: novo });
            carregar();
          } catch (e: any) {
            Alert.alert('Erro', e.message);
          }
        },
      },
    ]);
  }

  function excluir(u: UsuarioAdmin) {
    Alert.alert('Excluir usuário', `Excluir ${u.nome} e todos os dados dele (pets, eventos, fotos)?`, [
      { text: 'Cancelar', style: 'cancel' },
      {
        text: 'Excluir',
        style: 'destructive',
        onPress: async () => {
          try {
            await api.del(`/api/admin/usuarios/${u.id}`);
            carregar();
          } catch (e: any) {
            Alert.alert('Erro', e.message);
          }
        },
      },
    ]);
  }

  return (
    <Screen title="Administração" subtitle={loading ? '' : `${lista.length} usuário(s)`} back>
      {erro ? <ErrorBox message={erro} onRetry={carregar} /> : null}
      {loading ? (
        <Loading />
      ) : lista.length === 0 && !erro ? (
        <Empty title="Nenhum usuário" />
      ) : (
        lista.map((u) => (
          <Card key={u.id}>
            <View style={s.top}>
              <View style={{ flex: 1, paddingRight: 8 }}>
                <Text style={s.nome}>{u.nome}</Text>
                <Text style={s.sub}>{u.email}</Text>
                <Text style={s.sub}>{u.total_pets} pet(s)</Text>
              </View>
              <Badge label={u.papel} bg={u.papel === 'ADMIN' ? colors.primarySoft : colors.border} fg={u.papel === 'ADMIN' ? colors.primaryDark : colors.textSoft} />
            </View>
            <View style={s.acoes}>
              <Button label={u.papel === 'ADMIN' ? 'Tornar tutor' : 'Tornar admin'} small variant="soft" onPress={() => alternarPapel(u)} />
              <Button label="Excluir" small variant="danger" onPress={() => excluir(u)} />
            </View>
          </Card>
        ))
      )}
    </Screen>
  );
}

const s = StyleSheet.create({
  top: { flexDirection: 'row', alignItems: 'flex-start' },
  nome: { fontSize: 15, fontWeight: '800', color: colors.text },
  sub: { fontSize: 12, color: colors.muted, marginTop: 2 },
  acoes: { flexDirection: 'row', gap: 10, marginTop: 12 },
});
