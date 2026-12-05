# 🎯 Radar de Vagas: IA, Dados e Estágio

Automação em Python que procura vagas de estágio e júnior em Inteligência Artificial e Dados, filtra pelo meu perfil, pontua por aderência e me avisa no Telegram três vezes por dia. Roda sozinha no GitHub Actions, sem depender do meu computador ligado.

> Projeto final da disciplina **Automação e Programabilidade em Redes** (UniSenac Pelotas, Prof. Me. Wagner Loch).

---

## 1. Sobre o projeto e problema resolvido

Meu objetivo é conseguir uma vaga em IA e Dados, e eu procurava vagas abrindo vários sites todos os dias: o portal da Gupy com várias buscas diferentes e os repositórios de vagas da comunidade no GitHub. O processo tinha três problemas:

- **Tempo:** as mesmas buscas repetidas manualmente, todos os dias.
- **Ruído:** a maior parte dos resultados era de vagas sênior, presenciais em outros estados ou sem relação com IA (uma busca ingênua por "ia" no texto casa até com "farmácia").
- **Atraso:** vagas de estágio fecham rápido, e eu via algumas só depois de encerradas.

**Ganho prático:** as buscas passaram a ser automáticas, chegam apenas as vagas que combinam com o perfil (estágio, trainee ou júnior; remotas ou na minha região; com termos de IA e Dados), ordenadas por aderência e **sem repetir** vagas já enviadas.

## 2. Arquitetura e fluxo de funcionamento

```mermaid
flowchart LR
    A["⏰ Gatilho<br/>GitHub Actions<br/>cron 3x ao dia<br/>ou disparo manual"] --> B["🐍 python -m radar"]
    B -->|"HTTPS GET + JSON"| C["Gupy<br/>API do portal de vagas"]
    B -->|"HTTPS GET + JSON<br/>Bearer token"| D["GitHub REST API<br/>issues de backend-br/vagas<br/>e frontendbr/vagas"]
    C --> E["Normalização<br/>modelo único Vaga"]
    D --> E
    E --> F["Filtros e pontuação<br/>regras do config.yaml"]
    G[("dados/vagas_enviadas.json<br/>memória do que já foi enviado")] --> F
    F --> H["📲 Telegram Bot API<br/>HTTPS POST + JSON"]
    H --> I["Commit do novo estado<br/>no repositório"]
    I --> G
```

**Gatilho → Processamento → Saída**

1. **Gatilho:** o workflow `.github/workflows/radar.yml` roda às 08:07, 13:07 e 19:07 (horário de Brasília) ou manualmente pelo botão *Run workflow*.
2. **Coleta:** cada fonte é consultada de forma isolada. Na Gupy, vagas com inscrições encerradas já são descartadas aqui. Se uma cair, a outra continua e eu recebo um aviso.
3. **Transformação:** os dois formatos de JSON (Gupy e GitHub) são convertidos para um único modelo `Vaga` (título, empresa, local, modelo de trabalho, nível, link, data).
4. **Filtros, em ordem:** já enviada antes → publicada há mais de 14 dias → termo excluído no título (sênior, head...) → nível fora do perfil → presencial fora da região → pontuação abaixo do mínimo.
5. **Pontuação:** cada termo de interesse no título ou nas etiquetas soma pontos (ex.: *machine learning* = 5, *dados* = 3). A lista é ordenada por pontos e, no empate, pela data.
6. **Saída:** mensagens formatadas em HTML no Telegram, em blocos que respeitam o limite de 4096 caracteres. Depois do envio, os IDs das vagas são gravados em `dados/vagas_enviadas.json` e o workflow faz commit desse arquivo.

### Estrutura do código

```
radar/
├── __main__.py        # orquestra o fluxo e trata as falhas
├── configuracao.py    # lê config.yaml (preferências) e .env (segredos)
├── rede.py            # sessão HTTP com timeout e novas tentativas
├── fontes/
│   ├── gupy.py        # coleta e conversão da Gupy
│   └── github.py      # coleta e conversão das issues do GitHub
├── filtros.py         # regras de seleção e pontuação
├── texto.py           # normalização de acentos, nível e busca por palavra
├── estado.py          # memória das vagas enviadas (JSON)
└── telegram.py        # formatação e envio das mensagens
config.yaml            # o que buscar e como filtrar (sem segredos)
tests/                 # 12 testes com respostas gravadas das APIs
```

## 3. Tecnologias e APIs utilizadas

| Categoria | Item | Uso no projeto |
|---|---|---|
| Linguagem | Python 3.12 | Motor da automação |
| Bibliotecas | `requests` + `urllib3.Retry` | Chamadas HTTPS com timeout e novas tentativas |
| | `PyYAML` | Leitura das regras em `config.yaml` |
| | `python-dotenv` | Leitura dos segredos do `.env` na execução local |
| | `pytest` | Testes automatizados |
| API | **Gupy** (`portal.gupy.io/api/job-search/jobs`) | Busca de vagas por termo (JSON, sem autenticação) |
| API | **GitHub REST v3** (`/repos/{repo}/issues`) | Vagas da comunidade; autenticação por **Bearer token** |
| API | **Telegram Bot API** (`sendMessage`) | Envio dos alertas; autenticação pelo **token do bot** |
| Protocolos e formatos | HTTPS, JSON, YAML | Comunicação e dados estruturados |
| Orquestração | **GitHub Actions** | Agendamento (cron), execução na nuvem e gravação do estado |

### Segurança das credenciais

- Nenhum token está no código: localmente eles vêm do `.env` (ignorado pelo Git) e no GitHub Actions vêm dos **Repository Secrets**.
- O `GITHUB_TOKEN` usado na nuvem é o token temporário que o próprio Actions gera a cada execução, com permissão apenas neste repositório.
- O `.env.example` lista as variáveis sem nenhum valor real.

### Tratamento de erros e resiliência

| Falha | Como o radar reage |
|---|---|
| Timeout ou queda de rede | Timeout de 15 s; até 3 novas tentativas com espera crescente (1 s, 2 s, 4 s) |
| HTTP 429 ou 5xx | Novas tentativas automáticas; persistindo, a fonte é marcada como indisponível |
| HTTP 4xx ou resposta que não é JSON | Vira `ErroDeFonte` com mensagem clara no log |
| Uma fonte fora do ar | As outras continuam e chega um aviso ⚠️ no Telegram |
| Todas as fontes fora do ar | Aviso no Telegram e o workflow termina com erro (o GitHub me avisa por e-mail) |
| Telegram recusou a mensagem | O histórico **não** é gravado, para as vagas serem reenviadas na próxima execução, e o workflow falha |
| Configuração ou segredo ausente | Mensagem explicando o que falta e saída com código 2 |
| Arquivo de estado corrompido | Tratado como memória vazia, sem derrubar a execução |

## 4. Pré-requisitos e como executar

**Pré-requisitos:** Python 3.10 ou superior, Git e um bot do Telegram.

### 4.1 Criar o bot do Telegram

1. Fale com o [@BotFather](https://t.me/BotFather), envie `/newbot` e guarde o **token**.
2. Abra o seu bot e envie `/start` (sem isso ele não consegue escrever para você).
3. Descubra o seu ID numérico com o [@userinfobot](https://t.me/userinfobot).

### 4.2 Rodar no seu computador

```bash
git clone https://github.com/lele1zin645/radar-vagas.git
cd radar-vagas
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env               # Windows: copy .env.example .env
# edite o .env com TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID

python -m radar --dry-run          # mostra as mensagens no terminal, sem enviar
python -m radar                    # envia as vagas novas ao Telegram
python -m radar --demo             # reenvia as 5 melhores, ignorando o histórico
python -m pytest -v                # roda os testes
```

### 4.3 Colocar em produção no GitHub Actions

1. Faça um fork ou suba o projeto para um repositório seu.
2. Em **Settings → Secrets and variables → Actions → New repository secret**, crie `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`.
3. Em **Actions → Radar de Vagas → Run workflow**, faça a primeira execução. A partir daí ele roda sozinho três vezes por dia.

O botão *Run workflow* tem três modos:

| Modo | O que faz |
|---|---|
| `normal` | Envia só as vagas novas e grava o histórico (é o modo das execuções agendadas) |
| `demonstracao` | Reenvia as 5 melhores vagas, ignorando o histórico, sem gravar nada (usado na apresentação ao vivo) |
| `simulacao` | Não envia nada: mostra no log do Actions as mensagens que seriam enviadas |

### 4.4 Ajustar ao seu perfil

Tudo fica no `config.yaml`: termos buscados na Gupy, repositórios do GitHub, níveis aceitos, termos excluídos, locais aceitos para vagas presenciais e o peso de cada termo de interesse. Não é preciso mexer no código.

## 5. Demonstração (resultados)

**Alerta recebido no Telegram:**

<img src="docs/telegram.png" alt="Mensagem do Radar de Vagas no Telegram" width="380">

**Log de uma execução no GitHub Actions:**

![Log de execução no GitHub Actions](docs/execucao.png)

## 6. Melhorias futuras (roadmap)

- [ ] **Resumo com IA:** usar um LLM via API para resumir os requisitos de cada vaga em uma linha e dizer quais eu já cumpro.
- [ ] **Comandos no bot:** responder `/salvar` ou `/descartar` em cada vaga e guardar as candidaturas numa planilha do Google Sheets.
- [ ] **Mais fontes:** LinkedIn (via feed de alertas por e-mail), Programathor e vagas internacionais remotas.

---

Feito por **Leandro Drago Lemes** · [github.com/lele1zin645](https://github.com/lele1zin645)
