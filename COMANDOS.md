# Comandos do BrayBotinho

Prefixo: `%`. No chat, `%help <comando>` explica um comando e `%help <categoria>` lista os de uma categoria.

## Administração

Comandos para os moderadores do canal controlarem o bot

| Comando | Atalhos | O que faz |
|---|---|---|
| `%addcmd` | `%addcom`, `%criarcmd` | crie um comando personalizado no canal (também dá pelo painel do site) <br>_uso: %addcmd <nome> <resposta>, com {usuario}, {alvo}, {texto}, {contador}, {canal} ou {aleatorio} na resposta_ <br>exemplos: `%addcmd agenda as lives são de segunda a sexta, às 20h` (cria o %agenda); `%addcmd abraco {usuario} abraçou {alvo} 🤗` (usa variáveis) |
| `%delcmd` | `%apagarcmd`, `%delcom` | apague um comando personalizado do canal <br>_uso: %delcmd <nome>_ |
| `%disable` | - | desative um comando <br>_uso: %disable <nome_do_comando>_ |
| `%editcmd` | `%editcom` | mude a resposta de um comando personalizado do canal <br>_uso: %editcmd <nome> <nova resposta>_ |
| `%enable` | - | ative um comando <br>_uso: %enable <nome_do_comando>_ |
| `%idioma` | `%lang`, `%language`, `%lingua`, `%língua` | escolha a língua em que eu respondo neste canal (português ou inglês) <br>_uso: %idioma <pt\|en>_ <br>exemplos: `%idioma en` (o bot passa a responder em inglês neste canal); `%idioma` (mostra a língua atual) |
| `%start` | - | despause o bot |
| `%stop` | - | pause o bot |

## Canal

Rankings de bits e de subs de presente do canal (o streamer libera no painel do site)

| Comando | Atalhos | O que faz |
|---|---|---|
| `%topbits` | `%maisbits`, `%rankbits`, `%topcheer`, `%topcheers` | veja quem mais deu bits no canal (hoje, na semana, no mês, no ano ou desde sempre) <br>_uso: %topbits <hoje\|semana\|mes\|ano\|geral>_ <br>exemplos: `%topbits` (desde sempre); `%topbits mes` (neste mês) |
| `%topsubgifts` | `%maissubs`, `%rankgifts`, `%topgift`, `%topgifts`, `%topsubgift`, `%topsubs` | veja quem presenteou mais subs que estão ativos no canal <br>_uso: %topsubgifts_ |

## Casamento

Use cookies para se casar com alguém (não, não há poligamia... por enquanto)

| Comando | Atalhos | O que faz |
|---|---|---|
| `%divorce` | `%divorciar`, `%divórcio`, `%divorcio` | divorcie-se da pessoa com quem você é casada <br>_uso: %divorce <nome_do_usuario>_ |
| `%marriage` | `%casamento`, `%ma`, `%married` | saiba há quanto tempo algum usuário está casado <br>_uso: %ma <nome_do_usuario\|autor>_ |
| `%marry` | `%casar` | case-se e seja feliz para sempre, mas isso custará cookies <br>_uso: %marry <nome_do_usuario>_ |

## Cookie

Todos os usuários ganham 1 cookie por dia, e existem diversas formas de gastá-lo

| Comando | Atalhos | O que faz |
|---|---|---|
| `%cookie` | - | coma um cookie e receba uma frase da sorte <br>_uso: %cookie <quantidade\|1>_ |
| `%cookiecount` | `%cc`, `%cookies` | veja quantos cookies alguém já comeu <br>_uso: %cc <nome_do_usuario\|autor>_ |
| `%fornada` | `%proximafornada`, `%próximafornada`, `%proximocookie`, `%próximocookie` | veja se o seu cookie diário de hoje está disponível e quando sai a próxima fornada |
| `%gift` | `%give`, `%presente` | presenteie alguém com seu cookie diário <br>_uso: %gift <nome_do_usuario>_ |
| `%slotmachine` | `%sm` | aposte seu cookie diário para ter a chance de ganhar outros |
| `%stock` | - | estoque o seu cookie diário para gastar depois: cookies são a moeda de vários comandos |
| `%top` | `%topcookie`, `%topcookies` | veja quais são os maiores comedores ou doadores de cookies <br>_uso: %top <comidos\|doados\|recebidos>_ <br>exemplos: `%top` (quem mais comeu cookies); `%top doados` (quem mais deu cookies de presente); `%top recebidos` (quem mais ganhou cookies) |

## Curiosidades

Fatos, Wikipédia, dicionário, o que aconteceu hoje, DDD e a fase da lua

| Comando | Atalhos | O que faz |
|---|---|---|
| `%curiosidade` | `%curiosidades`, `%fato`, `%fatos`, `%sabiaque`, `%vocesabia` | receba uma curiosidade aleatória (vem em inglês e o bot traduz) |
| `%ddd` | - | veja de que estado e de quais cidades é um DDD <br>_uso: %ddd <número>_ |
| `%hoje` | `%historia`, `%história`, `%hojenahistoria`, `%hojenahistória`, `%nestedia` | descubra algo que aconteceu num dia como hoje na história |
| `%lua` | `%fasedalua`, `%luacheia` | veja a fase da lua hoje |
| `%significado` | `%def`, `%definicao`, `%definição`, `%dicionario`, `%dicionário` | veja o significado de uma palavra em português <br>_uso: %significado <palavra>_ |
| `%wiki` | `%oque`, `%oqueé`, `%wikipedia`, `%wikipédia` | veja o resumo de um assunto na Wikipédia <br>_uso: %wiki <assunto>_ |

## Dungeon

Participe de um mini RPG com os outros usuários, escolha sua classe e aumente seu nível

| Comando | Atalhos | O que faz |
|---|---|---|
| `%enterdungeon` | `%dungeon`, `%ed` | entre na dungeon, faça sua escolha e adquira experiência |
| `%fastdungeon` | `%fd`, `%fed` | entre na dungeon e adquira experiência sem precisar tomar uma escolha |
| `%level` | `%lvl`, `%nivel`, `%nível` | veja qual o seu level (ou de alguém) e outras estatísticas da dungeon <br>_uso: %level <nome_do_usuario\|autor>_ |
| `%rank` | `%rankdungeon`, `%topdungeon` | saiba quais são os melhores jogadores da dungeon <br>_uso: %rank <nivel\|vitorias>_ |

## Extras

Música, Steam, Minecraft, Valorant e Dead by Daylight

| Comando | Atalhos | O que faz |
|---|---|---|
| `%dbd` | `%dbdstats`, `%deadbydaylight` | veja as estatísticas do Dead by Daylight de alguém (ou do streamer), no total, hoje ou na semana. Só para quem joga na Steam, com o perfil público: Epic Games, PlayStation, Xbox e Switch não funcionam <br>_uso: %dbd <link ou nome do perfil da Steam> <hoje\|semana>, ou sem o perfil para o salvo no canal (%setdbd)_ <br>exemplos: `%dbd` (fugas, sacrifícios, geradores e mais do streamer, se o canal salvou o perfil com %setdbd); `%dbd hoje` (o que o streamer fez no DBD hoje); `%dbd semana` (o que o streamer fez no DBD desde segunda-feira); `%dbd https://steamcommunity.com/id/nome/` (as estatísticas de outro perfil da Steam) |
| `%mc` | `%minecraft`, `%servidormc` | veja se um servidor de Minecraft está online e quantos jogadores tem <br>_uso: %mc <endereço do servidor>, ex: %mc mc.hypixel.net (servidor Bedrock: %mc <endereço> bedrock)_ <br>exemplos: `%mc` (sem nada: o servidor do canal, salvo pelos moderadores com %setmc); `%mc mc.hypixel.net` (status de um servidor Java); `%mc play.cubecraft.net bedrock` (status de um servidor Bedrock) |
| `%musica` | `%música`, `%som`, `%song` | procure uma música: artista, álbum, duração e link para ouvir <br>_uso: %musica <nome da música ou artista>_ |
| `%santuario` | `%dbdsantuario`, `%dbdshrine`, `%santuário`, `%santuariodbd`, `%shrine` | veja as 4 perks do santuário de segredos do Dead by Daylight desta semana e quando ele troca |
| `%setdbd` | `%salvardbd`, `%savedbd` | salve o perfil da Steam do streamer para o %dbd mostrar as estatísticas dele (só moderadores). Só funciona com Steam e perfil público, não com Epic Games nem console <br>_uso: %setdbd <link ou nome do perfil da Steam>, ou %setdbd remover_ <br>exemplos: `%setdbd https://steamcommunity.com/id/nome/` (salva o perfil: depois é só digitar %dbd); `%setdbd` (mostra o perfil salvo); `%setdbd remover` (apaga o perfil salvo) |
| `%setmc` | `%salvarmc`, `%savemc`, `%saveminecraft`, `%setminecraft` | moderadores: salve o servidor de Minecraft do canal, para todos verem com %mc <br>_uso: %setmc <endereço do servidor> (Bedrock: %setmc <endereço> bedrock; para remover: %setmc remover)_ <br>exemplos: `%setmc mc.meuservidor.com` (salva o servidor do canal: depois é só digitar %mc); `%setmc play.meuservidor.com bedrock` (salva um servidor Bedrock); `%setmc` (mostra o servidor salvo); `%setmc remover` (apaga o servidor salvo) |
| `%setvalorant` | `%salvarvalorant`, `%savevalorant`, `%setvalo` | salve o Riot ID do streamer para o %valorant mostrar o rank dele (só moderadores) <br>_uso: %setvalorant <nome#tag ou link do tracker.gg>, ou %setvalorant remover_ <br>exemplos: `%setvalorant nome#tag` (salva o Riot ID: depois é só digitar %valorant); `%setvalorant https://tracker.gg/valorant/profile/riot/nome%23tag/overview` (também aceita o link do perfil no tracker.gg); `%setvalorant` (mostra o Riot ID salvo); `%setvalorant remover` (apaga o Riot ID salvo) |
| `%setvalorantsmurf` | `%setsmurf`, `%setvalosmurf`, `%setvalsmurf` | salve o Riot ID da conta secundária (smurf) do streamer para o %valorantsmurf (só moderadores) <br>_uso: %setvalorantsmurf <nome#tag ou link do tracker.gg>, ou %setvalorantsmurf remover_ <br>exemplos: `%setvalorantsmurf nome#tag` (salva a smurf: depois é só digitar %valorantsmurf); `%setvalorantsmurf` (mostra a smurf salva); `%setvalorantsmurf remover` (apaga a smurf salva) |
| `%steam` | `%preco`, `%preço` | veja o preço de um jogo na Steam, em reais <br>_uso: %steam <nome do jogo>_ |
| `%topmusicas` | `%hits`, `%paradas`, `%rankmusicas`, `%topmúsicas` | veja as músicas mais tocadas agora no Brasil, no mundo ou em outro país (Deezer) <br>_uso: %topmusicas <mundo\|país\|mulheres\|ano>, ex: %topmusicas mundo, %topmusicas japão, %topmusicas 2025_ <br>exemplos: `%topmusicas` (as mais tocadas no Brasil agora); `%topmusicas mundo` (as mais tocadas no mundo); `%topmusicas coreia` (de outro país (eua, japão, portugal, argentina, méxico, frança, uk...)); `%topmusicas mulheres` (as mais tocadas de artistas mulheres no Brasil (ou: mulheres mundo)); `%topmusicas 2025` (as mais tocadas do ano no Brasil (ou: mundo 2025)); `%topmusicas paises` (a lista de países) |
| `%valorant` | `%rankvalo`, `%rankvalorant`, `%val`, `%valo` | veja o rank do Valorant de alguém (ou do streamer), com o RR, o placar do dia, a semana e o K/D, KDA e HS% <br>_uso: %valorant <nome#tag> <semana\|kda\|hs>, ou sem o nome para o Riot ID salvo no canal (%setvalorant)_ <br>exemplos: `%valorant tisora#zzz` (rank, RR, vitórias e derrotas de hoje e a última competitiva); `%valorant` (o mesmo para o streamer, se o canal salvou o Riot ID com %setvalorant); `%valorant semana` (vitórias, derrotas e RR desde segunda-feira); `%valorant kda` (K/D, KDA, média por partida e HS% nas últimas 20 competitivas (o mesmo que %valorant hs)); `%valorant tisora#zzz semana` (a semana de outro jogador) |
| `%valorantsmurf` | `%valosmurf`, `%valsmurf` | o mesmo do %valorant, para a conta secundária (smurf) do streamer salva com %setvalorantsmurf <br>_uso: %valorantsmurf <semana\|kda\|hs>, ou %valorantsmurf <nome#tag>_ <br>exemplos: `%valorantsmurf` (rank, RR, vitórias e derrotas de hoje e a última competitiva da smurf do streamer); `%valorantsmurf semana` (a semana da smurf); `%valorantsmurf kda` (K/D, KDA e HS% da smurf) |

## Fandoms

Harry Potter e Star Wars: personagens, feitiços, o Chapéu Seletor e sabres de luz

| Comando | Atalhos | O que faz |
|---|---|---|
| `%casa` | `%casade`, `%minhacasa` | veja de qual casa de Hogwarts alguém é (sozinho, mostra as casas do canal) <br>_uso: %casa <nome_do_usuario\|eu\|geral>_ |
| `%casas` | `%hogwarts`, `%rankcasas` | veja quantas pessoas do canal (ou de todos os canais) estão em cada casa de Hogwarts <br>_uso: %casas <geral>_ |
| `%chapeu` | `%chapéu`, `%chapeuseletor`, `%chapéuseletor`, `%sorting` | faça o quiz do Chapéu Seletor e descubra sua casa de Hogwarts <br>_uso: %chapeu (ou %chapeu refazer, para fazer de novo)_ |
| `%feitico` | `%feitiço`, `%feiticos`, `%feitiços`, `%spell` | receba um feitiço de Harry Potter e o que ele faz (ou procure um pelo nome) <br>_uso: %feitico <nome do feitiço>_ |
| `%hp` | `%harrypotter`, `%potter` | veja casa, patrono, varinha e ator de um personagem de Harry Potter <br>_uso: %hp <personagem>_ |
| `%sabre` | `%lightsaber`, `%sabredeluz` | descubra a cor do sabre de luz de alguém <br>_uso: %sabre <nome_do_usuario\|autor>_ |
| `%sw` | `%starwars` | veja espécie, planeta natal e episódios de um personagem de Star Wars <br>_uso: %sw <personagem>_ |

## Futebol

Tabela do Brasileirão, das ligas e das copas, e como anda o seu time

| Comando | Atalhos | O que faz |
|---|---|---|
| `%brasileirao` | `%brasileirão`, `%seriea`, `%sériea`, `%tabela` | veja o topo (ou a zona de rebaixamento) da tabela do Brasileirão <br>_uso: %brasileirao <z4>_ <br>exemplos: `%brasileirao` (o topo da tabela); `%brasileirao z4` (a zona de rebaixamento) |
| `%champions` | `%championsleague`, `%ligadoscampeoes`, `%ucl` | veja o campeão, os próximos jogos ou os últimos resultados da Champions League |
| `%libertadores` | `%copalibertadores`, `%liberta` | veja o campeão, os próximos jogos ou os últimos resultados da Libertadores |
| `%liga` | `%campeonato`, `%tabelaeuropa` | veja o topo da tabela de um campeonato europeu <br>_uso: %liga <premier\|laliga\|seriea\|bundesliga\|ligue1\|portugal\|eredivisie\|champions>_ <br>exemplos: `%liga premier` (o topo da Premier League); `%liga laliga` (o topo do Campeonato Espanhol) |
| `%saveteam` | `%definirtime`, `%salvartime`, `%savetime`, `%setteam`, `%settime` | salve o seu time do coração: depois é só digitar %time sem nada <br>_uso: %saveteam <nome do time>, ex: %saveteam flamengo (para remover: %saveteam remover)_ <br>exemplos: `%saveteam corinthians` (salva o seu time (aceita apelidos, como mengão, galo, verdão)); `%saveteam` (mostra o time que você salvou); `%saveteam remover` (apaga o time salvo); `%time` (depois de salvar: mostra como está o seu time) |
| `%time` | `%clube`, `%meutime` | veja posição, pontos, últimos jogos e o próximo jogo de um time do Brasileirão <br>_uso: %time <nome do time> (ou salve o seu com %saveteam e digite só %time)_ <br>exemplos: `%time palmeiras` (como está um time); `%time galo` (também aceita apelidos e siglas); `%time` (sem nada: o seu time salvo com %saveteam) |

## Interação

Comandos divertidos para interagir com outros usuários

| Comando | Atalhos | O que faz |
|---|---|---|
| `%biceps` | `%bíceps`, `%braco`, `%braço` | descubra o tamanho do bíceps de alguém, de frango a monstro <br>_uso: %biceps <nome_do_usuario\|autor>_ |
| `%boatos` | `%boato`, `%fofoca`, `%fofocas`, `%gossip`, `%rumor` | sorteie alguém do chat e espalhe uma fofoca (inventada!) sobre a pessoa <br>_uso: %boatos [nome_do_usuario]_ <br>exemplos: `%boatos` (uma fofoca sobre alguém que falou no chat nos últimos 10 minutos; com o chat quieto, sobre alguém que está assistindo (se o bot for moderador)); `%boatos @fulano` (uma fofoca sobre fulano) |
| `%boga` | `%toba` | descubra o diâmetro da boga de alguém, de apertadinho a arrombado <br>_uso: %boga <nome_do_usuario\|autor>_ |
| `%comprar` | `%buy`, `%compra` | compre centímetros na %loja com seus cookies, só para você <br>_uso: %comprar <penis+\|penis-\|biceps+\|biceps-\|boga+\|boga-> <quantidade>_ <br>exemplos: `%comprar penis+` (aumenta 1cm do seu %penis por 100 cookies); `%comprar biceps+ 3` (aumenta 3cm do seu %biceps por 300 cookies); `%comprar diminuir boga` (diminui 1cm da sua %boga) |
| `%fight` | `%briga`, `%luta` | desafie alguém para lutar <br>_uso: %fight <nome_do_usuario>_ |
| `%grelo` | - | descubra o tamanho do grelo de alguém, de tímido a maior que meu pau <br>_uso: %grelo <nome_do_usuario\|autor>_ |
| `%hate` | `%odio`, `%ódio`, `%rivalidade` | veja quanto de ódio existe entre duas pessoas <br>_uso: %hate <nome_do_usuario_1> <nome_do_usuario_2\|autor>_ |
| `%hug` | `%abraco`, `%abraço` | dê um abraço em alguém do chat <br>_uso: %hug <nome_do_usuario>_ |
| `%kiss` | `%beijo` | dê um beijinho em alguém do chat <br>_uso: %kiss <nome_do_usuario>_ |
| `%loja` | `%lojinha`, `%shop` | veja a loja de cookies: centímetros a mais ou a menos no %penis, %biceps e %boga (100 cookies cada 1cm) |
| `%love` | `%amor`, `%ship` | veja quanto de amor existe entre o ship de duas pessoas <br>_uso: %love <nome_do_usuario_1> <nome_do_usuario_2\|autor>_ <br>exemplos: `%love fulano` (o amor entre você e o fulano); `%love fulano ciclano` (o amor entre duas outras pessoas) |
| `%pat` | `%cafune`, `%cafuné` | faça carinho em alguém do chat <br>_uso: %pat <nome_do_usuario>_ |
| `%penis` | - | é... é isso mesmo <br>_uso: %penis <nome_do_usuario\|autor>_ |
| `%rankbiceps` | `%topbiceps` | veja o ranking dos maiores (ou menores) %biceps do bot <br>_uso: %rankbiceps <maiores\|menores> <geral>_ <br>exemplos: `%rankbiceps` (os maiores deste canal); `%rankbiceps menores` (os menores deste canal); `%rankbiceps geral` (os maiores de todos os canais) |
| `%rankboga` | `%ranktoba`, `%topboga`, `%toptoba` | veja o ranking das maiores (ou menores) %boga do bot <br>_uso: %rankboga <maiores\|menores> <geral>_ <br>exemplos: `%rankboga` (os maiores deste canal); `%rankboga menores` (os menores deste canal); `%rankboga geral` (os maiores de todos os canais) |
| `%rankgrelo` | `%topgrelo` | veja o ranking dos maiores (ou menores) %grelo do bot <br>_uso: %rankgrelo <maiores\|menores> <geral>_ <br>exemplos: `%rankgrelo` (os maiores deste canal); `%rankgrelo menores` (os menores deste canal); `%rankgrelo geral` (os maiores de todos os canais) |
| `%rankpenis` | `%toppenis` | veja o ranking dos maiores (ou menores) %penis do bot <br>_uso: %rankpenis <maiores\|menores> <geral>_ <br>exemplos: `%rankpenis` (os maiores deste canal); `%rankpenis menores` (os menores deste canal); `%rankpenis geral` (os maiores de todos os canais) |
| `%slap` | `%tapa` | dê um tapa em alguém do chat <br>_uso: %slap <nome_do_usuario>_ |
| `%tinder` | `%crush`, `%match` | deslize no chat e veja com quem você dá match |
| `%tuck` | - | coloque alguém do chat na cama para dormir <br>_uso: %tuck <nome_do_usuario>_ |

## Jogos

Comandos para jogar no chat com outros usuários

| Comando | Atalhos | O que faz |
|---|---|---|
| `%hangman` | `%forca`, `%hm` | jogo da forca, descubra a palavra em até 5 tentativas, com 60 segundos para cada letra |
| `%longestword` | `%lw`, `%maiorpalavra` | jogo da palavra mais comprida com determinada sílaba, dura 30 segundos |
| `%mostword` | `%maispalavras`, `%mw` | jogo de mais palavras com determinada sílaba, dura 30 segundos |
| `%quempokemon` | `%adivinhapokemon`, `%pokequiz`, `%qep`, `%quemeessepokemon` | quem é esse Pokémon? descubra pelas dicas (uma por minuto) e ganhe um cookie |

## Lançamentos

Lançamentos e os mais bem avaliados de jogos, filmes e animes

| Comando | Atalhos | O que faz |
|---|---|---|
| `%anime` | - | veja nota, episódios e gêneros de um anime <br>_uso: %anime <nome do anime>_ |
| `%filmes` | `%estreias`, `%lancamentosfilmes` | veja os filmes que estreiam nos cinemas do Brasil nesta semana (ou na próxima) <br>_uso: %filmes <proxima>_ |
| `%jogos` | `%lancamentosjogos` | veja os jogos que lançam nesta semana (ou na próxima) <br>_uso: %jogos <proxima>_ |
| `%jogosgratis` | `%freegames`, `%gratis`, `%grátis`, `%jogosgrátis`, `%jogosgratuitos` | veja os jogos que estão de graça agora na Steam, na Epic, na GOG... <br>_uso: %jogosgratis <steam\|epic\|gog\|itch\|pc\|celular\|console\|todos>_ <br>exemplos: `%jogosgratis` (os jogos de graça agora); `%jogosgratis epic` (só os da Epic (também: steam, gog, itch, celular, console)) |
| `%lojafortnite` | `%fnloja`, `%fortnite`, `%fortniteshop`, `%itemshop`, `%lojafn` | veja os destaques da loja do Fortnite de hoje, ou procure se um item está à venda <br>_uso: %lojafortnite <nome do item>_ <br>exemplos: `%lojafortnite` (os itens que entraram na loja hoje); `%lojafortnite master chief` (procura um item: diz o preço e até quando fica) |
| `%marvel` | `%mcu`, `%vingadores` | veja quanto falta para o próximo filme ou série da Marvel |
| `%promo` | `%oferta`, `%promocao`, `%promoção` | veja a oferta de tecnologia e games mais recente do canal de promoções (só no canal do dono do bot) |
| `%topanime` | `%rankanime`, `%topanimes` | veja os animes mais bem avaliados da temporada, do ano ou de todos os tempos <br>_uso: %topanime <temporada\|ano\|geral>_ |
| `%topfilmes` | `%rankfilmes` | veja os filmes mais bem avaliados da semana, do mês ou do ano <br>_uso: %topfilmes <semana\|mes\|ano>_ |
| `%topjogos` | `%rankjogos` | veja os jogos mais bem avaliados da semana, do mês ou do ano <br>_uso: %topjogos <semana\|mes\|ano>_ |

## Miscelânea

Comandos gerais que contém informações básicas sobre o bot

| Comando | Atalhos | O que faz |
|---|---|---|
| `%apoiar` | `%apoie`, `%apoio`, `%contribuir`, `%doacao`, `%doação`, `%doar`, `%donate`, `%pix` | saiba como apoiar o projeto do bot com uma doação |
| `%botinfo` | `%bot`, `%info` | veja as principais informações sobre o bot |
| `%bug` | - | reporte um bug que está ocorrendo no Bot <br>_uso: %bug <mensagem>_ |
| `%fas` | `%fans`, `%fãs`, `%rankfãs`, `%rankfas`, `%topfãs`, `%topfas` | veja quem mais usa o BrayBotinho: os comandos que cada pessoa usou, somando todos os canais <br>_uso: %fãs [canal] [semana] [@nome]_ <br>exemplos: `%fãs` (as 5 pessoas que mais usaram o bot, em todos os canais); `%fãs canal` (as 5 que mais usaram o bot neste canal); `%fãs semana` (as 5 que mais usaram o bot nos últimos 7 dias); `%fãs @fulano` (a posição de fulano e quantos comandos ele já usou) |
| `%help` | `%ajuda`, `%comandos`, `%commands` | receba o link da lista de comandos ou veja como utilizar um comando específico <br>_uso: %help <nome_do_comando>_ |
| `%invite` | - | receba o link para adicionar o bot no seu chat |
| `%join` | `%connect` | me adicione no seu chat |
| `%leave` | `%disconnect`, `%part`, `%sair` | me remova do seu chat (só o dono do canal) |
| `%ping` | `%pong` | verifique se o bot está online |
| `%rejoin` | `%reconnect` | me reconecte ao seu chat, caso eu tenha sido banido ou algo do tipo |
| `%site` | `%github`, `%twitter` | receba o link do site do Bot para mais informações |
| `%suggest` | `%sugerir`, `%sugestao`, `%sugestão`, `%suggestion` | faça uma sugestão de recurso para o bot <br>_uso: %suggest <mensagem>_ |
| `%uptime` | - | verifique há quanto tempo o bot está online |

## Mundo

Loterias, países, a hora pelo mundo e memes

| Comando | Atalhos | O que faz |
|---|---|---|
| `%hora` | `%fuso`, `%horario`, `%horário`, `%horas` | veja que horas são agora em qualquer cidade do mundo <br>_uso: %hora <cidade> (sem nada: a sua cidade salva com %savecity, ou Brasília)_ <br>exemplos: `%hora tokyo` (que horas são em Tóquio); `%hora lisboa` (funciona com qualquer cidade do mundo); `%hora` (sem nada: a hora da sua cidade salva com %savecity (ou de Brasília)) |
| `%loteria` | `%loterias`, `%lotofacil`, `%lotofácil`, `%mega`, `%megasena`, `%milionaria`, `%quina` | veja o último resultado de uma loteria da Caixa <br>_uso: %loteria <megasena\|lotofacil\|quina\|lotomania\|duplasena\|timemania\|diadesorte\|milionaria>_ <br>exemplos: `%loteria megasena` (o último resultado da Mega-Sena); `%quina` (atalho direto para uma loteria) |
| `%meme` | `%memegen`, `%memes` | crie um meme com um modelo e o seu texto <br>_uso: %meme <modelo> <texto de cima> / <texto de baixo>, ex: %meme drake estudar / jogar_ <br>exemplos: `%meme drake estudar / jogar` (o texto antes da barra vai em cima, o depois vai embaixo); `%meme stonks investi em cookies` (modelo com uma linha só); `%meme` (mostra os modelos mais usados e o link da lista completa) |
| `%pais` | `%country`, `%país`, `%paises`, `%países` | veja capital, continente, língua, moeda, área e população de um país <br>_uso: %pais <nome do país>_ |

## Perfil

Comandos para salvar seus dados ou customizar seu perfil no bot

| Comando | Atalhos | O que faz |
|---|---|---|
| `%mention` | - | permita que utilizem comandos direcionados a você novamente |
| `%perfil` | `%profile` | veja o seu perfil no site (ou o de alguém), com tudo o que você já juntou no bot, e escolha se ele fica privado <br>_uso: %perfil <nome_do_usuario\|privar\|abrir>_ <br>exemplos: `%perfil` (o link do seu perfil no site); `%perfil fulano` (o link do perfil do fulano); `%perfil privar` (só você vê o seu perfil, entrando no site); `%perfil abrir` (todo mundo pode ver o seu perfil) |
| `%savebadge` | `%setbadge` | defina sua badge de apoiador <br>_uso: digite o comando e um emoji que quiser usar como badge_ |
| `%savecity` | `%setcity` | salve sua cidade: o %wt, o %previsao e o %hora passam a funcionar sem digitar nada <br>_uso: digite o comando e o nome da sua cidade para agilizar a previsão do tempo_ |
| `%savecolor` | `%setcolor` | salve um código hexadecimal de cor <br>_uso: digite o comando e um código de cor hexadecimal (ex: #FF0000)_ |
| `%unmention` | - | impeça que utilizem comandos direcionados a você |

## Pets

Use cookies para adquirir pets das mais diferentes espécies

| Comando | Atalhos | O que faz |
|---|---|---|
| `%pescar` | `%fish` | pesque até 3 peixes a cada 15 minutos para a sua coleção no jogo PetPat; é preciso ter entrado nele com a Twitch |
| `%pet` | `%pets` | veja os pets de alguém <br>_uso: %pet <nome_do_usuario\|autor>_ |
| `%petbuy` | - | adquira um dos pets disponíveis na loja (%petlist) <br>_uso: %petbuy <especie_do_pet>_ |
| `%petlist` | - | veja os pets disponíveis para adquirir |
| `%petname` | - | dê um nome para o seu pet |
| `%petpat` | - | faça carinho nos seus pets ou, se não tiver nenhum, chame um visitante do jogo PetPat para o chat: quem conversar enquanto ele está ganha uma visita no jogo |
| `%petsell` | - | devolva um pet em troca de parte da quantia que gastou |

## Randômicos

Comandos resultantes da aleatoriedade que podem ser usados para decidir algo

| Comando | Atalhos | O que faz |
|---|---|---|
| `%chance` | `%%` | receba uma probabilidade de 0 a 100 |
| `%choice` | `%choose`, `%escolha`, `%escolher`, `%pick` | dê opções separadas por vírgula (ou por "ou") e uma delas será escolhida <br>_uso: %choice <opções separadas por vírgula>, ex: %choice pizza, hambúrguer, sushi_ <br>exemplos: `%choice pizza, hambúrguer, sushi` (escolhe uma das opções); `%choice assistir ou dormir` (também dá para separar com "ou") |
| `%coin` | `%caraoucoroa`, `%cf`, `%coinflip`, `%moeda` | jogue uma moeda e veja se deu cara ou coroa |
| `%gato` | `%cat`, `%gatinho`, `%gatos`, `%randomcat` | receba uma foto aleatória de um gatinho |
| `%jokenpo` | `%jokempo`, `%rps` | tente vencer no pedra, papel e tesoura <br>_uso: %jokenpo <pedra\|papel\|tesoura>_ |
| `%killer` | `%dbdkiller` | receba um killer aleatório do Dead by Daylight |
| `%magicball` | `%8ball`, `%bola8` | tenha sua pergunta respondida por uma previsão <br>_uso: %8ball <pergunta>_ |
| `%randomcolor` | `%rcg` | gere uma cor hexadecimal aleatória |
| `%randomjoke` | `%4head`, `%hahaa`, `%joke`, `%piada`, `%piadas` | receba uma piada ou trocadilho |
| `%randomnumber` | `%numero`, `%número`, `%rng` | gere um número aleatório dentre o intervalo fornecido <br>_uso: %rng <valor_minimo> <valor_maximo>, ex: %rng 1 50_ <br>exemplos: `%rng 1 50` (um número de 1 a 50); `%rng` (sem nada: de 1 a 100) |
| `%randomsadcat` | `%sadcat`, `%sc` | receba uma foto aleatória de um gatinho triste |
| `%roll` | `%dado`, `%dados`, `%dice` | role um dado e veja o resultado <br>_uso: %roll <quantidade_de_dados>d<quantidade_de_lados>, ex: %roll 2d6 (dois dados de 6 lados)_ <br>exemplos: `%roll 1d20` (um dado de 20 lados); `%roll 2d6` (dois dados de 6 lados, com a soma) |

## Stalker

Obtenha informações de outros usuários da Twitch

| Comando | Atalhos | O que faz |
|---|---|---|
| `%accountage` | `%aa`, `%age`, `%create`, `%creation` | saiba há quanto tempo alguém criou sua conta <br>_uso: %age <nome_do_usuario\|autor>_ |
| `%avatar` | `%foto`, `%icon`, `%photo`, `%picture` | receba o link da foto de perfil de alguém <br>_uso: %avatar <nome_do_usuario\|autor>_ |
| `%color` | `%colors`, `%colour`, `%cor` | saiba a cor de alguém <br>_uso: %color <nome_do_usuario\|autor>_ |
| `%firstfollow` | `%ff` | saiba qual canal alguém seguiu primeiro e por quem ele foi seguido primeiro <br>_uso: %ff <nome_do_usuario\|autor> <nome_do_streamer\|canal>_ |
| `%followage` | `%fa`, `%follow`, `%followed` | saiba há quanto tempo alguém segue um canal <br>_uso: %fa <nome_do_usuario\|autor> <nome_do_streamer\|canal>_ <br>exemplos: `%fa` (há quanto tempo você segue este canal); `%fa fulano` (há quanto tempo o fulano segue este canal); `%fa fulano gaules` (há quanto tempo o fulano segue outro canal) |
| `%isafk` | - | verifique se alguém está AFK <br>_uso: %isafk <nome_do_usuario>_ |
| `%lastseen` | `%ls`, `%visto` | saiba a última vez que alguém foi visto por mim <br>_uso: %ls <nome_do_usuario>_ |
| `%live` | `%stream` | veja as informações da live de algum canal <br>_uso: %live <nome_do_streamer\|canal>_ |

## Utilitários

Comandos úteis com ferramentas para facilitar e agilizar sua vida

| Comando | Atalhos | O que faz |
|---|---|---|
| `%afk` | `%art`, `%brb`, `%code`, `%food`, `%game`, `%gn`, `%read`, `%shower`, `%study`, `%watch`, `%work` | informe que você está se ausentando do chat <br>_uso: %afk <mensagem>_ <br>exemplos: `%afk fui jantar` (avisa no chat que você saiu, com o motivo); `%brb` (o mesmo, sem motivo (também: %food, %gn, %shower, %study, %work...)); `%rafk` (voltou sem querer? retoma o AFK em até 2 minutos) |
| `%currency` | `%crypto` | saiba o valor da conversão de uma moeda em reais <br>_uso: %currency <sigla_da_moeda> <quantidade>, ex: %currency eur 50 ou %crypto btc 1_ <br>exemplos: `%currency eur 50` (quanto valem 50 euros em reais); `%crypto btc 1` (o mesmo para criptomoedas); `%dolar 20` (atalho para o dólar (também: %euro, %libra, %bitcoin)) |
| `%dolar` | `%bitcoin`, `%dollar`, `%ethereum`, `%euro`, `%libra` | saiba o valor da conversão de uma moeda em reais <br>_uso: %dolar <quantidade>_ |
| `%emote` | `%7tv`, `%emotes` | procure um emote do 7TV: primeiro nos emotes do canal, depois nos globais e por fim no site todo <br>_uso: %emote <nome_do_emote>_ <br>exemplos: `%emote catJAM` (procura o emote no canal, depois nos globais e depois no 7TV todo); `%emote` (sem nada: um emote aleatório do canal) |
| `%f1` | `%formula1`, `%fórmula1` | Fórmula 1: próxima corrida, classificação de pilotos e equipes ou o pódio da última <br>_uso: %f1 <proxima\|pilotos\|equipes\|ultima>_ <br>exemplos: `%f1` (a próxima corrida); `%f1 pilotos` (a classificação de pilotos); `%f1 equipes` (a classificação de equipes); `%f1 ultima` (o pódio da última corrida) |
| `%feriado` | `%feriados`, `%proximoferiado`, `%próximoferiado` | veja quanto falta para o próximo feriado nacional |
| `%math` | `%calc`, `%calcular`, `%conta`, `%evaluate` | calculadora: faça contas, porcentagens, potências, raízes e conversões de unidades <br>_uso: %math <conta>, ex: %math 2+2*3, %math 15% de 200, %math 2^10, %math raiz(144) ou %math 10 km para mi_ <br>exemplos: `%math 12,50 x 3` (multiplicação (pode usar x ou * e vírgula nos decimais)); `%math (2+3)*4` (parênteses resolvem primeiro: dá 20); `%math 1500 / 12` (divisão); `%math 15% de 200` (porcentagem de um valor: dá 30); `%math 100 + 10%` (valor com acréscimo: dá 110); `%math 2^10` (potência (2 elevado a 10)); `%math raiz(144)` (raiz quadrada); `%math 10 km para mi` (converte unidades: km, mi, m, ft, kg, lb, celsius, fahrenheit, hours, minutes...); `%math 100 fahrenheit para celsius` (converte temperatura); `%math 2 horas para minutos` (converte tempo: horas, minutos e segundos, em qualquer direção); `%math 5400 segundos para horas` (dá 1,5 horas e o tempo por extenso (1h30min)); `%math 1h30 para minutos` (também entende 1h30min, 2 horas e 15 minutos e 1:30:00); `%math 100 horas para dias` (dias também: dá 4,1667 dias (4d04h)) |
| `%nome` | `%nomes` | veja quantas pessoas no Brasil têm um nome e quando ele bombou (Censo 2010 do IBGE) <br>_uso: %nome <nome>_ |
| `%pergunta` | `%?`, `%duvida`, `%dúvida`, `%p`, `%pesquisa` | faça uma pergunta simples e a IA do bot responde em poucas palavras <br>_uso: %pergunta <sua pergunta>_ <br>exemplos: `%pergunta qual a capital da Austrália?` (conhecimentos gerais); `%p quantos ossos tem o corpo humano?` (atalho curto); `%? o que é um buraco negro?` (outro atalho) |
| `%pokemon` | `%dex`, `%pokedex`, `%pokédex`, `%pokémon` | veja os dados de um Pokémon pelo nome ou número (sem nada: um aleatório) <br>_uso: %pokemon <nome\|número>_ <br>exemplos: `%pokemon pikachu` (pelo nome); `%pokemon 25` (pelo número da Pokédex); `%pokemon` (sem nada: um aleatório) |
| `%previsao` | `%forecast`, `%previsão`, `%previsaodotempo`, `%previsãodotempo`, `%semana` | veja a previsão do tempo dos próximos dias de uma cidade do Brasil (CPTEC/INPE) <br>_uso: %previsao <cidade> (ou <cidade>, <UF>), ex: %previsao curitiba, %previsao santa maria, rs_ <br>exemplos: `%previsao recife` (os próximos 4 dias, com mínima e máxima); `%previsao bom jesus, pi` (diga o estado quando houver cidades com o mesmo nome); `%previsao` (sem nada: usa a cidade salva com %savecity); `%wt recife` (para o clima de agora, use o %wt) |
| `%rafk` | `%rart`, `%rbrb`, `%rcode`, `%rfood`, `%rgame`, `%rgn`, `%rread`, `%rshower`, `%rstudy`, `%rwatch`, `%rwork` | digite o comando em até 2 minutos após ter retornado do seu AFK para retomá-lo |
| `%remind` | `%lembrar`, `%lembrete`, `%remindme` | deixe um lembrete para algum usuário <br>_uso: %remind <nome_do_usuario\|me> <mensagem> (avisa quando a pessoa falar no chat), %remind me in 10min <mensagem> (daqui a um tempo) ou %remind me on 25/12 às 10h <mensagem> (num dia e hora)_ <br>exemplos: `%remind fulano devolve meu cookie` (avisa o fulano na próxima vez que ele falar no chat); `%remind me in 30min beber água` (te lembra daqui a 30 minutos (também: 2h, 1h30min)); `%remind me on amanhã às 9h tirar o lixo` (te lembra num dia e hora); `%remind fulano on 25/12 às 10h feliz natal` (lembra outra pessoa numa data) |
| `%topnomes` | `%ranknomes` | veja os nomes mais comuns do Brasil, no geral ou de uma década (Censo 2010 do IBGE) <br>_uso: %topnomes <década> <homens\|mulheres>, ex: %topnomes 1990 mulheres_ <br>exemplos: `%topnomes` (os nomes mais comuns do Brasil); `%topnomes 1990 mulheres` (os nomes de mulher mais comuns nos anos 90); `%topnomes homens` (só os nomes de homem) |
| `%translate` | `%t`, `%tradutor`, `%traduzir` | traduza uma mensagem: sem dizer o idioma, vai para o português; diga os idiomas pelo nome ou pela sigla <br>_uso: %t <mensagem> (para o português), %t inglês->espanhol <mensagem>, %t ->inglês <mensagem> ou %t para japonês <mensagem>. Lista de idiomas: %t idiomas_ <br>exemplos: `%t how are you?` (de qualquer idioma para o português); `%t ->inglês bom dia` (do português (ou de qualquer idioma) para o inglês); `%t para espanhol eu te amo` (o mesmo, escrito por extenso); `%t inglês->japonês good night` (de um idioma para outro, pelo nome); `%t en->ko thank you` (o mesmo, pelas siglas (en é inglês, ko é coreano)); `%t idiomas` (mostra os idiomas e as siglas que o bot entende) |
| `%weather` | `%clima`, `%tempo`, `%wt` | saiba o clima atual de alguma cidade <br>_uso: %wt <cidade> (ou <cidade>, <UF> ou <cidade>, <país>, ex: %wt barbacena, mg ou %wt toledo, es)_ <br>exemplos: `%wt curitiba` (o clima agora numa cidade); `%wt barbacena, mg` (diga o estado quando houver cidades com o mesmo nome); `%wt toledo, es` (cidade de outro país: nome, sigla do país); `%savecity curitiba` (salva a sua cidade; depois é só digitar %wt) |

## Zoeira

Larp, aura, delulu, red flag e sigma (um resultado por pessoa a cada dia) e roast (uma zoada nova a cada vez)

| Comando | Atalhos | O que faz |
|---|---|---|
| `%aura` | - | farme (ou perca) aura uma vez por dia e veja o saldo de aura de alguém <br>_uso: %aura <nome_do_usuario\|autor>_ <br>exemplos: `%aura` (farma a sua aura de hoje e mostra o seu saldo); `%aura fulano` (a aura de hoje do fulano) |
| `%delulu` | `%iludida`, `%iludido` | veja quanto alguém está delulu (iludido) hoje, de 1 a 100% <br>_uso: %delulu <nome_do_usuario\|autor>_ |
| `%larp` | `%larpando` | descubra de quem alguém está larpando hoje e o nível de larp <br>_uso: %larp <nome_do_usuario\|autor>_ <br>exemplos: `%larp` (o seu larp de hoje); `%larp fulano` (o larp do fulano hoje) |
| `%rankaura` | `%topaura` | veja quem tem mais (ou menos) aura no canal ou em todos os canais <br>_uso: %rankaura <maiores\|menores> <geral>_ <br>exemplos: `%rankaura` (quem tem mais aura neste canal); `%rankaura menores` (quem tem menos aura neste canal); `%rankaura geral` (quem tem mais aura em todos os canais) |
| `%redflag` | `%bandeiravermelha`, `%flag` | descubra uma red flag de alguém (muda a cada uso) <br>_uso: %redflag <nome_do_usuario\|autor>_ |
| `%roast` | `%flame`, `%zoar` | o bot dá uma zoada em alguém (uma diferente a cada vez) <br>_uso: %roast <nome_do_usuario\|autor>_ <br>exemplos: `%roast fulano` (zoa o fulano); `%roast` (zoa você mesmo) |
| `%sigma` | `%alfa`, `%beta` | descubra se alguém é sigma, alfa, beta ou NPC hoje <br>_uso: %sigma <nome_do_usuario\|autor>_ |
