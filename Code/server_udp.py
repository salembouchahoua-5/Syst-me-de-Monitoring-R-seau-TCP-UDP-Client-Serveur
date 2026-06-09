#le fonctionnement est presque le mème , les différences majeures sont dans l'implementation
#de la couche transport dans l'os  et non pas  dans la coté programmation

import socket
import threading
import time
import csv

HOST = '0.0.0.0'
PORT = 9998          # même port que agent_udp.py
BUFFER_SIZE = 1024
FORMAT = 'utf-8'
T = 5

agents = {}
lock = threading.Lock()

def start_server():
    # SOCK_DGRAM = UDP
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    print(f'[SERVER UDP] Listening on {HOST}:{PORT}')
    return server

def process_message(message):
    parts = message.split()

    if len(parts) == 0:
        return "ERROR"

    command = parts[0]

    if command == "HELLO":
        if len(parts) != 3:
            return "ERROR"
        agent_id, hostname = parts[1], parts[2]
        with lock:
            agents[agent_id] = {
                "hostname": hostname,
                "cpu": 0,
                "ram": 0,
                "last_seen": time.time()
            }
        print(f'[AGENT REGISTERED] {agent_id} ({hostname})')
        return "OK"

    elif command == "REPORT":
        if len(parts) != 5:
            return "ERROR"
        agent_id, timestamp, cpu, ram = parts[1], float(parts[2]), float(parts[3]), float(parts[4])
        if cpu < 0 or cpu > 100 or ram < 0:
            return "ERROR"
        with lock:
            if agent_id not in agents:
                return "ERROR"
            agents[agent_id]["cpu"] = cpu
            agents[agent_id]["ram"] = ram
            agents[agent_id]["last_seen"] = time.time()
        print(f'[REPORT] {agent_id} CPU = {cpu}% RAM = {ram}MB')
        return "OK"

    elif command == "BYE":
        if len(parts) != 2:
            return "ERROR"
        agent_id = parts[1]
        with lock:
            if agent_id in agents:
                del agents[agent_id]
        print(f'[AGENT REMOVED] {agent_id}')
        return "OK"

    else:
        return "ERROR"

def handle_udp_loop(server):
    # pas de accept() en UDP — on attend directement les messages
    while True:
        data, addr = server.recvfrom(BUFFER_SIZE)
        message = data.decode(FORMAT).strip()
        print(f'[RECEIVED] {addr} -> {message}')
        response = process_message(message)
        # sendto() obligatoire — UDP n'a pas de connexion établie
        server.sendto((response + "\n").encode(FORMAT), addr)

def print_stats():
    # créer le fichier avec l'en-tête si il n'existe pas
    with open('stats_udp.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp', 'nb_agents', 'avg_cpu', 'avg_ram'])

    while True:
        time.sleep(T)
        with lock:
            nb_agents = len(agents)
            if nb_agents == 0:
                print("[STATS] Aucun agent actif")
                continue
            avg_cpu = round(sum(a["cpu"] for a in agents.values()) / nb_agents, 1)
            avg_ram = round(sum(a["ram"] for a in agents.values()) / nb_agents, 1)

        print(f'[STATS] Agents actifs: {nb_agents} | CPU moy: {avg_cpu}% | RAM moy: {avg_ram}MB')

        # écriture dans le CSV
        with open('stats_udp.csv', 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([int(time.time()), nb_agents, avg_cpu, avg_ram])

def check_inactive_agents():
    while True:
        time.sleep(T)
        with lock:
            inactive = [
                agent_id for agent_id, data in agents.items()
                if time.time() - data["last_seen"] > 3 * T
            ]
            for agent_id in inactive:
                del agents[agent_id]
                print(f'[INACTIVE] {agent_id} supprimé — aucun REPORT depuis {3*T}s')

def main():
    server = start_server()

    stats_thread = threading.Thread(target=print_stats)
    stats_thread.daemon = True
    stats_thread.start()

    inactive_thread = threading.Thread(target=check_inactive_agents)
    inactive_thread.daemon = True
    inactive_thread.start()

    try:
        handle_udp_loop(server)  # tourne dans le thread principal
    except KeyboardInterrupt:
        print("\n[SERVER UDP] Arrêt du serveur.")
    finally:
        server.close()

if __name__ == '__main__':
    main()