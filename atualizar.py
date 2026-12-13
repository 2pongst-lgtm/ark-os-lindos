"""Lê o status do servidor ARK e grava status.json. Não usa senha.

py atualizar.py          atualiza uma vez
py atualizar.py --loop   atualiza a cada 60 segundos
"""
import datetime, json, pathlib, socket, struct, sys, time

SERVIDOR = ("89.43.106.159", 20510)  # porta de consulta
ENTRAR = "89.43.106.159:20500"
ARQUIVO = pathlib.Path(__file__).with_name("status.json")


def perguntar(soquete, pedido, sem_desafio):
    soquete.sendto(pedido + sem_desafio, SERVIDOR)
    resposta = soquete.recv(65535)
    if resposta[4:5] == b"A":  # o servidor pede para repetir com um código
        soquete.sendto(pedido + resposta[5:9], SERVIDOR)
        resposta = soquete.recv(65535)
    return resposta


def ler():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(4)
        info = perguntar(s, b"\xff\xff\xff\xffTSource Engine Query\x00", b"")[6:]
        textos = info.split(b"\x00", 4)
        jogadores, maximo = textos[4][2], textos[4][3]
        dados = perguntar(s, b"\xff\xff\xff\xffV", b"\xff\xff\xff\xff")
        campos = dados[7:].split(b"\x00")
        regras = {
            campos[i].decode("utf8", "replace"): campos[i + 1].decode("utf8", "replace")
            for i in range(0, struct.unpack("<H", dados[5:7])[0] * 2, 2)
        }
    return {
        "online": True,
        "nome": "os lindos",
        "mapa": textos[1].decode("utf8", "replace"),
        "jogadores": jogadores,
        "maximo": maximo,
        "dia": int(regras["DayTime_s"]) if "DayTime_s" in regras else None,
        "pve": regras.get("SESSIONISPVE_i") == "1",
        "mods": regras.get("HASACTIVEMODS_i") == "1",
        "battleye": regras.get("SERVERUSESBATTLEYE_b") == "true",
        "endereco": ENTRAR,
    }


def atualizar():
    status = {"online": False, "nome": "os lindos", "endereco": ENTRAR}
    for _ in range(3):  # um pacote perdido não pode marcar como desligado
        try:
            status = ler()
            break
        except (OSError, IndexError, struct.error):
            time.sleep(1)
    status["atualizado"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    ARQUIVO.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    print(status)


atualizar()
while "--loop" in sys.argv:
    time.sleep(60)
    atualizar()
