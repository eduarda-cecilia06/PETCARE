import React, { useEffect, useState } from 'react';
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen, Card, Field, Button, Loading, PetAvatar, SectionTitle } from '@/ui/components';
import { colors } from '@/ui/theme';
import { api, endpointIndisponivel } from '@/services/api';
import { session } from '@/services/session';
import { escolherFoto } from '@/services/photos';
import { cancelarTodos } from '@/services/notifications';

// UC3: Editar Perfil do Tutor (com foto) • UC4: Excluir Conta (+ sair)
export function TutorProfile() {
  const router = useRouter();
  const [nome, setNome] = useState('');
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(true);
  const [salvando, setSalvando] = useState(false);
  const [foto, setFoto] = useState<string | null>(session.getUsuario()?.foto ?? null);
  const [enviandoFoto, setEnviandoFoto] = useState(false);
  const [senhaAtual, setSenhaAtual] = useState('');
  const [novaSenha, setNovaSenha] = useState('');
  const [trocando, setTrocando] = useState(false);
  const [excluindo, setExcluindo] = useState(false);

  useEffect(() => {
    api
      .get('/api/usuarios/me')
      .then((u) => {
        setNome(u.nome);
        setEmail(u.email);
        setFoto(u.foto ?? null);
        session.setUsuario(u);
      })
      .catch((e) => Alert.alert('Erro', e.message))
      .finally(() => setLoading(false));
  }, []);

  async function salvar() {
    if (!nome.trim() || !/^\S+@\S+\.\S+$/.test(email.trim())) return Alert.alert('Atenção', 'Informe um nome e um e-mail válidos.');
    setSalvando(true);
    try {
      const u = await api.put('/api/usuarios/me', { nome: nome.trim(), email: email.trim() });
      session.setUsuario(u); // o token usa o id do usuário, então continua válido mesmo trocando o e-mail
      Alert.alert('Pronto!', 'Perfil atualizado com sucesso.');
    } catch (e: any) {
      Alert.alert('Erro ao salvar', endpointIndisponivel(e) ? 'O servidor ainda não tem o endpoint PUT /api/usuarios/me.' : e.message);
    } finally {
      setSalvando(false);
    }
  }

  async function trocarFoto() {
    const uri = await escolherFoto(true, 'Foto de perfil');
    if (!uri) return;
    setEnviandoFoto(true);
    try {
      const u = await api.put('/api/usuarios/me/foto', { foto: uri }); // o servidor reduz e guarda a imagem
      setFoto(u.foto ?? null);
      session.setUsuario(u);
    } catch (e: any) {
      Alert.alert('Erro ao salvar a foto', e.message);
    } finally {
      setEnviandoFoto(false);
    }
  }

  function removerFoto() {
    Alert.alert('Remover foto', 'Deseja remover a sua foto de perfil?', [
      { text: 'Cancelar', style: 'cancel' },
      {
        text: 'Remover',
        style: 'destructive',
        onPress: async () => {
          try {
            const u = await api.del('/api/usuarios/me/foto');
            setFoto(u?.foto ?? null);
            session.setUsuario(u);
          } catch (e: any) {
            Alert.alert('Erro', e.message);
          }
        },
      },
    ]);
  }

  async function trocarSenha() {
    if (!senhaAtual) return Alert.alert('Atenção', 'Informe a senha atual.');
    if (novaSenha.length < 6) return Alert.alert('Atenção', 'A nova senha deve ter pelo menos 6 caracteres.');
    setTrocando(true);
    try {
      await api.put('/api/usuarios/me/senha', { senha_atual: senhaAtual, nova_senha: novaSenha });
      setSenhaAtual('');
      setNovaSenha('');
      Alert.alert('Pronto!', 'Senha alterada com sucesso.');
    } catch (e: any) {
      Alert.alert('Erro ao alterar a senha', e.message);
    } finally {
      setTrocando(false);
    }
  }

  function sair() {
    Alert.alert('Sair', 'Deseja sair da sua conta?', [
      { text: 'Cancelar', style: 'cancel' },
      {
        text: 'Sair',
        onPress: async () => {
          await cancelarTodos();
          session.clear();
          router.replace('/');
        },
      },
    ]);
  }

  function excluirConta() {
    Alert.alert('Excluir conta', 'Todos os seus pets, eventos e fotos serão apagados permanentemente. Deseja continuar?', [
      { text: 'Cancelar', style: 'cancel' },
      {
        text: 'Excluir',
        style: 'destructive',
        onPress: async () => {
          setExcluindo(true);
          try {
            await api.del('/api/usuarios/me');
            await cancelarTodos();
            session.clear();
            Alert.alert('Conta excluída', 'Sentiremos sua falta!');
            router.replace('/');
          } catch (e: any) {
            Alert.alert('Erro ao excluir', endpointIndisponivel(e) ? 'O servidor ainda não tem o endpoint DELETE /api/usuarios/me.' : e.message);
          } finally {
            setExcluindo(false);
          }
        },
      },
    ]);
  }

  const atalhos = [
    { t: 'Notificações', p: '/notifications' },
    { t: 'Relatórios em PDF', p: '/reports' },
    { t: 'Gastos', p: '/expenses' },
  ];

  return (
    <Screen nav="profile" title="Meu perfil">
      {loading ? (
        <Loading />
      ) : (
        <>
          <View style={s.top}>
            <Pressable onPress={trocarFoto} disabled={enviandoFoto}>
              <PetAvatar pet={{ nome: nome || 'Tutor', foto }} size={96} />
              <View style={s.camBadge}>
                <Text style={{ fontSize: 10, fontWeight: '800', color: colors.primaryDark }}>{enviandoFoto ? '...' : 'FOTO'}</Text>
              </View>
            </Pressable>
            <View style={{ flexDirection: 'row', gap: 18, marginTop: 10 }}>
              <Pressable onPress={trocarFoto} disabled={enviandoFoto}>
                <Text style={s.photoLink}>{foto ? 'Trocar foto' : 'Adicionar foto'}</Text>
              </Pressable>
              {foto ? (
                <Pressable onPress={removerFoto} disabled={enviandoFoto}>
                  <Text style={[s.photoLink, { color: colors.danger }]}>Remover</Text>
                </Pressable>
              ) : null}
            </View>
            <Text style={s.name}>{nome}</Text>
            <Text style={s.email}>{email}</Text>
          </View>

          <Card>
            <Text style={s.cardTitle}>Dados pessoais</Text>
            <Field label="Nome completo" value={nome} onChangeText={setNome} placeholder="Seu nome" maxLength={100} />
            <Field label="E-mail" value={email} onChangeText={setEmail} placeholder="seu@email.com" keyboardType="email-address" autoCapitalize="none" autoCorrect={false} />
            <Button label="Salvar alterações" onPress={salvar} loading={salvando} />
          </Card>

          <Card>
            <Text style={s.cardTitle}>Alterar senha</Text>
            <Field label="Senha atual" value={senhaAtual} onChangeText={setSenhaAtual} placeholder="Sua senha atual" senha autoCapitalize="none" />
            <Field label="Nova senha" value={novaSenha} onChangeText={setNovaSenha} placeholder="Mínimo 6 caracteres" senha autoCapitalize="none" maxLength={64} />
            <Button label="Alterar senha" variant="outline" onPress={trocarSenha} loading={trocando} />
          </Card>

          <SectionTitle>Atalhos</SectionTitle>
          <Card style={{ paddingVertical: 4 }}>
            {atalhos.map((a, i) => (
              <Pressable key={a.t} style={[s.link, i < atalhos.length - 1 && s.linkBorder]} onPress={() => router.push(a.p as any)}>
                <Text style={s.linkTxt}>{a.t}</Text>
                <Text style={s.chev}>›</Text>
              </Pressable>
            ))}
          </Card>

          <Button label="Sair da conta" variant="outline" onPress={sair} style={{ marginBottom: 14 }} />

          <Card style={{ backgroundColor: colors.dangerSoft, borderColor: colors.dangerBorder }}>
            <Text style={s.dangerTitle}>Zona de perigo</Text>
            <Text style={s.dangerTxt}>Ao excluir sua conta, todos os registros dos seus pets e históricos serão apagados permanentemente.</Text>
            <Button label="Excluir conta" variant="danger" onPress={excluirConta} loading={excluindo} />
          </Card>
        </>
      )}
    </Screen>
  );
}

const s = StyleSheet.create({
  top: { alignItems: 'center', marginBottom: 18 },
  camBadge: { position: 'absolute', right: -2, bottom: -2, width: 34, height: 34, borderRadius: 17, backgroundColor: '#fff', borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center' },
  photoLink: { color: colors.primary, fontWeight: '700', fontSize: 13 },
  name: { fontSize: 20, fontWeight: '800', color: colors.text, marginTop: 10 },
  email: { fontSize: 13, color: colors.textSoft, marginTop: 2 },
  cardTitle: { fontSize: 16, fontWeight: '800', color: colors.text, marginBottom: 14 },
  link: { flexDirection: 'row', alignItems: 'center', paddingVertical: 14 },
  linkBorder: { borderBottomWidth: 1, borderBottomColor: colors.border },
  linkTxt: { flex: 1, fontSize: 14, fontWeight: '600', color: colors.text },
  chev: { fontSize: 24, color: colors.muted },
  dangerTitle: { fontSize: 15, fontWeight: '800', color: colors.danger, marginBottom: 6 },
  dangerTxt: { fontSize: 12, color: '#991b1b', lineHeight: 18, marginBottom: 14 },
});
