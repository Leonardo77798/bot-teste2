import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# Variáveis de ambiente configuradas na Vercel
EVOLUTION_URL = os.environ.get("EVOLUTION_URL", "").rstrip("/")
EVOLUTION_APIKEY = os.environ.get("EVOLUTION_APIKEY", "")
INSTANCE_NAME = os.environ.get("INSTANCE_NAME", "bot_teste")

# Link público da sua imagem tabela.jpeg na Vercel
URL_TABELA_VALORES = "https://vercel.app"

# Memória temporária para evitar processar o mesmo ID de mensagem duas vezes
mensagens_processadas = set()

def enviar_mensagem(numero, texto):
    url = f"{EVOLUTION_URL}/message/sendText/{INSTANCE_NAME}"
    headers = {
        "apikey": EVOLUTION_APIKEY,
        "Content-Type": "application/json"
    }
    payload = {
        "number": numero,
        "text": texto
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        return response.status_code, response.text
    except Exception as e:
        print(f"Erro ao enviar mensagem: {e}")
        return 500, str(e)

def enviar_imagem(numero, url_imagem, legenda=""):
    url = f"{EVOLUTION_URL}/message/sendMedia/{INSTANCE_NAME}"
    headers = {
        "apikey": EVOLUTION_APIKEY,
        "Content-Type": "application/json"
    }
    payload = {
        "number": numero,
        "mediatype": "image",
        "mimetype": "image/jpeg",
        "caption": legenda,
        "media": url_imagem,
        "fileName": "tabela.jpeg"
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        return response.status_code, response.text
    except Exception as e:
        print(f"Erro ao enviar imagem: {e}")
        return 500, str(e)

@app.route("/", methods=["GET"])
def home():
    return "Bot WhatsApp Online!", 200

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    if not data:
        return jsonify({"status": "empty"}), 200

    evento = data.get("event")
    if evento != "messages.upsert" and evento != "MESSAGES_UPSERT":
        return jsonify({"status": "ignored_event"}), 200

    dados = data.get("data", {})
    key = dados.get("key", {})
    
    # 1. Ignora mensagens enviadas pelo próprio bot
    if key.get("fromMe", False):
        return jsonify({"status": "ignored_from_me"}), 200

    remote_jid = key.get("remoteJid", "")
    
    # 2. Ignora grupos e status
    if "@g.us" in remote_jid or "status@broadcast" in remote_jid or not remote_jid:
        return jsonify({"status": "ignored_group_or_status"}), 200

    # 3. Trava contra mensagens duplicadas
    msg_id = key.get("id")
    if msg_id in mensagens_processadas:
        return jsonify({"status": "already_processed"}), 200
    
    if msg_id:
        mensagens_processadas.add(msg_id)
        if len(mensagens_processadas) > 500:
            mensagens_processadas.clear()

    message_obj = dados.get("message", {})
    texto_recebido = (
        message_obj.get("conversation") or
        message_obj.get("extendedTextMessage", {}).get("text") or
        ""
    ).strip().lower()

    if not texto_recebido:
        return jsonify({"status": "no_text"}), 200

    numero_cliente = remote_jid.split("@")[0]

    # Lógica do Menu de Atendimento
    if texto_recebido == "1":
        legenda_tabela = (
            "💅 *Confira nossa tabela de serviços e valores!*\n\n"
            "Digite *2* para agendar seu horário ou *0* para voltar ao menu inicial."
        )
        enviar_imagem(numero_cliente, URL_TABELA_VALORES, legenda_tabela)

    elif texto_recebido == "2":
        resposta = (
            "📅 *Agendamento de Horário:*\n\n"
            "Para agendar, me informe por favor:\n"
            "1. Seu nome\n"
            "2. Qual serviço deseja\n"
            "3. Melhor dia e horário para você\n\n"
            "Já vamos confirmar sua vaga! ✨"
        )
        enviar_mensagem(numero_cliente, resposta)

    elif texto_recebido == "3":
        resposta = (
            "📍 *Endereço e Horário de Funcionamento:*\n\n"
            "Atendemos de Terça a Sábado, das 09h às 19h.\n"
            "Para falar diretamente com a atendente, digite *4*."
        )
        enviar_mensagem(numero_cliente, resposta)

    elif texto_recebido == "4":
        resposta = "👩‍💻 Aguarde um instante! Em breve uma atendente vai responder você por aqui."
        enviar_mensagem(numero_cliente, resposta)

    else:
        resposta = (
            "Olá! Bem-vinda ao *Salão Marcielle Nascimento* 💅✨\n\n"
            "Escolha uma das opções abaixo digitando apenas o número:\n\n"
            "*1* - Ver serviços e valores\n"
            "*2* - Agendar horário\n"
            "*3* - Endereço e horário de funcionamento\n"
            "*4* - Falar com atendente"
        )
        enviar_mensagem(numero_cliente, resposta)

    return jsonify({"status": "success"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
