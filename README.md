# TravelPilot

Planificateur de voyages combinant recommandation par LLM, recherche de vols et d'hébergements et estimation budgétaire avec n8n, Ollama, SerpApi et Streamlit.

## Présentation

TravelPilot propose des destinations à partir d'une ville de départ, de dates, d'un budget global et des préférences du voyageur. Les suggestions de Qwen sont ensuite confrontées aux offres récupérées via les API pour estimer le coût du séjour.

L'objectif est de distinguer les destinations compatibles avec le budget estimé de celles qui le dépassent ou pour lesquelles les informations disponibles sont insuffisantes.

## Fonctionnalités

- Interface Streamlit avec formulaire de recherche.
- Recommandation de destinations avec Qwen 3.5 35B.
- Filtrage géographique et vérification des codes IATA.
- Recherche de vols aller-retour et d'hébergements via SerpApi.
- Récupération des options de réservation lorsqu'elles sont disponibles.
- Calcul du budget global et de la somme restante.
- Classement des destinations selon les informations budgétaires disponibles.
- Communication entre Streamlit et n8n via un webhook authentifié.

## Architecture

<p align="center">
  <img src="screenshots/architecture.svg" width="100%" alt="Architecture fonctionnelle de TravelPilot">
</p>

Le système repose sur deux workflows n8n : un workflow principal chargé de la recommandation et de l'orchestration, et un sous-workflow dédié à la recherche des offres et au calcul budgétaire.

<details>
<summary><b>Voir les workflows n8n complets</b></summary>

### Workflow principal

![Workflow principal TravelPilot](screenshots/workflow-principal.png)

### Sous-workflow de recherche dynamique

![Vue d'ensemble du sous-workflow](screenshots/recherche-vue-ensemble.png)

### Recherche des vols

![Vérification des aéroports et recherche des vols](screenshots/recherche-vols.png)

### Recherche des hébergements

![Recherche et sélection des hébergements](screenshots/recherche-hebergements.png)

### Fusion des offres et vérification du budget

![Fusion des offres et calcul budgétaire](screenshots/recherche-budget.png)

</details>

## Fonctionnement

### Recommandation des destinations

Le formulaire Streamlit transmet les critères de recherche au webhook n8n protégé par Header Auth. Une Basic LLM Chain, connectée à Qwen 3.5 35B via Ollama, génère des destinations adaptées aux préférences de l'utilisateur.

Les réponses sont contrôlées en JavaScript, notamment pour respecter la zone géographique demandée. Chaque destination retenue est transmise au sous-workflow de recherche.

### Recherche dynamique des offres

Le sous-workflow comporte deux branches :

| Branche | Fonctionnement |
|---|---|
| Transport | Contrôle des aéroports et de leur localisation, recherche Google Flights aller-retour, extraction des prix et des options de réservation disponibles. |
| Hébergement | Recherche Google Hotels, extraction et sélection des offres selon le budget et les informations disponibles. |

Les codes IATA sont contrôlés à partir d'une référence issue d'OurAirports et d'une localisation via Nominatim/OpenStreetMap. Pour les vols, la recherche du retour dépend du jeton de l'offre aller ; les options de réservation dépendent d'un jeton fourni par la réponse.

### Vérification budgétaire

Les résultats des deux branches sont réunis. Les coûts de transport et d'hébergement issus des API sont distingués des dépenses estimées en JavaScript : repas, transports locaux, activités et marge de sécurité.

Un budget dont un coût essentiel est indisponible reste incomplet. Les tarifs ferroviaires ne sont pas inventés. Les résultats sont agrégés puis renvoyés à Streamlit au format JSON.

## Démonstration

### Interface de recherche

![Formulaire de recherche TravelPilot](screenshots/formulaire.png)

### Résultat : vol et budget estimé

![Destination, vol aller-retour et budget estimé](screenshots/resultat-vol-budget.png)

Exemple d'une recherche réelle pour une personne, avec un budget de 600 €.

<details>
<summary><b>Voir les hébergements et le détail d'un itinéraire</b></summary>

### Hébergements

![Offres d'hébergement](screenshots/hebergements.png)

### Exemple d'une escale longue

![Détail d'un itinéraire avec escale longue](screenshots/escale.png)

</details>

Les tarifs et disponibilités correspondent à un test ponctuel et doivent être confirmés auprès des vendeurs avant toute réservation.

## Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python / Streamlit | Interface et communication avec le webhook |
| n8n | Orchestration des workflows |
| Ollama / Qwen 3.5 35B | Génération des recommandations |
| JavaScript | Validation, filtrage, traitement des offres et calcul budgétaire |
| SerpApi | Recherche Google Flights et Google Hotels |
| OurAirports | Référence des aéroports |
| Nominatim / OpenStreetMap | Localisation des destinations |
| RunPod | Exécution du modèle sur GPU |

## Installation et configuration

### 1. Cloner le dépôt

```bash
git clone https://github.com/Youdas-bedh/travelpilot.git
cd travelpilot
pip install -r requirements.txt
```

### 2. Préparer le modèle

Disposer d'une installation fonctionnelle de n8n et d'Ollama, ainsi que des ressources nécessaires à l'exécution du modèle.

```bash
ollama pull qwen3.5:35b
```

### 3. Importer les workflows n8n

Importer les deux fichiers :

- [`travel_agent.json`](workflows/travel_agent.json)
- [`recherche_dynamique.json`](workflows/recherche_dynamique.json)

Associer le sous-workflow de recherche au nœud `Recherche par destination` du workflow principal.

### 4. Configurer les services

- Associer le credential Ollama à la chaîne LLM.
- Configurer Header Auth pour le webhook.
- Configurer Query Auth pour la clé SerpApi et l'associer aux requêtes Google Flights et Google Hotels.
- Copier `data/airports-index.json` dans un répertoire dont la lecture est autorisée par n8n, puis adapter le chemin du nœud `Lire aéroports`. La référence est construite à partir des [données publiques OurAirports](https://ourairports.com/data/).
- Définir les variables d'environnement décrites dans [`.env.example`](.env.example). L'en-tête et sa valeur doivent correspondre au credential Header Auth. Ne pas publier les secrets.
- Publier le sous-workflow puis le workflow principal.

### 5. Lancer Streamlit

```bash
streamlit run travelpilot_app.py --server.address 127.0.0.1 --server.port 8502
```

L'interface est accessible localement sur le port 8502 ou via un tunnel SSH en cas de déploiement distant.

Les recherches SerpApi consomment le quota du compte, potentiellement plusieurs requêtes par destination.

## Tests réalisés

| Scénario | Résultat observé |
|---|---|
| Recherche depuis Streamlit | Testée de bout en bout |
| Recommandation de destinations européennes | Cinq destinations obtenues lors d'un test |
| Recherche aérienne et hôtelière | Vols aller-retour et hôtels obtenus pour trois destinations lors d'un test limité |
| Calcul du budget | Comparaison avec le budget demandé sur les résultats disponibles |

Pour Athènes, un test a retourné un transport à 158 €, un hébergement à 72 € et un total estimé de 520 € pour un budget de 600 €. Le vol retour arrivait cependant le lendemain de la date demandée : les frais supplémentaires éventuels n'étaient pas nécessairement couverts par cette estimation. Les deux autres destinations dépassaient le budget estimé.

## Limites

- Les prix sont des offres ponctuelles et non des tarifs garantis.
- Les dépenses sur place restent des estimations.
- Les tarifs ferroviaires ne sont pas disponibles.
- Les liens de réservation ne sont affichés que lorsqu'un lien utilisable est fourni. Aucun n'était disponible dans l'offre inspectée lors du test décrit.
- Les prix pour plusieurs voyageurs et l'occupation des hôtels restent à confirmer lorsque les informations nécessaires manquent.
- La recherche aérienne dépend de l'identification des aéroports et le filtrage géographique des graphies reconnues.

## Organisation du dépôt

```text
travelpilot/
├── README.md
├── travelpilot_app.py
├── country_names_fr.json
├── requirements.txt
├── .env.example
├── .gitignore
├── .streamlit/
├── data/
│   └── airports-index.json
├── workflows/
│   ├── travel_agent.json
│   └── recherche_dynamique.json
├── examples/
│   ├── request.json
│   └── response-extrait.json
└── screenshots/
```

## Auteur

**Youdas Bedhouche**

Projet personnel consacré à l'orchestration de LLM, à la recommandation de voyages et à l'intégration d'API.

[Profil GitHub](https://github.com/Youdas-bedh)
