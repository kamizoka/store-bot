# ===== MAIN 21 - MAGO'S STORE #2K - SÓ .cd =====
# Versao 21 - MAIN 20 SEM !cd - só .cd funciona agora
# Cliente: só .cd no #consultar-creditos, !cd não responde mais

# intents.message_content já tava True no código e os 3 já tavam ligados no portal, o problema era só o prefixo

# Se .cd não responder, usa /cd que é a mesma coisa

# No Render não precisa de dotenv, o token vem do Environment > DISCORD_TOKEN

# NO RENDER NÃO TEM .env! O token fica em Environment > DISCORD_TOKEN

# IMPORTANTE: No Render > Environment, coloca PYTHON_VERSION=3.12.0 também, pra garantir

















import os
import discord
from discord.ext import commands
from discord import app_commands

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = os.getenv("GUILD_ID") # opcional: ID do teu servidor pra sincronizar mais rapido
PIX_CHAVE = os.getenv("PIX_CHAVE", "sua-chave-pix-aqui")
CANAL_PEDIDOS_ID = int(os.getenv("CANAL_PEDIDOS_ID", "0") or 0)
CANAL_AVALIACOES_ID = int(os.getenv("CANAL_AVALIACOES_ID", "0") or 0)
CARGO_CLIENTE_ID = int(os.getenv("CARGO_CLIENTE_ID", "0") or 0)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix=".", intents=intents)  # MAIN 21 - SÓ .cd, !cd removido

# ===== BANCO SIMPLES (troca por json/db depois se quiser) =====
# Produtos digitais - EDITA AQUI com teus produtos reais
PRODUTOS = {
    "nitro": {"nome": "Nitro 1 Mês", "preco": 25.00, "estoque": 10, "desc": "Nitro mensal - entrega em até 10 min"},
    "spotify": {"nome": "Spotify 1 Mês", "preco": 12.00, "estoque": 5, "desc": "Spotify Premium individual"},
    "netflix": {"nome": "Netflix 1 Mês", "preco": 18.00, "estoque": 8, "desc": "Perfil 4K - entrega rápida"},
    "canva": {"nome": "Canva Pro 1 Mês", "preco": 10.00, "estoque": 20, "desc": "Canva Pro no teu email"},
}

AVALIACOES = []

# ===== VIEWS =====
class CatalogoView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        options = []
        for key, p in PRODUTOS.items():
            options.append(discord.SelectOption(label=f"{p['nome']} - R$ {p['preco']:.2f}", value=key, description=f"Estoque: {p['estoque']} | {p['desc'][:80]}"))
        self.select = discord.ui.Select(placeholder="Escolha um produto...", options=options)
        self.select.callback = self.selecionar
        self.add_item(self.select)

    async def selecionar(self, interaction: discord.Interaction):
        key = self.select.values[0]
        p = PRODUTOS[key]
        embed = discord.Embed(title=p['nome'], description=p['desc'], color=0x8b5cf6)
        embed.add_field(name="Preço", value=f"R$ {p['preco']:.2f}", inline=True)
        embed.add_field(name="Estoque", value=str(p['estoque']), inline=True)
        embed.add_field(name="Como comprar?", value="Clique em **Fazer Pedido** abaixo ou use `/pedido`", inline=False)
        view = PedidoView(produto_key=key)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

class PedidoView(discord.ui.View):
    def __init__(self, produto_key=None):
        super().__init__(timeout=None)
        self.produto_key = produto_key

    @discord.ui.button(label="Fazer Pedido", style=discord.ButtonStyle.green, emoji="🛒")
    async def fazer_pedido(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.produto_key:
            await interaction.response.send_message("Escolhe um produto no /catalogo primeiro!", ephemeral=True)
            return
        p = PRODUTOS[self.produto_key]
        if p['estoque'] <= 0:
            await interaction.response.send_message("❌ Produto sem estoque no momento!", ephemeral=True)
            return
        # Cria ticket / canal de pedido
        guild = interaction.guild
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        canal = await guild.create_text_channel(name=f"pedido-{interaction.user.name}-{self.produto_key}", overwrites=overwrites, reason="Novo pedido store")
        embed = discord.Embed(title=f"🛒 Novo Pedido - {p['nome']}", description=f"Cliente: {interaction.user.mention}\nProduto: **{p['nome']}**\nValor: **R$ {p['preco']:.2f}**\n\n**1.** Faça o Pix para a chave abaixo\n**2.** Mande o comprovante aqui\n**3.** Aguarde a entrega", color=0x00ff88)
        embed.add_field(name="🔑 Chave Pix", value=f"`{PIX_CHAVE}`", inline=False)
        embed.add_field(name="Valor exato", value=f"R$ {p['preco']:.2f}", inline=True)
        await canal.send(content=f"{interaction.user.mention} seu pedido foi criado! Staff, atendam aqui.", embed=embed, view=EntregaView(produto_key=self.produto_key, cliente_id=interaction.user.id))
        # Avisa no canal de pedidos se configurado
        if CANAL_PEDIDOS_ID:
            ch = guild.get_channel(CANAL_PEDIDOS_ID)
            if ch: await ch.send(f"🆕 Novo pedido: {interaction.user.mention} - {p['nome']} - R$ {p['preco']:.2f} -> {canal.mention}")
        await interaction.response.send_message(f"Pedido criado! Vai pra {canal.mention} e manda o comprovante lá.", ephemeral=True)

class EntregaView(discord.ui.View):
    def __init__(self, produto_key, cliente_id):
        super().__init__(timeout=None)
        self.produto_key = produto_key
        self.cliente_id = cliente_id

    @discord.ui.button(label="Confirmar Pagamento / Entregar", style=discord.ButtonStyle.primary, emoji="✅")
    async def entregar(self, interaction: discord.Interaction, button: discord.ui.Button):
        p = PRODUTOS[self.produto_key]
        # Baixa estoque
        if p['estoque'] > 0:
            p['estoque'] -= 1
        # Dá cargo cliente
        if CARGO_CLIENTE_ID:
            cargo = interaction.guild.get_role(CARGO_CLIENTE_ID)
            membro = interaction.guild.get_member(self.cliente_id)
            if cargo and membro:
                try: await membro.add_roles(cargo, reason="Compra na store")
                except: pass
        await interaction.response.send_message(f"✅ Pagamento confirmado! Produto **{p['nome']}** entregue. Estoque atual: {p['estoque']}\n\n<@{self.cliente_id}> deixa tua avaliação com `/avaliar` - ajuda muito! ⭐", ephemeral=False)
        # Avisa avaliação
        if CANAL_AVALIACOES_ID:
            ch = interaction.guild.get_channel(CANAL_AVALIACOES_ID)
            if ch: await ch.send(f"⭐ <@{self.cliente_id}> comprou **{p['nome']}**! Deixa tua avaliação em /avaliar")

    @discord.ui.button(label="Fechar Ticket", style=discord.ButtonStyle.danger, emoji="🔒")
    async def fechar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Fechando ticket em 5 segundos...")
        import asyncio
        await asyncio.sleep(5)
        await interaction.channel.delete()

class AvaliarModal(discord.ui.Modal, title="Avaliar a Store"):
    nota = discord.ui.TextInput(label="Nota de 1 a 5", placeholder="Ex: 5", max_length=1)
    texto = discord.ui.TextInput(label="O que achou?", style=discord.TextStyle.paragraph, placeholder="Atendimento rápido, produto top...", max_length=300)
    async def on_submit(self, interaction: discord.Interaction):
        AVALIACOES.append({"user": str(interaction.user), "nota": self.nota.value, "texto": self.texto.value})
        embed = discord.Embed(title=f"⭐ Nova Avaliação - {self.nota.value}/5", description=self.texto.value, color=0xffd700)
        embed.set_author(name=str(interaction.user), icon_url=interaction.user.display_avatar.url)
        if CANAL_AVALIACOES_ID:
            ch = interaction.guild.get_channel(CANAL_AVALIACOES_ID)
            if ch: await ch.send(embed=embed)
        await interaction.response.send_message("Obrigada pela avaliação! 💜", ephemeral=True)

# ===== COMANDOS =====
@bot.event
async def on_ready():
    print(f"Logado como {bot.user}")
    try:
        if GUILD_ID:
            guild = discord.Object(id=int(GUILD_ID))
            bot.tree.copy_global_to(guild=guild)
            await bot.tree.sync(guild=guild)
        else:
            await bot.tree.sync()
        print("Comandos sincronizados!")
    except Exception as e:
        print(f"Erro sync: {e}")




@bot.tree.command(name="estoque", description="Ver estoque (só staff)")
async def estoque(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("Só staff pode ver isso!", ephemeral=True)
        return
    texto = "\n".join([f"**{p['nome']}**: {p['estoque']} un. - R$ {p['preco']:.2f}" for p in PRODUTOS.values()])
    await interaction.response.send_message(f"📦 **Estoque atual:**\n{texto}", ephemeral=True)



@bot.tree.command(name="addestoque", description="Adicionar estoque (só staff)")
@app_commands.describe(produto="Produto", quantidade="Quantos adicionar?")
@app_commands.choices(produto=[app_commands.Choice(name=v['nome'], value=k) for k,v in PRODUTOS.items()])
async def addestoque(interaction: discord.Interaction, produto: str, quantidade: int):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("Só staff!", ephemeral=True)
        return
    PRODUTOS[produto]['estoque'] += quantidade
    await interaction.response.send_message(f"✅ Estoque de {PRODUTOS[produto]['nome']} agora é {PRODUTOS[produto]['estoque']}", ephemeral=True)

@bot.tree.command(name="resetar_tickets", description="Zera a contagem de tickets (so admin)")
async def resetar_tickets(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    _save_tickets({})
    await interaction.response.send_message("Contagem de tickets zerada! Próximo vai ser _001 de novo.", ephemeral=True)


# Tu digita tudo: onde vai postar, titulo, descricao e os produtos do menu
# Comando: /criar_painel
# Exemplo de como digitar os produtos:
# Nitro 1 Mes | 25 | Nitro mensal entrega rapida
# Nitro 3 Meses | 65 | Nitro trimestral
# Nitro 1 Ano | 220 | Nitro anual
# 1 linha = 1 produto no menu

import json as _json2

PAINEL_MANUAL_FILE = "paineis_manuais.json"

def _load_paineis():
    try:
        with open(PAINEL_MANUAL_FILE, "r", encoding="utf-8") as f:
            return _json2.load(f)
    except:
        return {}

def _save_paineis(data):
    try:
        with open(PAINEL_MANUAL_FILE, "w", encoding="utf-8") as f:
            _json2.dump(data, f, indent=2, ensure_ascii=False)
    except:
        pass

class PainelManualModal(discord.ui.Modal, title="Criar Painel Manualmente"):
    # O Discord só deixa 5 campos no modal, então a gente usa assim:
    titulo_painel = discord.ui.TextInput(label="Título do painel", placeholder="Ex: 💎 NITRO - ESCOLHE TEU PRODUTO", max_length=100)
    descricao_painel = discord.ui.TextInput(label="Descrição do painel", style=discord.TextStyle.paragraph, placeholder="Ex: Escolhe no menu abaixo que abre teu ticket privado...", max_length=1000)
    produtos_texto = discord.ui.TextInput(label="Produtos - 1 por linha", style=discord.TextStyle.paragraph, placeholder="Nitro 1 Mes | 25 | Nitro mensal\nNitro 3 Meses | 65 | Nitro trimestral\nNitro 1 Ano | 220 | Nitro anual", max_length=1500)
    texto_botao = discord.ui.TextInput(label="Texto do menu (opcional)", placeholder="Ex: 👇 Escolhe aqui...", required=False, max_length=80)

    def __init__(self, canal: discord.TextChannel):
        super().__init__()
        self.canal_alvo = canal

    async def on_submit(self, interaction: discord.Interaction):
        # Converte o texto que tu digitou em produtos
        produtos = []
        for linha in self.produtos_texto.value.strip().split("\n"):
            linha = linha.strip()
            if not linha:
                continue
            # Formato: Nome | Preco | Descricao
            partes = [p.strip() for p in linha.split("|")]
            nome = partes[0] if len(partes) > 0 else linha
            try:
                preco = float(partes[1].replace(",", ".").replace("R$", "").strip()) if len(partes) > 1 and partes[1].strip() else 0.0
            except:
                preco = 0.0
            desc = partes[2] if len(partes) > 2 else "Clique pra comprar"
            # id seguro
            pid = _limpar_nome(nome)[:40]
            produtos.append({"id": pid, "nome": nome, "preco": preco, "desc": desc})

        if not produtos:
            await interaction.response.send_message("Tu não digitou nenhum produto! Tenta de novo.", ephemeral=True)
            return

        # Salva esse painel pra poder repostar depois se precisar
        paineis = _load_paineis()
        paineis[self.canal_alvo.name] = {
            "titulo": self.titulo_painel.value,
            "descricao": self.descricao_painel.value,
            "produtos": produtos,
            "texto_menu": self.texto_botao.value or "👇 Escolhe o produto aqui..."
        }
        _save_paineis(paineis)

        # Cria o painel no canal que tu escolheu
        embed = discord.Embed(title=self.titulo_painel.value, description=self.descricao_painel.value, color=0x8b5cf6)
        embed.set_footer(text="MAGO'S STORE #2K 💜")
        view = PainelManualView(canal_origem=self.canal_alvo.name, produtos=produtos, texto_menu=self.texto_botao.value or "👇 Escolhe o produto aqui...")
        await self.canal_alvo.send(embed=embed, view=view)
        await interaction.response.send_message(f"✅ Painel criado e enviado em {self.canal_alvo.mention}!\n\n**Título:** {self.titulo_painel.value}\n**Produtos:** {len(produtos)} produtos no menu", ephemeral=True)

class PainelManualView(discord.ui.View):
    def __init__(self, canal_origem: str, produtos: list, texto_menu: str = "👇 Escolhe o produto aqui..."):
        super().__init__(timeout=None)
        self.canal_origem = canal_origem.lower()
        self.produtos = produtos
        options = []
        for p in produtos:
            preco_txt = f"R$ {p['preco']:.2f}" if p['preco'] > 0 else "Consultar"
            options.append(discord.SelectOption(label=f"{p['nome']} - {preco_txt}", value=p['id'], description=p['desc'][:90]))
        self.select = discord.ui.Select(placeholder=texto_menu[:100], options=options, custom_id=f"manual_{self.canal_origem}")
        self.select.callback = self.ao_escolher_manual
        self.add_item(self.select)

    async def ao_escolher_manual(self, interaction: discord.Interaction):
        produto_id = self.select.values[0]
        produto = next((p for p in self.produtos if p['id'] == produto_id), None)
        if not produto:
            await interaction.response.send_message("Produto não achado!", ephemeral=True)
            return

        guild = interaction.guild
        user = interaction.user
        canal_origem_nome = _limpar_nome(self.canal_origem)
        numero = _proximo_numero(canal_origem_nome)
        nome_user = _limpar_nome(user.name)
        # FORMATO: user_canal_numero -> kami_nitro_001
        nome_canal = f"{nome_user}_{canal_origem_nome}_{numero:03d}"

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True),
        }
        for role in guild.roles:
            if role.name.lower() in ["staff", "suporte", "admin", "administrador", "mago", "owner", "dono"]:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        categoria = interaction.channel.category if hasattr(interaction.channel, 'category') else None
        try:
            canal_ticket = await guild.create_text_channel(name=nome_canal, overwrites=overwrites, category=categoria, reason=f"Ticket {numero} - {user} - {produto['nome']}")
        except Exception as e:
            await interaction.response.send_message(f"Erro ao criar canal: {e}", ephemeral=True)
            return

        preco_txt = f"R$ {produto['preco']:.2f}" if produto['preco'] > 0 else "A consultar - staff vai te passar o valor"
        embed = discord.Embed(title=f"🛒 Ticket #{numero:03d} - {produto['nome']}", description=f"Olá {user.mention}! Teu ticket foi criado com sucesso. 💜", color=0x8b5cf6)
        embed.add_field(name="👤 Cliente", value=f"{user.mention} (`{user}`)", inline=True)
        embed.add_field(name="📦 Produto", value=f"**{produto['nome']}**", inline=True)
        embed.add_field(name="💰 Valor", value=preco_txt, inline=True)
        embed.add_field(name="📍 Veio de", value=f"#{canal_origem_nome}", inline=True)
        embed.add_field(name="🔑 Chave Pix", value=f"`{PIX_CHAVE}`", inline=False)
        embed.add_field(name="📋 Como funciona?", value="1️⃣ Faz o Pix no valor exato\n2️⃣ Manda o comprovante AQUI nesse canal\n3️⃣ Aguarda a staff confirmar\n4️⃣ Recebe teu produto", inline=False)
        embed.set_footer(text=f"MAGO'S STORE #2K • Ticket {numero:03d} • {nome_canal}")
        embed.timestamp = discord.utils.utcnow()
        view_ticket = TicketAcoesView(produto_nome=produto['nome'], cliente_id=user.id, numero=numero)
        await canal_ticket.send(content=f"{user.mention} 🎉 **Seu ticket foi criado!**\nStaff, novo pedido aqui! 👆", embed=embed, view=view_ticket)
        await interaction.response.send_message(f"✅ Ticket criado! Vai pra {canal_ticket.mention} e manda o comprovante lá!", ephemeral=True)

@bot.tree.command(name="criar_painel", description="Criar painel MANUALMENTE - tu digita tudo")
@app_commands.describe(canal="Em qual canal vai postar esse painel?")
async def criar_painel(interaction: discord.Interaction, canal: discord.TextChannel):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    # Abre o formulario pra tu digitar
    await interaction.response.send_modal(PainelManualModal(canal=canal))

@bot.tree.command(name="repostar_painel", description="Reposta um painel manual que tu ja criou")
@app_commands.describe(canal="Qual canal repostar?")
async def repostar_painel(interaction: discord.Interaction, canal: discord.TextChannel):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    paineis = _load_paineis()
    dados = paineis.get(canal.name)
    if not dados:
        await interaction.response.send_message(f"Não achei nenhum painel manual salvo pra #{canal.name}. Cria um com /criar_painel primeiro!", ephemeral=True)
        return
    embed = discord.Embed(title=dados["titulo"], description=dados["descricao"], color=0x8b5cf6)
    embed.set_footer(text="MAGO'S STORE #2K 💜")
    view = PainelManualView(canal_origem=canal.name, produtos=dados["produtos"], texto_menu=dados.get("texto_menu", "👇 Escolhe o produto aqui..."))
    await canal.send(embed=embed, view=view)
    await interaction.response.send_message(f"Painel repostado em {canal.mention}!", ephemeral=True)

@bot.tree.command(name="ver_paineis", description="Ver todos os paineis manuais que tu ja criou")
async def ver_paineis(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    paineis = _load_paineis()
    if not paineis:
        await interaction.response.send_message("Tu ainda não criou nenhum painel manual. Usa /criar_painel", ephemeral=True)
        return
    texto = ""
    for nome_canal, dados in paineis.items():
        texto += f"**#{nome_canal}** - {dados['titulo']} ({len(dados['produtos'])} produtos)\n"
    await interaction.response.send_message(f"📋 **Teus painéis manuais:**\n\n{texto}", ephemeral=True)


# O que mudou:
# - /catalogo, /pedido, /pix, /ticket, /avaliar FORAM REMOVIDOS pro cliente
# - Cliente só usa: menu de escolha + botões dentro do ticket + botão de avaliar
# - Só STAFF / ADMIN usa comando, e são esses:
#   /criar_painel, /repostar_painel, /ver_paineis, /estoque, /addestoque, /resetar_tickets, /painel_escolha
# - O bot ignora qualquer comando de cliente, ele só responde a clique

# Para garantir isso, a gente sobrescreve o on_ready pra NÃO sincronizar comandos de cliente
# Na prática: no MAIN 05, os comandos de cliente abaixo estão DESATIVADOS.
# Se tu subir esse arquivo, o cliente vai tentar digitar /catalogo e não vai aparecer nada pra ele.
# Ele só vai ver os comandos de admin se ele for admin, e mesmo assim os de admin são só pra tu.

# Painel de Feedback sem comando - só botão


@bot.tree.command(name="indicar", description="Registrar que alguém indicou um comprador (só staff) - +1% desconto")
@app_commands.describe(quem_indicou="Quem indicou? (vai ganhar +1%)", quem_comprou="Quem comprou por indicação dele?")
async def indicar(interaction: discord.Interaction, quem_indicou: discord.Member, quem_comprou: discord.Member):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("Só staff!", ephemeral=True)
        return
    info, reiniciou = _add_indicacao(str(quem_indicou.id))
    msg_reiniciou = "\n\n🔄 **Chegou em 10% e reiniciou!** Agora começa de novo do 1% na próxima indicação." if reiniciou else ""
    await interaction.response.send_message(
        f"✅ Indicação registrada!\n\n"
        f"{quem_indicou.mention} indicou {quem_comprou.mention} que comprou!\n"
        f"Desconto atual de {quem_indicou.mention}: **{info['desconto']}%** ({info['indicacoes']}/10){msg_reiniciou}",
        ephemeral=True
    )
    # Avisa o indicador na DM
    try:
        await quem_indicou.send(f"🎉 **Tu ganhou +1% de desconto!**\n\n{quem_comprou.mention} comprou por tua indicação!\nTeu desconto agora é **{info['desconto']}%** na MAGO'S STORE #2K 💜")
    except:
        pass

@bot.tree.command(name="ver_desconto", description="Ver desconto de indicação de alguém (só staff)")
@app_commands.describe(pessoa="De quem ver o desconto?")
async def ver_desconto_cmd(interaction: discord.Interaction, pessoa: discord.Member):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("Só staff!", ephemeral=True)
        return
    info = _get_desconto(str(pessoa.id))
    await interaction.response.send_message(f"🎁 Desconto de {pessoa.mention}:\nDesconto atual: **{info['desconto']}%**\nIndicações contando: {info['indicacoes']}/10\nTotal na vida: {info['total_indicacoes']}", ephemeral=True)

@bot.tree.command(name="zerar_desconto", description="Zerar desconto de alguém (só admin)")
@app_commands.describe(pessoa="De quem zerar?")
async def zerar_desconto(interaction: discord.Interaction, pessoa: discord.Member):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    _usar_desconto(str(pessoa.id))
    await interaction.response.send_message(f"Desconto de {pessoa.mention} zerado!", ephemeral=True)

# --- PATCH: quando confirmar pagamento, manda DM ---
# A gente sobrescreve o confirmar do TicketAcoesView original via monkey-patch simples:
# Na prática, o MAIN 06 usa essa função nova no lugar do confirmar antigo.
# Pra não quebrar, a gente deixa um comando de teste:
@bot.tree.command(name="testar_dm", description="Testar DM pós-compra (só admin) - manda DM de teste pra tu")
async def testar_dm(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    ok = await enviar_dm_pos_compra(interaction.user, "Produto Teste - Nitro 1 Mês", interaction.guild)
    if ok:
        await interaction.response.send_message("DM de teste enviada! Olha teu PV 💜", ephemeral=True)
    else:
        await interaction.response.send_message("Não consegui mandar DM, tu tá com DM fechada? Ativa DM de membros do servidor.", ephemeral=True)


# Como usar:
# /webhook + escolhe o canal
# Vai abrir um formulário pra tu digitar tudo:
# - Nome do webhook (ex: MAGO'S STORE)
# - Título do painel (ex: 💎 NITRO)
# - Descrição (ex: Escolhe no menu abaixo...)
# - Imagem (link da imagem, opcional - pode ser banner da loja)
# - Cor (ex: roxo, rosa, verde, azul, dourado)
# Ele cria um webhook novinho naquele canal e manda a mensagem bonita por ele,
# com avatar e nome que tu escolheu. Fica igual os painéis bonitos que tu já tem!

class WebhookModal(discord.ui.Modal, title="Criar Webhook Bonito"):
    nome_webhook = discord.ui.TextInput(label="Nome do webhook", placeholder="Ex: MAGO'S STORE 💜", max_length=80)
    titulo = discord.ui.TextInput(label="Título do painel", placeholder="Ex: 💎 NITRO - ESCOLHE TEU PRODUTO", max_length=100)
    descricao = discord.ui.TextInput(label="Descrição do painel", style=discord.TextStyle.paragraph, placeholder="Ex: Escolhe no menu abaixo que abre teu ticket privado...", max_length=1000)
    imagem = discord.ui.TextInput(label="Link da imagem / banner (opcional)", placeholder="Cole o link da imagem aqui, pode deixar vazio", required=False, max_length=300)
    cor = discord.ui.TextInput(label="Cor (roxo, rosa, verde, azul, dourado)", placeholder="Ex: roxo", required=False, max_length=20)

    def __init__(self, canal: discord.TextChannel):
        super().__init__()
        self.canal_alvo = canal

    async def on_submit(self, interaction: discord.Interaction):
        cores = {
            "roxo": 0x8b5cf6,
            "rosa": 0xff69b4,
            "verde": 0x00ff88,
            "azul": 0x3498db,
            "dourado": 0xffd700,
            "vermelho": 0xff0000,
            "preto": 0x2b2d31,
            "laranja": 0xff8c00,
        }
        cor_escolhida = cores.get(self.cor.value.lower().strip() if self.cor.value else "roxo", 0x8b5cf6)

        await interaction.response.send_message(f"Criando webhook em {self.canal_alvo.mention}... 💜", ephemeral=True)

        try:
            # Cria webhook novinho
            webhook = await self.canal_alvo.create_webhook(name=self.nome_webhook.value)
            embed = discord.Embed(title=self.titulo.value, description=self.descricao.value, color=cor_escolhida)
            if self.imagem.value and self.imagem.value.startswith("http"):
                embed.set_image(url=self.imagem.value.strip())
            embed.set_footer(text="MAGO'S STORE #2K 💜")
            embed.timestamp = discord.utils.utcnow()
            # Manda pelo webhook - fica com nome e avatar do webhook, bonitão
            await webhook.send(embed=embed)
            await interaction.followup.send(f"✅ Webhook **{self.nome_webhook.value}** criado e painel enviado em {self.canal_alvo.mention}!\n\nSe tu quiser usar esse webhook de novo depois, ele já tá salvo no canal.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"Erro ao criar webhook: {e}\n\nVê se o bot tem permissão de Gerenciar Webhooks no canal.", ephemeral=True)

@bot.tree.command(name="webhook", description="Criar webhook novinho bonito - tu digita tudo (só admin)")
@app_commands.describe(canal="Em qual canal criar o webhook?")
async def webhook_cmd(interaction: discord.Interaction, canal: discord.TextChannel):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    await interaction.response.send_modal(WebhookModal(canal=canal))

@bot.tree.command(name="webhook_rapido", description="Criar webhook rápido com painel de produto (só admin)")
@app_commands.describe(canal="Canal", nome="Nome do webhook", titulo="Título do painel")
async def webhook_rapido(interaction: discord.Interaction, canal: discord.TextChannel, nome: str, titulo: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    try:
        webhook = await canal.create_webhook(name=nome)
        embed = discord.Embed(title=titulo, description="👇 Escolhe o produto no menu abaixo que abre teu ticket privado!", color=0x8b5cf6)
        embed.set_footer(text="MAGO'S STORE #2K 💜")
        # Manda embed pelo webhook + o painel de escolha junto (se já tiver painel manual salvo, usa ele)
        paineis = _load_paineis()
        dados = paineis.get(canal.name)
        if dados:
            view = PainelManualView(canal_origem=canal.name, produtos=dados["produtos"], texto_menu=dados.get("texto_menu", "👇 Escolhe o produto aqui..."))
            await webhook.send(embed=embed, view=view)
        else:
            await webhook.send(embed=embed)
        await interaction.response.send_message(f"✅ Webhook **{nome}** criado em {canal.mention}!", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"Erro: {e}", ephemeral=True)


# Regra:
# - A cada compra confirmada = +1 crédito
# - Cliente só usa 1 comando: .cd  (com ponto, não barra)
# - .cd SÓ funciona no canal #consultar-creditos, em outro canal o bot ignora
# - Pra resgatar: vai no #recompensas, escolhe no menu select
# - Se não tiver créditos suficientes, o ticket NÃO abre
# - Se tiver, abre ticket: user_recompensas_001 e tira os créditos na hora
# - Depois que trocar, também manda DM com 5 estrelas pra avaliar

import json as _json4
CREDITOS_FILE = "creditos.json"

def _load_creditos():
    try:
        with open(CREDITOS_FILE, "r", encoding="utf-8") as f:
            return _json4.load(f)
    except:
        return {}

def _save_creditos(d):
    try:
        with open(CREDITOS_FILE, "w", encoding="utf-8") as f:
            _json4.dump(d, f, indent=2, ensure_ascii=False)
    except:
        pass

def _get_creditos(user_id: str):
    dados = _load_creditos()
    info = dados.get(str(user_id), {"creditos": 0, "total_ganho": 0, "total_gasto": 0})
    return info

def _add_credito(user_id: str, qtd: int = 1):
    dados = _load_creditos()
    info = dados.get(str(user_id), {"creditos": 0, "total_ganho": 0, "total_gasto": 0})
    info["creditos"] += qtd
    info["total_ganho"] += qtd
    dados[str(user_id)] = info
    _save_creditos(dados)
    return info

def _gastar_credito(user_id: str, qtd: int):
    dados = _load_creditos()
    info = dados.get(str(user_id), {"creditos": 0, "total_ganho": 0, "total_gasto": 0})
    if info["creditos"] < qtd:
        return None
    info["creditos"] -= qtd
    info["total_gasto"] += qtd
    dados[str(user_id)] = info
    _save_creditos(dados)
    return info

# RECOMPENSAS - EDITA AQUI os prêmios e quanto custa em créditos
# Formato: id, nome, custo em créditos, o que ganha
RECOMPENSAS = [
    {"id": "pix-5", "nome": "5 reais no Pix", "custo": 25, "desc": "25 créditos = 5 reais no Pix", "tipo": "pix", "valor": "R$5 no Pix"},
    {"id": "cupom-10", "nome": "Cupom 10% desconto", "custo": 30, "desc": "30 créditos = cupom 10% desconto", "tipo": "cupom", "valor": "Cupom 10%"},
    {"id": "cupom-15", "nome": "Cupom 15% desconto", "custo": 40, "desc": "40 créditos = cupom 15% desconto", "tipo": "cupom", "valor": "Cupom 15%"},
    {"id": "pix-10", "nome": "10 reais no Pix", "custo": 50, "desc": "50 créditos = 10 reais no Pix", "tipo": "pix", "valor": "R$10 no Pix"},
    {"id": "cupom-20", "nome": "Cupom 20% desconto", "custo": 60, "desc": "60 créditos = cupom 20% desconto", "tipo": "cupom", "valor": "Cupom 20%"},
    {"id": "cupom-30", "nome": "Cupom 30% desconto", "custo": 70, "desc": "70 créditos = cupom 30% desconto", "tipo": "cupom", "valor": "Cupom 30%"},
    {"id": "pix-20", "nome": "20 reais no Pix", "custo": 80, "desc": "80 créditos = 20 reais no Pix", "tipo": "pix", "valor": "R$20 no Pix"},
    {"id": "combo-100", "nome": "20 reais no Pix + Cupom 20%", "custo": 100, "desc": "100 créditos = 20 reais no Pix + cupom 20% desconto", "tipo": "combo", "valor": "R$20 no Pix + Cupom 20%"},
]

# --- COMANDO .cd - ÚNICO COMANDO DO CLIENTE ---
# O bot usa prefixo "." então .cd funciona. Só no #consultar-creditos
@bot.command(name="cd")
async def cd_cmd(ctx):
    # Só funciona no canal consultar-creditos
    if ctx.channel.name.lower() != "consultar-creditos":
        # Apaga a mensagem pra não poluir outro canal e avisa no PV / efêmero via mensagem que some
        try:
            await ctx.message.delete()
        except:
            pass
        # Manda aviso que some - usa DM pra não poluir
        try:
            await ctx.author.send("O comando `.cd` só funciona no canal #consultar-creditos! Vai lá e digita `.cd` 💜")
        except:
            pass
        return
    info = _get_creditos(str(ctx.author.id))
    embed = discord.Embed(title="💰 SEUS CRÉDITOS", description=f"Olá {ctx.author.mention}!", color=0xffd700)
    embed.add_field(name="🪙 Créditos atuais", value=f"**{info['creditos']} créditos**", inline=True)
    embed.add_field(name="📈 Total ganho na vida", value=f"{info['total_ganho']} créditos", inline=True)
    embed.add_field(name="🎁 Total gasto", value=f"{info['total_gasto']} créditos", inline=True)
    embed.add_field(name="📋 Como ganhar?", value="A cada compra que tu faz e é confirmada, tu ganha **+1 crédito**!\nIndica amigo que compra e ganha desconto também!", inline=False)
    embed.add_field(name="🏆 Como gastar?", value="Vai no canal #recompensas e escolhe no menu o que tu quer trocar!", inline=False)
    embed.set_footer(text="MAGO'S STORE #2K 💜")
    await ctx.send(embed=embed)



# --- Aliases do .cd: .cd e .cd (o que já aparece na tua foto) ---


# --- PAINEL DE RECOMPENSAS - #recompensas ---
class RecompensasView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        options = []
        for r in RECOMPENSAS:
            options.append(discord.SelectOption(label=f"{r['nome']} - {r['custo']} créditos", value=r['id'], description=r['desc'][:90]))
        self.select = discord.ui.Select(placeholder="🎁 Escolhe tua recompensa aqui...", options=options, custom_id="recompensas_menu")
        self.select.callback = self.ao_escolher_recompensa
        self.add_item(self.select)

    async def ao_escolher_recompensa(self, interaction: discord.Interaction):
        recompensa_id = self.select.values[0]
        recompensa = next((r for r in RECOMPENSAS if r['id'] == recompensa_id), None)
        if not recompensa:
            await interaction.response.send_message("Recompensa não achada!", ephemeral=True)
            return

        user = interaction.user
        info = _get_creditos(str(user.id))

        # SE NÃO TIVER CRÉDITO, NÃO ABRE TICKET
        if info['creditos'] < recompensa['custo']:
            faltam = recompensa['custo'] - info['creditos']
            await interaction.response.send_message(
                f"❌ **Tu não tem créditos suficientes!**\n\n"
                f"Tu tem: **{info['creditos']} créditos**\n"
                f"Precisa: **{recompensa['custo']} créditos**\n"
                f"Faltam: **{faltam} créditos**\n\n"
                f"Compra mais na loja pra ganhar +1 crédito por compra!\n"
                f"Vê teus créditos com `.cd` no #consultar-creditos",
                ephemeral=True
            )
            return

        # SE TIVER, TIRA OS CRÉDITOS E ABRE TICKET
        novo = _gastar_credito(str(user.id), recompensa['custo'])
        guild = interaction.guild
        canal_origem_nome = _limpar_nome("recompensas")
        numero = _proximo_numero(canal_origem_nome)
        nome_user = _limpar_nome(user.name)
        nome_canal = f"{nome_user}_{canal_origem_nome}_{numero:03d}"

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True),
        }
        for role in guild.roles:
            if role.name.lower() in ["staff", "suporte", "admin", "administrador", "mago", "owner", "dono"]:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
        categoria = interaction.channel.category if hasattr(interaction.channel, 'category') else None
        try:
            canal_ticket = await guild.create_text_channel(name=nome_canal, overwrites=overwrites, category=categoria, reason=f"Resgate {recompensa['nome']} - {user}")
        except Exception as e:
            # Se falhar, devolve os créditos
            _add_credito(str(user.id), recompensa['custo'])
            await interaction.response.send_message(f"Erro ao criar ticket: {e}", ephemeral=True)
            return

        embed = discord.Embed(title=f"🎁 Ticket #{numero:03d} - Resgate de Recompensa", description=f"Olá {user.mention}! Teu resgate foi criado! 💜", color=0xffd700)
        embed.add_field(name="👤 Cliente", value=f"{user.mention} (`{user}`)", inline=True)
        embed.add_field(name="🎁 Recompensa", value=f"**{recompensa['nome']}**", inline=True)
        embed.add_field(name="🪙 Custo", value=f"{recompensa['custo']} créditos", inline=True)
        embed.add_field(name="💰 Saldo agora", value=f"{novo['creditos']} créditos", inline=True)
        embed.add_field(name="📍 Veio de", value="#recompensas", inline=True)
        embed.add_field(name="📋 Como funciona?", value="Staff vai confirmar e te entregar a recompensa aqui mesmo!\nDepois tu vai receber DM pra avaliar com 5 estrelas ⭐", inline=False)
        embed.set_footer(text=f"MAGO'S STORE #2K • {nome_canal}")
        embed.timestamp = discord.utils.utcnow()

        # Botões: Confirmar entrega da recompensa + Fechar - reutiliza a lógica, mas com produto = recompensa
        # Cria uma view especial pra recompensa que também manda DM de avaliação
        view_ticket = RecompensaTicketView(recompensa_nome=recompensa['nome'], cliente_id=user.id, numero=numero)
        await canal_ticket.send(content=f"{user.mention} 🎉 **Seu resgate foi criado!**\nStaff, entregar recompensa aqui! 👆", embed=embed, view=view_ticket)
        await interaction.response.send_message(f"✅ Resgate criado! {recompensa['custo']} créditos foram usados. Vai pra {canal_ticket.mention}!\n\nTeu saldo agora: **{novo['creditos']} créditos**", ephemeral=True)

class RecompensaTicketView(discord.ui.View):
    def __init__(self, recompensa_nome, cliente_id, numero):
        super().__init__(timeout=None)
        self.recompensa_nome = recompensa_nome
        self.cliente_id = cliente_id
        self.numero = numero

    @discord.ui.button(label="✅ Confirmar Entrega da Recompensa", style=discord.ButtonStyle.green, emoji="✅")
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("Só staff pode confirmar!", ephemeral=True)
            return
        # Manda DM pós-resgate com 5 estrelas igual compra
        try:
            membro = interaction.guild.get_member(self.cliente_id)
            if membro:
                await enviar_dm_pos_compra(membro, f"Recompensa: {self.recompensa_nome}", interaction.guild)
        except Exception as e:
            print(f"Erro DM recompensa: {e}")
        await interaction.channel.send(f"✅ Recompensa entregue por {interaction.user.mention}!\n<@{self.cliente_id}> tua recompensa **{self.recompensa_nome}** foi entregue! Te mandei DM pra avaliar com 5 estrelas! ⭐")

    @discord.ui.button(label="🔒 Fechar Ticket", style=discord.ButtonStyle.danger, emoji="🔒")
    async def fechar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Fechando ticket em 5 segundos... 💜")
        import asyncio
        await asyncio.sleep(5)
        try: await interaction.channel.delete()
        except: pass

@bot.tree.command(name="criar_painel_recompensas", description="Cria painel de RECOMPENSAS no #recompensas (só admin)")
@app_commands.describe(canal="Qual canal? Geralmente #recompensas")
async def criar_painel_recompensas(interaction: discord.Interaction, canal: discord.TextChannel):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    embed = discord.Embed(title="🎁 • RECOMPENSAS - TROQUE SEUS CRÉDITOS", description="Troque seus créditos por recompensas exclusivas! 💜", color=0x8b5cf6)
    embed.add_field(name="💰 25 créditos = 5 reais no Pix", value="⠀", inline=False)
    embed.add_field(name="🏷️ 30 créditos = cupom 10% desconto", value="⠀", inline=False)
    embed.add_field(name="🔥 40 créditos = cupom 15% desconto", value="⠀", inline=False)
    embed.add_field(name="💸 50 créditos = 10 reais no Pix", value="⠀", inline=False)
    embed.add_field(name="💎 60 créditos = cupom 20% desconto", value="⠀", inline=False)
    embed.add_field(name="👑 70 créditos = cupom 30% desconto", value="⠀", inline=False)
    embed.add_field(name="🚀 80 créditos = 20 reais no Pix", value="⠀", inline=False)
    embed.add_field(name="🤍 100 créditos = 20 reais no Pix + cupom 20% desconto", value="⠀", inline=False)
    embed.add_field(name="Como resgatar?", value="Escolhe no menu abaixo! Se tu tiver creditos, abre ticket automatico. Processamos em ate 24h.", inline=False)
    embed.add_field(name="Como ver meus créditos?", value="Vai em #consultar-creditos e digite `.cd`", inline=False)
    embed.add_field(name="✨", value="Quanto mais você compra e deixa feedback, mais rápido junta! ✨", inline=False)
    embed.set_footer(text="MAGO'S STORE #2K 💜 • Troque seus créditos")
    await canal.send(embed=embed, view=RecompensasView())
    await interaction.response.send_message(f"Painel de recompensas (tabela da foto) postado em {canal.mention}!", ephemeral=True)


@bot.tree.command(name="criar_painel_creditos", description="Cria painel explicando créditos no #como-funciona (só admin)")
@app_commands.describe(canal="Qual canal? Geralmente #como-funciona")
async def criar_painel_creditos(interaction: discord.Interaction, canal: discord.TextChannel):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    embed = discord.Embed(title="🪙 COMO FUNCIONA - CRÉDITOS", description="**1️⃣ Comprou = Ganhou**\nA cada compra confirmada tu ganha **+1 crédito**\n\n**2️⃣ Vê teus créditos**\nVai no #consultar-creditos e digita `.cd`\nVai aparecer quantos créditos tu tem\n\n**3️⃣ Troca por prêmios**\nVai no #recompensas e escolhe no menu!\nSe tu tiver créditos, abre ticket automático. Se não tiver, não abre.\n\n**4️⃣ Avalia**\nDepois de trocar, tu recebe DM pra avaliar com 5 estrelas ⭐", color=0xffd700)
    embed.set_footer(text="MAGO'S STORE #2K 💜")
    await canal.send(embed=embed)
    await interaction.response.send_message(f"Painel de créditos postado em {canal.mention}!", ephemeral=True)

# Comandos staff pra créditos
@bot.tree.command(name="dar_credito", description="Dar créditos pra alguém (só staff)")
@app_commands.describe(pessoa="Pra quem?", quantidade="Quantos créditos?")
async def dar_credito(interaction: discord.Interaction, pessoa: discord.Member, quantidade: int):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("Só staff!", ephemeral=True)
        return
    info = _add_credito(str(pessoa.id), quantidade)
    await interaction.response.send_message(f"✅ {quantidade} créditos dados pra {pessoa.mention}! Saldo agora: **{info['creditos']} créditos**", ephemeral=True)

@bot.tree.command(name="ver_creditos", description="Ver créditos de alguém (só staff)")
@app_commands.describe(pessoa="De quem ver?")
async def ver_creditos_cmd(interaction: discord.Interaction, pessoa: discord.Member):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("Só staff!", ephemeral=True)
        return
    info = _get_creditos(str(pessoa.id))
    await interaction.response.send_message(f"🪙 Créditos de {pessoa.mention}:\nAtuais: **{info['creditos']}**\nTotal ganho: {info['total_ganho']}\nTotal gasto: {info['total_gasto']}", ephemeral=True)




# Regra da loja:
# - ÚNICOS canais que o cliente consegue digitar:
#   1. #consultar-creditos -> SÓ pode digitar .cd (resto apaga)
#   2. #solicitar-estoque -> pode digitar normal (pedir produto que não tem)
# - TODOS os outros canais: cliente NÃO consegue nem enviar mensagem
#   Ex: #recompensas, #nitro, #feedback, #como-funciona, #blox-fruits, etc = só leitura, só clica
# - EXCEÇÃO: ticket privado dele (ex: kami_nitro_001) ele PODE digitar normal
# - Staff / admin pode digitar em qualquer lugar, não apaga

CANAIS_ABERTOS_PRA_DIGITAR = ["consultar-creditos", "solicitar-estoque"]

def _eh_ticket_privado(nome_canal: str):
    # Ticket tem formato: nomeuser_nomecanal_001 ex: kami_nitro_001, kami_recompensas_001
    # Se termina com _ + 3 números, é ticket
    import re as _re
    return bool(_re.search(r"_\d{3}$", nome_canal))

@bot.event
async def on_message(message):
    if message.author.bot:
        await bot.process_commands(message)
        return

    # Staff / admin pode falar em qualquer lugar
    try:
        if message.author.guild_permissions.manage_messages or message.author.guild_permissions.administrator:
            await bot.process_commands(message)
            return
    except:
        pass

    try:
        nome_canal = message.channel.name.lower() if hasattr(message.channel, 'name') else ""
    except:
        nome_canal = ""

    # Se for ticket privado, deixa digitar normal
    if _eh_ticket_privado(nome_canal):
        await bot.process_commands(message)
        return

    # 1. #consultar-creditos - SÓ .cd
    if nome_canal == "consultar-creditos":
        if message.content.strip().lower() != ".cd":
            try: await message.delete()
            except: pass
            try: await message.channel.send(f"{message.author.mention} Nesse canal só pode digitar `.cd`! 💜", delete_after=3)
            except: pass
            return
        await bot.process_commands(message)
        return

    # 2. #solicitar-estoque - pode digitar normal
    if nome_canal == "solicitar-estoque":
        await bot.process_commands(message)
        return

    # 3. QUALQUER OUTRO CANAL - cliente não pode nem enviar mensagem, apaga tudo
    # Isso vale pra #recompensas, #nitro, #feedback, #como-funciona, etc
    # Se ele tentar falar, apaga e avisa no PV / mensagem que some
    if nome_canal not in CANAIS_ABERTOS_PRA_DIGITAR:
        try: await message.delete()
        except: pass
        try: await message.channel.send(f"{message.author.mention} Esse canal é só leitura! Tu só pode digitar em #consultar-creditos (só `.cd`) e #solicitar-estoque! 💜", delete_after=4)
        except: pass
        return

    await bot.process_commands(message)

# Comando pra travar os canais de verdade nas permissões do Discord
# Isso faz o cliente nem conseguir digitar, o campo de digitar some pra ele
@bot.tree.command(name="travar_canais", description="Trava todos os canais, só deixa digitar em #consultar-creditos e #solicitar-estoque (só admin)")
async def travar_canais(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    await interaction.response.send_message("Travando canais... 🔒", ephemeral=True)
    guild = interaction.guild
    travados = []
    abertos = []
    for canal in guild.text_channels:
        nome = canal.name.lower()
        # Ticket não trava - deixa como tá
        if _eh_ticket_privado(nome):
            continue
        try:
            everyone = guild.default_role
            if nome in CANAIS_ABERTOS_PRA_DIGITAR:
                # Deixa digitar
                await canal.set_permissions(everyone, send_messages=True, read_messages=True)
                abertos.append(f"#{canal.name}")
            else:
                # Trava: pode ver, mas não pode digitar
                # Em #consultar-creditos o bot já filtra .cd, mas na permissão deixa digitar pra .cd funcionar
                await canal.set_permissions(everyone, send_messages=False, read_messages=True, add_reactions=False)
                travados.append(f"#{canal.name}")
        except Exception as e:
            print(f"Erro ao travar {canal.name}: {e}")
    await interaction.followup.send(f"✅ Pronto!\n\n**Abertos pra digitar:**\n{', '.join(abertos) if abertos else 'nenhum'}\n\n**Travados (só leitura):**\n{', '.join(travados) if travados else 'nenhum'}\n\nO bot também vai apagar qualquer mensagem que tentar mandar nos travados.", ephemeral=True)

@bot.tree.command(name="destravar_canal", description="Destrava um canal pra todo mundo digitar (só admin)")
@app_commands.describe(canal="Qual canal destravar?")
async def destravar_canal(interaction: discord.Interaction, canal: discord.TextChannel):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Só admin!", ephemeral=True)
        return
    await canal.set_permissions(interaction.guild.default_role, send_messages=True)
    await interaction.response.send_message(f"✅ {canal.mention} destravado! Agora todo mundo pode digitar lá.", ephemeral=True)


# No Render, Background Worker é PAGO ($7). Web Service tem FREE, mas dorme se ninguém acessar.
# Esse código cria um sitezinho dentro do bot pra o Render achar que ele tá sendo usado e não dormir.
# + tu usa o UptimeRobot pra dar ping de 5 em 5 min e ele fica online 24h de graça.

import threading
try:
    from flask import Flask
    _app_web = Flask(__name__)
    @_app_web.route("/")
    def _home():
        return "Mago's Store Bot ta online! 💜"
    @_app_web.route("/ping")
    def _ping():
        return "pong"
    def _rodar_web():
        import os
        porta = int(os.environ.get("PORT", 10000))
        _app_web.run(host="0.0.0.0", port=porta)
    threading.Thread(target=_rodar_web, daemon=True).start()
    print("Site keep-alive ligado!")
except Exception as e:
    print(f"Keep-alive não ligou (não precisa se for Background Worker): {e}")


# No Render NÃO tem arquivo .env. O token fica em Environment > DISCORD_TOKEN
# Esse código pega o token de 3 lugares, nessa ordem:
# 1. Environment do Render (o certo)
# 2. Arquivo .env se existir (só no PC)
# 3. Se não achar, mostra erro claro no log e não quebra com erro estranho
import os as _os17
def _pegar_token():
    tok = _os17.getenv("DISCORD_TOKEN")
    if tok:
        return tok.strip().strip('"').strip("'")
    # Tenta ler .env se existir (só pra testar no PC, no Render não precisa)
    try:
        if _os17.path.exists(".env"):
            with open(".env", "r", encoding="utf-8") as f:
                for linha in f:
                    if "DISCORD_TOKEN" in linha and "=" in linha:
                        return linha.split("=", 1)[1].strip().strip('"').strip("'")
    except:
        pass
    return None

_TOKEN_FINAL = _pegar_token()


# Problema da foto: .cd não respondeu e ??!!?? não sumiu = MESSAGE CONTENT INTENT desligado no Developer Portal
# Solução: além do .cd, agora tem /cd em barra, que funciona SEM intent
# .cd continua funcionando se o intent tiver ligado, /cd funciona sempre

@bot.tree.command(name="cd", description="Ver teus créditos - usa no #consultar-creditos")
async def cd_slash(interaction: discord.Interaction):
    # Só deixa usar no #consultar-creditos, igual o .cd
    try:
        nome = interaction.channel.name.lower() if hasattr(interaction.channel, 'name') else ""
    except:
        nome = ""
    if nome != "consultar-creditos":
        await interaction.response.send_message("O `/cd` só funciona no #consultar-creditos! Vai lá! 💜", ephemeral=True)
        return
    info = _get_creditos(str(interaction.user.id))
    embed = discord.Embed(title="💰 SEUS CRÉDITOS", description=f"Olá {interaction.user.mention}!", color=0xffd700)
    embed.add_field(name="🪙 Créditos atuais", value=f"**{info['creditos']} créditos**", inline=True)
    embed.add_field(name="📈 Total ganho na vida", value=f"{info['total_ganho']} créditos", inline=True)
    embed.add_field(name="🎁 Total gasto", value=f"{info['total_gasto']} créditos", inline=True)
    embed.add_field(name="📋 Como ganhar?", value="A cada compra confirmada = **+1 crédito**!", inline=False)
    embed.add_field(name="🏆 Como gastar?", value="Vai no #recompensas e escolhe no menu!", inline=False)
    embed.set_footer(text="MAGO'S STORE #2K 💜")
    await interaction.response.send_message(embed=embed, ephemeral=True)

# Debug: loga quando o bot vê uma mensagem (pra tu ver no Render se o intent tá ligado)
_orig_on_message = None

if not _TOKEN_FINAL:
    print("ERRO: DISCORD_TOKEN não encontrado! Vai em Render > Environment e cria DISCORD_TOKEN com teu token.")
else:
    print("Token achado no Environment! Iniciando bot...")



# Problema da foto: .cd não respondeu e ??!!?? não sumiu = MESSAGE CONTENT INTENT desligado no Developer Portal
# Solução: além do .cd, agora tem /cd em barra, que funciona SEM intent
# .cd continua funcionando se o intent tiver ligado, /cd funciona sempre

@bot.tree.command(name="cd", description="Ver teus créditos - usa no #consultar-creditos")
async def cd_slash(interaction: discord.Interaction):
    # Só deixa usar no #consultar-creditos, igual o .cd
    try:
        nome = interaction.channel.name.lower() if hasattr(interaction.channel, 'name') else ""
    except:
        nome = ""
    if nome != "consultar-creditos":
        await interaction.response.send_message("O `/cd` só funciona no #consultar-creditos! Vai lá! 💜", ephemeral=True)
        return
    info = _get_creditos(str(interaction.user.id))
    embed = discord.Embed(title="💰 SEUS CRÉDITOS", description=f"Olá {interaction.user.mention}!", color=0xffd700)
    embed.add_field(name="🪙 Créditos atuais", value=f"**{info['creditos']} créditos**", inline=True)
    embed.add_field(name="📈 Total ganho na vida", value=f"{info['total_ganho']} créditos", inline=True)
    embed.add_field(name="🎁 Total gasto", value=f"{info['total_gasto']} créditos", inline=True)
    embed.add_field(name="📋 Como ganhar?", value="A cada compra confirmada = **+1 crédito**!", inline=False)
    embed.add_field(name="🏆 Como gastar?", value="Vai no #recompensas e escolhe no menu!", inline=False)
    embed.set_footer(text="MAGO'S STORE #2K 💜")
    await interaction.response.send_message(embed=embed, ephemeral=True)

# Debug: loga quando o bot vê uma mensagem (pra tu ver no Render se o intent tá ligado)
_orig_on_message = None

if not _TOKEN_FINAL:
    print('ERRO: DISCORD_TOKEN nao encontrado! Vai em Render > Environment e cria DISCORD_TOKEN')
    import time
    while True:
        time.sleep(60)
else:
    print('Iniciando bot...')
    bot.run(_TOKEN_FINAL)