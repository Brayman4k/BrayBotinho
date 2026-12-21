# Pendências

O que não funciona ou precisa de atenção. Nenhuma funcionalidade foi removida: tudo continua no código, só está anotado aqui.

## Melhorias planejadas

Ideias aprovadas, ainda não começadas. Cada uma sai como uma versão própria, sem tirar nada do que já existe.

- [ ] **Bot em outras línguas, por canal** (fase 1 na v0.55.0: inglês em 48 comandos; faltam os outros e o `%pergunta`): a língua fica guardada em `channels` e o bot responde nela naquele canal. Envolve um catálogo de traduções no lugar das cerca de 540 respostas fixas das cogs, aliases nos nomes dos comandos (`%pergunta` também como `%ask`, por exemplo) e o `%pergunta` respondendo na língua do canal. Os comandos que só fazem sentido no Brasil (IBGE, loterias, feriados, Dicio, forca) ficam em português ou escondidos. Começar pelo inglês nos comandos mais usados.
- [x] **Seletor de língua no painel do streamer** (v0.55.0): o streamer escolhe a língua do canal em `/painel`, sem comando.
- [ ] **Site em outras línguas**: um seletor de língua no site (português e inglês, para começar), lembrado no navegador. As páginas, a lista de comandos e os rankings seguem a língua escolhida.
- [ ] **Domínio braybotinho.com**: ainda não está registrado (consulta de 11/12/2026). Depois de registrado, apontar para o servidor; quem chegar por ele cai no site em inglês por padrão (por exemplo, redirecionando para `braybotinho.com.br/?lang=en`, ou servindo o site direto em inglês). Depende do site em outras línguas.

## Comandos sem implementação (respondiam "temporariamente desativado")

Implementados na v0.6.0 (10/12/2026).

- [x] `cookie.top`: ranking de cookies comidos, doados ou recebidos
- [x] `dungeon.rank`: ranking da dungeon por nível ou vitórias
- [x] `profile.setbadge`: salva a badge, que aparece na frente do nome nos rankings
- [x] `profile.setcity`: o `%wt` sem cidade usa a cidade salva
- [x] `profile.setcolor`: salva até 10 cores, que aparecem no `%color`
- [x] `stalker.firstfollow` (`ff`): não tem como funcionar (a Twitch não deixa mais ver os follows de ninguém). Agora explica isso em vez de dizer "temporariamente desativado"
- [x] `tools.rafk`: retoma o AFK até 2 minutos depois de voltar (guardado em memória, então se perde se o bot reiniciar nesse intervalo)

## Dependências externas quebradas ou frágeis

- [ ] **Follows da Twitch.** O endpoint antigo foi removido em 2023, e isso afeta:
  - `stalker.followage`. O endpoint novo, *Get Channel Followers*, só mostra se um usuário segue o canal quando o bot é moderador do canal ou tem autorização do streamer.
  - A regra de "mínimo de 50 seguidores" do `misc.join`. Passou a usar o `total` do endpoint novo, que é público.
  - Na migração, o `followage` passou a responder "ou eu não sou moderador do canal para conferir" quando a Twitch devolve a lista vazia.
- [x] **Dicio** (`services/dicio.py`): faz raspagem de HTML por `http://` e quebra se o layout do site mudar. Os métodos `meaning`, `etymology`, `word_class` e `synonyms` usam variáveis inexistentes (`page`, `etymology`); hoje só `exists` é usado pelos jogos. (v0.21.1: HTTPS, conferência da página, reserva no Dicionário Aberto)
- [x] **Google Translate não oficial** (`deep-translator`): parou em 10/12/2026 (o Google bloqueou o IP). Desde a v0.8.1 o `%t` cai para o MyMemory (sem chave, limite diário por IP) quando o Google falha.
- [x] **CoinAPI**: o plano gratuito ficou bem limitado. Trocada pela AwesomeAPI (sem chave) na v0.8.0.
- [x] **Wit.ai**: os lembretes com data dependiam dele. Desde a v0.8.0 o bot lê tempo e data sozinho; o Wit.ai fica só como reserva, se houver chaves.
- [x] **OpenWeather**: o `%wt` pedia chave. Desde a v0.8.0 usa o Open-Meteo, sem chave (o OpenWeather continua valendo se `WEATHER_KEY` estiver preenchida).
- [ ] **Dashbot**: o serviço existe no código, mas nunca é chamado (TODO em `bot.global_after_invoke`).
- [ ] **Genius + Spotify**: só servem para o jogo "complete a letra", que está comentado em `cogs/games.py`.

## Infraestrutura

- [x] **Python 3.9** não recebe mais suporte. Projeto movido para 3.11+ (Docker usa 3.12).
- [x] **TwitchIO 2.4 → 3.3**: migrado (EventSub por websocket + envio pela API). Testado ao vivo em 09/12/2026 (OAuth, entrada no canal e `%ping`); os demais comandos ainda não foram testados ao vivo.
- [ ] **Selo "Chat Bot"**: as mensagens saem com o token de usuário do bot (`Context.send/reply` em `ext/commands.py`), que só exige `user:write:chat`. Com o token do app o bot ganharia o selo, mas cada streamer teria que autorizar `channel:bot` ou dar moderador.
- [ ] **Escala de canais**: cada canal é uma inscrição EventSub no websocket do bot. A Twitch limita as inscrições por websocket; para centenas de canais, migrar para *conduits* (`AutoBot` da TwitchIO 3).
- [ ] **Testes (`tests/`) desatualizados**: já estavam fora de sincronia com o código antes da migração (`MockBot` sem `listeners`, testes de Dashbot com outra assinatura) e fazem *mock* de internals da TwitchIO 2 e do aiohttp antigo. Precisam ser reescritos.
- [x] **DynamoDB + Redis → SQLite**: tudo fica em `db/braybotinho.db` (tabelas separadas para cookies, dungeons, pets, lembretes, casamentos etc.). Os lembretes agendados saíram do Redis para a tabela `scheduled_reminders`. O código antigo está guardado em `legado/dynamodb-redis/`.
- [x] **Backup do banco**: `scripts/backup.py` + rclone para o Google Drive, agendado pelo cron (passo a passo no README). Falta configurar no servidor quando ele existir.
- [ ] Os dados antigos (cookies, levels, pets, casamentos) não estão acessíveis. O bot novo começa do zero.
- [x] O nome "Bobotinho" foi trocado por BrayBotinho no código (v0.20.0). Ele continua só nos créditos ao bot original e em `legado/`.

## Bugs pequenos

- [x] `profile.setcolor`: o texto de uso foi copiado do `setcity`. Corrigido.
- [x] `dungeon.level`: `%level fulano` mostrava a classe de quem digitou o comando (e quebrava se essa pessoa nunca tinha jogado). Corrigido.
- [x] `tools.remind` com "on"/"at": usava a variável `date` antes de defini-la (`UnboundLocalError`). Corrigido; a data do Wit.ai agora é convertida para UTC (antes o fuso era descartado e o lembrete saía 3h depois).
- [x] `tools.remind`: `lstrip("in ")` tirava letras soltas do começo da mensagem ("in 2h nada" virava "ada"). Trocado por `removeprefix`.
- [x] `tools.routine_remind`: dava `return` no primeiro lembrete futuro. Agora é `break`.
- [x] `tools.routine_remind`: a regra dos lembretes atrasados há mais de 1h nunca era aplicada (`date - now`). Agora, em vez de descartar, o lembrete vira um lembrete comum, entregue quando a pessoa falar no chat.
- [x] `tools.routine_remind`: a mensagem marcava o destinatário duas vezes ("@fulano, @fulano deixou um lembrete"); agora mostra quem deixou. Também não quebra mais se um dos usuários não existir.
- [x] Lembretes agendados para alguém cujo último canal está offline ficavam na fila para sempre. Depois de 1h de atraso viram lembretes comuns.
- [x] `bot.global_before_invoke`: `content.replace(...)` descartava o resultado. Corrigido na migração.
- [x] `rand.jokenpo`: comparava tupla com lista e só respondia no empate; vitória e derrota nunca saíam. Corrigido no teste ao vivo (09/12/2026).
- [x] `misc.help` / `misc.site`: sem `SITE_URL` mandavam o link quebrado `/docs/help`. Agora o `%help` lista as categorias e `%help <categoria>` lista os comandos.
- [x] Caractere invisível U+034F (7TV/BTTV para burlar "mensagem repetida") virava argumento (ex.: `%fa` respondia "@͏ é um canal inválido"). Agora é removido junto com U+E0000 e outros de largura zero.
- [x] Comandos que dependem de chave (`%dolar`, `%currency`, `%wt`, `%remind ... in/on/at`) agora avisam que o comando ainda não foi configurado quando a chave não está no `.env`.
