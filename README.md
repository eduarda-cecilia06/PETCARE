***

# PETCARE
## Sistema de Gestão de Cuidados com Pets
---

### Sobre o Projeto:

O PetCare é uma aplicação mobile desenvolvida para auxiliar tutores de pets no gerenciamento da saúde e bem-estar de seus animais. O sistema permite o registro e acompanhamento de vacinas, consultas veterinárias, vermifugações, medicamentos, exames e cirurgias, além do controle de gastos, centralizando todas as informações em um único local.

---

### Baixar o Aplicativo (Android):

**[Clique aqui para baixar o APK do PetCare](https://expo.dev/accounts/petcare-mobile/projects/PetCare/builds/53daac67-cb1f-4ae3-8770-d2197191ebd8)**

1. Abra o link acima no celular Android e baixe o arquivo `.apk`.
2. Permita a instalação de aplicativos de fontes desconhecidas, se o Android solicitar.
3. Instale e abra o PetCare.

---

### Funcionalidades:

| Funcionalidade | Descrição |
|----------------|-----------|
| Cadastrar Tutor | Registro de novos usuários com nome, e-mail e senha |
| Fazer Login | Autenticação segura do tutor utilizando Token JWT |
| Editar Perfil do Tutor | Atualização de nome, e-mail, foto de perfil e senha |
| Excluir Conta | Remoção da conta do tutor e de todos os dados associados |
| Recuperar Senha | Redefinição de senha por código de verificação enviado por e-mail |
| Cadastrar Pet | Registro de animais com nome, espécie, raça, gênero e data de nascimento |
| Editar Perfil do Pet | Atualização dos dados cadastrais do pet |
| Excluir Pet | Remoção do pet e de todo o seu histórico |
| Tirar Foto do Pet | Integração com a câmera e a galeria do dispositivo para foto de perfil do pet |
| Visualizar Galeria de Fotos | Galeria com várias fotos do pet, com legenda editável |
| Adicionar Evento | Registro de vacinas, consultas, vermífugos, medicamentos, exames e cirurgias, com data, próxima dose, anexo e custo |
| Visualizar Histórico | Listagem completa de todos os eventos de um pet |
| Filtrar Eventos | Filtros para localizar eventos por pet, tipo e observação |
| Registrar Gasto | Registro do custo de cada evento e resumo de gastos por tipo, pet e mês |
| Configurar Notificações | Lembretes de próximas doses e consultas, com antecedência configurável |
| Visualizar Dashboard | Painel inicial com resumo de pets, próximos eventos e gastos totais |
| Visualizar Calendário | Agenda com os compromissos de saúde dos pets |
| Gerar Relatório PDF | Geração de relatório com o histórico de saúde do pet por período |
| Compartilhar Relatório | Envio do relatório em PDF ao veterinário |
---

### Atores do Sistema:

**Tutor**
é o usuário principal do sistema, responsável por gerenciar sua conta, seus pets e seus eventos de saúde.

**Veterinário**
é o ator secundário (externo) que pode receber o relatório em PDF com o histórico de saúde do pet gerado e compartilhado pelo tutor.

---

### Diagramas do Sistema:

**Diagrama de Casos de Uso:**

![Diagrama de Casos de Uso](PetCare/docs/DIAGRAMA_DE_CASOS_DE_USO.png)

**Diagrama de Classes:**

![Diagrama de Classes](PetCare/docs/DIAGRAMA_DE_CLASSES.png)

---

### Protótipo das Telas:

Protótipo disponível em: [Figma - Prototipagem Mobile](https://www.figma.com/design/WnLbF2TOJfiT3QsvgQcnac/Prototipagem---mobile?m=auto&t=uDgUl5BqzzCzMCwa-6)

---

### Tecnologias Utilizadas:

| Camada | Tecnologia |
|--------|------------|
| Front-end | React Native com Expo |
| Estilização | StyleSheet (do React Native) |
| Navegação | Expo Router |
| Câmera e Galeria | Expo Image Picker |
| Notificações | Expo Notifications |
| Relatórios em PDF | Expo Print, Expo Filesystem e Expo Sharing |
| Armazenamento local | AsyncStorage |
| Back-end | Python com FastAPI |
| Mapeamento Objeto-Relacional (ORM) | SQLAlchemy |
| Autenticação | JWT e Bcrypt |
| Envio de e-mails | Brevo (API) ou SMTP |
| Banco de Dados | PostgreSQL (hospedado na Neon) |
| Hospedagem da API | Render (Docker) |
| Build do aplicativo | EAS Build (Expo) |
| Linguagens | TypeScript (Front) e Python (Back) |
| Versionamento | Git e GitHub |

---

### Estrutura do Repositório:

```
PETCARE/
├── Back-end/            # API REST (FastAPI)
│   └── app/
│       ├── routers/     # Endpoints: usuários, pets, fotos, eventos, notificações, relatórios, dashboard
│       ├── models.py    # Entidades do banco (SQLAlchemy)
│       └── schemas.py   # Validação de dados (Pydantic)
├── PetCare/             # Aplicativo mobile (Expo / React Native)
│   ├── src/app/         # Rotas (Expo Router)
│   ├── src/screens/     # Telas do aplicativo
│   ├── src/services/    # Comunicação com a API, sessão, notificações e relatórios
│   └── docs/            # Diagramas do sistema
├── docker-compose.yml   # Ambiente local completo (API + banco + e-mail de teste)
└── render.yaml          # Configuração de deploy da API no Render
```

---

### Como Executar o Projeto:

#### Pré-requisitos:

- Node.js instalado (versão 20 ou superior)
- Python instalado (versão 3.10 ou superior)
- Aplicativo Expo Go instalado no celular (Android ou iOS) **ou** o APK do PetCare instalado
- Git instalado
- Docker instalado (opcional, para subir a API e o banco localmente)

#### 1. Executando o Back-end (API):

**Opção A: com Docker**

Na raiz do projeto, suba a API, um PostgreSQL local e um servidor de e-mail de teste (Mailpit):
```bash
docker compose up --build
```
- API: `http://localhost:8000` (documentação interativa em `/docs`)
- E-mails de teste (código de recuperação de senha): `http://localhost:8025`

**Opção B: manualmente**

1. Acesse a pasta do back-end:
```bash
cd PETCARE/Back-end
```

2. Crie e ative o ambiente virtual:
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

3. Instale as dependências:
```bash
pip install -r requirements.txt
```

6. Inicie o servidor:
```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0
```

7. Acesse a documentação da API em `http://localhost:8000/docs`.

#### 2. Executando o Front-end (App):

1. Acesse a pasta do front-end:
```bash
cd PETCARE/PetCare
```

2. Instale as dependências:
```bash
npm install
```

5. Inicie o projeto:
```bash
npm run start
```

6. Abra o aplicativo:
- **No celular:** escaneie o QR Code com o app Expo Go (necessário estar na mesma rede Wi-Fi do computador).
- **No navegador:** pressione `w` no terminal.
- **No emulador Android:** pressione `a` no terminal.

---

### Publicação (Deploy):

| Item | Como é publicado |
|------|------------------|
| API | Render, usando o `Dockerfile` do `Back-end` e a configuração do `render.yaml` (health check em `/health`) |
| Banco de Dados | PostgreSQL na Neon, configurado pela variável `DATABASE_URL` |
| Aplicativo Android | Gerado com o EAS Build (`eas build -p android --profile preview`), resultando em um APK instalável |

---

### Dupla:

| Nome | Responsabilidade |
|----------------|-----------|
| Ana Clara Siqueira Gouveia | Front-End, Design e Prototipação |
| Eduarda Cecília da Silva Melo | Back-End, Banco de Dados e Documentação |

---
