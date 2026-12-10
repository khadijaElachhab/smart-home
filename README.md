# Smart Home IoT : plateforme de supervision et de commande

Projet de fin de module **Cloud Computing et Internet des Objets (IoT)**, S5 Informatique Appliquée, 2026–2027.
Sujet 2 : **Smart Home**.

Des équipements simulés (lampe, chauffage, température, mouvement, porte) publient leur état en MQTT. Node-RED valide les messages, les stocke dans PostgreSQL, applique des scénarios d'automatisation (mode absence / présence) et sert un dashboard pour consulter et commander les équipements.

## Fonctionnalités

- 5 équipements simulés en Python : `lamp`, `heater`, `temp`, `motion`, `door` (pièce `salon`).
- Dashboard Node-RED (Dashboard 2.0) : états, commandes (lampe, chauffage, consigne), mode absence, journal des événements filtrable.
- Commande avec **retour d'état réel** : l'affichage change uniquement quand l'équipement renvoie son nouvel état.
- Scénarios : mouvement en présence, lampe allumée ; mouvement ou porte ouverte en absence, alerte enregistrée.
- Stockage PostgreSQL : états, commandes, événements, **device shadow** (état désiré et état rapporté).
- Gestion d'erreur : message invalide enregistré dans `events`, sans arrêt du système.
- Sécurité : MQTT et Node-RED authentifiés, secrets dans `.env`.

## Architecture

```mermaid
flowchart LR
    subgraph Objets["Objets simulés (Python)"]
        L[lamp] ~~~ H[heater] ~~~ T[temp] ~~~ M[motion] ~~~ D[door]
    end
    Objets <-->|"MQTT : state / event / status / cmd"| B[("Mosquitto<br/>:1883")]
    B <-->|MQTT| N["Node-RED<br/>passerelle + plateforme<br/>:1880"]
    N -->|SQL| P[("PostgreSQL<br/>:5432")]
    N <-->|HTTP| U["Dashboard<br/>navigateur"]
```

Le schéma détaillé est dans `docs/architecture.svg`.

| Service (docker compose) | Rôle | Port |
|---|---|---|
| `mosquitto` | Broker MQTT, accès authentifié | 1883 |
| `postgres` | Stockage (PostgreSQL 16) | 5432 |
| `nodered` | Passerelle, règles, dashboard | 1880 |
| `sim-lamp`, `sim-heater`, `sim-temp`, `sim-motion`, `sim-door` | Simulateurs d'équipements | aucun |

### Convention des topics

```
smarthome/<piece>/<equipement>/<type>
```

| Type | Sens | Rôle |
|---|---|---|
| `state` | équipement → plateforme | état rapporté (retenu) |
| `cmd` | plateforme → équipement | commande |
| `event` | équipement → plateforme | événement (mouvement, porte, erreur) |
| `status` | équipement → plateforme | `online` / `offline` (Last Will) |

Exemple de message d'état :

```json
{
  "device_id": "lamp_salon",
  "room": "salon",
  "type": "light",
  "ts": "2026-11-25T15:32:16+00:00",
  "value": { "on": true, "brightness": 100 }
}
```

Commandes acceptées (`.../cmd`) :

| Équipement | Exemple |
|---|---|
| lampe | `{"on": true}`, `{"brightness": 80}` |
| chauffage | `{"on": true}`, `{"target": 22}` (5 à 30) |
| température | `{"temperature": 20}` (démonstration) |
| mouvement | `{"trigger": true}` (démonstration) |
| porte | `{"open": true}` (démonstration) |

### Tables PostgreSQL

| Table | Contenu |
|---|---|
| `states` | historique des états reçus |
| `commands` | commandes envoyées |
| `events` | événements, alertes et erreurs |
| `shadow` | `desired` (état voulu) et `reported` (état renvoyé) par équipement |

## Prérequis

- Docker Desktop (ou Docker Engine) avec **Docker Compose v2**.
- Git.
- Ports libres : **1883**, **1880**, **5432**.
- Windows PowerShell, macOS ou Linux (les commandes ci-dessous sont en PowerShell).

## Installation

### 1. Récupérer le projet

```powershell
git clone <url-du-depot> smart-home
cd smart-home
```

### 2. Créer le fichier `.env`

```powershell
Copy-Item .env.example .env
```

Ouvrez `.env` et remplacez toutes les valeurs `change_me` par vos propres mots de passe. Variables :

| Variable | Rôle |
|---|---|
| `MQTT_SIM_USER`, `MQTT_SIM_PASSWORD` | compte MQTT des simulateurs |
| `MQTT_NR_USER`, `MQTT_NR_PASSWORD` | compte MQTT de Node-RED |
| `DB_USER`, `DB_PASSWORD`, `DB_NAME` | base PostgreSQL |
| `NR_ADMIN_USER`, `NR_ADMIN_PASSWORD` | accès à l'éditeur et au dashboard Node-RED |
| `NR_CREDENTIAL_SECRET` | clé de chiffrement des identifiants stockés par Node-RED |

Le fichier `.env` n'est jamais versionné (`.gitignore`). Ne le publiez pas.

### 3. Créer le compte MQTT de Mosquitto

Le fichier de mots de passe `mosquitto/config/passwd` n'est pas versionné. Générez-le avec le **même** identifiant et mot de passe que `MQTT_SIM_*` et `MQTT_NR_*` (ici `gateway`) :

```powershell
docker run --rm -v "${PWD}/mosquitto/config:/mosquitto/config" eclipse-mosquitto:2.0 mosquitto_passwd -b -c /mosquitto/config/passwd gateway <MQTT_PASSWORD>
```

Remplacez `<MQTT_PASSWORD>` par le mot de passe choisi dans `.env`.

## Lancement

```powershell
docker compose up -d
docker compose ps
```

Les 8 conteneurs doivent être `Up`. La base est créée automatiquement au premier démarrage (`db/init.sql`). Les données sont conservées dans le volume `pgdata` et dans les dossiers `mosquitto/data` et `nodered`.

| Accès | Adresse | Identifiants |
|---|---|---|
| Dashboard | http://localhost:1880/dashboard/maison | `NR_ADMIN_USER` / `NR_ADMIN_PASSWORD` |
| Éditeur Node-RED | http://localhost:1880 | idem |

Arrêt :

```powershell
docker compose down        # conserve les données
docker compose down -v     # supprime aussi la base (repart de zéro)
```

### Première installation : identifiants Node-RED

Node-RED chiffre les identifiants de ses connexions dans `nodered/flows_cred.json` avec `NR_CREDENTIAL_SECRET`. Si vous avez changé la clé ou les mots de passe par rapport au projet d'origine, rouvrez une fois l'éditeur :

1. Menu ☰, **Noeuds de configuration**.
2. Ouvrez la connexion **mosquitto** : utilisateur `MQTT_NR_USER`, mot de passe `MQTT_NR_PASSWORD`.
3. Ouvrez la connexion **postgres** : utilisateur `DB_USER`, mot de passe `DB_PASSWORD`.
4. Cliquez sur **Déployer**. Les nœuds MQTT doivent afficher « Connecté ».

## Tests

Les commandes publient sur le broker avec l'identifiant `gateway`. Pour ne pas écrire le mot de passe dans le terminal :

```powershell
$pw = (Get-Content .env | Select-String '^MQTT_SIM_PASSWORD=').Line.Split('=')[1]
```

Sous Windows PowerShell 5.1, les guillemets doubles d'un JSON doivent être échappés : `'{\"on\": true}'`.

### Test 1 : états et device shadow

```powershell
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT device_id, desired, reported FROM shadow;"
```

Attendu : 5 lignes, `reported` rempli.

### Test 2 : commande de la lampe

```powershell
docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/lamp/cmd" -m '{\"on\": true}'
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT * FROM commands ORDER BY id DESC LIMIT 3;"
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT device_id, desired, reported FROM shadow WHERE device_id='lamp_salon';"
```

Attendu : une ligne dans `commands`, `desired` puis `reported` à `{"on": true, ...}`.

### Test 3 : message invalide

```powershell
docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/lamp/state" -m "ceci n'est pas du json"
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT id, kind, detail FROM events WHERE kind='error' ORDER BY id DESC LIMIT 3;"
```

Attendu : une ligne `error` avec la raison « JSON invalide ». Le système continue de fonctionner.

### Test 4 : scénarios et mode absence

1. Sur le dashboard, laissez **Mode absence** désactivé, puis :
   ```powershell
   docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/motion/cmd" -m '{\"trigger\": true}'
   ```
   La lampe s'allume toute seule et un événement `scenario_light` est enregistré.
2. Activez **Mode absence** sur le dashboard, attendez 15 secondes, puis :
   ```powershell
   docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/door/cmd" -m '{\"open\": true}'
   docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/motion/cmd" -m '{\"trigger\": true}'
   ```
   Le dashboard affiche l'alerte, la lampe reste éteinte.
3. Vérifiez les alertes :
   ```powershell
   docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT id, device_id, detail->>'message' AS message FROM events WHERE detail->>'event'='alert' ORDER BY id DESC LIMIT 5;"
   ```
4. Refermez la porte (`'{\"open\": false}'`) puis désactivez le mode absence : « Dernière alerte » revient à « aucune ».

### Test 5 : sécurité

```powershell
docker compose exec mosquitto mosquitto_pub -h localhost -t "test" -m "x"
curl.exe -i http://localhost:1880/dashboard/maison
```

Attendu : `Connection Refused: not authorised` et `401 Unauthorized`.

### Test 6 : persistance

```powershell
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT count(*) FROM events;"
docker compose down
docker compose up -d
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT count(*) FROM events;"
```

Attendu : le nombre n'a pas diminué.

## Dépannage

| Problème | Cause probable | Solution |
|---|---|---|
| Les simulateurs affichent « connexion refusée » | compte MQTT absent ou mot de passe différent de `.env` | refaire l'étape 3, puis `docker compose restart` |
| Les nœuds MQTT de Node-RED restent « Déconnecté » | identifiants non déchiffrés | suivre « Première installation : identifiants Node-RED » |
| Commande de test sans effet sous PowerShell | guillemets du JSON supprimés | utiliser `'{\"on\": true}'` |
| Nœuds du dashboard ou PostgreSQL « inconnus » | modules Node-RED non installés | `docker compose exec nodered sh -c "cd /data && npm install"` puis `docker compose restart nodered` |
| Port déjà utilisé | autre service sur 1883, 1880 ou 5432 | arrêter ce service ou changer le port dans `docker-compose.yml` |
| Repartir de zéro | | `docker compose down -v` puis relancer |

## Structure du projet

```
smart-home/
├── docker-compose.yml        # 3 services + 5 simulateurs
├── .env.example              # modèle des variables (sans secret)
├── db/init.sql               # tables states, commands, events, shadow
├── mosquitto/config/         # mosquitto.conf, passwd (non versionné)
├── nodered/                  # flows.json, settings.js, package.json
├── simulators/               # simulator.py, Dockerfile, requirements.txt
└── docs/                     # schéma d'architecture
```

## Sécurité

- Aucun accès anonyme : Mosquitto exige un compte, Node-RED protège l'éditeur et le dashboard.
- Les secrets sont dans `.env`, exclu de Git. `.env.example` ne contient que des valeurs factices.
- Limites connues : MQTT n'est pas chiffré (pas de TLS) et les droits ne sont pas séparés par équipement (pas d'ACL). C'est une piste d'amélioration.

## Auteurs

Khadija El Achhab, Siham Bouzid