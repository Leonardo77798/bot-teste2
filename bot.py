import os
import time
import base64
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# Variáveis de ambiente configuradas na Vercel
EVOLUTION_URL = os.environ.get("EVOLUTION_URL", "").rstrip("/")
EVOLUTION_APIKEY = os.environ.get("EVOLUTION_APIKEY", "")
INSTANCE_NAME = os.environ.get("INSTANCE_NAME", "bot_teste")

# Variáveis opcionais do Upstash Redis (para manter as 8h mesmo se a Vercel reiniciar)
UPSTASH_REDIS_REST_URL = os.environ.get("UPSTASH_REDIS_REST_URL", "").rstrip("/")
UPSTASH_REDIS_REST_TOKEN = os.environ.get("UPSTASH_REDIS_REST_TOKEN", "")

# Tempo de janela do atendimento: 8 horas em segundos (8 * 60 * 60)
TEMPO_EXPIRACAO = 28800

# Caminho local da imagem dentro da pasta static
CAMINHO_TABELA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "tabela.jpeg")

# Memória temporária (usada para deduplicação e como backup se o Upstash não estiver configurado)
mensagens_processadas = set()
sessoes_memoria = {}


def obter_estado_cliente(numero):
    """Retorna 'NO_MENU', 'PAUSADO' ou None (se expirou ou é novo contato)."""
    if UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN:
        try:
            url = f"{UPSTASH_REDIS_REST_URL}/get/sessao:{numero}"
            headers = {"Authorization": f"Bearer {UPSTASH_REDIS_REST_TOKEN}"}
            resp = requests.get(url, headers=headers, timeout=5)
            if resp.status_code == 200:
                return resp.json().get("result")
        except Exception as e:
            print(f"Erro ao ler Upstash: {e}")

    # Fallback em memória caso ainda não tenha configurado o Upstash
    dados = sessoes_memoria.get(numero)
    if dados:
        if time.time() - dados["timestamp"] < TEMPO_EXPIRACAO:
            return dados["estado"]
        else:
            del sessoes_memoria[numero]
    return None


def salvar_estado_cliente(numero, estado):
    """Salva o estado do cliente com expiração automática de 8 horas."""
    if UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN:
        try:
            url = f"{UPSTASH_REDIS_REST_URL}/set/sessao:{numero}/{estado}?EX={TEMPO_EXPIRACAO}"
            headers = {"Authorization": f"Bearer {UPSTASH_REDIS_REST_TOKEN}"}
            requests.get(url, headers=headers, timeout=5)
            return
        except Exception as e:
            print(f"Erro ao salvar no Upstash: {e}")

    # Fallback em memória
    sessoes_memoria[numero] = {
        "estado": estado,
        "timestamp": time.time()
    }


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
        print("Texto status:", response.status_code, response.text)
        return response.status_code, response.text
    except Exception as e:
        print(f"Erro ao enviar mensagem: {e}")
        return 500, str(e)


def enviar_imagem_local(numero, caminho_arquivo, legenda=""):
    url = f"{EVOLUTION_URL}/message/sendMedia/{INSTANCE_NAME}"
    headers = {
        "apikey": EVOLUTION_APIKEY,
        "Content-Type": "application/json"
    }
    try:
        with open(caminho_arquivo, "rb") as img_file:
            img_base64 = base64.b64encode(img_file.read()).decode("utf-8")

        payload = {
            "number": numero,
            "mediatype": "image",
            "mimetype": "image/jpeg",
            "caption": legenda,
            "media": img_base64,
            "fileName": "tabela.jpeg"
        }
        response = requests.post(url, json=payload, headers=headers, timeout=20)
        print("Imagem status:", response.status_code, response.text)
        return response.status_code, response.text
    except Exception as e:
        print(f"Erro ao enviar imagem: {e}")
        return 500, str(e)


def enviar_menu_inicial(numero):
    resposta = (
        "Olá! Bem-vinda ao *Salão Marcielle Nascimento* 💅✨\n\n"
        "Escolha uma das opções abaixo digitando apenas o número:\n\n"
        "*1* - Ver serviços e valores\n"
        "*2* - Agendar horário\n"
        "*3* - Endereço e horário de funcionamento\n"
        "*4* - Falar com atendente"
    )
    enviar_mensagem(numero, resposta)
    salvar_estado_cliente(numero, "NO_MENU")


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
    estado_atual = obter_estado_cliente(numero_cliente)

    # Comando manual para reabrir o menu a qualquer momento
    if texto_recebido in ("0", "#menu"):
        enviar_menu_inicial(numero_cliente)
        return jsonify({"status": "menu_reopened"}), 200

    # Se o atendimento já foi encerrado/passado para humano nas últimas 8h, o bot fica em silêncio
    if estado_atual == "PAUSADO":
        return jsonify({"status": "paused_for_human"}), 200

    # Se não há sessão ativa nas últimas 8h, envia o menu inicial pela primeira vez
    if estado_atual is None:
        enviar_menu_inicial(numero_cliente)
        return jsonify({"status": "first_message_menu_sent"}), 200

    # Se o cliente já recebeu o menu nas últimas 8h (estado == "NO_MENU"), responde apenas às opções válidas
    if texto_recebido == "1":
        legenda_tabela = (
            "💅 *Confira nossa tabela de serviços e valores!*\n\n"
            "Digite *2* para agendar seu horário ou *0* para voltar ao menu inicial."
        )
        status, resp = enviar_imagem_local(numero_cliente, CAMINHO_TABELA, legenda_tabela)
        if status not in (200, 201):
            enviar_mensagem(numero_cliente, "Não foi possível carregar a imagem agora. Tente novamente em instantes.")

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
        # Pausa o bot por 8h para a cliente digitar os dados sem o menu interromper
        salvar_estado_cliente(numero_cliente, "PAUSADO")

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
        # Pausa o bot por 8h para a atendente humana assumir
        salvar_estado_cliente(numero_cliente, "PAUSADO")

    else:
        # Cliente já recebeu o menu há menos de 8h e mandou texto livre: não reenvia o menu
        return jsonify({"status": "ignored_free_text_within_8h"}), 200

    return jsonify({"status": "success"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
