import tkinter as tk
from tkinter import messagebox, ttk
import requests
import json
import random

# ==============================
# CONFIGURAÇÃO DO FIREBASE
# ==============================
FIREBASE_URL = "https://leo-rpg-default-rtdb.firebaseio.com/"

def firebase_get(path):
    r = requests.get(f"{FIREBASE_URL}{path}.json")
    if r.status_code == 200:
        return r.json() or {}
    return {}

def firebase_set(path, data):
    r = requests.put(f"{FIREBASE_URL}{path}.json", data=json.dumps(data))
    return r.status_code == 200

def firebase_update(path, data):
    r = requests.patch(f"{FIREBASE_URL}{path}.json", data=json.dumps(data))
    return r.status_code == 200

def firebase_push(path, data):
    r = requests.post(f"{FIREBASE_URL}{path}.json", data=json.dumps(data))
    return r.status_code == 200

# ==============================
# VARIÁVEIS GLOBAIS
# ==============================
current_player = None

# ==============================
# PLAYERS / LOGIN
# ==============================
def cadastrar_player():
    global current_player
    nome = entry_nome_player.get().strip()
    if not nome:
        messagebox.showwarning("Erro", "Digite o nome do player!")
        return

    players = firebase_get("players")
    for p in players:
        if p.lower() == nome.lower():
            messagebox.showerror("Erro", "Já existe um player com esse nome!")
            return

    player_data = {"saldo": 100000, "skills": [], "vida": 100}
    firebase_set(f"players/{nome}", player_data)
    current_player = nome
    label_jogador.config(text=f"Logado como: {current_player}")
    mostrar_banco()
    atualizar_batalha_skills()
    atualizar_ranking()
    atualizar_feed()
    messagebox.showinfo("Sucesso", f"Player {nome} cadastrado e logado!")

def login_player():
    global current_player
    nome = entry_nome_player.get().strip()
    player = firebase_get(f"players/{nome}")
    if not player:
        messagebox.showerror("Erro", "Player não encontrado!")
        return
    current_player = nome
    label_jogador.config(text=f"Logado como: {current_player}")
    mostrar_banco()
    atualizar_batalha_skills()
    atualizar_ranking()
    atualizar_feed()
    messagebox.showinfo("Sucesso", f"Logado como {current_player}")

# ==============================
# BANCO / SALDO
# ==============================
def atualizar_saldo():
    relato = entry_relato_banco.get().strip()
    if not relato:
        messagebox.showwarning("Erro", "Digite o relato da transação!")
        return
    try:
        nome, valor = relato.split()
        valor = float(valor.replace(",", "."))
    except:
        messagebox.showerror("Erro", "Formato inválido! Use: Nome +3000 ou Nome -3000")
        return

    player = firebase_get(f"players/{nome}")
    if not player:
        messagebox.showerror("Erro", "Player não encontrado!")
        return

    saldo_atual = player.get("saldo", 0)
    novo_saldo = max(saldo_atual + valor, 0)

    firebase_update(f"players/{nome}", {"saldo": novo_saldo})
    firebase_push("historico", {"player": nome, "acao": f"Transação de {valor:+}", "saldo_restante": novo_saldo})
    mostrar_banco()
    atualizar_ranking()
    atualizar_feed()
    messagebox.showinfo("Sucesso", f"Novo saldo de {nome}: ${novo_saldo}")

def mostrar_banco():
    players = firebase_get("players")
    texto = "\n".join([f"{p}: ${dados.get('saldo',0)} | Vida: {dados.get('vida',100)} | Skills: {', '.join(dados.get('skills',[]))}" for p,dados in players.items()])
    texto_banco.delete(1.0, tk.END)
    texto_banco.insert(tk.END, texto)

# ==============================
# SKILLS
# ==============================
def cadastrar_skill():
    nome = entry_nome_skill.get().strip()
    dano = entry_dano_skill.get().strip()
    defesa = entry_defesa_skill.get().strip()
    detalhes = entry_detalhes_skill.get("1.0", tk.END).strip()
    preco = entry_preco_skill.get().strip()
    tipo = combo_tipo_skill.get()

    if not nome or not preco:
        messagebox.showwarning("Erro", "Nome e preço são obrigatórios!")
        return

    skill_data = {
        "nome": nome,
        "dano": float(dano) if dano else 0,
        "defesa": float(defesa) if defesa else 0,
        "detalhes": detalhes,
        "preco": float(preco),
        "tipo": tipo  # "ataque" ou "cura"
    }
    firebase_set(f"skills/{nome}", skill_data)
    messagebox.showinfo("Sucesso", f"Skill '{nome}' cadastrada!")
    mostrar_loja()
    atualizar_batalha_skills()

def mostrar_loja():
    skills = firebase_get("skills")
    texto = ""
    for nome, dados in skills.items():
        texto += f"{nome} - ${dados.get('preco',0)} | Tipo: {dados.get('tipo','ataque')}\n"
        texto += f"  Dano: {dados.get('dano','N/A')} | Defesa: {dados.get('defesa','N/A')}\n"
        texto += f"  Detalhes: {dados.get('detalhes','')}\n\n"
    texto_loja.delete(1.0, tk.END)
    texto_loja.insert(tk.END, texto)

def comprar_skill():
    global current_player
    if not current_player:
        messagebox.showwarning("Erro", "Faça login primeiro!")
        return

    skill_nome = entry_nome_skill.get().strip()
    if not skill_nome:
        messagebox.showwarning("Erro", "Digite o nome da skill para comprar!")
        return

    player = firebase_get(f"players/{current_player}")
    skill = firebase_get(f"skills/{skill_nome}")
    if not skill:
        messagebox.showerror("Erro", "Skill não encontrada!")
        return

    saldo = player.get("saldo",0)
    preco = skill.get("preco",0)
    if saldo < preco:
        messagebox.showwarning("Saldo insuficiente", f"{current_player} não tem saldo para comprar {skill_nome}.")
        return

    skills = player.get("skills", [])
    if not isinstance(skills,list): skills = []
    if skill_nome in skills:
        messagebox.showinfo("Aviso", f"{current_player} já possui a skill {skill_nome}.")
        return

    skills.append(skill_nome)
    novo_saldo = saldo - preco
    firebase_update(f"players/{current_player}", {"saldo": novo_saldo, "skills": skills})
    firebase_push("historico", {"player": current_player, "acao": f"Comprou skill {skill_nome} por ${preco}", "saldo_restante": novo_saldo})

    mostrar_banco()
    atualizar_batalha_skills()
    atualizar_feed()
    messagebox.showinfo("Sucesso", f"{current_player} comprou {skill_nome}! Novo saldo: ${novo_saldo}")

def remover_skill(skill_nome):
    if not skill_nome:
        messagebox.showwarning("Erro", "Digite o nome da skill a remover!")
        return

    skills = firebase_get("skills")
    if skill_nome not in skills:
        messagebox.showerror("Erro", f"Skill '{skill_nome}' não encontrada!")
        return

    firebase_set(f"skills/{skill_nome}", None)
    mostrar_loja()
    atualizar_batalha_skills()
    atualizar_feed()
    messagebox.showinfo("Sucesso", f"Skill '{skill_nome}' removida da loja!")

# ==============================
# BATALHA
# ==============================
def atualizar_batalha_skills():
    if current_player:
        player = firebase_get(f"players/{current_player}")
        skills = player.get("skills",[])
        combo_skills_batalha['values'] = skills
        if skills:
            combo_skills_batalha.current(0)
        else:
            combo_skills_batalha.set('')

def atacar_player():
    global current_player
    if not current_player:
        messagebox.showwarning("Erro", "Faça login primeiro!")
        return

    alvo = entry_alvo.get().strip()
    skill_nome = combo_skills_batalha.get().strip()
    if not alvo or not skill_nome:
        messagebox.showwarning("Erro", "Preencha alvo e skill!")
        return

    player = firebase_get(f"players/{current_player}")
    target = firebase_get(f"players/{alvo}")
    skill = firebase_get(f"skills/{skill_nome}")

    if not target and skill.get("tipo") == "ataque":
        messagebox.showerror("Erro", "Player alvo não encontrado!")
        return
    if skill_nome not in player.get("skills",[]):
        messagebox.showwarning("Erro", f"Você não possui a skill {skill_nome}!")
        return

    # Verifica tipo de skill
    if skill["tipo"] == "ataque":
        dano_base = skill.get("dano",0)
        defesa_alvo = skill.get("defesa",0)
        dano_final = max(0, dano_base - defesa_alvo + random.randint(-5,5))
        vida_atual = target.get("vida",100)
        nova_vida = max(0, vida_atual - dano_final)
        firebase_update(f"players/{alvo}", {"vida": nova_vida})
        acao_texto = f"{current_player} atacou {alvo} com {skill_nome} causando {dano_final} de dano. Vida de {alvo}: {nova_vida}"
    else:  # skill de cura
        cura_base = skill.get("dano",0)
        vida_atual = player.get("vida",100)
        nova_vida = min(100, vida_atual + cura_base)
        firebase_update(f"players/{current_player}", {"vida": nova_vida})
        acao_texto = f"{current_player} usou {skill_nome} e recuperou {nova_vida - vida_atual} de vida. Vida atual: {nova_vida}"

    firebase_push("historico", {"player": current_player, "acao": acao_texto})
    atualizar_feed()
    mostrar_banco()
    atualizar_ranking()
    messagebox.showinfo("Batalha", acao_texto)

# ==============================
# FEED DE BATALHAS
# ==============================
def atualizar_feed():
    feed_data = firebase_get("historico")
    feed_text.delete(1.0, tk.END)
    if feed_data:
        for key in sorted(feed_data.keys()):
            feed_text.insert(tk.END, f"{feed_data[key]['acao']}\n")

# ==============================
# RANKING
# ==============================
def atualizar_ranking():
    players = firebase_get("players")
    ranking_list.delete(0, tk.END)
    sorted_players = sorted(players.items(), key=lambda x: (x[1].get("vida",0), x[1].get("saldo",0)), reverse=True)
    for idx, (nome,dados) in enumerate(sorted_players,1):
        ranking_list.insert(tk.END, f"{idx}. {nome} - Vida: {dados.get('vida',100)} | Saldo: ${dados.get('saldo',0)}")

# ==============================
# INTERFACE Tkinter
# ==============================
root = tk.Tk()
root.title("RPG Battle Card Multiplayer - Final V2")
root.geometry("1200x750")
notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True)

# Label player logado
label_jogador = tk.Label(root, text="Nenhum player logado")
label_jogador.pack()

# --- Cadastro/Login Players ---
frame_cadastro = ttk.Frame(notebook)
notebook.add(frame_cadastro, text="Cadastro/Login Players")
tk.Label(frame_cadastro,text="Nome do Player:").pack()
entry_nome_player = tk.Entry(frame_cadastro)
entry_nome_player.pack()
tk.Button(frame_cadastro,text="Cadastrar", command=cadastrar_player).pack(pady=5)
tk.Button(frame_cadastro,text="Login", command=login_player).pack(pady=5)

# --- Banco ---
frame_banco = ttk.Frame(notebook)
notebook.add(frame_banco, text="Banco")
entry_relato_banco = tk.Entry(frame_banco,width=40)
entry_relato_banco.pack()
tk.Button(frame_banco,text="Atualizar Saldo", command=atualizar_saldo).pack(pady=5)
tk.Button(frame_banco,text="Mostrar Banco", command=mostrar_banco).pack(pady=5)
texto_banco = tk.Text(frame_banco,width=100,height=20)
texto_banco.pack(pady=10)

# --- Loja ---
frame_loja = ttk.Frame(notebook)
notebook.add(frame_loja,text="Loja de Skills")
tk.Button(frame_loja,text="Atualizar Loja", command=mostrar_loja).pack(pady=5)
texto_loja = tk.Text(frame_loja,width=80,height=20)
texto_loja.pack(pady=10)

# --- Cadastro/Compra/Remoção Skills ---
frame_skill = ttk.Frame(notebook)
notebook.add(frame_skill,text="Cadastro/Compra/Remoção Skills")
tk.Label(frame_skill,text="Nome da Skill:").pack()
entry_nome_skill = tk.Entry(frame_skill)
entry_nome_skill.pack()
tk.Label(frame_skill,text="Dano/Cura:").pack()
entry_dano_skill = tk.Entry(frame_skill)
entry_dano_skill.pack()
tk.Label(frame_skill,text="Defesa:").pack()
entry_defesa_skill = tk.Entry(frame_skill)
entry_defesa_skill.pack()
tk.Label(frame_skill,text="Detalhes:").pack()
entry_detalhes_skill = tk.Text(frame_skill,height=4,width=40)
entry_detalhes_skill.pack()
tk.Label(frame_skill,text="Preço:").pack()
entry_preco_skill = tk.Entry(frame_skill)
entry_preco_skill.pack()
tk.Label(frame_skill,text="Tipo de Skill:").pack()
combo_tipo_skill = ttk.Combobox(frame_skill, values=["ataque","cura"], state="readonly")
combo_tipo_skill.current(0)
combo_tipo_skill.pack()
tk.Button(frame_skill,text="Cadastrar Skill", command=cadastrar_skill).pack(pady=5)
tk.Button(frame_skill,text="Comprar Skill", command=comprar_skill).pack(pady=5)
tk.Button(frame_skill,text="Remover Skill", command=lambda: remover_skill(entry_nome_skill.get().strip())).pack(pady=5)

# --- Batalha ---
frame_batalha = ttk.Frame(notebook)
notebook.add(frame_batalha,text="Batalha")
tk.Label(frame_batalha,text="Alvo:").pack()
entry_alvo = tk.Entry(frame_batalha)
entry_alvo.pack()
tk.Label(frame_batalha,text="Skill:").pack()
combo_skills_batalha = ttk.Combobox(frame_batalha, state="readonly")
combo_skills_batalha.pack()
tk.Button(frame_batalha,text="Usar Skill", command=atacar_player).pack(pady=10)

# --- Ranking ---
frame_ranking = ttk.Frame(notebook)
notebook.add(frame_ranking,text="Ranking")
ranking_list = tk.Listbox(frame_ranking,width=80,height=20)
ranking_list.pack(pady=10)
tk.Button(frame_ranking,text="Atualizar Ranking", command=atualizar_ranking).pack(pady=5)

# --- Feed de batalhas ---
frame_feed = ttk.Frame(notebook)
notebook.add(frame_feed,text="Feed de Batalhas")
feed_text = tk.Text(frame_feed,width=100,height=25)
feed_text.pack(pady=10)
tk.Button(frame_feed,text="Atualizar Feed", command=atualizar_feed).pack(pady=5)

root.mainloop()
