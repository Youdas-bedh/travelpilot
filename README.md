# TravelPilot

Application Streamlit de recommandations de voyage, orchestree par n8n et Qwen via Ollama.

## Etat du projet

La recommandation et la recherche Google Hotels ont ete testees. Les offres de vols et la verification complete du budget restent a implementer. Les prix et disponibilites sont a confirmer.

## Installation

Installer les dependances de requirements.txt, importer les deux workflows, reconfigurer leurs credentials et identifier le sous-workflow dans le noeud correspondant. Definir les variables de .env.example sans enregistrer leurs valeurs dans Git.

Lancer Streamlit sur une interface privee : `streamlit run travelpilot_app.py --server.address 127.0.0.1 --server.port 8502`. Le webhook n8n doit etre publie et protege par Header Auth.

Aucun test reel complet de bout en bout n est revendique.
