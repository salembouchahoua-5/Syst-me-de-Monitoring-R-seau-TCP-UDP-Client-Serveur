import socket
import threading
import time
import csv

HOST= '0.0.0.0'
PORT = 9999
HEADER = 1024
FORMAT = 'utf-8'

T = 5 #seconds

agents = {} #état partagé
lock = threading.Lock() #pour la sécurité de thread

def start_server() :
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print(f'[SERVER] Listening on {HOST}:{PORT}')
    return server

def handle_client(conn, addr) :
    print(f'[NEW CONNECTION] {addr} connected.')
    # recv(1024) : lit jusqu'à 1024 octets — suffisant pour nos messages texte
    try :
        while True :
            data = conn.recv(HEADER)

            if not data :
                print(f'[Disconnect] {addr}')
                break
            message = data.decode(FORMAT).strip()
            print(f'[RECEIVED] {addr} -> {message}')

            response = process_message(message)
            conn.send((response + "\n").encode(FORMAT))
    except Exception as e :
        print(f'[DISCONNECT BRUTALLY] {addr} -> {e}')
    finally :
        conn.close()

def process_message(message) :
    parts = message.split()

    if len(parts) == 0 :
        return "ERROR"

    command = parts[0]

    ## si le client a envoyé HELLO :
    if command == "HELLO" :
        if len(parts) != 3 :
            return "ERROR"
        agent_id, hostname = parts[1], parts[2] #juste tuple unpacking ici
        with lock :
            agents[agent_id] = {
                "hostname" : hostname,
                "cpu": 0,
                "ram": 0,
                "last_seen" : time.time()
            }
        print(f'[AGENT REGISTERED] {agent_id} ({hostname})')
        return "OK"
    # si le message envoyé est de type REPORT :
    elif command == "REPORT" :
        if len(parts) != 5 :
            return "ERROR"

        agent_id, timestamp, cpu, ram = parts[1], float(parts[2]), float(parts[3]), float(parts[4])

        if cpu < 0 or cpu > 100 or ram <0 :
            return "ERROR"

        with lock :
            if agent_id not in agents :
                return "ERROR"
            agents[agent_id]["cpu"] = cpu
            agents[agent_id]["ram"] = ram
            agents[agent_id]["last_seen"] = time.time()
            print(f'[REPORT] {agent_id} CPU = {cpu}% RAM = {ram}MB')
            return "OK"

        #si le message envoyé est de type BYE :
    elif command == "BYE" :
        if len(parts) != 2 :
            return "ERROR"

        agent_id = parts[1]
        with lock :
            if agent_id  in agents :
                del agents[agent_id]
        print(f'[AGENT REMOVED] {agent_id} ')
        return "OK"
    #message non reconnu :
    else :
        return "ERROR"


def print_stats():
    # créer le fichier avec l'en-tête si il n'existe pas
    with open('stats.csv', 'w', newline='') as f:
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
        with open('stats'
                  '.csv', 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([int(time.time()), nb_agents, avg_cpu, avg_ram])


def check_inactive_agents() :
    while True :
        time.sleep(T)
        with lock :
            inactive = [agent_id for agent_id , data in agents.items()
                        if time.time() - data["last_seen"] > 3 * T
                        ]
            for agent_id in inactive :
                del agents[agent_id]
                print(f'[INACTIVE] {agent_id} supprimé - aucun REPORT depuis {3*T}s')


def main() :
    server = start_server()
    stats_thread = threading.Thread(target=print_stats)
    stats_thread.daemon = True  # s'arrête automatiquement quand le serveur s'arrête
    stats_thread.start()

    inactive_thread = threading.Thread(target=check_inactive_agents)
    inactive_thread.daemon = True
    inactive_thread.start()


    try:
        while True:
            conn, addr = server.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr))
            thread.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Arrêt du serveur.") #pour le test de l'arrêt brutal du serveur
    finally:
        server.close()


if __name__ == '__main__':
    main()
    