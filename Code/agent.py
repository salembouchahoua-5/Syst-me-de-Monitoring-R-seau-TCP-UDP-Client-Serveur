import socket
import time

HOST = "127.0.0.1"
PORT = 9999
AGENT_ID = "agent1"
HOSTNAME = "PC-LAB"

T = 5 #seconds

def connect_to_server() :
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect((HOST, PORT))
    print("[AGENT] Connected to server")
    return client

def send_and_receive(client, message):
    t_send = time.time()
    client.send((message + "\n").encode())
    response = client.recv(1024).decode().strip()
    t_recv = time.time()
    latence = round((t_recv - t_send) * 1000, 2)
    print(f'[SERVER RESPONSE] {response} | latence: {latence}ms')

#on va implementer l'obtention des infos liées aux RAM et CPU avec les biblios standards seulement :

def get_cpu_pct() :
    #première lecture :
    with open('/proc/stat') as f :
        line = f.readline().split()
    # les valeurs après "cpu" : user, nice, system, idle, iowait, ...
    idle1 = int(line[4])
    total1 = sum(int(x) for x in line[1:])

    time.sleep(0.5)

    #deuxième lecture :
    with open('/proc/stat') as f :
        line = f.readline().split()
    idle2 = int(line[4])
    total2 = sum(int(x) for x in line[1:])

    #ce qui a changé entre les deux lectures :
    delta_idle = idle2 - idle1
    total_delta = total2 - total1

    return round(100* (1 - delta_idle / total_delta), 1)

def get_ram_mb() :
    with open('/proc/meminfo') as f :
        lines = f.readlines()
    #transformer les lignes en dictionnaire {clé : valeur en KB }
    meminfo = {}
    for line in lines :
        parts = line.split()
        meminfo[parts[0].rstrip(':')] = int(parts[1])
    used_kb = meminfo['MemTotal'] - meminfo['MemAvailable']
    return round(used_kb / 1024, 1)



def main() :
    client = connect_to_server()
    #envoi d'un HELLO :

    send_and_receive(client, f'HELLO {AGENT_ID} {HOSTNAME}')

    #envoi d'une suite de  REPORT
    for i in range(5) :
        cpu = get_cpu_pct()
        ram = get_ram_mb()
        timestamp = int(time.time())

        msg = f'REPORT {AGENT_ID} {timestamp} {cpu} {ram}'
        send_and_receive(client, msg)
        time.sleep(T - 0.5)
    #envoi d'un message de type BYE :
    send_and_receive(client, f'BYE {AGENT_ID}')
    client.close()

if __name__ == "__main__" :
    main()

