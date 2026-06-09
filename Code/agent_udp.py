import socket
import time

HOST = '127.0.0.1'
PORT = 9998          # port différent pour ne pas confondre avec TCP
AGENT_ID = "agent1"
HOSTNAME = "PC-LAB"
T = 5

def get_cpu_pct():
    with open('/proc/stat') as f:
        line = f.readline().split()
    idle1 = int(line[4])
    total1 = sum(int(x) for x in line[1:])

    time.sleep(0.5)

    with open('/proc/stat') as f:
        line = f.readline().split()
    idle2 = int(line[4])
    total2 = sum(int(x) for x in line[1:])

    delta_idle = idle2 - idle1
    total_delta = total2 - total1
    return round(100 * (1 - delta_idle / total_delta), 1)

def get_ram_mb():
    with open('/proc/meminfo') as f:
        lines = f.readlines()
    meminfo = {}
    for line in lines:
        parts = line.split()
        meminfo[parts[0].rstrip(':')] = int(parts[1])
    used_kb = meminfo['MemTotal'] - meminfo['MemAvailable']
    return round(used_kb / 1024, 1)

def send_and_receive(client, message):
    # sendto() au lieu de send() — on précise l'adresse à chaque envoi
    # car UDP n'a pas de connexion établie
    t_send = time.time()
    client.sendto((message + "\n").encode(), (HOST, PORT))

    response, _ = client.recvfrom(1024)
    t_recv = time.time()

    latence = round((t_recv - t_send) * 1000, 2)  # en millisecondes
    print(f'[SERVER RESPONSE] {response.decode().strip()} | latence: {latence}ms')

def main():
    # SOCK_DGRAM = UDP
    client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # pas de connect() — UDP n'établit pas de connexion
    print("[AGENT UDP] Démarrage")

    send_and_receive(client, f'HELLO {AGENT_ID} {HOSTNAME}')

    for i in range(5):
        cpu = get_cpu_pct()
        ram = get_ram_mb()
        timestamp = int(time.time())
        msg = f'REPORT {AGENT_ID} {timestamp} {cpu} {ram}'
        send_and_receive(client, msg)
        time.sleep(T - 0.5)

    send_and_receive(client, f'BYE {AGENT_ID}')
    client.close()

if __name__ == "__main__":
    main()