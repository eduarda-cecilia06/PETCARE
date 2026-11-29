import { Alert, Linking } from 'react-native';
import * as ImagePicker from 'expo-image-picker';

type Origem = 'camera' | 'galeria';

async function capturar(origem: Origem, quadrada: boolean): Promise<string | null> {
  const perm = origem === 'camera' ? await ImagePicker.requestCameraPermissionsAsync() : await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) {
    const motivo = origem === 'camera' ? 'Precisamos de acesso à câmera para tirar a foto.' : 'Precisamos de acesso à galeria para escolher a foto.';
    Alert.alert(
      'Permissão negada',
      motivo,
      perm.canAskAgain ? [{ text: 'OK' }] : [{ text: 'Abrir configurações', onPress: () => Linking.openSettings() }, { text: 'Agora não', style: 'cancel' }]
    );
    return null;
  }

  const opcoes: ImagePicker.ImagePickerOptions = {
    mediaTypes: ['images'],
    allowsEditing: quadrada,
    aspect: quadrada ? [1, 1] : undefined,
    // O servidor reduz para no máximo 1280 px e comprime; aqui só evitamos enviar arquivos enormes.
    quality: 0.7,
    base64: true,
  };

  const result = origem === 'camera' ? await ImagePicker.launchCameraAsync(opcoes) : await ImagePicker.launchImageLibraryAsync(opcoes);
  if (result.canceled || !result.assets?.length) return null;

  const a = result.assets[0];
  if (!a.base64) {
    Alert.alert('Não foi possível ler a foto', 'Tente escolher outra imagem.');
    return null;
  }
  return `data:image/jpeg;base64,${a.base64}`;
}

/* Pergunta se o tutor quer usar a câmera ou a galeria e devolve a imagem (data URI) ou null.
   A imagem só é guardada de verdade quando o app a envia ao servidor (cadastro do pet, galeria ou perfil). */
export function escolherFoto(quadrada = true, titulo = 'Foto do pet'): Promise<string | null> {
  return new Promise((resolve) => {
    Alert.alert(
      titulo,
      'Como deseja adicionar a foto?',
      [
        { text: 'Tirar foto', onPress: () => capturar('camera', quadrada).then(resolve, () => resolve(null)) },
        { text: 'Escolher da galeria', onPress: () => capturar('galeria', quadrada).then(resolve, () => resolve(null)) },
        { text: 'Cancelar', style: 'cancel', onPress: () => resolve(null) },
      ],
      { cancelable: true, onDismiss: () => resolve(null) }
    );
  });
}
