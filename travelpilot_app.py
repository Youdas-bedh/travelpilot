"""TravelPilot MVP — Streamlit UI connected to an n8n travel-planning webhook.

Run behind an SSH tunnel. Do not expose this unauthenticated app publicly.
"""
from datetime import date, timedelta
import os

import requests
import streamlit as st

st.set_page_config(page_title="TravelPilot | Conseiller IA voyage", page_icon="✈️", layout="wide")

DEFAULT_WEBHOOK = "http://127.0.0.1:5678/webhook/travelpilot"
WEBHOOK_URL = os.environ.get("TRAVELPILOT_WEBHOOK_URL", DEFAULT_WEBHOOK)
HEADER_NAME = os.environ.get("TRAVELPILOT_HEADER_NAME", "")
HEADER_VALUE = os.environ.get("TRAVELPILOT_HEADER_VALUE", "")

st.title("✈️ TravelPilot")
st.caption("Planificateur de voyage avec n8n, Ollama et Qwen 3.5")
st.info(
    "Les destinations sont proposées par l'IA. Les offres d'hôtels, lorsqu'elles sont disponibles, "
    "proviennent des recherches disponibles ; prix, occupation et frais restent à confirmer avant réservation."
)

with st.form("travel_request"):
    left, right = st.columns(2)
    with left:
        departure = st.text_input("Ville de départ", value="Paris", max_chars=100)
        budget = st.number_input("Budget total (€), transport et séjour inclus", min_value=50, max_value=100000, value=600, step=50)
        travelers = st.number_input("Nombre de voyageurs", min_value=1, max_value=12, value=1, step=1)
    with right:
        start = st.date_input("Date de départ", value=date.today() + timedelta(days=30), format="DD/MM/YYYY")
        end = st.date_input("Date de retour", value=date.today() + timedelta(days=35), format="DD/MM/YYYY")
        style = st.selectbox("Style de voyage", [
            "Culture et découverte", "Plage et détente", "Nature et randonnée",
            "Gastronomie", "Voyage petit budget", "Surprends-moi",
        ])
        zone = st.selectbox("Zone de voyage", ["National", "Europe", "International", "Sans préférence"])
    send = st.form_submit_button("🔎 Trouver des destinations", type="primary", use_container_width=True)

if send:
    if not departure.strip():
        st.error("Indique une ville de départ.")
        st.stop()
    if start < date.today():
        st.error("La date de départ doit être dans le futur.")
        st.stop()
    if end <= start:
        st.error("La date de retour doit être postérieure à la date de départ.")
        st.stop()

    payload = {
        "departure_city": departure.strip(),
        "budget_eur": int(budget),
        "travellers": int(travelers),
        "date_depart": start.isoformat(),
        "date_retour": end.isoformat(),
        "style": style,
        "zone_voyage": zone,
    }
    headers = {"Content-Type": "application/json"}
    if HEADER_NAME and HEADER_VALUE:
        headers[HEADER_NAME] = HEADER_VALUE

    with st.spinner("Qwen étudie les destinations possibles…"):
        try:
            response = requests.post(WEBHOOK_URL, json=payload, headers=headers, timeout=240)
        except requests.Timeout:
            st.error("Le webhook n8n ne répond pas dans le délai imparti.")
            st.stop()
        except requests.RequestException:
            st.error("Impossible de joindre le webhook n8n. Vérifiez le service et son URL.")
            st.stop()
        if not response.ok:
            st.error(f"Le webhook n8n a répondu HTTP {response.status_code}. Vérifiez son activation et son authentification.")
            st.stop()
        try:
            result = response.json()
        except ValueError:
            st.error(f"Le webhook n8n a répondu HTTP {response.status_code} avec un corps vide ou un JSON invalide.")
            st.stop()

    if not isinstance(result, dict) or not result.get("success"):
        st.error("Le workflow a renvoyé une erreur.")
        st.json(result)
        st.stop()

    destinations = result.get("destinations", [])
    if not isinstance(destinations, list) or not destinations:
        st.warning("Aucune destination proposée.")
        st.stop()

    st.success(f"{len(destinations)} destinations proposées pour {int((end - start).days)} nuits et {budget:,.0f} € de budget total.")
    order = {"compatible_estime": 0, "verification_incomplete": 1, "hors_budget_estime": 2}
    destinations = sorted((x for x in destinations if isinstance(x, dict)), key=lambda x: order.get((x.get("voyage") or {}).get("statut_budget"), 1))
    for i, item in enumerate(destinations, start=1):
        city = str(item.get("city", "Destination inconnue"))
        country = str(item.get("country", ""))
        voyage = item.get("voyage") or {}
        status = voyage.get("statut_budget", "verification_incomplete")
        messages = {"compatible_estime": "Compatible avec le budget estimé", "hors_budget_estime": "Dépasse le budget estimé", "verification_incomplete": "Budget impossible à vérifier avec les données disponibles"}
        with st.container(border=True):
            st.subheader(f"{i}. {city}, {country}")
            st.write("Saison :", item.get("season", "Non renseignée"))
            st.markdown("**Transport et budget**")
            mode = item.get("transport_mode")
            st.write("Mode :", {"train": "Train", "flight": "Avion"}.get(mode, "Non renseigné"))
            if mode == "train" and voyage.get("prix_transport_eur") is None:
                st.info("Tarif ferroviaire indisponible : le trajet en train n’est pas chiffré.")
            elif mode == "flight" and voyage.get("prix_transport_eur") is None:
                st.info("Aucun tarif aérien aller-retour vérifié disponible.")
            flights = voyage.get("flights") or {}
            if flights:
                for label, key in [("Aller", "aller"), ("Retour", "retour")]:
                    legs = flights.get(key) or []
                    if legs:
                        duration = flights.get(f"{key}_duration")
                        st.write(f"{label} — {max(0, len(legs) - 1)} escale(s)" + (f" — {duration} min" if duration else ""))
                        for leg in legs:
                            depart = leg.get("departure") or {}
                            arrivee = leg.get("arrival") or {}
                            st.write(f"{leg.get('airline') or 'Compagnie non précisée'} {leg.get('flight_number') or ''} : {depart.get('id', '')} {depart.get('time', '')} → {arrivee.get('id', '')} {arrivee.get('time', '')}")
                if flights.get("price_eur") is not None:
                    st.write(f"Vol aller-retour : {flights['price_eur']:.2f} € (tarif à confirmer)")
                for offer in flights.get("booking") or []:
                    if (offer.get("link") or "").startswith("https://"):
                        st.link_button("Voir le vol", offer["link"])
            st.write(messages.get(status, messages["verification_incomplete"]))
            total = voyage.get("cout_total_estime_eur")
            remaining = voyage.get("budget_restant_eur")
            if total is None or remaining is None:
                st.warning("Transport ou hébergement indisponible ou incomplet : aucune compatibilité budgétaire ne peut être confirmée.")
            else:
                st.write(f"Total estimé : {total:.2f} € — budget restant : {remaining:.2f} €")
            if voyage.get("prix_hebergement_eur") is not None:
                st.write(f"Hébergement retenu pour le budget : {voyage['prix_hebergement_eur']:.2f} €")
            estimates = voyage.get("depenses_estimees") or {}
            if estimates:
                st.caption("Hypothèses pour le séjour, non issues des API :")
                for label, key in [("Repas", "repas"), ("Transports locaux", "transports_locaux"), ("Activités", "activites"), ("Marge", "marge")]:
                    if estimates.get(key) is not None:
                        st.write(f"{label} : {estimates[key]} €")
            st.markdown("**Hôtels trouvés**")
            hotels = voyage.get("hotels") or []
            if not hotels:
                st.info("Aucune offre d’hôtel disponible.")
            for hotel in hotels:
                rating = hotel.get("rating")
                rating_text = f"{rating:.1f}/5" if isinstance(rating, (int, float)) else "non disponible"
                st.write(f"{hotel.get('name', 'Hôtel')} — note : {rating_text}")
                if hotel.get("total_eur") is not None:
                    st.write(f"Prix affiché pour le séjour : {hotel['total_eur']} € — occupation et frais à confirmer.")
                if (hotel.get("link") or "").startswith("https://"):
                    st.link_button("Voir l’offre", hotel["link"])

    st.caption(result.get("disclaimer", "Les prix doivent être vérifiés avant toute réservation."))
    with st.expander("Afficher la réponse JSON pour débogage"):
        st.json(result)

st.divider()
st.caption("Usage privé recommandé via un tunnel SSH. Ne pas exposer publiquement sans authentification.")
