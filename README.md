[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg?logo=python)](https://www.python.org)
[![TwitchIO](https://img.shields.io/badge/TwitchIO-3-9146FF.svg?logo=twitch)](https://twitchio.dev)
[![License](https://img.shields.io/badge/license-AGPL%20v3-yellow.svg)](https://github.com/Brayman4k/braybotinho/blob/main/LICENSE)
[![Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

# BrayBotinho

Bot brasileiro e gratuito para o chat da Twitch, com cookies, dungeon, pets, casamentos, jogos, futebol, memes, lembretes, AFK e mais de 120 comandos. A lista completa está em [`COMANDOS.md`](COMANDOS.md) e no site: **[braybotinho.com.br](https://braybotinho.com.br)**.

## ➕ Coloque o BrayBotinho no seu canal

> ### É de graça e leva 10 segundos:
>
> 1. Abra o chat do bot: **[twitch.tv/braybotinho/chat](https://www.twitch.tv/popout/braybotinho/chat)** (funciona com o canal offline)
> 2. Digite **`%join`**
> 3. Pronto! O bot entra no seu chat na hora. ✅
>
> **Dica:** dê moderador para o bot no seu chat com **`/mod braybotinho`**. Assim o `%followage` funciona, e o bot não cai no limite de mensagens da Twitch.
>
> Para tirar o bot, digite **`%leave`** em qualquer chat em que ele esteja. O canal precisa ter mais de 50 seguidores.

## 📜 A história

O BrayBotinho é uma continuação do **[Bobotinho](https://github.com/leandcesar/bobotinho)**, bot brasileiro para chats da Twitch criado por [@leandcesar](https://github.com/leandcesar). O projeto foi **descontinuado e teve o repositório arquivado em fevereiro de 2023**, e o código parou no tempo: a Twitch mudou a forma de os bots lerem o chat, removeu APIs que ele usava, e as bibliotecas envelheceram.

Nós gostávamos do Bobotinho e quisemos revivê-lo. Como não temos acesso à conta nem aos dados do bot original, ele volta com outro nome e começando do zero, mas com **todas as funcionalidades preservadas**: nenhum comando foi removido. O que ainda não funciona está registrado em [`PENDENCIAS.md`](PENDENCIAS.md), e um mapa do código está em [`MAPA.md`](MAPA.md).

Todo o crédito pelo bot original é do autor do Bobotinho. Este repositório mantém o histórico de commits do projeto original.

## 🆕 Versões

### v0.68.0 (31/12/2026): presentes sem limite para o dono do bot

- **`%give` do dono:** o dono do bot dá quantos cookies quiser, ex.: `%give fulano 50`, sem gastar o cookie diário e sem esperar entre um presente e outro. Esses presentes não contam no ranking de doadores. Para as outras pessoas, nada muda.

### v0.67.0 (30/12/2026): o `%aura` volta às 21h

- **Quanto falta:** quem já farmou no dia vê a hora e o tempo que falta para a próxima aura, ex.: "a próxima sai às 21h (daqui 2h15min)".
- **Mesma hora do cookie:** o `%aura` agora vira às 21h de Brasília, junto com o cookie diário do `%sm`, e não mais à meia-noite.

### v0.66.0 (28/12/2026): tamanho do peixe no `%pescar`

- **Tamanho e raridade:** o `%pescar` diz quanto o peixe mede e se esse tamanho é comum, incomum, raro ou lendário. Um peixe comum também pode vir com um tamanho lendário, mas é bem difícil.
- **Ranking:** os peixes pescados no chat valem no ranking de maiores peixes do jogo [PetPat](https://petpat.braybotinho.com.br), para quem participa dele.

### v0.65.0 (28/12/2026): conquistas, rankings e evolução no perfil

- **Conquistas:** 23 para ganhar usando o bot (comer cookies, subir na dungeon, juntar aura, adotar um pet...). As que faltam aparecem apagadas, com o que fazer e quanto falta. Conquista ganha não se perde, mesmo que o número volte atrás.
- **Título:** cada conquista vira um título, e a pessoa escolhe qual aparece embaixo do nome.
- **Nos rankings:** a posição em cookies, dungeon, aura, medidas e entre os fãs do bot, com link para o ranking completo. Quem usou `%unmention` continua fora deles.
- **Ao vivo agora:** se a pessoa estiver em live, o perfil mostra o jogo e leva ao canal.
- **Últimos 30 dias:** gráfico de comandos por dia, da aura e do XP da dungeon. A aura e o XP começam a ser guardados nesta versão.
- **Dead by Daylight:** o cartão agora alterna entre total, hoje e semana.
- **Compartilhar:** uma imagem com o avatar, o título e os números, pronta para o Discord e as redes, além do link do perfil.

### v0.64.0 (28/12/2026): smurf do Valorant no perfil

- **Smurf:** quem tem uma conta secundária do Valorant ganha um cartão só dela no perfil do site. Vale a do `%setvalorantsmurf` do canal ou a salva em "Editar contas", e dá para tirar do perfil deixando o campo vazio.

### v0.63.1 (28/12/2026): %time de volta

- **`%time`:** o serviço de futebol passou a recusar a consulta de jogos por time, e o comando parava de responder. Agora ele usa os jogos do Brasileirão quando isso acontece, no chat e no perfil.
- **Avatar:** o cabelo aparece debaixo do chapéu do mago, do elmo e do capuz.

### v0.63.0 (28/12/2026): avatar da dungeon, time e jogos no perfil

- **Avatar da dungeon:** o perfil no site mostra um boneco desenhado conforme a classe, com o nível, a barra de XP e a próxima classe. O equipamento muda a cada 10 níveis, e guerreiros, arqueiros e magos ganham asas diferentes conforme o ramo escolhido no nível 30.
- **Personalizável:** quem entra com a Twitch escolhe pele, cabelo, olhos, rosto, o que vai na cabeça, cor da roupa e fundo.
- **Time e jogos:** o time do `%saveteam` (posição, últimos jogos e o próximo), o rank do Valorant e os números do Dead by Daylight. As contas são salvas na própria página, em "Editar contas"; para streamers, já valem as do `%setvalorant` e do `%setdbd`.
- **Mais no "Sobre":** sabre de luz, cores salvas, lugar entre os fãs do bot, servidor de Minecraft do canal e desde quando a conta da Twitch existe.
- **Privacidade:** o perfil da Steam nunca aparece, só os números do jogo, e um servidor de Minecraft com endereço numérico também fica de fora.

### v0.62.1 (28/12/2026): perfis mais organizados

- **Todo perfil tem a mesma estrutura:** topo com foto, aura e comandos usados; as quatro medidas; e os cartões de cookies, dungeon e "Sobre", com o mesmo tamanho. O que a pessoa ainda não tem aparece como um traço, em vez de sumir e mudar tudo de lugar.
- **Foto maior:** clicar na foto, ou em "Ver foto maior", abre a imagem grande.
- **Topo do site:** o botão "Adicionar ao meu canal" não fica mais cortado em janelas de largura média.

### v0.62.0 (28/12/2026): perfis de quem usa o bot

- **Perfil no site:** `braybotinho.com.br/perfil/<nick>` junta, com a foto da Twitch, o que a pessoa já tem no bot: medidas (%penis, %biceps, %boga e %grelo), aura, cookies, dungeon, pets, casamento, casa de Hogwarts e quantos comandos já usou.
- **`%perfil`** manda o link do seu, e `%perfil fulano` o de outra pessoa. Os nomes nos rankings do site também levam ao perfil.
- **Privado quando quiser:** `%perfil privar` no chat, ou um botão no próprio perfil depois de entrar com a Twitch (o login não pede nenhuma permissão). `%perfil abrir` volta atrás. Privar esconde o perfil, mas não tira o nome dos rankings.
- **Só tem perfil quem já usou um comando.** Quem usou `%unmention` começa com o perfil privado.
- **O que nunca aparece,** nem para o dono do perfil: cidade salva, mensagens, canais em que a pessoa fala, lembretes, Pix e sugestões. Os perfis também pedem para ficar fora do Google.

### v0.61.0 (28/12/2026): mais peixes no `%pescar` e visita sem mínimo de pessoas

- **`%pescar`:** agora são até 3 peixes a cada 15 minutos por pessoa, em vez de um por dia. O bot diz quantos ainda dá para pescar e, depois do terceiro, quanto tempo falta.
- **Moedas:** os 5 primeiros peixes do dia vêm com moedas no jogo [PetPat](https://petpat.braybotinho.com.br). Os outros vão só para a coleção.
- **`%petpat`:** a visita não precisa mais de 3 pessoas conversando. Se só uma falar, só ela ganha.

### v0.60.0 (27/12/2026): pescar no chat com o `%pescar`

- **`%pescar`** (ou `%fish`) traz um peixe por dia para a coleção do jogo [PetPat](https://petpat.braybotinho.com.br), com moedas. O bot conta no chat qual peixe veio e se ele é comum, incomum, raro ou lendário.
- **É preciso ter a Twitch conectada ao jogo.** Para quem ainda não conectou, o bot explica como fazer.
- **O link do jogo vai em toda resposta.** Quem pescar de novo no mesmo dia vê o peixe que já pegou.
- **O que o bot conta ao jogo:** o dia e o número na Twitch de quem usou o comando. O jogo só guarda o de quem já entrou nele com a Twitch.

### v0.59.0 (27/12/2026): o `%petpat` sempre mostra o jogo

- **O link em toda resposta:** tudo o que o bot responde ao `%petpat` traz o endereço do jogo [PetPat](https://petpat.braybotinho.com.br).
- **Quem tem pets no bot** faz carinho neles, a qualquer hora.
- **Quem não tem** chama o visitante do dia para o chat. Se ele já estiver lá, o bot diz que ainda dá tempo de conversar e ganhar a visita no jogo.
- **Se a visita já foi embora,** o bot avisa que amanhã tem outra.

### v0.58.0 (27/12/2026): a visita do PetPat sem encher o chat

- **Basta conversar:** o primeiro `%petpat` do dia no canal chama um bichinho do jogo [PetPat](https://petpat.braybotinho.com.br), que fica 10 minutos no chat. Quem conversar nesse tempo ganha uma visita no jogo, sem digitar comando.
- **Três mensagens em vez de trinta:** o comando, um aviso do bot quando o visitante chega e outro quando vai embora. Durante a visita, o bot não responde a outros `%petpat`.
- **Dá tempo de entrar:** o aviso tem o endereço do jogo, e vale entrar com a Twitch até o visitante ir embora.
- **Uma visita por dia em cada canal**, com pelo menos 3 pessoas conversando. Se o chat estiver quieto, dá para chamar de novo mais tarde.
- **Seus pets:** fora da visita, `%petpat` continua fazendo carinho neles.
- **O que o bot conta ao jogo:** o dia e o número na Twitch de quem conversou durante a visita. Depois disso o bot apaga a lista, e o jogo só guarda o de quem já entrou nele com a Twitch.

### v0.57.0 (26/12/2026): o presente do PetPat chega sozinho

- **Sem código para digitar:** quando o chat completa os 15 carinhos, cada pessoa que usou `%petpat` naquele dia ganha uma visita no jogo [PetPat](https://petpat.braybotinho.com.br). Ela chega sozinha à porta do abrigo de quem entrou no jogo com a Twitch.
- **Quem chega depois também ganha:** basta um `%petpat` no mesmo dia.
- **Dá tempo de entrar:** o presente espera 7 dias, e o bot avisa quem ainda não entrou no jogo com a Twitch. É um presente por pessoa por dia, mesmo em várias lives.
- **O que o bot conta ao jogo:** só o número na Twitch de quem fez carinho e o dia. Os dois rodam no mesmo servidor.

### v0.56.0 (24/12/2026): o chat ganha presentes no jogo PetPat

- **%petpat:** agora faz carinho no visitante do dia, um dos 432 bichinhos do jogo [PetPat](https://petpat.braybotinho.com.br), e continua fazendo carinho nos seus pets. São até 3 carinhos por pessoa por dia em cada canal.
- **Presente para o chat todo:** com 15 carinhos no canal, o bot mostra o código do dia. Quem digitar o código nos Ajustes do jogo recebe uma visita na porta. Ele vale no dia e no dia seguinte, pelo horário de Brasília.
- **Sem cadastro:** o jogo e o bot não conversam. Os dois chegam ao mesmo código pela data.
- **Pets em inglês:** `%pet`, `%petbuy`, `%petlist`, `%petname`, `%petpat` e `%petsell` também respondem em inglês nos canais que escolheram essa língua. São 54 comandos agora.

### v0.55.0 (21/12/2026): o bot também fala inglês (fase 1)

- **Língua por canal:** `%idioma en` (ou `%language en`), só para o streamer e os moderadores, ou o botão "Língua do bot no seu canal" no painel. O padrão continua sendo o português, e nada muda para quem já usa o bot.
- **48 comandos em inglês:** os aleatórios (`%coin`, `%choice`, `%roll`, `%rps`, `%8ball`...), os de cookie, os de administração, a maior parte dos de informação e as interações (`%hug`, `%love`, `%fight`, `%tinder`, `%rumor`...), com a ajuda do `%help` e as mensagens de erro. Os outros ainda respondem em português.
- **Conteúdo próprio em inglês:** piadas, frases da sorte e fofocas escritas para o inglês, porque trocadilho não se traduz.
- **Atalhos novos:** `%rps`, `%gossip`, `%language` e `%lang`. O `%fight` aceita "yes" e "no", e o `%jokenpo` aceita "rock", "paper" e "scissors".
- **Para quem mexe no código:** os textos passam pelo `tr("...")` (`braybotinho/ext/i18n.py`), com as traduções em `braybotinho/data/<língua>/textos.json`. Um teste falha se algum texto ficar sem tradução.

### v0.54.1 (20/12/2026): respostas na Kick

- **Correção:** o bot mandava as respostas da Kick como "bot", e nesse modo a Kick ignora o canal e tenta postar no canal da própria conta do bot (dava "404 Not found"). Agora as respostas vão como a conta do bot, no canal de onde veio o comando.

### v0.54.0 (20/12/2026): primeiros passos na Kick (em teste)

- **Ponte com a Kick** (`braybotinho/kick/`), no mesmo processo do bot da Twitch: a Kick manda cada mensagem do chat por webhook para `/kick/webhook`; o bot confere a assinatura RSA da Kick (chave pública buscada na API, nunca fixa no código), responde na hora e trata a mensagem em segundo plano. Mensagens repetidas pela Kick são ignoradas.
- **Comandos liberados nesta fase:** `%ping`, `%piada`, `%killer`, `%moeda`, `%escolha`, `%roll`, `%santuario` e `%boatos` (que sorteia quem falou no chat da Kick). Os outros chegam aos poucos.
- **Dados separados:** quem usa pela Kick fica no banco como `kick:<id>`, sem misturar com a conta da Twitch.
- **Login da conta do bot:** em `/kick/entrar` (OAuth 2.1 com PKCE); só a conta do `KICK_BOT` é aceita. O token fica fora do git e é renovado sozinho.
- **Configuração:** `KICK_CLIENT_ID`, `KICK_CLIENT_SECRET`, `KICK_BOT` e `KICK_CHANNELS` no `.env`. Sem elas, nada da Kick liga. Erros da Kick só vão para o log e não afetam a Twitch.

### v0.53.0 (20/12/2026): %boatos também sorteia quem está só assistindo

- **%boatos com o chat quieto:** se ninguém falou nos últimos 10 minutos, o bot sorteia alguém da lista de viewers da Twitch, deixando de fora os bots conhecidos (Nightbot, StreamElements, Streamlabs, Moobot, Fossabot, bots de visualização e qualquer nome terminado em "bot"), o autor e quem usou o `%unmention`. A lista fica guardada por 1 minuto.
- **Só onde o bot é moderador:** a Twitch só entrega a lista de viewers a moderadores, com a permissão `moderator:read:chatters`, que entrou na lista de permissões do bot (a conta do bot precisa autorizar de novo). Nos outros canais, o comando continua como antes.

### v0.52.0 (20/12/2026): %boatos

- **%boatos** (também `%boato`, `%fofoca` e `%rumor`): sorteia alguém que falou no chat nos últimos 10 minutos e espalha uma fofoca inventada e bem-humorada sobre a pessoa, juntando uma fonte ("o porteiro viu tudo e disse que"), a fofoca e às vezes um final ("(não fui eu que disse)"). São 30 fontes, 70 fofocas e 16 finais em `braybotinho/data/boatos.json`.
- **%boatos @nome** inventa a fofoca sobre uma pessoa escolhida.
- Quem usou o `%unmention` nunca é sorteado nem pode ser escolhido, e o autor do comando não sorteia a si mesmo.

### v0.51.1 (18/12/2026): reconexão do chat mais rápida

- **Correção:** quando a conexão com o chat cai, a TwitchIO abre outra e refaz as inscrições dos canais. O vigia do bot esperava só 1 minuto e, se as inscrições ainda não tinham voltado, fechava essa conexão no meio do caminho e recomeçava do zero, deixando o bot uns 2 minutos sem ouvir o chat. Agora, com uma conexão aberta, ele espera até 3 minutos; sem conexão nenhuma, continua recomeçando depois de 1 minuto.

### v0.51.0 (16/12/2026): %fãs, o ranking de quem mais usa o bot, e %santuario do DBD

- **%fãs** (também `%fas`, `%fans`, `%topfãs` e `%rankfãs`): o top 5 das pessoas que mais usaram comandos do BrayBotinho, somando todos os canais.
- **%fãs canal** mostra só o canal onde o comando foi usado; **%fãs semana**, só os últimos 7 dias (dá para juntar: `%fãs canal semana`); **%fãs @nome**, a posição da pessoa e quantos comandos ela já usou.
- Conta cada comando que o bot respondeu, incluindo os comandos personalizados dos canais; não contam os comandos bloqueados, os barrados pelo tempo de espera, o dono do bot nem o próprio bot. A contagem começa nesta versão.
- **%santuario** (também `%santuário` e `%shrine`): as 4 perks do santuário de segredos do Dead by Daylight da semana, com o personagem de cada uma, o preço em fragmentos e quando ele troca. As perks vêm do dbd.tricky.lol, com os nomes em português da wiki oficial (`braybotinho/data/perks_pt.txt`, 269 perks; as mais novas, que a wiki ainda não traduziu, aparecem em inglês). Os assassinos aparecem pelo título em inglês, como no `%killer`.

### v0.50.1 (16/12/2026): comandos respondidos duas vezes

- **Correção:** depois que a Twitch pedia para o bot trocar a conexão do chat, uma falha da TwitchIO fazia o bot achar que tinha ficado sem conexão e entrar de novo em todos os canais por uma segunda conexão, enquanto a primeira continuava viva. Cada mensagem chegava duas vezes e cada comando era respondido duas vezes. Agora a troca de conexão não perde a conexão nova, e o bot ignora uma mensagem que já tratou, mesmo que ela chegue de novo.

### v0.50.0 (16/12/2026): %dbd com as estatísticas do Dead by Daylight

- **%dbd perfil:** horas jogadas, bloodpoints e, como assassino e como sobrevivente, sacrifícios, mortes, fugas (e quantas pelo alçapão), geradores, curas e partidas perfeitas. O perfil pode ser o link da Steam (`steamcommunity.com/id/nome`), o nome do link ou o número (Steam ID). Também funciona como `%deadbydaylight` e `%dbdstats`.
- **%dbd hoje** e **%dbd semana:** o que a pessoa fez desde a meia-noite ou desde segunda-feira (horário de Brasília). A Steam só dá os totais, então o bot guarda uma foto dos números a cada 15 minutos (só quando mudam) dos perfis salvos nos canais e de quem já foi consultado, e mostra a diferença; para um perfil novo, conta a partir da primeira consulta.
- **%setdbd perfil:** os moderadores salvam o perfil da Steam do streamer; depois, `%dbd` sozinho mostra as estatísticas dele. `%setdbd remover` apaga.
- **De onde vem:** da Steam Web API (chave grátis `STEAM_KEY` no `.env`), atualizada depois de cada partida; se a Steam falhar ou não houver chave, do dbd.tricky.lol, que é uma cópia guardada pelo site (e o bot avisa a data dela). Só funciona com perfis públicos na Steam: quem joga no Epic ou no console fica de fora.
- O `%killer` (ou `%dbdkiller`) continua sorteando um assassino.

### v0.49.1 (16/12/2026): links do tracker.gg e nomes com caracteres especiais no %valorant

- **Links do tracker.gg:** `%setvalorant`, `%setvalorantsmurf` (agora também `%setsmurf`) e o próprio `%valorant` aceitam o link do perfil (`tracker.gg/valorant/profile/riot/nome%23tag/overview`) no lugar do `nome#tag`.
- **RR da semana e do dia:** saía +0 RR para quem a HenrikDev não guarda o histórico (a maioria das contas). Agora o bot soma o RR de cada partida pelo histórico ao vivo das 10 últimas competitivas e, se precisar, completa com o guardado; se ainda faltar o RR de alguma partida do período, mostra só vitórias e derrotas, sem um número errado.
- **Caracteres invisíveis:** o Chatterino e o 7TV põem um caractere invisível no fim de uma mensagem repetida, e ele grudava na tag, fazendo o bot não achar a conta. O bot agora tira esses caracteres antes de procurar. Nomes com letras de outras línguas (como `CRT SraShigure愛#CRT`) já funcionavam e continuam funcionando.

### v0.49.0 (16/12/2026): %valorant semana, kda e hs, e o %valorantsmurf

- **%valorant semana:** vitórias, derrotas e o RR ganho ou perdido desde segunda-feira (horário de Brasília), junto do rank atual.
- **%valorant kda** (ou **hs**): K/D, KDA, a média de abates, mortes e assistências por partida, a porcentagem de tiros na cabeça (HS%) e a taxa de vitórias nas últimas 20 competitivas.
- **%valorantsmurf** (ou %valsmurf, %valosmurf): o mesmo do `%valorant`, com semana, kda e hs, para a conta secundária do streamer. Os moderadores salvam com **%setvalorantsmurf nome#tag** (ou %setvalsmurf, %setvalosmurf), separada da conta principal.
- As palavras valem com o Riot ID salvo do canal (`%valorant semana`) ou com outro jogador, antes ou depois do nome (`%valorant nome#tag kda`). O bot agora olha as últimas 50 competitivas, e trocar de `%valorant` para `semana` ou `kda` no mesmo jogador não gasta consulta nova da API por 5 minutos.

### v0.48.0 (16/12/2026): %valorant com o rank, o placar do dia e a última competitiva

- **%valorant nome#tag:** mostra o rank do Valorant em português (ex.: Imortal 2), o RR, quanto ganhou ou perdeu na última partida, a posição no ranking (para quem está lá), o maior rank, as vitórias e derrotas do dia com o RR ganho ou perdido desde a meia-noite (horário de Brasília) e a última competitiva (vitória ou derrota, placar, agente, mapa e K/D/A), com o link do perfil no tracker.gg. Procura primeiro no servidor do Brasil e, se não achar, na região da conta.
- **%setvalorant nome#tag:** os moderadores salvam o Riot ID do streamer; depois, `%valorant` sozinho mostra o rank dele. `%setvalorant remover` apaga.
- **De onde vem:** a Riot não libera a API oficial do Valorant para bots, então o bot usa a API da HenrikDev (grátis, com chave `HENRIK_KEY` no `.env`, limite de 30 consultas por minuto; cada `%valorant` gasta 3). Cada resultado fica guardado por 5 minutos.

### v0.47.0 (16/12/2026): %redflag com mais frases e sorteada a cada uso

- **%redflag:** agora sorteia uma red flag nova a cada uso (antes era uma por pessoa por dia) e não repete as 40 últimas do canal. A lista passou de 20 para 90 frases, e saiu a do áudio de bicicleta.

### v0.47.0 (16/12/2026): página /apoiar, Pix que vira cookies de presente

- **Página /apoiar:** quem apoia o bot por Pix ganha 10 cookies de presente por real, direto na conta. A pessoa entra com a Twitch (um login que não pede permissão nenhuma, só para saber em qual conta pôr os cookies), escolhe o valor (de R$ 1 a R$ 500), e a página mostra o QR Code e o Pix copia e cola. Quando o pagamento cai, os cookies chegam sozinhos e o apoio entra no ranking de apoiadores.
- **Como o pagamento é conferido:** o Pix passa pelo Mercado Pago. O bot só dá os cookies depois de consultar o próprio Mercado Pago e ver que aquela cobrança foi paga com o valor certo, e cada cobrança credita uma vez só, mesmo com aviso repetido. Cada pessoa pode pedir até 5 Pix por hora.
- **Liga com o .env:** a página só funciona com `MP_ACCESS_TOKEN` no `.env` (aplicação de Checkout Transparente com a API de Orders do Mercado Pago, com o Webhook do tópico "Order" apontando para `/painel/api/apoio/aviso`); sem o token, mostra "em breve" e o link do pixgg.
- **No site:** o "Apoiar" do menu e o botão "Apoiar e ganhar cookies" da página inicial levam à página nova; o Pix com mensagem pelo pixgg continua como outra opção.
- **Site:** as cores de erro e de sucesso passam a existir também no modo claro (os erros do painel apareciam na cor do texto).

### v0.46.0 (15/12/2026): %loja de centímetros, forca mostra a palavra e %ed mais firme

- **%loja e %comprar:** uma loja de cookies (também como `%lojinha` e `%shop`), 100 cookies por 1cm, só para você mesmo: aumentar ou diminuir o `%penis`, o `%biceps` e a `%boga` (`%comprar penis+`, `%comprar biceps+ 3`, `%comprar diminuir boga`). A medida comprada aparece no comando (com "+3cm da loja") e conta nos rankings do chat e do site. Há limites: %penis de 1 a 40cm, %biceps de 15 a 70cm e %boga de 1 a 20cm. Como `%loja` agora é do bot, o exemplo de comando personalizado do `%addcmd` e do painel passou a ser `%agenda`.
- **Forca:** quando ninguém acerta (acabou o tempo ou as tentativas), o bot mostra qual era a palavra. O tempo para mandar cada letra subiu de 30 para 60 segundos.
- **%ed:** a dungeon continua ouvindo só a resposta de quem chamou o comando. Agora, responder com `%ed 1` ou chamar `%ed` de novo enquanto a pergunta está aberta não abre outra dungeon por cima da primeira.

### v0.45.0 (15/12/2026): o bot volta sozinho quando a conexão com o chat cai, e %wt com estado

- **Conexão com o chat:** em 15/12, a Twitch pediu uma troca de conexão, a troca falhou e o bot ficou umas 4 horas sem ouvir o chat, achando que estava em todos os canais. Agora ele confere a cada 30 segundos se a conexão com o chat está aberta; se ficar 1 minuto sem ela, fecha o que sobrou e entra de novo em todos os canais, sem precisar reiniciar.
- **%wt com estado:** o %wt aceita a sigla do estado como o %previsao (`%wt barbacena, mg`, `%wt barbacena mg`, `%wt barbacena/mg`). Antes, "mg" era lido como código de país (Madagascar) e o bot não achava a cidade. Siglas que não são estado continuam valendo como país (`%wt toledo, es`), e a mensagem de erro agora explica os dois jeitos.

### v0.44.0 (14/12/2026): %promo com o link curto do site de ofertas

- O `%promo` passa a mostrar o link curto do site de ofertas do Promo 4K (ofertas.braybotinho.com.br), que leva direto à loja. Assim dá para saber quantas pessoas da live abriram a oferta.
- Enquanto o site de ofertas não estiver ligado, o `%promo` continua mostrando o link do post no canal, como antes.

### v0.43.0 (14/12/2026): %promo mostra a oferta do canal de promoções

- Novo comando `%promo`: responde com a oferta de tecnologia e games mais recente do canal de promoções, com o título, o preço (quando tem) e os links. Se não houver oferta recente, convida para o canal.
- Funciona só no canal do dono do bot; nos outros canais, o bot não responde nada. Ele também fica quieto se o dono ainda não configurou o canal de promoções.
- Nada muda para os outros comandos.

### v0.42.0 (13/12/2026): estatísticas por canal para o dono do bot

- Na página **Estatísticas** do painel, o dono do bot ganha um filtro de canal: o próprio canal, **todos os canais** somados ou qualquer canal onde o bot está. Com "Todos os canais", aparece também o gráfico **por canal**, com os canais em ordem de comandos usados ou de mensagens no chat (segue a escolha do gráfico por dia).
- Cada streamer continua vendo só o próprio canal: o servidor recusa pedidos de outros canais de quem não é o dono.

### v0.41.0 (12/12/2026): estatísticas do canal no painel

- Página **Estatísticas** no painel, com os números de 7, 30 ou 90 dias: comandos usados, mensagens no chat e quantas pessoas conversaram; um gráfico por dia (de comandos ou de mensagens, com os valores ao passar o mouse e uma tabela para quem prefere); os 10 comandos mais usados e as 10 pessoas que mais conversaram.
- O bot passa a contar as mensagens do chat por pessoa e por dia em cada canal (só a quantidade, não o texto), gravadas em lote junto com o resto da atividade. Os comandos já eram contados desde a v0.38.0.

### v0.40.0 (11/12/2026): mensagens automáticas e menu no painel

- **Mensagens automáticas:** até 10 por canal, criadas no painel. O bot manda cada uma a cada 5 minutos a 2 horas, mas só se o chat teve um mínimo de mensagens desde a última vez (5 por padrão) e, se o streamer quiser, só com a live no ar. Sai no máximo uma por canal por vez, e nada sai com o bot pausado. Cada mensagem tem um interruptor para pausar sem apagar e aceita `{canal}` e `{aleatorio}`.
- **Menu no painel:** as partes do painel (Canal, Comandos, Personalizados, Mensagens automáticas, Rankings e, para o dono, Sugestões e bugs) viraram páginas separadas num menu lateral, que acompanha a rolagem. No celular, o menu vira uma faixa de abas no topo. O endereço guarda a página aberta (por exemplo, `/painel#comandos`).

### v0.39.0 (11/12/2026): comandos personalizados

- Cada canal pode ter até 100 **comandos personalizados** (`%loja`, `%discord`, `%regras`…) com a resposta que quiser. Eles são criados no painel do site, que mostra uma prévia da resposta, ou pelos mods no chat com **`%addcmd <nome> <resposta>`**, **`%editcmd`** e **`%delcmd`**.
- Variáveis na resposta: `{usuario}` (quem usou), `{alvo}` (quem foi marcado, ou quem usou), `{texto}` (o que veio depois do comando), `{contador}` (quantas vezes já foi usado), `{canal}` e `{aleatorio}` (1 a 100, ou `{aleatorio:1-6}`).
- Cada comando tem tempo de espera próprio (5 segundos por padrão) e pode ficar só para o streamer e os mods; quem não pode usar ou está na espera fica sem resposta. Os comandos do bot têm prioridade: não dá para criar um com o nome de um que já existe. O `%discord` deixou de ser atalho do `%site` para ficar livre para os canais.

### v0.38.1 (11/12/2026): lista de comandos do painel redesenhada

- A lista de comandos do painel agora é dividida por categoria: cada uma abre e fecha, mostra quantos comandos tem e quantos estão desligados, e tem o interruptor da categoria inteira no cabeçalho (o bloco separado de categorias saiu).
- Interruptores no lugar dos botões “Ligado/Desligado”, o limite de cada comando aparece como etiqueta, e filtros para ver só os desligados ou só os que têm limite. A busca abre as categorias com resultados.
- No celular, os blocos do painel não passam mais da largura da tela.

### v0.38.0 (11/12/2026): painel com categorias, limites e sugestões

- **Colocar o bot pelo painel:** quem entrou no painel com a Twitch adiciona o bot ao próprio canal com um botão, sem digitar `%join` (a regra dos 50 seguidores continua valendo).
- **Categorias:** o streamer liga e desliga uma categoria inteira de comandos (Jogos, Zoeira, Futebol…) de uma vez. Administração e Miscelânea ficam sempre ligadas.
- **Quem pode começar jogos:** só o streamer e os mods (o padrão) ou qualquer pessoa.
- **Servidor de Minecraft** salvo pelo painel, o mesmo do `%setmc`.
- **Limites por comando:** tempo de espera entre um uso e outro no canal e máximo de usos por dia (zera à meia-noite, horário de Brasília). Quem bate no limite recebe um aviso uma vez; o streamer e os mods não têm limite.
- **Uso dos comandos:** o bot passa a contar quantas vezes cada comando foi usado por dia em cada canal (é a base do limite diário e das futuras estatísticas do painel).
- **Sugestões e bugs:** o `%suggest` e o `%bug` agora guardam a mensagem no banco, e o dono do bot vê tudo no painel. Antes elas dependiam de um webhook do Discord que não estava configurado, e se perdiam. O webhook (`DISCORD_WEBHOOK_URL`) continua opcional, como aviso extra.

### v0.37.0 (11/12/2026): perguntas com IA

- **`%pergunta`** (`%duvida`, `%pesquisa`, `%p`, `%?`): responde perguntas simples em até duas frases, em português. Usa a API gratuita da **Groq** (`GROQ_KEY`, modelos `openai/gpt-oss-120b` e `qwen/qwen3.8-27b`) e, quando ela bate no limite do plano grátis, a do **Google Gemini** (`GEMINI_KEY`, modelos `gemini-3.5-flash-lite` e `gemini-3.1-flash-lite`). O limite grátis é por modelo (na Groq, 1.000 perguntas por dia cada), então o bot passa de um para o outro sozinho; as listas podem ser trocadas com `GROQ_MODEL` e `GEMINI_MODEL`, separadas por vírgula. Sem nenhuma chave, o comando avisa que está desligado.
- A IA não tem acesso à internet: para notícias e dados em tempo real ela diz que não sabe. Ela é instruída a recusar temas ofensivos ou contra as regras da Twitch, e um filtro de termos barra perguntas e respostas ofensivas antes de irem ao chat.
- Tempo de espera de 20 segundos por pessoa; o streamer pode desligar com `%disable pergunta` ou pelo painel.

### v0.36.1 (11/12/2026): aviso nos jogos

- Os jogos (`%quempokemon`, `%forca` e os outros da categoria Jogos) continuam começando só pelo streamer e pelos moderadores, mas agora o bot **avisa** quem tentou sem permissão, em vez de ficar calado (no máximo um aviso a cada 30 segundos por pessoa).
- O dono do bot (`DEV_NICK`) pode começar jogos em qualquer canal.

### v0.36.0 (10/12/2026): painel do streamer, %topbits, %topsubgifts e aura acumulada

- **Painel do streamer** (`/painel` no site): o streamer entra com a conta da Twitch e, sem comandos, liga ou pausa o bot no canal e desliga os comandos que não quer (o mesmo do `%stop`, `%start`, `%disable` e `%enable`), além de ver os rankings de bits e de subs de presente. **Não é preciso entrar para usar o bot**: o painel só adiciona funções. A Twitch pede só para ver o ranking de bits e as assinaturas do canal; "Desconectar a conta" apaga e revoga a autorização. O painel roda dentro do bot (só em `127.0.0.1`, atrás do Caddy) e liga com `PAINEL_SECRET` e `SITE_URL` no `.env`; o endereço `SITE_URL/painel/callback` precisa estar cadastrado no app do dev.twitch.tv.
- **`%topbits`** (`%rankbits`, `%topcheers`, `%maisbits`): quem mais deu bits no canal, desde sempre ou `hoje`, `semana`, `mes` e `ano`. Usa o histórico completo da Twitch.
- **`%topsubgifts`** (`%topgifts`, `%topsubs`, `%rankgifts`, `%maissubs`): quem presenteou mais subs entre os que estão ativos agora (a Twitch não mostra o histórico de presentes).
- Os dois só funcionam depois que o streamer entra no painel; antes disso, o bot explica como liberar.
- **Aura acumulada**: o `%aura` soma os pontos de cada dia num saldo. A primeira vez no dia farma (ou perde) a aura do dia; as outras mostram o que já foi farmado e o saldo. **`%rankaura`** (`%topaura`) mostra quem tem mais (ou menos) aura no canal ou em todos (`geral`), e o site ganhou a aba de aura nos rankings.

### v0.35.0 (10/12/2026): comandos de zoeira

Nova categoria **Zoeira**, no estilo do `%love` e do `%hate`: o resultado de cada pessoa fica fixo durante o dia e muda à meia-noite. Todos aceitam um nome (`%larp fulano`) ou, sozinhos, falam de quem usou. Quem optou por não ser mencionado fica de fora.

- **`%larp`**: de quem a pessoa está larpando hoje ("gamer profissional que nunca passou do ouro", "ex-jogador de futebol (jogou no recreio)"...) e o nível de larp, de 0 a 100%.
- **`%roast`**: uma zoada do bot na pessoa, entre 100 diferentes. Este é o único que muda a cada uso, e não repete nenhuma das 40 últimas zoadas do canal.
- **`%aura`**: quantos pontos de aura a pessoa ganhou ou perdeu hoje (de −10.000 a +10.000) e o motivo.
- **`%delulu`**: quanto a pessoa está iludida, de 1 a 100%, com um comentário.
- **`%redflag`**: uma red flag da pessoa, sorteada a cada uso.
- **`%sigma`**: se a pessoa é sigma, alfa, beta, NPC, gigachad... e a justificativa.

### v0.34.0 (10/12/2026): dias no %math e os canais na home

- **`%math` com dias**: a conversão de tempo agora vai de dias a segundos e volta: `%math 100 horas para dias` (dá "4,1667 dias (4d04h)"), `%math 2 dias para horas`, `%math 1 dia e 2 horas para minutos`, `%math 1000000 segundos para dias`.
- **Canais na home do site**: a seção "Já está nestes canais" mostra os 12 maiores canais que usam o bot, com a foto e o número de seguidores na Twitch, do maior para o menor. O servidor atualiza a lista a cada hora (`scripts/site_data.py canais`, junto dos rankings), sem contar o canal do próprio bot.
- **Página com todos os canais**: o botão "Ver todos os canais", embaixo da seção da home, abre `/canais`, a lista completa com busca pelo nome.

### v0.33.0 (10/12/2026): casa de alguém e "já tenho" na loja do Fortnite

- **`%casa fulano`** mostra no chat de qual casa de Hogwarts a pessoa é (`%casa eu` ou `%minhacasa` mostram a sua). Sozinho, `%casa` continua mostrando as casas do canal, igual a `%casas`. Quem optou por não ser mencionado não aparece.
- **Emojis das casas no site**: o ranking de casas mostra 🦁 🐍 🦅 🦡 ao lado de cada nome, iguais aos do chat.
- **"Já tenho" na loja do Fortnite**: cada cartão tem um botão para marcar o item como seu. "Selecionar vários" marca ou desmarca vários de uma vez (inclusive todos da lista filtrada), e "Esconder os que já tenho" tira os seus da lista. Fica salvo só no seu navegador, e vale também quando o item volta à loja outro dia, porque cada item agora tem uma identificação fixa.
- **`%math` converte tempo**: horas, minutos e segundos em qualquer direção, em português: `%math 2 horas para minutos`, `%math 5400 segundos para horas` (dá "1,5 horas (1h30min)"), `%math 1h30 para minutos` e `%math 1:02:03 para segundos`. É feito no próprio bot, sem depender da API de contas.

### v0.32.1 (10/12/2026): cotações com reserva

- A AwesomeAPI passou a recusar pedidos sem chave quando passam de um limite, e o `%dolar`, o `%euro`, o `%libra`, o `%bitcoin`, o `%ethereum` e o `%currency` davam erro. Agora, quando ela recusa, o bot usa a Coinbase (moedas e criptomoedas) e a ExchangeRate-API (moedas), as duas sem chave, e só volta a tentar a AwesomeAPI 10 minutos depois. Cada cotação fica guardada por 4 horas, já que o comando é pouco usado.

### v0.32.0 (10/12/2026): selo de Chat Bot

- O bot tenta falar com o token do aplicativo, que dá o **selo de Chat Bot** da Twitch. Ele aparece nos canais onde o bot é moderador (ou onde o streamer autorizou `channel:bot`).
- Onde a Twitch recusa, o bot volta a falar como antes, com o token de usuário, e só tenta de novo naquele canal uma hora depois. Nenhuma mensagem se perde por causa do selo. No canal do próprio bot o selo nunca aparece, então lá ele nem tenta.
- `CHAT_BADGE=0` no `.env` desliga a tentativa.
- **Modo escuro no site:** segue o tema do aparelho, e o botão de lua ou sol no topo troca e grava a escolha no navegador. As cores foram refeitas para fundo escuro, com o mesmo lilás, e mantêm o contraste de leitura. O tema é aplicado antes de a página aparecer, para não piscar claro. No celular, o botão do topo fica só "Adicionar", para caber ao lado do botão de tema.
- **Animações:** na home, o chat do topo monta a conversa em ordem, o mascote entra como um adesivo sendo colado (e balança quando o mouse passa) e os três passos sobem quando chegam na tela. Nas abas de rankings, lançamentos, jogos grátis, Fortnite e comandos, a lista nova entra com um deslize curto. Com "reduzir movimento" ligado no aparelho, tudo aparece pronto, sem animação.
- [Loja do Fortnite](https://braybotinho.com.br/fortnite): os itens aparecem em lotes de 48, e o próximo lote entra sozinho quando a rolagem chega perto do fim (ou pelo botão "Mostrar mais"). A busca, os tipos e a ordenação continuam valendo para a loja inteira. Os pacotes que trazem carro aparecem também em "Carros".
- [Jogos grátis](https://braybotinho.com.br/gratis): o preço original aparece riscado e cada jogo tem a imagem dele ao lado do nome, as categorias embaixo (da Steam, ou do IGDB traduzidas) e o preço em reais: o oficial da loja no Brasil (Steam pelo número do jogo, GOG pelo catálogo, ou a Steam pelo nome; a Epic bloqueia acesso automático), ou o preço em dólar convertido pela cotação do dia, marcado com ≈ (Frankfurter, do Banco Central Europeu, ou ExchangeRate-API, as duas sem chave). O nome leva direto à loja (ou ao sorteio) onde o jogo está de graça, sem passar pelo GamerPower. Nas listas de jogos (da semana, top jogos e por ano), o nome também leva direto à loja: Steam, Epic, GOG, PlayStation, Xbox ou Nintendo, nessa ordem, com as páginas em português quando a loja tem; a etiqueta do lado diz qual é. Sem loja conhecida, o link vai para o IGDB. A lista vai do mais caro para o mais barato (o `%jogosgratis` no chat continua com os 5 mais populares). As listas por data e de jogos grátis deixam de destacar os 3 primeiros, que só fazem sentido nos rankings.

### v0.31.1 (10/12/2026): desligamento sem falha, de verdade

- A causa do "status=1" em todo reinício era o servidor web interno da TwitchIO, que sai com `GracefulExit` (código 1) ao receber o sinal de parada. Agora isso conta como saída normal.

### v0.31.0 (10/12/2026): ranking de apoiadores e rankings em páginas

- **[Ranking de apoiadores](https://braybotinho.com.br/ranking/apoiadores)**: do mês (o padrão), do ano e de todos os tempos. Mostra só a ordem, quem apoiou mais primeiro, nunca os valores.
- Os apoios são registrados pelo dono do bot no chat: `%addapoio <nick> <valor>` (ex.: `%addapoio fulano 10,50`) e `%delapoio <nick>` para apagar o último. A resposta não repete o valor. Esses comandos ficam fora da lista de comandos e do `%help`.
- Rankings longos em páginas de 25 nomes, com busca por nome (já estava no ar desde a v0.30.0).

### v0.30.0 (10/12/2026): jogos grátis, anos nos tops e ordem na loja do Fortnite

- **[Jogos grátis](https://braybotinho.com.br/gratis)** ganhou página própria no menu, fora dos lançamentos. O `%jogosgratis` manda o link novo.
- **Top jogos, filmes e animes**: além de semana, mês e ano, dá para escolher qualquer ano desde 2000 (os 20 mais bem avaliados de cada um, atualizados toda semana).
- **[Loja do Fortnite](https://braybotinho.com.br/fortnite)**: ordenar por nome, tipo, preço, saindo em breve, lançados há menos tempo e raridade. Cada item mostra a raridade.
- **Rankings**: as abas de cookies viraram "Quem mais comeu", "Quem mais doou" e "Quem mais recebeu" (o aviso de vazio das doações indica o `%give`); a dungeon ganhou "Mais derrotas"; o canal se escolhe digitando parte do nome; as classificações aparecem com o emoji, como no chat.
- O botão do site agora diz "Adicionar ao meu canal".
- O site também responde em www.braybotinho.com.br.
- Rankings longos ficam em páginas de 25 nomes, com busca: quem procura o próprio nome vê em que posição está. Cada ranking agora leva até 1000 nomes para o site.
- O servidor passa a contar as visitas do site, sem cookies e sem guardar o IP inteiro. O relatório sai com `scripts/visitas.py` (páginas mais abertas, abas vistas, de onde as pessoas vieram e visitas por dia).

### v0.29.1 (10/12/2026): desligamento sem falha

- O bot agora trata o sinal de parada do sistema e sai com código 0. Antes, todo reinício aparecia como falha no systemd, mesmo fechando tudo direito.
- Nas páginas de lançamentos, só o nome do jogo, filme ou anime é link, não a linha inteira.
- Os jogos das listas de lançamentos ganham um botão para a página na Steam, quando o jogo está lá (o dado vem do IGDB).
- As abas de lançamentos e de rankings trocam de lista sem recarregar a página, e cada lista já vista fica guardada: voltar a ela é instantâneo.

### v0.29.0 (10/12/2026): loja do Fortnite

- **`%lojafortnite`** (atalhos: fortnite, lojafn, itemshop): as novidades da loja do Fortnite de hoje, com preço em V-Bucks. Com um nome (`%lojafortnite master chief`), diz se o item está à venda, por quanto e até quando.
- **[Loja do Fortnite no site](https://braybotinho.com.br/fortnite)**: a loja inteira com imagens, busca e filtros (novos hoje, skins, pacotes, gestos, músicas...). Os dados vêm do fortnite-api.com, gratuito e sem chave, e são atualizados de hora em hora.

### v0.28.0 (10/12/2026): páginas de lançamentos e desligamento limpo

- **[Lançamentos no site](https://braybotinho.com.br/lancamentos/jogos)**: jogos da semana (e da próxima), top jogos, estreias nos cinemas, top filmes, jogos grátis por loja e top animes, com até 20 itens e link para cada um. As listas são atualizadas de hora em hora pelo `scripts/site_data.py lancamentos`.
- `%jogos`, `%topjogos`, `%filmes`, `%topfilmes`, `%jogosgratis` e `%topanime` continuam com o top 5 no chat e agora terminam com o link da lista completa.
- O bot desliga sem erros: a conexão do Genius agora é fechada, o Bugsnag só liga com `BUGSNAG_KEY` e o desligamento não roda duas vezes.

### v0.27.0 (10/12/2026): dados salvos, previsão do tempo e paradas do mundo

- **`%saveteam`** (atalhos `%settime`, `%setteam`, `%savetime`, `%salvartime`, `%definirtime`): salve o seu time do coração e o `%time` (ou `%meutime`) sem nada mostra como ele está.
- **`%setmc`** (moderadores): salve o servidor de Minecraft do canal e qualquer um vê se ele está online só com `%mc`.
- **`%hora`** sem nada mostra a hora da sua cidade salva com `%savecity` (quem não salvou continua vendo Brasília).
- **`%previsao`**: previsão do tempo de 4 dias de qualquer cidade do Brasil, pelo CPTEC/INPE (via BrasilAPI). Sem nada, usa a cidade salva.
- **`%topmusicas`** de outros lugares: `mundo`, 19 países (`japão`, `eua`, `coreia`...), `mulheres` e as do ano (`2025`), pelas listas oficiais do Deezer. `%topmusicas paises` mostra a lista.
- **`%fornada`** (atalhos `%proximocookie`, `%proximafornada`): diz se o seu cookie diário está disponível e quanto falta para a próxima fornada. Quando o cookie de hoje já foi usado, o aviso agora diz a hora (21h de Brasília) em vez de "amanhã".
- Banco de dados: as colunas novas (time e servidor de Minecraft) são criadas sozinhas ao iniciar.

### v0.26.0 (10/12/2026): exemplos, tradutor e calculadora mais fáceis

- **Categorias novas**: Futebol (`%brasileirao`, `%champions`, `%libertadores`, `%liga`, `%time`) e Curiosidades (`%curiosidade`, `%wiki`, `%hoje`, `%significado`, `%ddd`, `%lua`). `%help <categoria>` agora sempre lista a categoria; para explicar um comando de mesmo nome, use `%help %comando`.
- **`%t` entende o nome dos idiomas**: `%t inglês->japonês good night`, `%t ->inglês bom dia` ou `%t para espanhol eu te amo`, além das siglas (`%t en->ko thank you`). `%t idiomas` lista os idiomas e as siglas.
- **`%math` do jeito brasileiro**: aceita `x`, `×`, `÷` e vírgula nos decimais, `15% de 200`, `raiz(144)` e conversões com "para" (`%math 10 km para mi`). O resultado vem com vírgula. Novos atalhos: `%calcular` e `%conta`.
- **Exemplos de uso** em 27 comandos (`%remind`, `%afk`, `%meme`, `%wt`, `%f1`, `%fa` e outros): aparecem no site, em "Ver exemplos", e o `%help <comando>` mostra dois deles e o link para o resto.
- `%choice` separa por vírgula e por "ou" ao mesmo tempo (`%choice pizza, sushi ou lasanha`); `%stock` explica que os cookies são a moeda de vários comandos.
- A lista de comandos (`COMANDOS.md` e o site) agora é gerada direto do código, por `scripts/comandos_md.py`.

### v0.25.2 (10/12/2026): atalhos mais fáceis de ler

- Atalhos e modo de uso dos comandos no site agora aparecem em etiquetas maiores e em negrito.
- A lista da página inicial começa com uma seleção de comandos para começar, sem nenhuma categoria marcada (clicar de novo numa categoria desmarca).
- Na página de todos os comandos, clicar numa categoria leva o título dela para o alto da tela.

### v0.25.1 (10/12/2026): site mais fácil de usar

- **"Colocar no meu canal"** abre uma janelinha com o passo a passo e um botão que copia o `%join` e abre o chat do bot: é só colar e apertar Enter. (A Twitch não deixa abrir o chat com a mensagem já escrita.)
- Na página de comandos, a categoria escolhida fica marcada, e o "Ver todos os comandos" da página inicial já abre na categoria que estava aberta.
- A barra de busca e categorias não fica mais presa no topo ao rolar a página.

### v0.25.0 (10/12/2026): rankings completos no site

- **Os rankings mandam o link do ranking completo**: `%top`, `%rank`, `%rankpenis`, `%rankboga`, `%rankgrelo`, `%rankbiceps` e `%casas` continuam mostrando o top 5 no chat e, com `SITE_URL` no `.env`, terminam com o link da página do ranking no site (com o canal e a ordem certos).
- **Páginas novas no site**: [todos os comandos](https://braybotinho.com.br/comandos), com atalhos e modo de uso, e [rankings](https://braybotinho.com.br/ranking/cookies) de cookies, dungeon, casas de Hogwarts e dos comandos de medida, com filtro por canal e por maiores ou menores.
- O `%help` agora aponta para a página de comandos. Os comandos de lançamentos (`%jogos`, `%filmes`, `%topanime` e afins) voltaram a mostrar o top 5 sem link, porque essas listas ainda não têm página no site.
- Site: favicon sem fundo, os atalhos de volta na lista de comandos e o passo de dar moderador deixou de ser opcional.

### v0.24.0 (10/12/2026): site e visual novo

- **Site [braybotinho.com.br](https://braybotinho.com.br)**: como colocar o bot no canal, todos os comandos com busca (sem ligar para acentos), os rankings de cookies e da dungeon atualizados a cada 5 minutos, e como apoiar com Pix. O site fica na pasta `site/`, é só HTML, CSS e JavaScript, e roda no mesmo servidor do bot.
- **`scripts/site_data.py`** gera os dados do site: a lista de comandos (a partir do `COMANDOS.md`), os rankings (do banco) e o apoio (do `.env`). No servidor, um timer do systemd roda a cada 5 minutos.
- **Visual do bot**: mascote robô lilás, foto de perfil, banner e banner offline da Twitch, na pasta `marca/`. O mascote foi gerado com IA; o banner e o resto foram montados em código, então o texto pode ser trocado à vontade (`marca/twitch/*.html`).

### v0.23.0 (10/12/2026): `%emote` e `%curiosidade`

- **`%emote <nome>`** (`%7tv`, `%emotes`): procura um emote do 7TV e manda o link, com quem criou e se é animado. Procura primeiro nos emotes ativos do canal, depois nos globais do 7TV e só então no site todo, preferindo o nome exato (a busca geral do 7TV traz muitas cópias). Sem nome, diz quantos emotes do 7TV o canal tem e sorteia um.
- **`%curiosidade`** (`%fato`, `%sabiaque`, `%vocesabia`): uma curiosidade aleatória. Vem em inglês e o bot traduz. Se a tradução falhar, manda em inglês mesmo.
- Os dois têm testes (agora são 93).

### v0.22.1 (10/12/2026): testes automáticos em dia

- Os testes antigos eram do Bobotinho original e quase todos quebravam: chamavam serviços que mudaram, APIs que saíram e partes do TwitchIO que não existem mais na versão 3.
- Agora são 83 testes que rodam em cerca de 1 segundo, sem internet e sem conectar na Twitch: cada site consultado é simulado, e um pedido para um site sem resposta simulada faz o teste falhar.
- Cobrem os comandos novos (`%loteria`, `%pais`, `%hora`, `%meme`, `%brasileirao`, `%time`, `%libertadores`, `%significado`, `%ddd`, `%steam`, `%mc`, `%apoiar`, `%followage`), o `%love` e o `%hate` do dia, os rankings por canal, a conferência do `%dicio` com o dicionário reserva, a gravação em lote da v0.22.0 e a troca do banco antigo pelo novo.
- **`%botinfo`**: dizia que o bot estava em 0 canais e somava cada atalho como um comando à parte (400 em vez de 126). Agora mostra os canais e os comandos de verdade.
- O GitHub roda os testes sozinho a cada envio, na aba Actions.

### v0.22.0 (10/12/2026): menos gravações no banco a cada mensagem

- Antes, a cada mensagem do chat, o bot lia a ficha inteira de quem falou (cookies, pets, lembretes, casamentos...) e regravava tudo no banco, mesmo sem nenhum comando.
- Agora o nome, a última mensagem, o canal e a cor ficam guardados na memória e são gravados juntos a cada 5 segundos, num único comando que mexe só nesses campos. A ficha inteira só é lida quando a pessoa tem um AFK ou lembretes pendentes, ou quando usa um comando.
- No teste, isso deixou o trabalho por mensagem cerca de 36 vezes mais leve. É o primeiro passo para o bot aguentar muitos canais.
- Também corrige um risco de perder dados: se alguém criasse um lembrete para uma pessoa no exato momento em que ela falava no chat, a regravação podia apagar o lembrete.
- Ao desligar normalmente, o que ainda não foi gravado é salvo. Se o processo for encerrado à força, perdem-se no máximo os últimos 5 segundos de "última mensagem", e nada de cookies, pets ou lembretes.

### v0.21.1 (10/12/2026): conferência de palavras mais segura

- **`%maiorpalavra` e `%maispalavras`**: a conferência das palavras no Dicio ficou mais segura:
  - Agora usa HTTPS e só aceita a palavra quando a página do Dicio é a de uma palavra de verdade. Antes, uma página de erro do site contava como palavra válida.
  - Se o Dicio sair do ar, a conferência passa para o Dicionário Aberto. Se os dois falharem, o jogo avisa que ficou sem resultado em vez de dar a vitória a qualquer palavra.
  - As palavras são conferidas até 5 por vez e ficam guardadas, então o resultado sai mais rápido.
- Corrigidas as partes do leitor do Dicio que usavam variáveis inexistentes (significado, classe, etimologia e sinônimos).

### v0.21.0 (10/12/2026): %apoiar

- **`%apoiar`** (`%apoio`, `%pix`, `%doar`, `%doacao`, `%donate`, `%contribuir`, `%apoie`): mostra como apoiar o projeto com uma doação. A chave Pix e o link de doação ficam no `.env` (`SUPPORT_PIX` e `SUPPORT_URL`). Enquanto nenhum dos dois estiver definido, o bot só agradece. Use a chave aleatória do Pix, porque ela aparece no chat para todo mundo.

### v0.20.2 (10/12/2026): %followage avisa quando o bot não é moderador

- **`%followage`**: quando o bot não é moderador do canal, ele avisa que precisa ser e mostra o comando `/mod braybotinho`, em vez de dizer que a pessoa não segue o canal. A Twitch só mostra os follows de um canal para os moderadores dele.
- **`%join`**: ao entrar num canal novo, o bot lembra que precisa de moderador para o `%followage` funcionar.

### v0.20.1 (10/12/2026): %meme com "/"

- **`%meme`**: o `/` também separa as linhas de texto (`%meme drake estudar / jogar`), além do `|`.
- A lista completa dos 209 modelos, com os apelidos em português, está em [MEMES.md](MEMES.md). O bot manda o link quando alguém usa um modelo que não existe.

### v0.20.0 (10/12/2026): o código agora se chama BrayBotinho

- O pacote Python passou de `bobotinho` para **`braybotinho`**, e a classe do bot de `Bobotinho` para **`BrayBotinho`**. Para rodar: `python -m braybotinho`.
- O banco padrão passou a ser `db/braybotinho.db`. Quem já tinha o `db/bobotinho.db` não precisa fazer nada: o bot renomeia o arquivo sozinho na primeira vez que abrir.
- Os backups passam a se chamar `braybotinho-AAAAMMDD-HHMMSS.db.gz`, e as cópias antigas (`bobotinho-...`) continuam entrando na limpeza automática.
- O nome Bobotinho continua nos créditos ao bot original e no código antigo guardado em `legado/`.

### v0.19.0 (10/12/2026): memes

- **`%meme <modelo> <texto de cima> / <texto de baixo>`** (`%memes`): gera a imagem de um meme e manda o link. Aceita os modelos do Memegen e apelidos em português, como `namorado`, `pombo`, `cerebro` e `tudobem`.

### v0.18.0 (10/12/2026): loterias, países, hora pelo mundo e futebol europeu

- **`%loteria`** (`%megasena`, `%lotofacil`, `%quina`, `%milionaria`): o último resultado das Loterias Caixa, se acumulou e a estimativa do próximo prêmio. Funciona com Mega-Sena, Lotofácil, Quina, Lotomania, Dupla Sena, Timemania, Dia de Sorte e +Milionária.
- **`%pais <nome>`**: bandeira, capital, região, línguas, moeda, área e população, pela API de países do IBGE.
- **`%hora <cidade>`** (`%fuso`): que horas são agora em qualquer cidade do mundo e a diferença para Brasília.
- **`%libertadores`** e **`%champions`**: o campeão, os próximos jogos ou os últimos resultados.
- **`%liga <campeonato>`**: o top 5 da Premier League, La Liga, Serie A, Bundesliga, Ligue 1, Liga Portugal, Eredivisie, Championship ou da fase de liga da Champions.

### v0.17.0 (10/12/2026): times, dicionário, DDD, lua, Steam e Minecraft

- **`%time <time>`** (`%clube`, `%meutime`): posição, pontos, campanha, saldo, os últimos 5 jogos e o próximo jogo de um time da Série A. Entende apelidos como mengão, verdão, timão, galo, furacão e fogão.
- **`%brasileirao z4`**: a zona de rebaixamento. A tabela agora vem do football-data.org, com fallback para a TheSportsDB sem a chave.
- **`%significado <palavra>`** (`%dicionario`, `%def`): até 3 significados pelo Dicionário Aberto.
- **`%ddd <número>`**: o estado e as cidades de um DDD, com a capital primeiro (BrasilAPI).
- **`%lua`** (`%fasedalua`): a fase da lua, quanto está iluminada e quando é a próxima lua cheia. É calculada no próprio bot, sem API.
- **`%steam <jogo>`** (`%preco`): o preço em reais na Steam, com o desconto quando está em promoção.
- **`%mc <servidor>`** (`%minecraft`): se um servidor de Minecraft está online, quantos jogadores tem e a versão. Use `%mc <servidor> bedrock` para servidores Bedrock (mcstatus.io).

### v0.16.0 (10/12/2026): amor e ódio do dia

- **`%love`** e **`%hate`**: a porcentagem fica fixa durante o dia e muda à meia-noite (horário de Brasília). Cada dia tem o seu valor. A porcentagem do `%tinder` segue a mesma regra.

### v0.15.1 (10/12/2026): %hate aleatório

- **`%hate`**: a porcentagem de ódio agora é sorteada a cada uso.

### v0.15.0 (10/12/2026): %hate e atalhos em português

- **`%hate`** (`%odio`, `%ódio`, `%rivalidade`): o contrário do `%love`, com a porcentagem de ódio entre duas pessoas. A porcentagem é sorteada a cada uso (desde a v0.15.1).
- **Atalhos em português** para os comandos que só tinham nome em inglês: `%forca`, `%abraco`, `%beijo`, `%tapa`, `%cafune`, `%luta`, `%briga`, `%casar`, `%divorciar`, `%casamento`, `%amor`, `%clima`, `%tempo`, `%traduzir`, `%lembrete`, `%dado`, `%moeda`, `%escolha`, `%bola8`, `%numero`, `%ajuda`, `%comandos`, `%presente`, `%cookies`, `%foto`, `%cor`, `%maiorpalavra`, `%maispalavras`, `%dungeon`, `%nivel`, `%sugestao` e `%visto`.
- **`%wiki` e `%hoje`** configurados: o contato que a Wikimedia exige é o link deste repositório.

### v0.14.0 (10/12/2026): Brasileirão, músicas e Wikipédia

- **`%brasileirao`** (`%tabela`): os 5 primeiros do Brasileirão, com pontos e os últimos 5 jogos (✅➖❌). Quando o campeonato acaba, mostra o campeão. Usa a chave pública de teste da TheSportsDB, que só traz o top 5.
- **`%topmusicas`** (`%hits`): as 5 mais tocadas no Brasil agora, pelo Deezer.
- **`%musica <nome>`** (`%música`, `%som`): artista, álbum, duração e link do Deezer para ouvir.
- **`%wiki <assunto>`**: resumo do artigo da Wikipédia em português, com o link.
- **`%hoje`** (`%nestedia`): algo que aconteceu num dia como hoje na história.
- O `%wiki` e o `%hoje` precisam do `BOT_CONTACT` no `.env`: a Wikimedia exige que todo bot informe um link ou e-mail de contato.
- **`%toba`**: novo atalho do `%boga` (e `%ranktoba` para o ranking).

### v0.13.1 (10/12/2026): correção no %chapeu

- O anúncio da casa no `%chapeu` não usa mais o 🎩, que a Twitch mostrava como `:tophat:`.

### v0.13.0 (10/12/2026): Harry Potter e Star Wars

- **`%chapeu`** (`%chapéu`): quiz do Chapéu Seletor. São 4 perguntas sorteadas de 8, com respostas embaralhadas, e você responde com o número. A casa fica salva, e `%chapeu refazer` faz o quiz de novo.
- **`%casas`**: quantas pessoas do canal estão em cada casa. Com `geral`, mostra todos os canais.
- **`%casa fulano`**: de qual casa a pessoa é (`%casa eu` ou `%minhacasa` para a sua).
- **`%hp <personagem>`**: casa, origem, patrono, varinha e ator, tudo em português. Também entende nomes da tradução brasileira, como Edwiges, Bichento e Almofadinhas.
- **`%feitico`** (`%feitiço`): um feitiço aleatório ou procurado pelo nome, com a descrição traduzida (77 feitiços).
- **`%sw <personagem>`** (`%starwars`): espécie, planeta natal, altura, ano de nascimento e episódios (I a VI).
- **`%sabre`** (`%sabredeluz`): a cor do sabre de luz de alguém. Cada pessoa tem sempre a mesma cor, e as raras (roxo, branco, laranja e o Sabre Negro) aparecem menos.

### v0.12.0 (10/12/2026): nomes, Marvel e gatinhos

- **`%nome <nome>`**: quantas pessoas no Brasil têm o nome, em que década ele bombou e quantos são homens e mulheres (Censo 2010 do IBGE).
- **`%topnomes`** (`%ranknomes`): os nomes mais comuns do Brasil. Aceita década (`1990`, `90`, `anos90`) e `homens`/`mulheres`, em qualquer ordem: `%topnomes 90 mulheres`.
- **`%marvel`** (`%mcu`): quantos dias faltam para o próximo filme ou série da Marvel e qual vem depois. Com a chave do TMDB, os títulos saem em português.
- **`%gato`** (`%gatinho`, `%cat`): foto aleatória de um gatinho 🐱. O `%sadcat` continua igual.

### v0.11.3 (10/12/2026): piadas novas

- Três piadas novas no `%piada`: a da plantinha muda, a do atum e a do Pão-tera Negra.

### v0.11.2 (10/12/2026): %piada

- **`%piada`** e **`%piadas`** viraram atalhos do `%joke`, com uma piada nova na lista. A JokeAPI só tem duas piadas em português, e uma delas já estava na lista, por isso não virou uma API.

### v0.11.1 (10/12/2026): pokequiz mais longo

- **`%quempokemon`**: agora sai uma dica por minuto. Se ninguém acertar, a resposta sai 3 minutos depois da última dica (5 minutos no total).

### v0.11.0 (10/12/2026): rankings por canal, Pokémon, F1, animes e mais

- **Rankings por canal**: `%rankpenis`, `%rankboga`, `%rankgrelo` e `%rankbiceps` agora mostram só quem usou o comando no canal. Com **`geral`** mostram todos os canais. As opções se combinam em qualquer ordem: `%rankpenis geral`, `%rankpenis reverso geral`. Quem já estava nos rankings entrou no ranking do último canal em que falou. O `%top` dos cookies e o `%rank` da dungeon continuam gerais.
- **`%jogosgratis`** (`%gratis`, `%freegames`): jogos que estão de graça agora na Steam, na Epic e na GOG, com o preço normal e até quando vale. Também aceita `steam`, `epic`, `gog`, `itch`, `pc`, `celular`, `console` e `todos`.
- **`%pokemon <nome|número>`** (`%pokedex`, `%dex`): tipo, altura, peso, geração e imagem. Sem nada depois, mostra um Pokémon aleatório.
- **`%quempokemon`** (`%qep`, `%pokequiz`): jogo "Quem é esse Pokémon?". São três dicas, uma por minuto (tipo e geração, primeira letra, nome com metade das letras). Se ninguém acertar, a resposta sai 3 minutos depois da última dica. Quem acertar primeiro ganha 1 cookie 🍪. Como os outros jogos, só mods e o streamer podem começar.
- **`%feriado`** (`%feriados`): o próximo feriado nacional, quantos dias faltam e se dá para emendar, mais os dois seguintes.
- **`%f1`** (`%formula1`): a próxima corrida no horário de Brasília, com a classificação e a sprint. Também aceita `%f1 pilotos`, `%f1 equipes` e `%f1 ultima` (pódio da última corrida). Fora da temporada, mostra o campeão.
- **`%anime <nome>`**: nota, formato, ano, episódios (ou quando sai o próximo), gêneros e link.
- **`%topanime`** (`%topanimes`): os mais bem avaliados da temporada, com `ano` e `geral` como opções.

### v0.10.1 (10/12/2026): semana que vem

- **`%filmes proxima`** e **`%jogos proxima`** mostram as estreias e os lançamentos da semana que vem. Também aceitam `próxima semana` e `semana que vem`.

### v0.10.0 (10/12/2026): estreias de filmes

- **`%filmes`** (`%estreias`, `%lancamentosfilmes`): filmes que estreiam nos cinemas do Brasil nesta semana, os mais populares primeiro (relançamentos de clássicos ficam de fora).
- **`%topfilmes`** (`%rankfilmes`): filmes mais bem avaliados da semana, do mês ou do ano, com nota de 0 a 10: `%topfilmes`, `%topfilmes mes`, `%topfilmes ano`. Para entrar, o filme precisa de pelo menos 10, 50 ou 500 votos, conforme o período.
- Os dois usam o TMDB, que precisa de uma chave gratuita (`TMDB_KEY` no `.env`). Seguem as mesmas regras do `%jogos` e do `%topjogos`.

### v0.9.1 (10/12/2026): %biceps

- **`%biceps`** (`%bíceps`, `%braco`, `%braço`): no estilo do `%penis`, mostra o bíceps (20 a 55 cm) com classificação: frango 🐔, normal 🙂, marombeiro 💪, bombado 🏋️ ou monstro 🦍.
- **`%rankbiceps`** (`%topbiceps`): ranking de quem já usou o `%biceps`, com as mesmas opções dos outros rankings (`menores`, `reverso`).

### v0.9.0 (10/12/2026): lançamentos de jogos

- **`%jogos`** (`%lancamentosjogos`): jogos que lançam nesta semana (segunda a domingo), os mais aguardados primeiro.
- **`%topjogos`** (`%rankjogos`): jogos mais bem avaliados da semana (últimos 7 dias), do mês (últimos 30 dias) ou do ano (desde 1º de janeiro): `%topjogos`, `%topjogos mes`, `%topjogos ano`. A nota (0 a 100) junta crítica e jogadores; para entrar, o jogo precisa de pelo menos 1, 3 ou 20 avaliações, conforme o período.
- Os dois usam o IGDB, que é da Twitch e funciona com o mesmo app do bot, sem chave nova. Como nos rankings, mostram 5 jogos no chat, ou 3 e o link quando houver site. Uso limitado a uma vez a cada 30 segundos por canal.

### v0.8.3 (10/12/2026): %dollar

- **`%dollar`**: novo atalho do `%dolar`, com a grafia em inglês.

### v0.8.2 (10/12/2026): %wt no mundo todo

- **`%wt`** só achava cidades do Brasil (o bot colocava ", br" em toda busca). Agora procura no mundo todo: `%wt paris`, `%wt tóquio`, `%wt nova york`. Quando o nome existe no Brasil e fora, prefere a cidade brasileira (`%wt toledo` dá Toledo, PR); para escolher outro país, use o código dele: `%wt toledo, es`.

### v0.8.1 (10/12/2026): %t de volta

- **`%t`** parou porque o Google passou a bloquear as traduções do bot (página de "tráfego incomum"). Agora, quando o Google falha, o bot traduz pelo MyMemory, gratuito e sem chave. A tradução também deixou de travar o bot enquanto espera a resposta.

### v0.8.0 (10/12/2026): sem chaves de API

- **`%dolar`, `%euro`, `%libra`, `%bitcoin`, `%ethereum` e `%currency`** agora usam a AwesomeAPI, gratuita e sem chave (a CoinAPI ficou guardada em `legado/coinapi/`). `%currency` com uma moeda que não existe avisa em vez de dar erro.
- **`%wt`** usa o Open-Meteo, também sem chave. Com `WEATHER_KEY` no `.env`, continua usando o OpenWeather.
- **`%remind`** entende tempo e data sozinho, sem o Wit.ai: `in 2h30min`, `in 2 horas e 15 minutos`, `on amanhã às 10h`, `at 25/12 18h`, `on 18h` (hoje, ou amanhã se já passou). Só a data lembra às 9h. O fuso é o de Brasília (`BOT_TIMEZONE` no `.env` para mudar). O Wit.ai fica como reserva, se as chaves estiverem configuradas.
- Nova dependência: `tzdata`, para o fuso funcionar também no Windows.

### v0.7.0 (10/12/2026): badge nos rankings e %killer

- A badge do **`%setbadge`** agora aparece na frente do nome em todos os rankings (`%rankpenis`, `%rankboga`, `%rankgrelo`, `%top` e `%rank`).
- **`%killer`** (`%dbdkiller`): sorteia um dos 45 killers do Dead by Daylight, com o nome do personagem quando o jogo tem um. Lista em `braybotinho/data/killers.txt`, atualizada até The Terrifier (patch 10.3, novembro de 2026).

### v0.6.0 (10/12/2026): comandos que estavam desativados

- **`%top`** (`%topcookie`): ranking de cookies comidos, doados (`%top doados`) ou recebidos (`%top recebidos`).
- **`%rank`** (`%rankdungeon`, `%topdungeon`): ranking da dungeon por nível ou por vitórias (`%rank vitorias`).
- **`%setcity`**: salva sua cidade, e o `%wt` sem nada passa a usar ela.
- **`%setcolor`**: salva até 10 cores, que aparecem no `%color`. `%setcolor limpar` apaga.
- **`%setbadge`**: salva um emoji como badge. `%setbadge remover` tira.
- **`%rafk`** (`%rgn`, `%rwork` etc.): retoma o AFK até 2 minutos depois de voltar, sem zerar o tempo.
- **`%ff`**: a Twitch não permite mais ver os follows de ninguém, então agora o comando explica isso.
- Rankings de cookies e da dungeon deixam de fora quem usou `%unmention` e mostram os nomes sem `@`.
- Corrigido o `%level fulano`, que mostrava a classe de quem digitou o comando.

### v0.5.1 (10/12/2026): correções

- **`%remind ... on/at`** (lembrete com data) não quebra mais, e o horário respeita o fuso. **`%remind ... in`** não come mais letras do começo da mensagem.
- **Lembretes agendados** atrasados mais de 1 hora (bot fora do ar ou canal desligado) viram lembretes comuns, entregues quando a pessoa falar no chat, em vez de ficarem presos na fila. A mensagem agora mostra quem deixou o lembrete.
- **`%dolar`, `%currency`, `%wt` e `%remind` com tempo** avisam que ainda não foram configurados quando falta a chave da API, em vez de "ocorreu um erro".
- Texto de uso do `%setcolor` corrigido.

### v0.5.0 (09/12/2026): %grelo

- **`%grelo`**: no mesmo estilo do `%penis` e do `%boga`, mostra o tamanho do grelo (1 a 12 cm) com classificação de tímido a "maior que meu pau". Pedido do chat do gatolloxx.
- **`%rankgrelo`** (`%topgrelo`): ranking de quem já usou o `%grelo`, com as mesmas opções dos outros rankings (`menores`, `reverso` etc.).
- Os rankings aceitam também `reverso` para inverter a ordem.

### v0.4.0 (09/12/2026): rankings

- **`%rankpenis`** (`%toppenis`) e **`%rankboga`** (`%topboga`): ranking do maior para o menor entre quem já usou o próprio comando: `%penis` entra no `%rankpenis` e `%boga` entra no `%rankboga` (quem só foi marcado por outra pessoa não entra; quem usou `%unmention` fica de fora). Sem emoji no ranking, porque a Twitch trocava o 🍆 por `:eggplant:`. Com `menores` (ou `reverso`) a ordem inverte: `%rankpenis menores` e `%rankboga reverso`. Por enquanto mostram o top 5 no chat; quando `SITE_URL` estiver configurado, mostram o top 3 e o link do ranking completo no site (`/ranking/penis` e `/ranking/boga`). Os nomes aparecem sem `@` para não notificar ninguém. Uso limitado a uma vez a cada 30 segundos por canal.

### v0.3.0 (09/12/2026): o bot sabe ir embora

- **`%leave`** (atalhos `%part`, `%sair` e `%disconnect`): o streamer tira o bot do próprio canal, mandando o comando no próprio chat ou em qualquer chat em que o bot esteja. O canal sai do cadastro; os dados dos usuários (cookies, pets etc.) continuam. Para voltar, basta `%join`. O dono do bot pode tirar qualquer canal com `%leave <canal>`.
- **`%sadcat`**: 21 das 341 fotos tinham sido apagadas do Imgur e o bot mandava link quebrado. Saíram da lista (ficaram 320), e o script `scripts/check_sadcats.py --prune` refaz essa limpeza quando precisar.
- **`%boga`**: no estilo do `%penis`, mostra o diâmetro (1 a 13 cm) com classificação de apertadinho a arrombado. Sempre o mesmo valor para a mesma pessoa; quem usou `%unmention` não pode ser alvo.

### v0.2.0 (09/12/2026): primeiro comando novo

- **`%tinder`** (atalhos `%match` e `%crush`): sorteia alguém que falou no chat nos últimos 10 minutos e mostra se deu match, com a mesma compatibilidade do `%ship`. Quem usou `%unmention` nunca é sorteado. Primeiro comando criado no BrayBotinho, que não existia no Bobotinho.
- **[`COMANDOS.md`](COMANDOS.md)**: lista de todos os comandos, atalhos e como usar.
- **Mensagem repetida:** a Twitch recusa a mesma mensagem duas vezes em 30 segundos; o bot agora reenvia com um caractere invisível, em vez de ficar sem responder.
- **`%join`** não dá mais erro quando o webhook do Discord não está configurado.

### v0.1.0 (09/12/2026): o renascimento

- **TwitchIO 2.4 → 3.3.** O bot lê o chat pelo EventSub (websocket) e responde pela API da Twitch, em vez do IRC antigo.
- **Login oficial da Twitch (OAuth).** No primeiro start o bot mostra um link para autorizar a conta dele; o token fica salvo e é renovado sozinho.
- **DynamoDB + Redis → SQLite.** Todos os dados ficam num único arquivo (`db/braybotinho.db`), sem custo e sem serviço externo. O código antigo está guardado em [`legado/dynamodb-redis/`](legado/dynamodb-redis/README.md).
- **Backup diário** do banco para o Google Drive (`scripts/backup.py` + rclone).
- **Fila de envio por canal**, para não estourar o limite de mensagens da Twitch.
- **`%followage`** adaptado à API de seguidores de 2023 (o bot precisa ser moderador do canal para conferir).
- **`%help`** lista categorias e comandos direto no chat (`%help jogos`), sem depender de site.
- Correções: `%jokenpo` só respondia em caso de empate; caracteres invisíveis enviados por extensões de chat (7TV/BTTV) viravam argumento de comandos.
- Python 3.11+.

## 💻 Tecnologias

- [**TwitchIO 3**](https://twitchio.dev/en/latest/): biblioteca Python assíncrona para a API da Twitch e o EventSub
- [**SQLite**](https://docs.python.org/3/library/sqlite3.html): banco de dados num arquivo local, já incluso no Python
- [**aiohttp**](https://docs.aiohttp.org/en/stable/): cliente/servidor HTTP assíncrono

## 🧰 Serviços externos (opcionais)

Sem chave nenhuma (escolhidas na lista [public-apis](https://github.com/public-apis/public-apis)):

- [**Open-Meteo**](https://open-meteo.com/): clima e busca de cidades (`%weather`/`%wt`, `%hora`), gratuito para uso não comercial
- [**AwesomeAPI**](https://docs.awesomeapi.com.br/api-de-moedas), com [Coinbase](https://docs.cdp.coinbase.com/coinbase-app/docs/api-exchange-rates) e [ExchangeRate-API](https://www.exchangerate-api.com/docs/free) de reserva: cotações (`%dolar`, `%euro`, `%bitcoin`, `%currency`)
- [**GamerPower**](https://www.gamerpower.com/api-read): jogos de graça (`%jogosgratis`), sem chave
- [**PokéAPI**](https://pokeapi.co/): Pokémon (`%pokemon`, `%quempokemon`), sem chave
- [**BrasilAPI**](https://brasilapi.com.br/): feriados nacionais e DDDs (`%feriado`, `%ddd`), sem chave
- [**Jolpica F1**](https://github.com/jolpica/jolpica-f1): Fórmula 1 (`%f1`), sucessora da Ergast, sem chave
- [**AniList**](https://docs.anilist.co/): animes (`%anime`, `%topanime`), sem chave
- [**IBGE**](https://servicodados.ibge.gov.br/api/docs/nomes): nomes do Censo 2010 (`%nome`, `%topnomes`), sem chave
- [**When is the next MCU film**](https://www.whenisthenextmcufilm.com/): próxima estreia da Marvel (`%marvel`), sem chave
- [**Cataas**](https://cataas.com/): fotos de gatos (`%gato`), sem chave
- [**HP-API**](https://hp-api.onrender.com/): personagens de Harry Potter (`%hp`), sem chave
- [**SWAPI**](https://swapi.info/): personagens de Star Wars (`%sw`), sem chave
- [**football-data.org**](https://www.football-data.org/): Brasileirão, Libertadores, Champions e ligas europeias (`%brasileirao`, `%time`, `%libertadores`, `%champions`, `%liga`), com chave gratuita (`FOOTBALL_DATA_KEY` no `.env`)
- [**TheSportsDB**](https://www.thesportsdb.com/): tabela do Brasileirão quando não há a chave do football-data.org, com a chave pública de teste
- [**Deezer**](https://developers.deezer.com/api): músicas (`%topmusicas`, `%musica`), sem chave
- [**Wikipédia**](https://pt.wikipedia.org/): resumos e "neste dia" (`%wiki`, `%hoje`), sem chave, mas com `BOT_CONTACT` no `.env`
- [**Dicionário Aberto**](https://dicionario-aberto.net/): significados (`%significado`), sem chave
- [**Steam**](https://store.steampowered.com/): preços em reais (`%steam`), API pública da loja, sem chave
- [**mcstatus.io**](https://mcstatus.io/): servidores de Minecraft (`%mc`), sem chave
- [**Loterias Caixa**](https://loterias.caixa.gov.br/): resultados das loterias (`%loteria`), API pública do portal, sem chave
- [**Memegen**](https://memegen.link/): memes (`%meme`), sem chave
- [**IBGE Países**](https://servicodados.ibge.gov.br/api/docs/paises): países em português (`%pais`), sem chave
- [**IGDB**](https://api-docs.igdb.com/): lançamentos e notas de jogos (`%jogos`, `%topjogos`), com o mesmo app da Twitch do bot
- [**7TV**](https://7tv.app/): emotes do canal, globais e a busca do site (`%emote`), sem chave
- [**Useless Facts**](https://uselessfacts.jsph.pl/): curiosidades aleatórias em inglês, traduzidas pelo bot (`%curiosidade`), sem chave
- **Google Tradutor** (não oficial, via `deep-translator`) e, quando o Google bloqueia, [**MyMemory**](https://mymemory.translated.net/doc/spec.php): tradução (`%t`, `%curiosidade`)

Os lembretes com tempo e data (`%remind me in 2h ...`, `%remind me on amanhã às 10h ...`) são lidos pelo próprio bot, sem serviço externo.

Opcionais, só funcionam com a chave correspondente no `.env`:

- [**TMDB**](https://developer.themoviedb.org/docs): estreias e notas de filmes (`%filmes`, `%topfilmes`). Chave gratuita em themoviedb.org → Configurações → API, no `.env` como `TMDB_KEY`
- [**OpenWeather**](https://openweathermap.org/): se `WEATHER_KEY` estiver preenchida, o `%wt` usa ele no lugar do Open-Meteo
- [**Wit.ai**](https://wit.ai/): reserva para os lembretes, usada só quando o bot não entende o tempo ou a data
- [**math.js**](https://api.mathjs.org/): calculadora (`%math`)
- [**The Color API**](https://www.thecolorapi.com/): nomes de cores (`%color`)
- [**Bugsnag**](https://www.bugsnag.com/): monitoramento de erros
- [**Dashbot**](https://www.dashbot.io/): análise de conversas (não usado no momento)

## 🏁 Antes de começar

Você vai precisar de:

- uma conta na [**Twitch**](https://twitch.tv/) para o bot;
- [**Python 3.11+**](https://www.python.org/) e [**pip**](https://pip.pypa.io/en/stable/).

```bash
$ python3 --version
$ pip3 --version
```

## 🔒 App da Twitch e OAuth

1. Crie um app em [**dev.twitch.tv/console/apps**](https://dev.twitch.tv/console/apps):
   - **OAuth Redirect URL:** `http://localhost:4343/oauth/callback`
   - **Category:** Chat Bot
   - **Client Type:** Confidential

   Anote o **Client ID** e gere um **Client Secret**.
2. Descubra o **ID numérico** da conta do bot e da sua conta (é o `id` retornado pela API `GET /helix/users?login=<nome>`).
3. Copie `.env.template` para `.env` e preencha:

```
BOT_CLIENT_ID=seu-client-id
BOT_SECRET=seu-client-secret
BOT_ID=id-numerico-do-bot
DEV_ID=seu-id-numerico
DEV_NICK=seu-nick
```

4. Na primeira execução o bot ainda não tem token. Ele mostra no log um link `http://localhost:4343/oauth?scopes=...`. Abra esse link **logado na Twitch com a conta do bot** e autorize. O token fica salvo em `.tio.tokens.json` (não versionado) e é renovado automaticamente.

> Para rodar num servidor sem domínio: autorize uma vez no seu PC e copie o `.tio.tokens.json` para o servidor.

## 💾 Backup do banco (Google Drive)

O banco é um único arquivo SQLite (`db/braybotinho.db`). O script `scripts/backup.py` faz uma cópia consistente (mesmo com o bot rodando), confere a integridade, compacta, guarda as últimas 7 cópias em `db/backups/` e, se `BACKUP_REMOTE` estiver preenchido, envia para o Google Drive pelo [rclone](https://rclone.org). Só usa a biblioteca padrão do Python, então roda direto no servidor (fora do Docker).

1. Instale o rclone no servidor: `sudo -v ; curl https://rclone.org/install.sh | sudo bash`
2. Crie o acesso ao Drive com `rclone config`:
   - `n` (novo remote), nome `gdrive`, tipo `drive`;
   - `client_id`/`client_secret` em branco;
   - scope `drive.file` (o rclone só enxerga os arquivos que ele mesmo criou, não o resto do seu Drive);
   - em "Use web browser to automatically authenticate?" responda `n` (servidor sem navegador). Ele mostra um comando `rclone authorize "drive" "..."`: rode esse comando **no seu PC** (com o rclone instalado), faça login na conta Google e cole no servidor o token que aparecer.
3. No `.env`: `BACKUP_REMOTE=gdrive:braybotinho-backups`
4. Teste: `python3 scripts/backup.py` e confira a pasta `braybotinho-backups` no Drive.
5. Agende uma vez por dia (4h da manhã) com `crontab -e`:

```
0 4 * * * cd /caminho/do/projeto && /usr/bin/python3 scripts/backup.py >> db/backups/backup.log 2>&1
```

No Drive ficam as cópias dos últimos 30 dias (`BACKUP_REMOTE_KEEP_DAYS`).

**Restaurar:** pare o bot, baixe a cópia (`rclone copy gdrive:braybotinho-backups/braybotinho-AAAAMMDD-HHMMSS.db.gz db/backups/`), apague `db/braybotinho.db-wal` e `db/braybotinho.db-shm` se existirem e rode `gunzip -c db/backups/braybotinho-AAAAMMDD-HHMMSS.db.gz > db/braybotinho.db`.

## ▶️ Como rodar


### 🏠 Opção 1: com `make`

```bash
$ make install
$ make run
```

### 🐋 Opção 2: com `docker`

É preciso ter o [**Docker**](https://docs.docker.com/get-docker/) instalado.

```bash
$ docker build -t braybotinho .
$ docker run --env-file=.env -p 4343:4343 -v "$(pwd)/db:/app/db" braybotinho
```

### 🐳 Opção 3: com `docker-compose`

É preciso ter o [**Docker Compose**](https://docs.docker.com/compose/install/) instalado.

```bash
$ docker-compose up
```

### ☁️ Opção 4: num servidor (VPS Linux)

O bot oficial roda num VPS com Ubuntu 24.04 (1 GB de RAM sobra: ele usa uns 50 MB). O script [`scripts/setup-server.sh`](scripts/setup-server.sh) prepara tudo de uma vez, como root:

```bash
$ bash setup-server.sh
```

Ele instala o Python, baixa o bot em `/opt/braybotinho`, cria um usuário próprio para ele, deixa o bot como serviço do systemd (liga com o servidor, religa sozinho se cair e fecha direito ao desligar), agenda um backup diário do banco às 4h, liga o firewall só com o SSH e desliga o login por senha. Depois é só copiar o `.env`, o `.tio.tokens.json` e o banco para `/opt/braybotinho` e ligar:

```bash
$ systemctl start braybotinho
$ journalctl -u braybotinho -f        # ver o log
```

Para atualizar depois de um envio para o GitHub:

```bash
$ cd /opt/braybotinho && sudo -u bot git pull && sudo -u bot .venv/bin/pip install -q -r requirements.txt && systemctl restart braybotinho
```

### 🧪 Testes

```bash
$ pip install -r requirements-dev.txt
$ python -m pytest
```

Não precisam de internet, de chaves nem de conta na Twitch: usam um banco temporário e respostas simuladas dos sites.

### 🎉 Usar

Vá até [twitch.tv/`DEV_NICK`](https://twitch.tv/) e mande `%ping`. Para ver os comandos: `%help`.

## ⚖️ Licença

Distribuído sob a [GNU Affero General Public License v3.0](LICENSE), a mesma do Bobotinho original. Se você rodar uma versão modificada deste bot para outras pessoas, a AGPL exige que o código-fonte modificado também esteja disponível.
