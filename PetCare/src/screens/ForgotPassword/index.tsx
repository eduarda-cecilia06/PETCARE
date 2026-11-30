import React, { useState } from 'react';
import { Alert, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen, Field, Button, Card } from '@/ui/components';
import { api } from '@/services/api';
import { colors } from '@/ui/theme';

// UC5: Recuperar Senha — em 2 passos: (1) pede o código por e-mail, (2) informa o código e a nova senha.
export function ForgotPassword() {
  const router = useRouter();
  const [etapa, setEtapa] = useState<1 | 2>(1);
  const [email, setEmail] = useState('');
  const [codigo, setCodigo] = useState('');
  const [codigoTeste, setCodigoTeste] = useState<string | null>(null);
  const [nova, setNova] = useState('');
  const [confirmar, setConfirmar] = useState('');
  const [loading, setLoading] = useState(false);

  async function enviarCodigo() {
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) return Alert.alert('Atenção', 'Informe o e-mail da sua conta.');
    setLoading(true);
    try {
      const resp = await api.post('/api/usuarios/recuperar-senha/solicitar', { email: email.trim() });
      // "codigo_dev" só vem quando o servidor está em modo de demonstração (sem envio de e-mail)
      setCodigoTeste(resp?.codigo_dev ?? null);
      setEtapa(2);
    } catch (e: any) {
      Alert.alert('Não foi possível enviar o código', e.message);
    } finally {
      setLoading(false);
    }
  }

  async function redefinir() {
    if (!/^\d{6}$/.test(codigo.trim())) return Alert.alert('Atenção', 'Digite o código de 6 dígitos recebido por e-mail.');
    if (nova.length < 6) return Alert.alert('Atenção', 'A nova senha deve ter pelo menos 6 caracteres.');
    if (nova !== confirmar) return Alert.alert('Atenção', 'As senhas não coincidem.');

    setLoading(true);
    try {
      await api.post('/api/usuarios/recuperar-senha/redefinir', { email: email.trim(), codigo: codigo.trim(), nova_senha: nova });
      Alert.alert('Senha redefinida', 'Entre com a sua nova senha.', [{ text: 'OK', onPress: () => router.replace('/') }]);
    } catch (e: any) {
      Alert.alert('Não foi possível redefinir', e.message);
    } finally {
      setLoading(false);
    }
  }

  if (etapa === 1) {
    return (
      <Screen title="Recuperar senha" back>
        <Card style={{ backgroundColor: colors.infoSoft, borderColor: '#bfdbfe' }}>
          <Text style={{ color: '#1e3a8a', fontSize: 13, lineHeight: 19 }}>Informe o e-mail cadastrado. Enviaremos um código de 6 dígitos para você criar uma nova senha.</Text>
        </Card>
        <Field label="E-mail" value={email} onChangeText={setEmail} placeholder="seu@email.com" keyboardType="email-address" autoCapitalize="none" autoCorrect={false} />
        <Button label="Enviar código" onPress={enviarCodigo} loading={loading} style={{ marginTop: 8 }} />
      </Screen>
    );
  }

  return (
    <Screen title="Recuperar senha" back>
      <Card style={{ backgroundColor: colors.infoSoft, borderColor: '#bfdbfe' }}>
        <Text style={{ color: '#1e3a8a', fontSize: 13, lineHeight: 19 }}>
          Se {email.trim()} estiver cadastrado, enviamos um código de 6 dígitos (válido por 15 minutos). Digite-o abaixo e escolha a nova senha.
        </Text>
        {codigoTeste ? (
          <Text style={{ color: '#1e3a8a', fontSize: 13, fontWeight: '700', marginTop: 8 }}>Modo de demonstração — seu código: {codigoTeste}</Text>
        ) : null}
      </Card>
      <Field label="Código" value={codigo} onChangeText={(t) => setCodigo(t.replace(/\D/g, ''))} placeholder="000000" keyboardType="number-pad" maxLength={6} />
      <Field label="Nova senha" value={nova} onChangeText={setNova} placeholder="Mínimo 6 caracteres" senha autoCapitalize="none" maxLength={64} />
      <Field label="Confirmar nova senha" value={confirmar} onChangeText={setConfirmar} placeholder="Repita a senha" senha autoCapitalize="none" maxLength={64} />
      <Button label="Redefinir senha" onPress={redefinir} loading={loading} style={{ marginTop: 8 }} />
      <Button label="Reenviar código / trocar e-mail" variant="ghost" onPress={() => setEtapa(1)} style={{ marginTop: 4 }} />
    </Screen>
  );
}
