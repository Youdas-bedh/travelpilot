# TravelPilot

TravelPilot aide à explorer des destinations à partir d'une ville de départ, de dates, d'un budget global et de préférences. Une interface Streamlit transmet la demande à un workflow n8n protégé ; Qwen propose des destinations, puis n8n applique des contrôles géographiques et recherche des offres.

## Fonctionnement

Le modèle `qwen3.5:35b`, appelé avec une Basic LLM Chain et Ollama, propose des destinations sans connaître les prix en temps réel. Un traitement JavaScript filtre ensuite les résultats par zone, puis transmet chaque destination au sous-workflow de recherche. Celui-ci interroge Google Hotels par SerpApi et, lorsque les aéroports sont vérifiés, peut interroger Google Flights.

Les dépenses de repas, transports locaux, activités et marge sont des hypothèses calculées en JavaScript. Le budget n'est considéré comme vérifiable que si les coûts essentiels de transport et d'hébergement sont disponibles. Les tarifs ferroviaires ne sont pas fournis : une destination en train reste sans coût de transport chiffré.

```mermaid
flowchart LR
    UI[Streamlit] --> Hook[Webhook authentifié]
    Hook --> Qwen[Basic LLM Chain · Qwen / Ollama]
    Qwen --> Filtre[Filtrage géographique]
    Filtre --> Recherche[Sous-workflow par destination]
    Recherche --> Budget[Offres et budget]
    Budget --> UI
```

```mermaid
flowchart LR
    Input[Destination] --> Aeroports[Référence aéroports et localisation]
    Aeroports --> Aller[Google Flights · aller]
    Aller --> Retour[Google Flights · retour]
    Retour --> Booking[Options de réservation si disponibles]
    Booking --> Fusion[Fusion des offres]
    Input --> Hotels[Google Hotels]
    Hotels --> Selection[Sélection des hébergements]
    Selection --> Fusion
    Fusion --> Verification[Calcul et statut budgétaire]
```

L'appel de retour dépend du jeton de l'offre aller ; l'appel de réservation dépend d'un jeton fourni par la réponse. Les vols et les hôtels indisponibles restent explicitement signalés.

## Captures d’écran

Les captures présentent une recherche réelle pour une personne. Les prix et disponibilités correspondent à ce test ponctuel et doivent être confirmés avant réservation.

**Recherche**

![Formulaire de recherche TravelPilot](screenshots/formulaire.png)

**Résultat : vol et budget estimé**

![Destination, vol aller-retour et budget estimé](screenshots/resultat-vol-budget.png)

**Hébergements**

![Offres d’hébergement pour la destination](screenshots/hebergements.png)

**Exemple d’une escale longue**

![Détail d’un itinéraire avec escale longue](screenshots/escale.png)

### Workflows n8n

**Workflow principal**

![Workflow principal TravelPilot dans n8n](screenshots/workflow-principal.png)

**Sous-workflow de recherche : vue d’ensemble**

![Sous-workflow de recherche des vols et hébergements](screenshots/recherche-vue-ensemble.png)

**Détail de la recherche des vols**

![Vérification des aéroports et recherche des vols](screenshots/recherche-vols.png)

**Recherche des hébergements**

![Nœuds de recherche et de sélection des hébergements](screenshots/recherche-hebergements.png)

**Fusion et vérification du budget**

![Nœuds de fusion des offres et de vérification du budget](screenshots/recherche-budget.png)

## Installation

1. Installer Python, n8n et Ollama, puis disposer du modèle `qwen3.5:35b`.
2. Installer les dépendances : `pip install -r requirements.txt`.
3. Importer les deux fichiers de `workflows/` dans n8n. Associer le sous-workflow de recherche dans le nœud `Recherche par destination` du workflow principal.
4. Configurer dans n8n les credentials Ollama, Header Auth pour le webhook et Query Auth pour la clé SerpApi. Associer le même credential SerpApi aux requêtes Google Hotels et Google Flights.
5. Copier `data/airports-index.json` dans le répertoire autorisé par n8n pour la lecture de fichiers et adapter le chemin du nœud `Lire aéroports`. La référence est construite à partir des [données publiques OurAirports](https://ourairports.com/data/). La localisation utilise Nominatim/OpenStreetMap.
6. Renseigner les variables décrites dans `.env.example`, sans publier de fichier `.env`. Le nom et la valeur de l'en-tête doivent correspondre au credential Header Auth.
7. Publier le sous-workflow puis le workflow principal. Lancer l'interface en accès privé :

```bash
streamlit run travelpilot_app.py --server.address 127.0.0.1 --server.port 8502
```

L'accès peut être assuré par un tunnel SSH. Les recherches SerpApi consomment le quota du compte, potentiellement plusieurs recherches par destination.

## Tests et limites

Un premier test réel depuis Streamlit a retourné cinq destinations européennes et des offres d'hébergement. Un second test limité à trois destinations a obtenu trois vols aller-retour et leurs hôtels : pour Athènes, le transport était affiché à 158 €, l'hôtel à 72 € et le total estimé à 520 € pour un budget de 600 €. Le retour arrivait toutefois le lendemain de la date demandée : le budget ne couvre pas nécessairement les frais supplémentaires. Les deux autres destinations dépassaient le budget estimé. Ces valeurs sont des résultats ponctuels, pas des tarifs actuels. Les liens de réservation n'étaient pas fournis dans l'offre inspectée. Les prix et disponibilités doivent être confirmés auprès du vendeur.

La recherche aérienne exige des codes IATA d'aéroports identifiés et une correspondance géographique contrôlée. Les prix de groupe et l'occupation des hôtels ne sont pas considérés comme vérifiés lorsque les informations nécessaires manquent. Les liens de réservation ne sont affichés que lorsqu'un lien utilisable est disponible. La couverture des pays du filtre géographique est volontairement limitée aux graphies reconnues.

## Organisation

- `travelpilot_app.py` : interface Streamlit.
- `country_names_fr.json` : traduction des noms de pays pour l’affichage.
- `workflows/` : exports n8n sans credentials, à réassocier après import.
- `data/airports-index.json` : référence aéroportuaire nécessaire au contrôle des codes.
- `.env.example` et `requirements.txt` : configuration et dépendances.

## Auteur

**Youdas Bedhouche**

Projet personnel consacré à la recommandation de voyages, à l'orchestration de LLM et à l'intégration d'API.

[Profil GitHub](https://github.com/Youdas-bedh)
