import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# Dados da sua Evolution API (configure nas Variáveis de Ambiente da Vercel)
EVOLUTION_URL = os.environ.get("EVOLUTION_URL") # Ex: https://sua-evolution.com
EVOLUTION_APIKEY = os.environ.get("EVOLUTION_APIKEY") # Sua Global API Key ou Token
INSTANCE_NAME = os.environ.get("INSTANCE_NAME") # Nome da sua instância

MENU_TEXTO = (
    "--------------------------------------\n"
    "1- Tabela de Valores\n"
    "2- Consultar horários disponíveis\n"
    "3- Agendar um horário\n"
    "4- Endereço e formas de pagamento\n"
    "5- Falar com atendente\n"
    "0- Sair / Encerrar atendimento\n"
    "--------------------------------------\n"
    "Digite o número da opção desejada:"
)

def enviar_whatsapp(numero, texto):
    url = f"{EVOLUTION_URL}/message/sendText/{INSTANCE_NAME}"
    headers = {
        "apikey": EVOLUTION_APIKEY,
        "Content-Type": "application/json"
    }
    payload = {
        "number": numero,
        "text": texto
    }
    requests.post(url, json=payload, headers=headers)

@app.route("/", methods=["GET"])
def home():
    return "Bot do Salão Marcielle Nascimento está online!"

@app.route("/webhook", methods=["POST"])
def webhook():
    dados = request.get_json(silent=True) or {}

    # Verifica se é uma mensagem recebida
    if dados.get("event") == "messages.upsert":
        data = dados.get("data", {})
        key = data.get("key", {})

        # Ignora mensagens enviadas pelo próprio bot para não entrar em loop
        if key.get("fromMe"):
            return jsonify({"status": "ignored"}), 200

        numero_cliente = key.get("remoteJid", "").split("@")[0]
        msg_obj = data.get("message", {})
        mensagem = msg_obj.get("conversation") or msg_obj.get("extendedTextMessage", {}).get("text", "")
        mensagem = mensagem.strip()

        if mensagem.isdigit():
            num_chave = int(mensagem)
            if num_chave == 1:
                resposta = "TABELA DE VALORES\n(Aqui será enviada a lista de preços)"
            elif num_chave == 2:
                resposta = "Horários disponíveis:\nQuinta: 14h e 16h\nSexta: 09h e 15h"
            elif num_chave == 3:
                resposta = "Agendado! Em breve confirmaremos os detalhes."
            elif num_chave == 4:
                resposta = "Salão Marcielle Nascimento\nFormas de pagamento: dinheiro, cartão e pix"
            elif num_chave == 5:
                resposta = "Em alguns minutos a Marcielle vai entrar em contato com você."
            elif num_chave == 0:
                resposta = "Atendimento encerrado, até logo!"
            else:
                resposta = f"Você digitou uma opção inválida.\n\n{MENU_TEXTO}"
        else:
            resposta = f"Olá! Bem-vindo(a) ao Salão Marcielle Nascimento.\n\n{MENU_TEXTO}"

        if numero_cliente:
            enviar_whatsapp(numero_cliente, resposta)

    return jsonify({"status": "ok"}), 200
