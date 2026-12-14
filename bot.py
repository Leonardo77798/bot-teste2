from flask import Flask, request, jsonify

app = Flask(__name__)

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

@app.route("/", methods=["GET"])
def home():
    return "Bot do Salão Marcielle Nascimento está online!"

@app.route("/webhook", methods=["POST"])
def webhook():
    # Pega os dados enviados pela requisição (ex: Evolution API ou teste via Postman/Insomnia)
    dados = request.get_json(silent=True) or {}
    
    # Tenta extrair a mensagem enviada pelo usuário (ajuste a chave conforme sua API)
    mensagem = str(dados.get("mensagem", "")).strip()

    # Verifica se o usuário digitou um número válido
    if mensagem.isdigit():
        num_chave = int(mensagem)

        if num_chave == 1:
            resposta = "TABELA DE VALORES\n(Aqui será enviada a imagem/lista de preços)"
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
            resposta = (f"Você digitou uma opção inválida.\n\n{MENU_TEXTO}")
    else:
        # Se a pessoa mandou "Oi", "Olá" ou qualquer texto, envia o menu inicial
        resposta = (f"Olá! Bem-vindo(a) ao Salão Marcielle Nascimento.\n\n{MENU_TEXTO}")

    return jsonify({"resposta": resposta}), 200

if __name__ == "__main__":
    app.run(debug=True)
