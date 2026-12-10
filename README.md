# Plateforme IoT Smart Home

Supervision et commande d'une maison intelligente.

Projet du module **Cloud Computing et Internet des Objets (IoT)**, Filière Informatique Appliquée, Semestre 5 (2026–2027), Faculté des Sciences d'Oujda, Université Mohamed Premier. Sujet 2 : **Smart Home**.

> Le rapport technique du projet (`Rapport_Smart_Home_IoT.pdf`) décrit l'architecture, les choix techniques et les tests en détail. Ce README explique comment installer, lancer et tester la plateforme.

## Présentation

Cinq équipements virtuels (lampe, chauffage, température, mouvement, porte) sont simulés en Python et publient leur état en MQTT. **Node-RED** valide les messages, les enregistre dans **PostgreSQL**, applique des scénarios d'automatisation (mode absence ou présence) et sert un dashboard pour consulter et commander la maison. Tout est lancé par **Docker Compose**, sans matériel physique.

## Fonctionnalités

- **5 équipements simulés** (pièce `salon`) : `lamp`, `heater`, `temp`, `motion`, `door`.
- **Dashboard Node-RED 2.0** : états, commandes (lampe, chauffage, consigne de 5 à 30 °C), mode absence, dernière alerte et journal des événements filtrable.
- **Commande avec retour d'état réel** : l'affichage ne change que lorsque l'équipement renvoie son nouvel état, jamais sur le simple clic.
- **3 scénarios d'automatisation** :
  1. mouvement en mode présence : la lampe s'allume ;
  2. mouvement en mode absence : alerte d'intrusion, la lampe reste éteinte ;
  3. porte ouverte en mode absence : alerte « Porte ouverte pendant l'absence ».
- **Stockage PostgreSQL** : états, commandes, événements et **device shadow** (état désiré et état rapporté).
- **Gestion d'erreurs** : un message invalide est enregistré dans `events` sans arrêter le système.
- **Sécurité** : MQTT et Node-RED authentifiés, secrets dans `.env`.
- **Extensions** : device shadow et journal des événements avec filtres.

## Architecture

![Architecture de la plateforme](docs/architecture.svg)

| Couche | Technologie |
|---|---|
| Objets IoT | Python 3.12, `paho-mqtt` |
| Communication | MQTT, broker Mosquitto 2.0 |
| Passerelle et plateforme | Node-RED 3.1 |
| Stockage | PostgreSQL 16 |
| Application | Node-RED Dashboard 2.0 |
| Déploiement | Docker et Docker Compose |

| Service (docker compose) | Rôle | Port |
|---|---|---|
| `mosquitto` | Broker MQTT, accès authentifié | 1883 |
| `postgres` | Base PostgreSQL 16 | 5432 |
| `nodered` | Passerelle, règles, dashboard | 1880 |
| `sim-lamp`, `sim-heater`, `sim-temp`, `sim-motion`, `sim-door` | Simulateurs d'équipements | aucun |

### Convention des topics

```
smarthome/<piece>/<equipement>/<type_de_message>
```

| Type | Sens | Rôle |
|---|---|---|
| `state` | équipement → plateforme | état rapporté, publié périodiquement et après chaque commande (retenu) |
| `cmd` | plateforme → équipement | commande à exécuter |
| `event` | équipement → plateforme | événement ponctuel (mouvement, ouverture, erreur) |
| `status` | équipement → plateforme | `online` ou `offline` (Last Will, retenu) |

Les alertes des automatisations sont publiées sur `smarthome/salon/automation/event`. L'identifiant d'un équipement suit la forme `<equipement>_<piece>` (exemple : `lamp_salon`).

### Format des messages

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

| Équipement | Valeurs d'état | Exemple de commande (`.../cmd`) |
|---|---|---|
| lampe | `on`, `brightness` (0 à 100) | `{"on": true}`, `{"brightness": 80}` |
| chauffage | `on`, `target` (5 à 30) | `{"on": true}`, `{"target": 22}` |
| température | `temperature`, `unit` | `{"temperature": 20}` (démonstration) |
| mouvement | `motion` | `{"trigger": true}` (démonstration) |
| porte | `open` | `{"open": true}` (démonstration) |

### Tables PostgreSQL

| Table | Contenu |
|---|---|
| `states` | historique de tous les états reçus |
| `commands` | commandes envoyées (équipement, valeur, source, horodatage) |
| `events` | événements, alertes et erreurs (`id`, `device_id`, `kind`, `detail` jsonb, `ts`) |
| `shadow` | une ligne par équipement : `desired` (état voulu) et `reported` (état renvoyé) |

## Prérequis

- **Docker Desktop** (ou Docker Engine) avec **Docker Compose v2**.
- **Git**.
- Ports libres : **1883**, **1880** et **5432**.
- Les commandes ci-dessous sont en **PowerShell** (Windows). Les équivalents macOS et Linux sont donnés dans la section [macOS et Linux](#macos-et-linux).

## Installation

### 1. Récupérer le projet

```powershell
git clone <url-du-depot> smart-home
cd smart-home
```

> Remplacez `<url-du-depot>` par l'adresse du dépôt Git du projet.

### 2. Créer le fichier `.env`

```powershell
Copy-Item .env.example .env
```

Ouvrez `.env` et remplacez toutes les valeurs `change_me` par vos propres mots de passe (évitez le caractère `=` dans les mots de passe).

| Variable | Rôle |
|---|---|
| `MQTT_SIM_USER`, `MQTT_SIM_PASSWORD` | compte MQTT des simulateurs |
| `MQTT_NR_USER`, `MQTT_NR_PASSWORD` | compte MQTT de Node-RED |
| `DB_USER`, `DB_PASSWORD`, `DB_NAME` | base PostgreSQL |
| `NR_ADMIN_USER`, `NR_ADMIN_PASSWORD` | accès à l'éditeur et au dashboard Node-RED |
| `NR_CREDENTIAL_SECRET` | clé de chiffrement des identifiants stockés par Node-RED |

Le fichier `.env` n'est jamais versionné (`.gitignore`). Ne le publiez pas.

### 3. Créer le compte MQTT de Mosquitto

Le fichier de mots de passe `mosquitto/config/passwd` n'est pas versionné. Générez-le avec l'identifiant `gateway` et le mot de passe choisi dans `.env` :

```powershell
docker run --rm -v "${PWD}/mosquitto/config:/mosquitto/config" eclipse-mosquitto:2.0 mosquitto_passwd -b -c /mosquitto/config/passwd gateway <MQTT_PASSWORD>
```

Remplacez `<MQTT_PASSWORD>` par le mot de passe défini dans `.env`.

> **Important :** `MQTT_SIM_USER` et `MQTT_NR_USER` doivent valoir `gateway` avec le même mot de passe (`MQTT_SIM_PASSWORD` = `MQTT_NR_PASSWORD`), car un seul compte est créé ici. Si vous voulez deux comptes distincts, ajoutez le second avec la même commande **sans** l'option `-c` (qui recrée le fichier).

## Lancement

```powershell
docker compose up -d
docker compose ps
```

Les **8 conteneurs** doivent être `Up`. La base est créée automatiquement au premier démarrage (`db/init.sql`). Les données sont conservées dans le volume Docker `pgdata` et dans les dossiers `mosquitto/data` et `nodered`.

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

Node-RED chiffre les identifiants de ses connexions dans `nodered/flows_cred.json` avec `NR_CREDENTIAL_SECRET`. Si vous avez changé la clé ou les mots de passe par rapport au projet d'origine, rouvrez l'éditeur une fois :

1. Menu ☰, **Noeuds de configuration**.
2. Ouvrez la connexion **mosquitto** : utilisateur `MQTT_NR_USER`, mot de passe `MQTT_NR_PASSWORD`.
3. Ouvrez la connexion **postgres** : utilisateur `DB_USER`, mot de passe `DB_PASSWORD`.
4. Cliquez sur **Déployer**. Les nœuds MQTT doivent afficher « Connecté ».

## Tests

Les 11 tests suivent la numérotation du rapport (section 9 et annexe B). Chaque test indique le résultat attendu.

Les commandes publient sur le broker avec le compte `gateway`. Pour ne pas écrire le mot de passe dans le terminal :

```powershell
$pw = (Get-Content .env | Select-String '^MQTT_SIM_PASSWORD=').Line.Split('=')[1]
```

Sous Windows PowerShell 5.1, les guillemets doubles d'un JSON doivent être échappés : `'{\"on\": true}'`.

> Les commandes `psql` utilisent l'utilisateur et la base `smarthome` (valeurs par défaut). Adaptez `-U` et `-d` si vous avez changé `DB_USER` ou `DB_NAME`.

### Tests 1 et 2 : démarrage, états et device shadow

```powershell
docker compose up -d
docker compose ps
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT device_id, desired, reported FROM shadow;"
```

Attendu : 8 conteneurs actifs, 5 lignes dans `shadow` avec `reported` rempli.

### Test 3 : message invalide

```powershell
docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/lamp/state" -m "ceci n'est pas du json"
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT id, kind, detail FROM events WHERE kind='error' ORDER BY id DESC LIMIT 3;"
```

Attendu : une ligne `error` avec la raison « JSON invalide ». Le système continue de fonctionner.

### Tests 4 et 5 : commandes de la lampe et du chauffage

```powershell
docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/lamp/cmd" -m '{\"on\": true}'
docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/heater/cmd" -m '{\"target\": 24}'
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT * FROM commands ORDER BY id DESC LIMIT 3;"
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT device_id, desired, reported FROM shadow;"
```

Attendu : deux lignes dans `commands`, puis `desired` et `reported` mis à jour dans `shadow`. Sur le dashboard, l'état affiché change et la température tend vers la consigne.

### Tests 6 à 9 : scénarios et mode absence

1. **Test 6, mode présence** (interrupteur « Mode absence » désactivé) :
   ```powershell
   docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/motion/cmd" -m '{\"trigger\": true}'
   ```
   La lampe s'allume toute seule et un événement `scenario_light` est enregistré.
2. **Tests 7 et 8, mode absence** : activez « Mode absence » sur le dashboard, **attendez 15 secondes**, puis :
   ```powershell
   docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/motion/cmd" -m '{\"trigger\": true}'
   docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/door/cmd" -m '{\"open\": true}'
   ```
   La lampe reste éteinte et le dashboard affiche l'alerte. Vérification des alertes :
   ```powershell
   docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT id, device_id, detail->>'message' AS message FROM events WHERE detail->>'event'='alert' ORDER BY id DESC LIMIT 5;"
   ```
3. **Test 9, retour en présence** : refermez la porte puis désactivez le mode absence :
   ```powershell
   docker compose exec mosquitto mosquitto_pub -h localhost -u gateway -P $pw -t "smarthome/salon/door/cmd" -m '{\"open\": false}'
   ```
   « Dernière alerte » revient à « aucune ».

### Test 10 : filtres du journal

Aucune commande n'est nécessaire. Sur le dashboard, choisissez tour à tour chaque filtre du journal (Tous, Alertes, Automatisations, Porte, Mouvement, Erreurs) : seules les lignes du type choisi s'affichent.

### Test 11 : persistance

```powershell
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT count(*) FROM events;"
docker compose down
docker compose up -d
docker compose exec postgres psql -U smarthome -d smarthome -c "SELECT count(*) FROM events;"
```

Attendu : le nombre d'événements n'a pas diminué (1152 avant et après lors de notre test).

### Vérification complémentaire : sécurité

```powershell
docker compose exec mosquitto mosquitto_pub -h localhost -t "test" -m "x"
curl.exe -i http://localhost:1880/dashboard/maison
```

Attendu : `Connection Refused: not authorised` et `401 Unauthorized`.

### Scénario de démonstration

Commander la lampe depuis le dashboard, suivre la commande dans `commands` puis `shadow`, constater le changement d'état, puis déclencher un mouvement en présence (lampe allumée) et en absence (alerte).

## macOS et Linux

Les mêmes commandes fonctionnent, avec ces différences :

```bash
cp .env.example .env
pw=$(grep '^MQTT_SIM_PASSWORD=' .env | cut -d= -f2-)
docker run --rm -v "$(pwd)/mosquitto/config:/mosquitto/config" eclipse-mosquitto:2.0 mosquitto_passwd -b -c /mosquitto/config/passwd gateway <MQTT_PASSWORD>
```

Dans les commandes de test, remplacez `$pw` par `"$pw"` et écrivez les JSON **sans** échapper les guillemets : `-m '{"on": true}'`. Remplacez `curl.exe` par `curl`.

## Dépannage

| Problème | Cause probable | Solution |
|---|---|---|
| Les simulateurs affichent « connexion refusée » | compte MQTT absent ou mot de passe différent de `.env` | refaire l'étape 3, puis `docker compose restart` |
| Les nœuds MQTT de Node-RED restent « Déconnecté » | identifiants non déchiffrés | suivre « Première installation : identifiants Node-RED » |
| Commande de test sans effet sous PowerShell | guillemets du JSON supprimés | utiliser `'{\"on\": true}'` |
| Nœuds du dashboard ou PostgreSQL « inconnus » | modules Node-RED non installés | `docker compose exec nodered sh -c "cd /data && npm install"` puis `docker compose restart nodered` |
| Port déjà utilisé | autre service sur 1883, 1880 ou 5432 | arrêter ce service ou changer le port dans `docker-compose.yml` |
| Mode absence revenu à « présence » | il est conservé en mémoire Node-RED | le réactiver après un redémarrage complet (limite connue) |
| Repartir de zéro | | `docker compose down -v` puis relancer |

## Structure du projet

```
smart-home/
├── docker-compose.yml        # 3 services + 5 simulateurs
├── .env.example              # modèle des variables (sans secret)
├── README.md                 # prérequis, installation, lancement, tests
├── db/init.sql               # tables states, commands, events, shadow
├── mosquitto/config/         # mosquitto.conf, passwd (non versionné)
├── nodered/                  # flows.json, settings.js, package.json
├── simulators/               # simulator.py, Dockerfile, requirements.txt
└── docs/                     # schéma d'architecture
```

## Sécurité

- Aucun accès anonyme : Mosquitto exige un compte (fichier `passwd` haché) et Node-RED protège l'éditeur et le dashboard.
- Les secrets sont dans `.env`, exclu de Git. `.env.example` ne contient que des valeurs factices.
- Les messages non JSON sont rejetés et enregistrés comme erreurs. Les simulateurs vérifient les bornes des commandes (luminosité de 0 à 100, consigne de 5 à 30).
- Le Last Will publie `offline` si un équipement disparaît.
- **Limites connues :** le trafic MQTT n'est pas chiffré (pas de TLS, port 1883) et les droits ne sont pas séparés par équipement (pas d'ACL). Dans un déploiement réel, il faudrait activer TLS et des ACL.

## Pistes d'amélioration

Plusieurs pièces, TLS et ACL, persistance du mode absence en base, statistiques d'utilisation (Grafana), notifications des alertes, journal paginé et rétention des données. Le détail est dans la section 11 du rapport.

## Références

- [Eclipse Mosquitto](https://mosquitto.org/documentation/)
- [Spécification MQTT (OASIS)](https://mqtt.org/mqtt-specification/)
- [Node-RED](https://nodered.org/docs/)
- [Node-RED Dashboard 2.0 (FlowFuse)](https://dashboard.flowfuse.com/)
- [PostgreSQL 16](https://www.postgresql.org/docs/16/)
- [Docker Compose](https://docs.docker.com/compose/)

## Auteurs

- El Achhab Khadija
- Bouzid Siham

Encadré par **Pr. Belouch Mustapha**. Année universitaire 2026–2027.