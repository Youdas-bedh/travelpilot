"""Interface Streamlit de TravelPilot, connectée au webhook n8n protégé."""
from datetime import date, datetime, timedelta
from html import escape
import json
import os
from pathlib import Path

import requests
import streamlit as st

st.set_page_config(page_title="TravelPilot", page_icon="✈️", layout="wide")

WEBHOOK_URL = os.environ.get("TRAVELPILOT_WEBHOOK_URL", "http://127.0.0.1:5678/webhook/travelpilot")
HEADER_NAME = os.environ.get("TRAVELPILOT_HEADER_NAME", "")
HEADER_VALUE = os.environ.get("TRAVELPILOT_HEADER_VALUE", "")

with Path(__file__).with_name("country_names_fr.json").open(encoding="utf-8") as file:
    COUNTRY_NAMES = {key.casefold(): value for key, value in json.load(file).items()}


def country_in_french(name):
    name = str(name or "").strip()
    return COUNTRY_NAMES.get(name.casefold(), name)


def parse_flight_time(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def format_time(value):
    moment = parse_flight_time(value)
    return moment.strftime("%d/%m/%Y à %H h %M") if moment else "Horaire indisponible"


def format_duration(minutes):
    if not isinstance(minutes, (int, float)) or isinstance(minutes, bool) or minutes < 0:
        return "Durée indisponible"
    hours, minutes = divmod(int(minutes), 60)
    return f"{hours} h {minutes:02d}" if hours else f"{minutes} min"


def final_arrival_date(voyage):
    flights = voyage.get("flights") or {}
    legs = flights.get("retour") or []
    if not legs:
        return None
    arrival = parse_flight_time((legs[-1].get("arrival") or {}).get("time"))
    return arrival.date() if arrival else None


def return_mismatch(voyage, requested_date):
    actual = final_arrival_date(voyage)
    return actual is not None and actual != requested_date


def return_needs_check(voyage, requested_date):
    legs = (voyage.get("flights") or {}).get("retour") or []
    return bool(legs) and (final_arrival_date(voyage) is None or return_mismatch(voyage, requested_date))

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
.stApp {background:#f7f6f2;color:#182a36;font-family:'DM Sans',sans-serif;}
.stApp [data-testid="stHeader"] {background:transparent;}
.stApp [data-testid="stMainBlockContainer"] {max-width:1180px;padding-top:2rem;padding-bottom:4rem;}
.stApp h1,.stApp h2,.stApp h3 {color:#182a36;}
.stApp p,.stApp label,.stApp [data-testid="stMarkdownContainer"] {color:#344750;}
.hero {background:linear-gradient(112deg,#183d45 0%,#285d60 63%,#458479 100%);border-radius:24px;padding:42px 46px;color:white;position:relative;overflow:hidden;}
.hero:after {content:'✦';position:absolute;right:55px;top:-35px;color:rgba(255,255,255,.09);font-size:220px;line-height:1;}
.hero .eyebrow {color:#c8e3d7;letter-spacing:.18em;font-size:.72rem;font-weight:700;text-transform:uppercase;}
.hero h1 {font-family:'Playfair Display',serif;color:#fff;font-size:clamp(2.4rem,5vw,4rem);line-height:1.04;margin:16px 0 12px;}
.hero p {color:#e2eee8;font-size:1.03rem;max-width:590px;margin:0;line-height:1.6;}
.section-kicker {font-size:.72rem;letter-spacing:.15em;text-transform:uppercase;color:#b0714f;font-weight:700;margin:28px 0 4px;}
.section-title {font-family:'Playfair Display',serif;color:#182a36;font-size:1.75rem;line-height:1.25;margin:0 0 8px;}
.section-copy {color:#687a7f;font-size:.92rem;margin:0 0 18px;}
.stApp [data-testid="stForm"] {background:#fff;border:1px solid #e3e9e4;border-radius:20px;padding:24px 26px;box-shadow:0 8px 26px rgba(27,53,51,.035);}
.stApp [data-testid="stVerticalBlockBorderWrapper"] > div {background:#fff;border:1px solid #e3e9e4;border-radius:20px;padding:22px;box-shadow:0 8px 26px rgba(31,59,54,.035);}
.stApp input,.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],.stApp [data-baseweb="select"] > div {background:#f8f9f6!important;color:#223a40!important;border-color:#dde5de!important;border-radius:10px!important;}
.stApp input::placeholder {color:#849390;}
.stApp [data-testid="stDateInput"] button,.stApp [data-testid="stNumberInput"] button {color:#315f5b;}


.stApp [data-testid="stFormSubmitButton"] button {
    background: #285d60 !important;
    border: 1px solid #285d60 !important;
    border-radius: 10px;
    color: #ffffff !important;
    min-height: 60px;
}

.stApp [data-testid="stFormSubmitButton"] button p {
    color: #ffffff !important;
    font-size: 22px !important;
    font-weight: 700 !important;
}

.stApp [data-testid="stFormSubmitButton"] button:hover {
    background: #1d484b !important;
    border-color: #1d484b !important;
}
.stApp [data-testid="stSpinner"] {background:#edf5f1;border:1px solid #d5e6db;border-radius:10px;color:#285d60;padding:12px 15px;}
.stApp [data-testid="stSpinner"] p {color:#285d60!important;font-weight:600;}
.stApp [data-testid="stSpinner"] svg {color:#285d60;}
.stApp [data-testid="stBaseButton-secondary"],.stApp [data-testid="stLinkButton"] a {border-radius:9px;}
.stApp [data-testid="stExpander"] {border-color:#e4e9e3;border-radius:12px;}
.stApp [data-testid="stCaptionContainer"] p {color:#71827e;}
.destination-head {display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin:0 0 12px;}
.destination-index {font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;color:#ad7357;font-weight:700;}
.destination-name {font-family:'Playfair Display',serif;font-size:1.8rem;line-height:1.15;color:#18323a;margin:5px 0;}
.destination-meta {color:#72807e;font-size:.86rem;}
.status {display:inline-block;border-radius:999px;padding:6px 11px;font-size:.74rem;font-weight:700;white-space:nowrap;}
.status-good {background:#e5f4eb;color:#28745a;}.status-over {background:#fbece7;color:#a94e37;}.status-unknown {background:#f4f2e9;color:#83733b;}
.budget-grid {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:16px 0;}
.budget-tile {background:#f7f9f6;border:1px solid #edf1eb;border-radius:12px;padding:13px 15px;}
.budget-label {font-size:.72rem;color:#71817d;margin-bottom:5px;}.budget-value {font-size:1.23rem;font-weight:700;color:#19363a;}
.budget-bar {display:flex;height:9px;border-radius:99px;overflow:hidden;background:#e8ede8;margin:14px 0 8px;}
.budget-bar span {height:100%;}.budget-legend {display:flex;gap:15px;flex-wrap:wrap;font-size:.73rem;color:#6b7b77;margin:4px 0 14px;}
.dot {display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px;}
.budget-footnote {font-size:.77rem;color:#7a8883;margin:0 0 12px;}
@media (max-width:650px){.hero{padding:30px 24px}.hero:after{right:12px;top:10px;font-size:130px}.budget-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.destination-head{flex-direction:column}}
</style>
""", unsafe_allow_html=True)


def euro(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{value:,.0f}".replace(",", " ") + " €"
    return "Indisponible"


def budget_card(voyage, budget):
    transport = voyage.get("prix_transport_eur")
    hotel = voyage.get("prix_hebergement_eur")
    total = voyage.get("cout_total_estime_eur")
    remaining = voyage.get("budget_restant_eur")
    items = [("Transport", transport), ("Hébergement", hotel), ("Budget estimé", total), ("Reste estimé", remaining)]
    tiles = "".join(f'<div class="budget-tile"><div class="budget-label">{escape(label)}</div><div class="budget-value">{escape(euro(value))}</div></div>' for label, value in items)
    chart = ""
    if all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in (transport, hotel, total, remaining)):
        other = max(0, total - transport - hotel)
        parts = [("Transport", transport, "#518fb3"), ("Hébergement", hotel, "#a791c8"), ("Autres dépenses estimées", other, "#d8a654"), ("Budget restant", max(0, remaining), "#68aa8c")]
        scale = max(float(budget), sum(value for _, value, _ in parts), 1)
        bars = "".join(f'<span style="width:{max(0,value)/scale*100:.3f}%;background:{color}"></span>' for _, value, color in parts)
        legend = "".join(f'<span><i class="dot" style="background:{color}"></i>{escape(label)} · {escape(euro(value))}</span>' for label, value, color in parts)
        chart = f'<div class="budget-bar">{bars}</div><div class="budget-legend">{legend}</div>'
    st.markdown(f'<div class="budget-grid">{tiles}</div>{chart}<div class="budget-footnote">Offres à confirmer · Dépenses sur place estimées</div>', unsafe_allow_html=True)


def display_flights(voyage, requested_return):
    flights = voyage.get("flights") or {}
    if not flights:
        return
    st.markdown("**Vols aller-retour**")
    if flights.get("price_eur") is not None:
        if flights.get("price_status") == "unverified":
            st.write(f"Tarif affiché pour cette recherche : {euro(flights['price_eur'])} — montant total pour les voyageurs à confirmer.")
        else:
            st.write(f"Tarif aller-retour : {euro(flights['price_eur'])} — prix à confirmer.")
    st.caption("Horaires locaux des aéroports.")
    for label, key in [("Aller", "aller"), ("Retour", "retour")]:
        legs = flights.get(key) or []
        if not legs:
            continue
        duration = format_duration(flights.get(f"{key}_duration"))
        first_departure = parse_flight_time((legs[0].get("departure") or {}).get("time"))
        final_arrival = parse_flight_time((legs[-1].get("arrival") or {}).get("time"))
        stops = len(legs) - 1
        st.markdown(f"**{label}** · {stops} escale{'s' if stops != 1 else ''} · {duration}")
        if first_departure and final_arrival:
            days = (final_arrival.date() - first_departure.date()).days
            if days == 1:
                st.info("Arrivée le lendemain du départ de ce trajet.")
            elif days > 1:
                st.info(f"Arrivée {days} jours après le départ de ce trajet.")
        for index, leg in enumerate(legs):
            departure = leg.get("departure") or {}
            arrival = leg.get("arrival") or {}
            takeoff = parse_flight_time(departure.get("time"))
            landing = parse_flight_time(arrival.get("time"))
            airline = leg.get("airline") or "Compagnie non précisée"
            flight_number = leg.get("flight_number") or ""
            st.write(f"{airline} {flight_number} · {format_duration(leg.get('duration'))}")
            st.write(f"{departure.get('id') or 'Départ'} · {format_time(departure.get('time'))}  →  {arrival.get('id') or 'Arrivée'} · {format_time(arrival.get('time'))}")
            if takeoff and landing and landing.date() > takeoff.date():
                delta = (landing.date() - takeoff.date()).days
                st.info("Arrivée le lendemain du départ." if delta == 1 else f"Arrivée {delta} jours après le départ.")
            if index < len(legs) - 1:
                next_departure = legs[index + 1].get("departure") or {}
                next_time = parse_flight_time(next_departure.get("time"))
                same_airport = arrival.get("id") and arrival.get("id") == next_departure.get("id")
                if same_airport and landing and next_time:
                    try:
                        wait = (next_time - landing).total_seconds() / 60
                    except TypeError:
                        wait = -1
                    if wait >= 0:
                        text = f"Escale à {arrival['id']} : {format_duration(wait)}"
                        if wait >= 240:
                            st.warning(f"Escale longue — {text}.")
                        else:
                            st.caption(text)
                elif arrival.get("id") and next_departure.get("id") and not same_airport:
                    st.warning("Changement d’aéroport pendant la correspondance : transfert à vérifier.")
    actual = final_arrival_date(voyage)
    if actual and actual != requested_return:
        st.warning(f"Date de retour demandée : {requested_return:%d/%m/%Y}. Arrivée réelle : {actual:%d/%m/%Y}. Vérifiez les éventuels frais supplémentaires avant de réserver.")
    elif actual:
        st.caption(f"Arrivée du retour le {actual:%d/%m/%Y}, conforme à la date demandée.")
    elif flights.get("retour"):
        st.warning("La date réelle d’arrivée du retour est indisponible : la correspondance avec votre date demandée ne peut pas être vérifiée.")
    for offer in flights.get("booking") or []:
        link = offer.get("link") or ""
        if link.startswith("https://"):
            st.link_button("Voir l’offre de vol", link)


st.markdown('''<div class="hero"><div class="eyebrow">TravelPilot · Votre prochain voyage</div><h1>Le voyage commence<br>par une idée.</h1><p>Parlez-nous de vos envies. Nous explorons des destinations et leurs offres pour vous aider à choisir en toute confiance.</p></div>''', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">01 / Préparez votre escapade</div><div class="section-title">Où vos envies vous mèneront-elles ?</div><div class="section-copy">Quelques détails suffisent pour commencer votre recherche.</div>', unsafe_allow_html=True)

with st.form("travel_request"):
    left, right = st.columns(2, gap="large")
    with left:
        departure = st.text_input("Ville de départ", value="Paris", max_chars=100, placeholder="Ex. Paris")
        budget = st.number_input("Budget total pour tous les voyageurs (€)", min_value=50, max_value=100000, value=600, step=50)
        travelers = st.number_input("Nombre de voyageurs", min_value=1, max_value=12, value=1, step=1)
    with right:
        start = st.date_input("Date de départ", value=date.today() + timedelta(days=30), format="DD/MM/YYYY")
        end = st.date_input("Date de retour", value=date.today() + timedelta(days=35), format="DD/MM/YYYY")
        style = st.selectbox("Style de voyage", ["Culture et découverte", "Plage et détente", "Nature et randonnée", "Gastronomie", "Voyage petit budget", "Surprends-moi"])
        zone = st.selectbox("Zone de voyage", ["National", "Europe", "International", "Sans préférence"])
    send = st.form_submit_button("Trouver des destinations  →", type="primary", use_container_width=True)

if send:
    if not departure.strip():
        st.error("Indiquez une ville de départ.")
        st.stop()
    if start <= date.today() or end <= start:
        st.error("Choisissez un départ futur et un retour après le départ.")
        st.stop()
    payload = {"departure_city": departure.strip(), "budget_eur": int(budget), "travellers": int(travelers), "date_depart": start.isoformat(), "date_retour": end.isoformat(), "style": style, "zone_voyage": zone}
    headers = {"Content-Type": "application/json"}
    if HEADER_NAME and HEADER_VALUE:
        headers[HEADER_NAME] = HEADER_VALUE
    with st.spinner("Nous recherchons des destinations et des offres…"):
        try:
            response = requests.post(WEBHOOK_URL, json=payload, headers=headers, timeout=240)
        except requests.Timeout:
            st.error("La recherche prend trop de temps. Réessayez dans quelques instants.")
            st.stop()
        except requests.RequestException:
            st.error("Impossible de joindre le service de recherche. Vérifiez le webhook n8n.")
            st.stop()
        if not response.ok:
            st.error(f"Le service a répondu HTTP {response.status_code}. Vérifiez le webhook n8n et son authentification.")
            st.stop()
        try:
            result = response.json()
        except ValueError:
            st.error(f"Le service a répondu HTTP {response.status_code} avec un contenu vide ou invalide.")
            st.stop()
    if not isinstance(result, dict) or not result.get("success"):
        st.error("La recherche n’a pas pu aboutir. Vérifiez vos paramètres et réessayez.")
        st.stop()
    destinations = result.get("destinations", [])
    if not isinstance(destinations, list) or not destinations:
        st.warning("Aucune destination disponible pour cette recherche.")
        st.stop()
    order = {"compatible_estime": 0, "verification_incomplete": 1, "hors_budget_estime": 2}
    destinations = sorted((x for x in destinations if isinstance(x, dict)), key=lambda x: (return_needs_check(x.get("voyage") or {}, end), order.get((x.get("voyage") or {}).get("statut_budget"), 1)))
    st.markdown(f'<div class="section-kicker">02 / Votre sélection</div><div class="section-title">Des idées pour votre prochain départ</div><div class="section-copy">{len(destinations)} destinations · {(end-start).days} nuits · budget de {escape(euro(budget))}</div>', unsafe_allow_html=True)
    for index, item in enumerate(destinations, 1):
        voyage = item.get("voyage") or {}
        status = voyage.get("statut_budget", "verification_incomplete")
        labels = {"compatible_estime": ("Budget estimé compatible", "good"), "hors_budget_estime": ("Au-dessus du budget", "over"), "verification_incomplete": ("Budget incomplet", "unknown")}
        label, variant = labels.get(status, labels["verification_incomplete"])
        if return_needs_check(voyage, end):
            label, variant = "Retour à vérifier", "unknown"
        city, country = escape(str(item.get("city") or "Destination")), escape(country_in_french(item.get("country")))
        mode = {"train": "Train", "flight": "Avion"}.get(item.get("transport_mode"), "Transport à préciser")
        season = escape(str(item.get("season") or "Saison non renseignée"))
        with st.container(border=True):
            st.markdown(f'<div class="destination-head"><div><div class="destination-index">Destination {index:02d}</div><div class="destination-name">{city}, {country}</div><div class="destination-meta">{escape(mode)} · {season}</div></div><span class="status status-{variant}">{label}</span></div>', unsafe_allow_html=True)
            if item.get("transport_mode") == "train" and voyage.get("prix_transport_eur") is None:
                st.info("Le tarif ferroviaire n’est pas disponible pour cette destination.")
            elif item.get("transport_mode") == "flight" and voyage.get("prix_transport_eur") is None:
                if (voyage.get("flights") or {}).get("price_eur") is not None:
                    st.info("Un tarif aérien est disponible ci-dessous ; le montant total pour les voyageurs reste à confirmer.")
                else:
                    st.info("Aucun tarif aérien aller-retour vérifié n’est disponible pour le moment.")
            budget_card(voyage, budget)
            if status == "verification_incomplete":
                st.caption("Le transport ou l’hébergement manque : la compatibilité avec votre budget ne peut pas être confirmée.")
            if return_mismatch(voyage, end):
                st.caption("Budget calculé pour les dates demandées ; il ne tient pas nécessairement compte des frais liés à une arrivée plus tardive.")
            display_flights(voyage, end)
            hotels = voyage.get("hotels") or []
            if hotels:
                with st.expander(f"Hébergements disponibles · {len(hotels)} offres"):
                    for hotel in hotels:
                        rating = hotel.get("rating")
                        rating_text = f"{rating:.1f}/5" if isinstance(rating, (int, float)) else "Note indisponible"
                        left_hotel, right_hotel = st.columns([3, 1])
                        with left_hotel:
                            st.markdown(f"**{escape(str(hotel.get('name') or 'Hébergement'))}**")
                            st.caption(rating_text)
                        with right_hotel:
                            st.markdown(f"**{euro(hotel.get('total_eur'))}**")
                            st.caption("pour le séjour" if hotel.get("price_status") == "verified_total" else "séjour et occupation à confirmer")
                        link = hotel.get("link") or ""
                        if link.startswith("https://"):
                            st.link_button("Voir l’offre", link)
            else:
                st.caption("Aucune offre d’hébergement disponible.")
            estimates = voyage.get("depenses_estimees") or {}
            if estimates:
                with st.expander("Détail des dépenses estimées"):
                    for label, key in [("Repas", "repas"), ("Transports locaux", "transports_locaux"), ("Activités", "activites"), ("Marge de sécurité", "marge")]:
                        st.write(f"{label} : {euro(estimates.get(key))}")
    st.caption(result.get("disclaimer", "Prix et disponibilités à confirmer avant réservation."))

st.markdown('<div class="section-copy" style="margin-top:32px">TravelPilot · Les prix et disponibilités peuvent évoluer avant réservation.</div>', unsafe_allow_html=True)
