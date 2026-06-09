# Système de Monitoring Réseau — TCP/UDP Client-Serveur

Une application de monitoring distribué construite de zéro avec **uniquement la bibliothèque standard Python**. Les agents collectent de vraies métriques système (CPU, RAM) et les envoient à un serveur central en TCP ou UDP.

Réalisé dans le cadre du cours Réseaux RT2 à l'INSAT.

---

## Architecture

```
agent.py  ──TCP──►  server.py
agent.py  ──TCP──►  (multi-threadé, un thread par client)

agent_udp.py  ──UDP──►  server_udp.py
```

Chaque agent :
1. Se connecte au serveur
2. Envoie un message `HELLO` pour s'enregistrer
3. Envoie des rapports `REPORT` toutes les T secondes (CPU/RAM réels)
4. Envoie `BYE` et se déconnecte proprement

Le serveur :
- Gère plusieurs agents en simultané grâce aux threads
- Maintient un état partagé des agents actifs (protégé par un lock)
- Calcule et affiche les statistiques globales toutes les T secondes
- Détecte et supprime les agents inactifs après 3×T secondes
- Exporte les statistiques en CSV

---

## Protocole applicatif

Tous les messages sont en texte brut, terminés par un saut de ligne (`\n`).

### Client → Serveur

| Message | Format | Description |
|---|---|---|
| `HELLO` | `HELLO <agent_id> <hostname>` | Enregistrement de l'agent |
| `REPORT` | `REPORT <agent_id> <timestamp> <cpu_pct> <ram_mb>` | Rapport périodique de métriques |
| `BYE` | `BYE <agent_id>` | Déconnexion propre |

### Serveur → Client

| Réponse | Signification |
|---|---|
| `OK` | Message accepté |
| `ERROR` | Message malformé ou invalide |

### Contraintes
- `agent_id` : sans espaces
- `cpu_pct` : réel entre 0.0 et 100.0
- `ram_mb` : réel ≥ 0
- Un agent est considéré inactif si aucun `REPORT` n'est reçu pendant `3 × T` secondes

### Exemple d'échange

```
Client → HELLO agent1 PC-LAB
Serveur → OK

Client → REPORT agent1 1700000000 25.5 2048.0
Serveur → OK

Client → BYE agent1
Serveur → OK
```

---

## Structure du projet

```
.
├── server.py         # Serveur TCP — multi-threadé
├── agent.py          # Agent TCP — métriques CPU/RAM réelles
├── server_udp.py     # Serveur UDP
├── agent_udp.py      # Agent UDP
├── stats.csv         # Généré automatiquement — historique TCP
├── stats_udp.csv     # Généré automatiquement — historique UDP
└── README.md
```

---

## Lancer le projet

### TCP (par défaut)

```bash
# Terminal 1 — lancer le serveur en premier
python server.py

# Terminal 2 — lancer un agent
python agent.py

# Terminal 3 — lancer un deuxième agent en simultané (test multi-clients)
python agent.py
```

### UDP

```bash
# Terminal 1
python server_udp.py

# Terminal 2
python agent_udp.py
```

### Configuration

Les constantes à modifier sont en haut de chaque fichier :

| Constante | Fichier | Valeur par défaut | Description |
|---|---|---|---|
| `PORT` | server.py | 9999 | Port d'écoute TCP |
| `PORT` | server_udp.py | 9998 | Port d'écoute UDP |
| `T` | agent.py / server.py | 5 | Intervalle entre rapports (secondes) |
| `HOST` | agent.py | 127.0.0.1 | Adresse du serveur |

Pour tester sur un vrai réseau (deux machines sur le même WiFi) :
```python
# agent.py
HOST = '192.168.x.x'  # remplacer par l'IP réelle de la machine serveur
```

---

## Choix techniques

### Bibliothèque standard uniquement
Aucune dépendance externe (`psutil`, `requests`, etc.). Les métriques CPU et RAM sont lues directement depuis les fichiers système Linux :
- CPU → `/proc/stat` (deux lectures espacées de 0.5s pour calculer le delta)
- RAM → `/proc/meminfo` (`MemTotal - MemAvailable`)

### Thread safety
Le dictionnaire `agents` est accédé par plusieurs threads en simultané. Toutes les lectures et écritures sont protégées par un `threading.Lock()` pour éviter les race conditions.

### Détection d'agents inactifs
Un agent est actif tant qu'un `REPORT` a été reçu dans les `3 × T` dernières secondes. Un thread tourne en arrière-plan, vérifie cette condition toutes les T secondes et supprime les agents qui ont disparu sans envoyer `BYE`.

---

## Comparaison TCP vs UDP

Les deux protocoles implémentent le même protocole applicatif. La différence se situe au niveau de la couche transport :

| | TCP | UDP |
|---|---|---|
| Connexion | Obligatoire (handshake 3 voies) | Aucune |
| Garantie de livraison | Oui — retransmet les paquets perdus | Non |
| Garantie d'ordre | Oui | Non |
| Latence (localhost) | ~0.1–0.5ms | ~0.05–0.2ms |
| Complexité serveur | Un thread par client | Thread unique |
| Recommandé pour | Monitoring fiable | Télémétrie haute fréquence |

Pour un système de monitoring où la perte de données est acceptable (ex. un rapport CPU manquant), UDP offre moins d'overhead. Pour une infrastructure critique où chaque rapport doit arriver, TCP est le bon choix.

---

## Tests

| # | Test | Comment reproduire | Résultat attendu |
|---|---|---|---|
| 1 | Client unique | Serveur + un agent | Séquence HELLO/REPORT/BYE complète |
| 2 | Plusieurs clients | Serveur + 3 agents en simultané | Les 3 gérés, moyennes correctes |
| 3 | Arrêt brutal | Ctrl+C sur l'agent en cours d'envoi | `[DISCONNECT BRUTALLY]`, serveur continue |
| 4 | Message malformé | `telnet localhost 9999`, taper `GARBAGE` | Serveur répond `ERROR`, reste en vie |
| 5 | Vérification des moyennes | 2 agents à des valeurs connues | Moyenne affichée == calcul manuel |
| 6 | Détection d'inactivité | Tuer l'agent sans BYE, attendre 3×T | `[INACTIVE]`, agent supprimé |

---

## Extensions implémentées

- [x] Mode UDP avec comparaison de latence
- [x] Détection d'agents inactifs (fenêtre 3×T)
- [x] Export CSV (`stats.csv`, `stats_udp.csv`)

---

## Prérequis

- Python 3.8+
- Linux (utilise `/proc/stat` et `/proc/meminfo`)
- Aucun package externe requis
