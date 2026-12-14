import time

while True:
    print ('--------------------------------------');
    print ('1- Tabela de Valores');
    print ('2- Consultar horários disponíveis');
    print ('3- Agendar um horário');
    print ('4- Endereço e formas de pagamento');
    print ('5- Falar com atendente');
    print ('0- Sair / Encerrar atendimento')
    print ('--------------------------------------');

    num_chave = int(input ('Digite o número da opção desejada: '));

    if num_chave == 1:
        print ('''
Pé e Mão 
Alongamento em Gel
''');
        time.sleep(6);

    elif num_chave == 2:
        print ('Quinta: 14h e 16h \nSexta: 09h e 15h');
        time.sleep(6);

    elif num_chave == 3:
        print ('agendado');
        time.sleep(6);

    elif num_chave == 4:
        print ('Salão Marcielle Nascimento \n dinheiro, cartão e pix');
        time.sleep(6);

    elif num_chave == 5:
        print ('Em alguns minutos a Marcielle vai entrar em contato com você');
        time.sleep(6);

    elif num_chave == 0:
        print ('Atendimento encerrado, até logo');
        break;

    else:
        print ('Você digitou uma opção inválida');

time.sleep(2);