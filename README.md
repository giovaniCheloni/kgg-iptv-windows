<div align="center">

<img src="docs/icon.png" width="150" alt="KGG Iptv">

# KGG Iptv — Windows

**Player IPTV para Windows que roda no navegador, sem instalar programas pesados e sem `.exe`.**
TV ao vivo, filmes, séries, jogos do dia, favoritos, controle parental e temas — tudo em uma interface moderna.

![Versão](https://img.shields.io/badge/vers%C3%A3o-2.20-00c8ff)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4)
![Python](https://img.shields.io/badge/Python-3%20(biblioteca%20padr%C3%A3o)-3776ab)

</div>

> **Aviso:** o KGG Iptv é apenas um **player**. Ele não fornece canais, filmes nem listas.
> Use somente listas/serviços aos quais você tem direito de acesso.

---

## Sumário

1. [O que é](#o-que-é)
2. [Por que não é um .exe](#por-que-não-é-um-exe)
3. [Telas do aplicativo](#telas-do-aplicativo)
4. [Instalação](#instalação)
5. [Como usar](#como-usar)
6. [Tecnologias](#tecnologias)
7. [Como o app funciona por dentro](#como-o-app-funciona-por-dentro)
8. [Estrutura do projeto](#estrutura-do-projeto)
9. [Atalhos de teclado](#atalhos-de-teclado)
10. [Onde ficam seus dados](#onde-ficam-seus-dados)
11. [Privacidade e segurança](#privacidade-e-segurança)
12. [Problemas comuns](#problemas-comuns)
13. [Versão para outros aparelhos](#versão-para-outros-aparelhos)

---

## O que é

O KGG Iptv lê a sua lista IPTV (**Xtream Codes** ou **link M3U**) e organiza o conteúdo em abas:
**Início, Filmes, Séries, TV, Jogos e Ajustes**. Ao abrir, ele inicia um pequeno servidor local no seu
computador e mostra a interface no navegador padrão.

Principais recursos:

- **TV ao vivo, Filmes e Séries** com categorias, busca, capas, notas, sinopse, elenco, temporadas e episódios.
- **Player embutido**: os vídeos abrem dentro do app (HLS, MP4, MKV), com tela cheia, pular 10 s, trocar de canal e volume.
- **Guia de programação (EPG)**: na aba TV cada canal mostra o programa atual, o horário e uma barra de progresso.
- **Painéis de vídeo fixos** no topo de Filmes, Séries, TV e Jogos, com "Conteúdos em alta" / "Eventos do dia" da sua lista e botão **Trocar conteúdo** (aceita também link do YouTube ou `.m3u8`/`.mp4`).
- **Jogos do Dia**: futebol, NBA, NFL e UFC com placar ao vivo, horário e **canal onde assistir** (guia de TV do futebol brasileiro).
- **Favoritos**, **histórico**, **marcação de assistido** (séries passam ao próximo episódio sozinhas) e **retomada** de onde parou.
- **Controle parental** com senha: oculta categorias adultas e libera por 30 minutos.
- **7 temas** de cores, **barras de rolagem** no estilo do tema e layout responsivo.
- **Player externo opcional**: VLC, mpv, MPC-HC/BE, PotPlayer, SMPlayer, KMPlayer e Kodi são detectados automaticamente.
- **Instalador e desinstalador** com atalhos na Área de Trabalho e no Menu Iniciar.

## Por que não é um .exe

O app é um **script Python (`iptvplayer.pyw`) + uma página HTML (`ui.html`)**. Como não existe executável próprio,
o **Controle Inteligente de Aplicativos do Windows 11** (Smart App Control) e o SmartScreen não bloqueiam o programa.
Todo o código pode ser lido e alterado por você.

## Telas do aplicativo

> As capturas abaixo usam **uma lista de teste** (conteúdo de exemplo). Nos painéis de vídeo aparece uma
> imagem de teste no lugar da transmissão real.

### Primeira abertura

Sem playlist cadastrada, o app mostra a tela de boas-vindas com o botão **Adicionar playlist**.

![Primeira abertura](docs/0-vazio.jpg)

### Início

Destaque rotativo e faixas: **Continuar assistindo**, **Filmes adicionados recentemente**,
**Séries atualizadas recentemente** e **Mais bem avaliados**. No topo: busca, **★ Favoritos**, **🔒 Adulto** e **⟳ Atualizar**.

![Início](docs/1-inicio.jpg)

### Filmes

Painel de vídeo fixo com **Filmes em destaque** (⏮ ⏭ trocam de item, 🔇 ativa o som, ⛶ tela cheia, ✎ trocar conteúdo, ⏻ desligar),
categorias fixas em chips e grade de capas com nota e ★ de favorito.

![Filmes](docs/2-filmes.jpg)

### Séries

Mesma estrutura de Filmes. Ao abrir uma série você escolhe a temporada e o episódio; os já vistos ficam marcados.

![Séries](docs/3-series.jpg)

### TV ao vivo

Painel **Conteúdos em alta**, categorias à esquerda e lista de canais com **programa atual (EPG)** e favorito.

![TV ao vivo](docs/4-tv.jpg)

### Jogos do Dia

Painel **Eventos do dia**, jogo em destaque com escudos, placar e canal de transmissão, navegação por data (◀ ▶ **Hoje**)
e linhas por esporte (Futebol, NBA, NFL, UFC). Os botões 📡 abrem a aba TV já filtrada pelo canal.

![Jogos do Dia](docs/5-jogos.jpg)

### Detalhes de filme e série

Filme: capa de fundo, sinopse, elenco, **Assistir/Continuar** e **Favoritar**. Série: temporadas e episódios com marcação de vistos.

| Filme | Série |
|---|---|
| ![Detalhe do filme](docs/7-detalhe-filme.jpg) | ![Detalhe da série](docs/8-detalhe-serie.jpg) |

### Ajustes

Gerenciar playlists (atualizar, ver conta, renomear, editar, excluir), adicionar nova lista, escolher o tema e configurar
o controle parental, a reprodução e o player externo.

![Ajustes](docs/6-ajustes.jpg)

![Ajustes — controle parental, reprodução e player externo](docs/11-controle-parental.jpg)

### Controle parental

Categorias como "Adultos", "XXX", "+18" ficam ocultas até você criar uma senha e desbloquear pelo botão **🔒 Adulto**.

![Conteúdo adulto oculto](docs/9-adulto-oculto.jpg)

### Temas

Wave Dark (padrão), Escuro, Claro, Flix, Oceano, Aurora e Cinematic. As cores se aplicam também às barras de rolagem.
Na imagem: Flix, Cinematic, Claro e Oceano.

![Temas](docs/12-temas.jpg)

## Instalação

**Requisito:** Windows 10 ou 11. O **Python 3** é necessário; se não estiver instalado, o instalador o instala pelo `winget`
(ou baixe em <https://www.python.org/downloads/> marcando **Add python.exe to PATH**).

### Instalador (recomendado)

1. **Extraia o `.zip` inteiro** (botão direito → *Extrair tudo*). Não execute de dentro do zip.
2. Dê dois cliques em **`INSTALAR KGG Iptv.bat`**. Ele:
   1. procura o Python (e instala, se precisar);
   2. copia o app para `%LOCALAPPDATA%\Programs\KGGIptv`;
   3. cria atalhos na **Área de Trabalho** e no **Menu Iniciar**;
   4. registra o programa em *Aplicativos instalados*;
   5. abre o app.
3. Para remover: **Configurações → Aplicativos → KGG Iptv → Desinstalar** (ou `DESINSTALAR KGG Iptv.bat`).
   O desinstalador pergunta se você quer apagar também seus dados.

### Sem instalar (portátil)

Extraia a pasta `app` e dê dois cliques em **`Iniciar KGG Iptv.bat`**. Para fechar de vez: **Ajustes → Encerrar o app**
(ou `Encerrar KGG Iptv.bat`).

## Como usar

1. Na primeira abertura clique em **Adicionar playlist**.
2. Escolha **Xtream Codes** (servidor, usuário e senha) ou **Link M3U**. Links do tipo `…/get.php?username=…&password=…`
   são reconhecidos como conta Xtream e liberam Filmes e Séries.
3. Navegue pelas abas e clique em um item para assistir. Use ⭐ para favoritar e **⟳ Atualizar** para recarregar a lista.
4. Se uma playlist falhar, o app mostra uma janela com o **motivo real** do erro e não a salva.

## Tecnologias

| Camada | Tecnologia | Para que serve |
|---|---|---|
| Servidor local | **Python 3** — somente biblioteca padrão (`http.server`, `urllib`, `json`, `hashlib`, `threading`…) | Atende a interface em `127.0.0.1:17845` e faz as requisições de rede |
| Interface | **HTML + CSS + JavaScript puro** (arquivo único `ui.html`, sem frameworks) | Todas as telas, temas e o player embutido |
| Vídeo | Elemento `<video>` do navegador + **hls.js 1.5.17** | Reprodução de HLS (.m3u8), MP4 e MKV; baixado e guardado na 1ª vez |
| Proxy de vídeo | Rota `/api/stream` do servidor local | Evita bloqueios de CORS/mixed content, reescreve listas HLS e repassa *Range* |
| API do provedor | **Xtream Codes** (`player_api.php`, `get.php`) e **M3U** | Canais, filmes, séries, EPG e dados da conta |
| Jogos | **API pública da ESPN** + guia **Mantos do Futebol** | Placares, horários e canais de transmissão |
| Players externos | VLC, mpv, MPC-HC/BE, PotPlayer, SMPlayer, KMPlayer, Kodi | Formatos que o navegador não toca (HEVC/H.265, áudio AC3/DTS) |
| Seletor de arquivos | `tkinter` (somente para escolher um player) | Adicionar programas manualmente |
| Segurança | **PBKDF2-SHA256** (200 000 iterações) com sal | Senha do controle parental |
| Armazenamento | Arquivos JSON em `%APPDATA%\KGGIptv` | Playlists, favoritos, histórico, tema, senha |
| Instalação | **Batch (`.bat`) + PowerShell + `winget`** | Instalador, atalhos, desinstalador |

## Como o app funciona por dentro

```
 Navegador padrão (Edge / Chrome / Firefox)
 ┌──────────────────────────────────────────────┐
 │  ui.html  (HTML + CSS + JS)                   │
 │  telas · temas · player embutido · hls.js     │
 └───────────────┬──────────────────────────────┘
                 │  fetch('/api/…')  (JSON)        http://127.0.0.1:17845
 ┌───────────────▼──────────────────────────────┐
 │  iptvplayer.pyw  (Python, servidor local)     │
 │                                              │
 │  /api/store    ler/gravar estado             │
 │  /api/load     carregar playlist (Xtream/M3U)│
 │  /api/items · series · vodinfo · epg · account│
 │  /api/games    ESPN + guia de TV             │
 │  /api/par/*    controle parental             │
 │  /api/stream   proxy de vídeo                │
 │  /api/play · players · diag · installvlc     │
 └───────┬──────────────┬──────────────┬────────┘
         │              │              │
   Provedor IPTV     ESPN / Mantos   VLC · mpv · …
   (Xtream / M3U)    (jogos)         (player externo)
```

- **Servidor só local.** Ele escuta apenas em `127.0.0.1` (não fica acessível na sua rede). Ao abrir de novo, se já houver uma cópia
  rodando, o app a reutiliza; se for de outra versão/pasta, encerra a antiga e assume a porta.
- **Playlists.** `/api/load` aceita Xtream (live, VOD e séries por `player_api.php`) ou M3U. Se o endereço `https://` falhar, tenta `http://`
  (e vice-versa); se o servidor bloquear o programa (HTTP 401/403/884…), tenta outros *User-Agent* (VLC, okhttp, navegador).
- **Controle parental.** Palavras-chave (padrão + as suas) filtram categorias/nomes; a senha é guardada apenas como *hash* PBKDF2;
  5 erros bloqueiam por 60 s e o desbloqueio vale 30 min.
- **Jogos do Dia.** Consulta ligas de futebol (Brasileirão A/B, Copa do Brasil, Libertadores, Sul-Americana, Champions, Europa League,
  Premier League, LaLiga, Serie A, Bundesliga, Ligue 1, Primeira Liga, MLS, Liga Argentina, Copa do Mundo), NBA, NFL e UFC na ESPN
  e cruza horário (Brasília) + nomes dos times com o guia do Mantos do Futebol (lido no máximo 1 vez a cada 10 min). Jogos que só existem
  no guia também aparecem.
- **Painéis de vídeo.** Procuram na sua lista uma categoria/canal chamado "CONTEÚDOS EM ALTA" / "EVENTOS DO DIA" (ou o que você escolher em
  **Trocar conteúdo**) e tocam em sequência, sem som. O painel usa **uma conexão** da sua conta enquanto toca.

## Estrutura do projeto

```
KGG-Iptv-Windows/
├── INSTALAR KGG Iptv.bat          # instalador
├── DESINSTALAR KGG Iptv.bat       # desinstalador
├── criar-atalho.ps1               # cria os atalhos (Área de Trabalho / Menu Iniciar)
└── app/
    ├── iptvplayer.pyw             # servidor local (Python)
    ├── ui.html                    # interface completa (HTML/CSS/JS)
    ├── icon.png · banner.jpg      # logotipo e imagem da tela inicial
    ├── KGG Iptv.ico               # ícone do programa
    ├── Iniciar KGG Iptv.bat       # abre o app (sem instalar)
    ├── Encerrar KGG Iptv.bat      # fecha o servidor em segundo plano
    └── LEIA-ME.txt                # histórico de versões e dicas
```

## Atalhos de teclado

| Tecla | Ação |
|---|---|
| **Espaço** / **K** | Pausar / continuar |
| **F** ou duplo clique | Tela cheia |
| ← / → | Voltar / avançar 10 s (filmes) |
| ↑ / ↓ | Trocar de canal (TV) ou volume |
| **N** / **P** | Próximo / anterior |
| **M** | Mudo |
| **Esc** | Fechar o player / voltar |

## Onde ficam seus dados

`%APPDATA%\KGGIptv\`

- `data.json` — playlists, favoritos, vistos, histórico, tema e preferências;
- `parental.json` — senha do controle parental (somente *hash*) e palavras-chave extras.

Quem usava a versão antiga (`%APPDATA%\IPTVPlayer`) tem os dados **copiados automaticamente** na primeira abertura.
Esqueceu a senha parental? Feche o app e apague `parental.json`.

## Privacidade e segurança

- Tudo fica **no seu computador**. Nada é enviado a servidores do KGG Iptv.
- As únicas conexões externas são para **o seu provedor IPTV**, a **API da ESPN**, o **guia do Mantos do Futebol**, a CDN do **hls.js** (uma vez) e,
  se você usar, o **YouTube** nos painéis.
- O servidor local escuta somente em `127.0.0.1`.
- A senha parental nunca é guardada em texto.

## Problemas comuns

| Sintoma | O que fazer |
|---|---|
| "Página não encontrada (404)" ou tela antiga | Havia uma cópia antiga em segundo plano. Rode `Encerrar KGG Iptv.bat` e abra de novo. |
| TV ao vivo não toca na 1ª vez | O hls.js é baixado na primeira vez (precisa de internet). Se sua rede bloquear, baixe <https://cdn.jsdelivr.net/npm/hls.js@1.5.17/dist/hls.min.js> e salve como `hls.min.js` ao lado do `iptvplayer.pyw`. |
| Vídeo sem som / não abre (HEVC, AC3, DTS) | O navegador não toca alguns formatos. Use **Abrir no player externo** (VLC). Em *Ajustes → Reprodução* você pode escolher sempre o player externo. |
| "Reprodutor de Mídia do Windows" dá erro `0xC00D0035` | Ele não é compatível com IPTV. Use VLC, mpv ou outro da lista. |
| Playlist não carrega | A janela de erro mostra o motivo. Confira usuário/senha e se a conta não está em uso em outro aparelho (muitos provedores permitem só 1 conexão). |
| Painel de vídeo ocupa a minha conexão | Clique em **⏻ Desligar** no painel ao assistir em outro aparelho. |
| Python não encontrado | O instalador tenta o `winget`; ou instale em python.org marcando **Add python.exe to PATH**. |

## Versão para outros aparelhos

A mesma interface existe para **Android** (celular e TV) e para **TV LG (webOS)**; veja os respectivos repositórios/READMEs.

---

<div align="center">

**KGG Iptv** · feito para assistir TV, filmes, séries e esportes no seu computador.

</div>
