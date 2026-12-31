# -*- coding: utf-8 -*-
"""Comandos de zoeira no estilo do %love e do %hate: o resultado de cada pessoa fica fixo durante o dia
e muda à meia-noite, para o chat poder zoar a mesma resposta o dia inteiro. O %aura vira junto com o cookie, às 21h."""
import asyncio
import hashlib
import random
from collections import deque

from braybotinho.bot import BrayBotinho
from braybotinho.cogs.cookie import next_batch
from braybotinho.cogs.interact import RANKING_GLOBAL, RANKING_LARGEST, RANKING_SMALLEST, daily_percentage, ranking_link, today
from braybotinho.ext.database import db, to_db_datetime
from braybotinho.models.mixins import utcnow
from braybotinho.utils.time import datetime
from braybotinho.ext.commands import Bucket, Cog, Context, Username, cooldown, command, examples, helper, usage

LARPS = [
    "\"eu sou diferente das outras pessoas\"",
    "personagem principal",
    "vilão incompreendido",
    "gamer profissional que nunca passou do ouro",
    "ex-jogador de futebol (jogou no recreio)",
    "especialista em tudo depois de ver um vídeo de 1 minuto",
    "influencer com 12 seguidores",
    "coach quântico",
    "CEO de startup que nunca lançou nada",
    "trader de cripto que só perdeu dinheiro",
    "sigma que ainda pede dinheiro pra mãe",
    "rico de Instagram com cartão bloqueado",
    "sommelier de vinho de caixinha",
    "hacker porque abriu o inspecionar elemento",
    "\"eu leio muito\" (leu a sinopse)",
    "streamer que vai estourar mês que vem desde 2019",
    "lobo solitário que manda bom dia no grupo da família",
    "psicólogo formado em vídeo de 30 segundos",
    "atleta de academia que foi duas vezes",
    "romântico incurável que visualiza e não responde",
    "investidor anjo com R$ 12 na conta",
    "\"eu não ligo pra opinião dos outros\" (lê todos os comentários)",
    "nerd de anime que viu só os filmes",
    "músico incompreendido que sabe tocar 2 acordes",
    "programador sênior que só copia do fórum",
    "monge zen que surta na fila do mercado",
    "pessoa misteriosa que posta 40 stories por dia",
    "chef de cozinha que só faz miojo",
    "intelectual que cita frase de filme como se fosse dele",
    "ex-pro player de um campeonato da escola",
]
LARP_LEVELS = [  # (até quantos %, comentário)
    (20, "quase convincente"),
    (40, "dá pra acreditar se não prestar atenção"),
    (60, "o chat já percebeu"),
    (80, "ninguém tá acreditando"),
    (95, "pode parar, ficou feio"),
    (100, "larp nível Oscar, já virou personagem de novela"),
]

ROASTS = [
    "você é a prova de que até a Twitch tem bug",
    "seu carisma tá em modo avião",
    "se fosse pra ser engraçado, você já teria sido",
    "você é o tipo de pessoa que perde no pedra, papel e tesoura contra o bot",
    "até o seu Wi-Fi tem mais conexão com as pessoas do que você",
    "você é o \"lagou\" em forma de gente",
    "sua opinião tem o mesmo peso de um termo de uso: ninguém lê",
    "você entra no chat e até os emotes ficam em silêncio",
    "você é tipo atualização do Windows: ninguém pediu e ainda demora",
    "se vergonha alheia gerasse energia, você abastecia o Brasil",
    "você não é burro, só tem azar quando pensa",
    "você é o motivo de o streamer ter ativado o slow mode",
    "nem o algoritmo te recomenda",
    "você tem a energia de um carregador paraguaio",
    "suas piadas chegam com 3 dias de atraso, igual entrega dos Correios",
    "você é aquele tutorial de 20 minutos que resolve o problema no último segundo, só que não resolve",
    "você é o NPC que dá a missão errada",
    "até o seu reflexo no espelho dá unfollow",
    "você é tipo bateria de celular velho: some quando mais precisa",
    "seu QI e o seu ping estão disputando quem é menor",
    "você é a pessoa que responde \"kkk\" sozinha no grupo",
    "se ser chato fosse profissão, você já era CEO",
    "você ganhou na loteria da vida e perdeu o bilhete",
    "você é o spoiler que ninguém pediu",
    "seu humor é igual sinal de operadora: some no meio da frase",
    "você é tão esquecível que até o bot precisou pesquisar quem é você",
    "você tem a confiança de quem nunca jogou ranqueada",
    "até o Clippy te acharia irritante",
    "você é a tela de carregamento da vida de alguém",
    "seu brilho é igual o da tela no modo economia",
    "você é o \"ok\" seco de uma conversa animada",
    "seu talento é igual senha do Wi-Fi da vizinha: ninguém sabe qual é",
    "você faz o lag parecer rápido",
    "até o corretor automático desistiu de você",
    "você é o motivo de existir o botão de pular anúncio",
    "seu plano de vida tem mais bug que jogo lançado na sexta",
    "você é o \"carregando...\" que nunca termina",
    "sua personalidade veio de um tutorial do YouTube com 200 visualizações",
    "você é aquele boleto que chega no dia do pagamento",
    "seus argumentos são igual guarda-chuva de camelô: quebram no primeiro vento",
    "você é a fila do banco em forma de gente",
    "até o bot de spam tem mais conversa que você",
    "você é tão previsível que até o algoritmo cansou",
    "seu ponto forte é ser fraco em tudo de forma consistente",
    "você é o \"áudio de 4 minutos\" que ninguém escuta",
    "você não erra, você inova no fracasso",
    "você é o teclado sem a tecla da vírgula: confuso e cansativo",
    "seu histórico no chat é um museu de vergonha",
    "você é igual pop-up: aparece do nada e ninguém quer",
    "seu cérebro tem mais abas abertas do que o navegador, e todas travadas",
    "você é o tipo de pessoa que bate palma quando o avião pousa",
    "você é a música de espera do telemarketing",
    "seu senso de humor tá na garantia, mas perdeu a nota fiscal",
    "você é o \"amanhã eu começo\" da academia",
    "até o modo fácil acha você difícil",
    "você é o cabo HDMI que só funciona na terceira tentativa",
    "sua presença no chat é igual mosquito: pequena, mas incomoda",
    "você é o patch que piorou o jogo",
    "seu carisma foi nerfado",
    "você é a skin padrão da vida",
    "você é o tipo de jogador que cai do mapa no tutorial",
    "você entrou no servidor e o ping subiu",
    "seu ranking é ferro com orgulho",
    "você é o colega que joga a granada no próprio time",
    "você é o \"gg ez\" de quem perdeu",
    "seu K/D é igual a sua vida social: zerado",
    "até o NPC desvia de você",
    "você joga igual quem tá com o controle desligado",
    "seu save game foi corrompido de nascença",
    "você é o easter egg que ninguém procurou",
    "você é o follow de volta que nunca veio",
    "suas mensagens têm mais erro de digitação que acerto",
    "você é o \"quem?\" da festa",
    "você chega no grupo e a conversa morre na hora",
    "seu humor é igual pão de ontem: duro e ninguém quer",
    "você é o motivo de o streamer fingir que não viu a mensagem",
    "até seu horóscopo pediu desculpas",
    "você é igual promoção de Black Friday: parece bom e é metade do dobro",
    "você é o despertador da segunda-feira em forma de gente",
    "seu sobrenome deveria ser \"tanto faz\"",
    "você ganha discussão só quando o outro desiste de cansaço",
    "você é aquele vídeo vertical que alguém gravou de lado",
    "seu cheiro de vitória é cheiro de miojo queimado",
    "você é o tipo de pessoa que lê o manual depois de quebrar",
    "você é a nota de rodapé da história de alguém",
    "até seu eco demora pra responder",
    "você é o \"rsrs\" no meio de uma briga",
    "seu talento oculto continua muito bem escondido",
    "você é o print que alguém mandou no grupo errado",
    "sua aura tá devendo pro banco",
    "você é igual sinal do GPS no túnel: perdido",
    "você é o mute que o streamer esqueceu de tirar",
    "seu bom senso tá em manutenção desde 2015",
    "você é a fila do micro-ondas no trabalho",
    "você digita \"kkkkkkkk\" com a cara mais séria do mundo",
    "você é o motivo de inventarem o botão de denunciar",
    "você tem a energia de um domingo às 18h",
    "seu ego é maior que o seu armazenamento, e o armazenamento tá cheio",
    "você é igual figurinha repetida: ninguém troca",
    "você é a atualização obrigatória que trava o celular",
]

AURA_UP = [
    "chegou no chat e não mandou \"oi sumido\"",
    "acertou o palpite do jogo",
    "não deu spoiler de nada hoje",
    "segurou o sub mesmo na crise",
    "mandou um meme que todo mundo riu",
    "chegou atrasado na live com uma desculpa boa",
    "ganhou a aposta sem se gabar",
    "ficou quieto quando era pra ficar quieto",
    "foi o primeiro a dar bom dia e todo mundo respondeu",
    "fez a jogada e saiu como se nada tivesse acontecido",
]
AURA_DOWN = [
    "mandou \"kkk\" sozinho no chat",
    "perdeu a aposta pra um bot",
    "pediu pro streamer jogar outra coisa",
    "deu spoiler sem querer (querendo)",
    "mandou o mesmo emote 15 vezes",
    "riu da própria piada antes de terminar",
    "tomou timeout e voltou fingindo que nada aconteceu",
    "falou \"primeiro\" e chegou em décimo",
    "explicou a piada depois que ninguém riu",
    "foi pego larpando de gamer profissional",
]

DELULU = [  # (até quantos %, comentário)
    (15, "pé no chão, nem parece da internet"),
    (35, "uma ilusãozinha saudável"),
    (55, "já acha que o streamer leu a mensagem dele de propósito"),
    (75, "jura que o crush curtiu o story porque gosta"),
    (90, "já escolheu o nome dos filhos com alguém que nem sabe que existe"),
    (100, "delulu é a solução e você é o presidente"),
]

RED_FLAGS = [
    "responde áudio de 2 minutos com \"ok\"",
    "manda \"oi\" e some por 3 dias",
    "fala \"então, voltando\" e nunca volta",
    "tem 47 abas abertas e diz que é organizado",
    "fala \"sem ofensa\" antes de ofender",
    "visualiza no story mas não responde a mensagem",
    "deixa o celular sempre no modo silencioso de propósito",
    "pula a abertura do anime mas assiste os créditos de filme",
    "diz que não liga pra futebol e xinga o juiz",
    "nunca devolve o carregador emprestado",
    "come a última fatia sem perguntar",
    "diz \"já tô chegando\" ainda no banho",
    "acha que \"kkkkk\" é resposta completa",
    "joga ranqueada às 3 da manhã em dia de semana",
    "põe o leite antes do cereal",
    "tem o volume do celular no máximo no transporte público",
    "fala \"vou ver e te aviso\" e nunca avisa",
    "lê só o título da notícia e já tem opinião formada",
    "dá unfollow e follow de novo pra ver se a pessoa percebe",
    "tem 3 mil notificações não lidas e vive em paz",
    "salva meme pra mandar depois e nunca manda",
    "chama todo jogo novo de \"Dark Souls do gênero\"",
    "culpa o lag quando perde e o talento quando ganha",
    "compra jogo na promoção e nunca abre",
    "tem 200 jogos na biblioteca e joga sempre o mesmo",
    "dá spoiler e diz \"mas isso todo mundo já sabe\"",
    "pede \"só mais uma partida\" há 4 horas",
    "pausa o filme pra explicar o filme",
    "manda print em vez de copiar o link",
    "deixa o vídeo no 2x e diz que assistiu",
    "responde \"kk\" com dois K só (frieza total)",
    "liga a câmera da call com o teto aparecendo",
    "esquece o microfone aberto na call",
    "manda mensagem \"tá acordado?\" às 2 da manhã",
    "diz \"não sou de brigar\" e briga no comentário do vídeo",
    "abre o pacote de bolacha pelo lado errado",
    "deixa um gole de refrigerante na garrafa e guarda na geladeira",
    "guarda a caixa vazia do leite na geladeira",
    "fala \"perdi o fone\" com o fone no pescoço",
    "chama qualquer jogo difícil de \"mal otimizado\"",
    "compra skin antes de aprender a jogar",
    "troca de main toda semana",
    "dá AFK no meio da ranqueada pra pegar comida",
    "jura que não tava tiltado",
    "joga de suporte e reclama que ninguém protege",
    "manda \"rs\" sem rir",
    "responde e-mail com \"segue em anexo\" e esquece o anexo",
    "chega 15 minutos atrasado e pergunta \"já começou?\"",
    "fala \"amanhã eu começo a dieta\" toda segunda",
    "põe despertador de 5 em 5 minutos desde as 6",
    "deixa 98% de bateria e diz que tá acabando",
    "anda com o celular com a tela trincada há 2 anos",
    "nunca atualiza o celular e reclama que tá lento",
    "tem senha \"123456\" e se acha hacker",
    "pede a senha do wi-fi antes de dizer oi",
    "deixa o PC ligado a noite toda \"baixando um negócio\"",
    "tem 0 bytes livres no HD e não apaga nada",
    "guarda print de conversa de 2019",
    "escreve \"mds\" em vez de \"meu deus\" até falando",
    "responde pergunta com outra pergunta",
    "manda 12 mensagens seguidas em vez de uma",
    "fala \"cinco minutinhos\" e some por uma hora",
    "come miojo cru e defende isso",
    "acha que pizza de ketchup é aceitável",
    "bebe café gelado esquecido na mesa",
    "diz que não assiste reality e sabe o nome de todos",
    "assiste série dublada e legendada ao mesmo tempo",
    "começa 6 séries e não termina nenhuma",
    "chora em comercial de margarina",
    "grita com o jogo como se o personagem ouvisse",
    "xinga o NPC por andar devagar",
    "salva o jogo de 2 em 2 minutos",
    "nunca usa os itens de cura \"pra guardar pra depois\"",
    "termina o jogo com 99 poções no inventário",
    "lê os termos de uso (ninguém faz isso)",
    "aceita os cookies de todos os sites sem ler",
    "clica em \"lembrar depois\" na atualização há meses",
    "entra no grupo e silencia na mesma hora",
    "responde \"tô de boa\" e tá claramente bravo",
    "diz \"faço em 5 minutos\" e leva o dia todo",
    "deixa a louça \"de molho\" por 3 dias",
    "põe a roupa limpa na cadeira em vez do armário",
    "tem uma cadeira só pra roupa",
    "compra RGB pra tudo e chama de \"setup profissional\"",
    "chama mouse pad de \"tapete\"",
    "não tira o plástico da tela do monitor novo",
    "deixa o adesivo da marca no notebook pra todo mundo ver",
    "pergunta o preço e diz \"tá caro\" sem saber quanto custa",
    "comenta \"primeiro\" em todo vídeo",
    "dá dislike sem assistir",
]

SIGMAS = [  # (classe, emoji)
    ("sigma", "🐺"),
    ("alfa", "🦁"),
    ("beta", "🐑"),
    ("ômega", "🐢"),
    ("NPC", "🤖"),
    ("gigachad", "🗿"),
    ("sigma de Taubaté", "🐕"),
    ("lobo solitário (de pelúcia)", "🧸"),
]
SIGMA_REASONS = [
    "dorme às 4 da manhã e chama isso de grindset",
    "toma café sem açúcar só pra postar",
    "não responde mensagem e diz que é foco",
    "assistiu um vídeo de motivação e já se sente outra pessoa",
    "anda sempre com fone sem nada tocando",
    "fala \"eu e Deus\" no story toda segunda",
    "faz musculação mental (não faz nada)",
    "acordou às 5h uma vez em 2022 e não para de falar disso",
    "tem foto de perfil olhando pro horizonte",
    "chama a mãe de \"minha gerente\"",
    "come frango com batata doce e conta pra todo mundo",
    "diz que não tem tempo pra relacionamento (ninguém pediu)",
]


def daily_pick(key: str, options: list, day: str = ""):
    """Um item da lista, fixo durante o dia para a mesma chave (como o %love e o %hate)."""
    digest = hashlib.sha256(f"{key}:{day or today()}".encode()).hexdigest()
    return options[int(digest, 16) % len(options)]


def aura_day() -> str:
    """O dia do %aura: vira à meia-noite UTC (21h de Brasília), junto com o cookie diário."""
    return utcnow().date().isoformat()


def aura_points(name: str) -> int:
    """Os pontos de aura do dia: de -10.000 a +10.000, em passos de 50, fixos durante o dia."""
    return (daily_percentage(f"aura:{name}", aura_day()) * 200 - 10_000) // 50 * 50


def farm_aura(user_id: str, name: str, channel: str, points: int) -> tuple[int, bool]:
    """Soma os pontos do dia ao saldo, só na primeira vez do dia. Devolve (saldo, se já tinha farmado hoje)."""
    day = aura_day()
    row = db.fetchone("SELECT total, last_day FROM aura WHERE user_id = ?", (user_id,))
    now = to_db_datetime(datetime.utcnow())
    db.execute("INSERT OR IGNORE INTO aura_channels (user_id, channel) VALUES (?, ?)", (user_id, channel))
    if row and row["last_day"] == day:
        db.execute("UPDATE aura SET name = ? WHERE user_id = ?", (name, user_id))
        return row["total"], True
    total = (row["total"] if row else 0) + points
    db.execute(
        "INSERT INTO aura (user_id, name, total, last_day, last_points, updated_on) VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET name = excluded.name, total = excluded.total, last_day = excluded.last_day, "
        "last_points = excluded.last_points, updated_on = excluded.updated_on",
        (user_id, name, total, day, points, now),
    )
    return total, False


def aura_ranking(channel: str = "", smallest: bool = False, limit: int = 5) -> list[tuple[str, int]]:
    """Saldos de aura (do canal, ou de todos), menos quem usou %unmention; desempate em ordem alfabética."""
    join, params = ("JOIN aura_channels c ON c.user_id = a.user_id AND c.channel = ?", [channel]) if channel else ("", [])
    rows = db.fetchall(
        f"SELECT a.name, a.total FROM aura a {join} LEFT JOIN user_settings s ON s.user_id = a.user_id "
        f"WHERE COALESCE(s.unmention, 0) = 0 ORDER BY a.total {'ASC' if smallest else 'DESC'}, a.name LIMIT ?",
        (*params, limit),
    )
    return [(row["name"], row["total"]) for row in rows]


def aura_text(points: int, sign: bool = True) -> str:
    text = f"{abs(points):,}".replace(",", ".")
    return (("+" if points >= 0 else "−") + text) if sign else text


def level(percentage: int, levels: list[tuple[int, str]]) -> str:
    return next(comment for limit, comment in levels if percentage <= limit)


class Zoeira(Cog):
    """Zoeira

    Larp, aura, delulu, red flag e sigma (um resultado por pessoa a cada dia) e roast (uma zoada nova a cada vez)
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.recent_roasts: dict[str, deque] = {}  # as últimas zoadas de cada canal, para não repetir logo
        self.recent_redflags: dict[str, deque] = {}  # as últimas red flags de cada canal

    async def target(self, ctx: Context, name: str) -> tuple[str, str] | None:
        """Quem é o alvo e como chamá-lo ("você" ou "@fulano"); None se a pessoa optou por não ser mencionada."""
        name = name or ctx.author.name
        if name == ctx.author.name:
            return name, "você"
        user = await self.bot.fetch_user_db(name)
        if user and user.settings and not user.settings.mention:
            await ctx.reply("esse usuário optou por não permitir ser mencionado")
            return None
        return name, f"@{name}"

    @helper("descubra de quem alguém está larpando hoje e o nível de larp")
    @usage("para usar: %larp <nome_do_usuario|autor>")
    @examples(("%larp", "o seu larp de hoje"), ("%larp fulano", "o larp do fulano hoje"))
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["larpando"])
    async def larp(self, ctx: Context, name: Username = "") -> None:
        if name == self.bot.nick:
            return await ctx.reply("eu não larpo, eu sou literalmente um robô 🤖")
        found = await self.target(ctx, name)
        if not found:
            return None
        name, who = found
        persona = daily_pick(f"larp:{name}", LARPS)
        percentage = daily_percentage(f"larp:{name}")
        return await ctx.reply(f"{who} hoje está larpando de {persona} 🎭 nível de larp: {percentage}% ({level(percentage, LARP_LEVELS)})")

    @helper("o bot dá uma zoada em alguém (uma diferente a cada vez)")
    @usage("para usar: %roast <nome_do_usuario|autor>")
    @examples(("%roast fulano", "zoa o fulano"), ("%roast", "zoa você mesmo"))
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["zoar", "flame"])
    async def roast(self, ctx: Context, name: Username = "") -> None:
        if name == self.bot.nick:
            return await ctx.reply("tentou me zoar? eu rodo num servidor que custa menos que o seu lanche 🤖")
        found = await self.target(ctx, name)
        if not found:
            return None
        name, who = found
        # aleatória a cada uso, sem repetir as 40 últimas do canal
        recent = self.recent_roasts.setdefault(ctx.channel.name, deque(maxlen=40))
        line = random.choice([r for r in ROASTS if r not in recent])
        recent.append(line)
        return await ctx.reply(f"{who}, {line} 🔥" if who != "você" else f"{line} 🔥")

    @helper("farme (ou perca) aura uma vez por dia e veja o saldo de aura de alguém")
    @usage("para usar: %aura <nome_do_usuario|autor>")
    @examples(("%aura", "farma a sua aura de hoje e mostra o seu saldo"), ("%aura fulano", "a aura de hoje do fulano"))
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def aura(self, ctx: Context, name: Username = "") -> None:
        if name == self.bot.nick:
            return await ctx.reply("minha aura é infinita, eu nunca tomei timeout 🤖✨")
        found = await self.target(ctx, name)
        if not found:
            return None
        name, who = found
        if who == "você":
            user_id = str(ctx.author.id)
        else:
            twitch_user = await self.bot.fetch_user(name)
            if not twitch_user:
                return await ctx.reply(f"não achei ninguém chamado @{name} na Twitch")
            user_id = str(twitch_user.id)
        points = aura_points(name)
        total, already = await asyncio.to_thread(farm_aura, user_id, name, ctx.channel.name, points)
        total_text = f"saldo: {aura_text(total)} de aura"
        if already:
            done = "farmou" if points >= 0 else "perdeu"
            hour, left = next_batch()
            return await ctx.reply(
                f"{who} já {done} {aura_text(points, sign=points >= 0)} de aura hoje, a próxima sai às {hour} (daqui {left}) ⌛ | {total_text}"
            )
        if points >= 0:
            reason = daily_pick(f"aura-motivo:{name}", AURA_UP, aura_day())
            return await ctx.reply(f"{who} ganhou {aura_text(points)} de aura hoje ✨ ({reason}) | {total_text}")
        reason = daily_pick(f"aura-motivo:{name}", AURA_DOWN, aura_day())
        return await ctx.reply(f"{who} perdeu {aura_text(points, sign=False)} de aura hoje 📉 ({reason}) | {total_text}")

    @helper("veja quem tem mais (ou menos) aura no canal ou em todos os canais")
    @usage("para usar: %rankaura <maiores|menores> <geral>")
    @examples(
        ("%rankaura", "quem tem mais aura neste canal"),
        ("%rankaura menores", "quem tem menos aura neste canal"),
        ("%rankaura geral", "quem tem mais aura em todos os canais"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["topaura"])
    async def rankaura(self, ctx: Context, *, order: str = "") -> None:
        smallest = everywhere = False
        for word in order.lower().split():
            if word in RANKING_SMALLEST:
                smallest = True
            elif word in RANKING_GLOBAL:
                everywhere = True
            elif word not in RANKING_LARGEST:
                return await ctx.reply(f"para usar: {ctx.prefix}rankaura <maiores|menores> <geral>")
        channel = "" if everywhere else ctx.channel.name
        ranked = await asyncio.to_thread(aura_ranking, channel, smallest)
        if not ranked:
            where = "" if everywhere else " deste canal"
            return await ctx.reply(f"ninguém{where} farmou aura ainda, use {ctx.prefix}aura")
        title = f"{'menos' if smallest else 'mais'} aura {'(geral)' if everywhere else 'do canal'}"
        # sem "@" para não notificar todo mundo do ranking
        entries = " | ".join(f"{i}º {n} {aura_text(t)}" for i, (n, t) in enumerate(ranked, start=1))
        query = [f"canal={channel}"] if channel else []
        if smallest:
            query.append("ordem=menores")
        return await ctx.reply(f"{title}: {entries}{ranking_link('ranking/aura' + ('?' + '&'.join(query) if query else ''))}")

    @helper("veja quanto alguém está delulu (iludido) hoje, de 1 a 100%")
    @usage("para usar: %delulu <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["iludido", "iludida"])
    async def delulu(self, ctx: Context, name: Username = "") -> None:
        if name == self.bot.nick:
            return await ctx.reply("0% delulu, eu sei que sou só um bot 🤖")
        found = await self.target(ctx, name)
        if not found:
            return None
        name, who = found
        percentage = max(1, daily_percentage(f"delulu:{name}"))
        return await ctx.reply(f"{who} está {percentage}% delulu hoje 🦄 ({level(percentage, DELULU)})")

    @helper("descubra uma red flag de alguém (muda a cada uso)")
    @usage("para usar: %redflag <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["flag", "bandeiravermelha"])
    async def redflag(self, ctx: Context, name: Username = "") -> None:
        if name == self.bot.nick:
            return await ctx.reply("minha red flag: respondo todo mundo em menos de 1 segundo 🤖🚩")
        found = await self.target(ctx, name)
        if not found:
            return None
        name, who = found
        # aleatória a cada uso, sem repetir as 40 últimas do canal
        recent = self.recent_redflags.setdefault(ctx.channel.name, deque(maxlen=40))
        flag = random.choice([f for f in RED_FLAGS if f not in recent])
        recent.append(flag)
        whose = "sua red flag" if who == "você" else f"a red flag de {who}"
        return await ctx.reply(f"{whose}: {flag} 🚩")

    @helper("descubra se alguém é sigma, alfa, beta ou NPC hoje")
    @usage("para usar: %sigma <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["alfa", "beta"])
    async def sigma(self, ctx: Context, name: Username = "") -> None:
        if name == self.bot.nick:
            return await ctx.reply("eu sou um bot, estou acima dessa hierarquia 🤖🗿")
        found = await self.target(ctx, name)
        if not found:
            return None
        name, who = found
        kind, emoji = daily_pick(f"sigma:{name}", SIGMAS)
        reason = daily_pick(f"sigma-motivo:{name}", SIGMA_REASONS)
        return await ctx.reply(f"{who} hoje é {kind} {emoji}: {reason}")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Zoeira(bot))
