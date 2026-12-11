from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import yfinance as yf
from bs4 import BeautifulSoup


st.set_page_config(
    layout="centered",
    page_title="Fondi Pensione",
    page_icon="📊",
)

# =====================================================
# COSTANTI
# =====================================================

COLORI = {
    "SecondaPensione": "#1D4ED8",
    "CorePension": "#0284C7",
    "Allianz": "#BE123C",
    "Cometa Crescita": "#B45309",
}
MEDAGLIE = ["🥇", "🥈", "🥉"]
PERIODI = ["YTD", "1 Anno", "3 Anni", "5 Anni", "Dal Lancio", "Personalizzato"]
ETICHETTE_PERIODO = {
    "YTD": "da inizio anno",
    "1 Anno": "ultimo anno",
    "3 Anni": "ultimi 3 anni",
    "5 Anni": "ultimi 5 anni",
    "Dal Lancio": "dal lancio",
    "Personalizzato": "personalizzato",
}
DATA_MINIMA = date(2000, 1, 1)

URL_SECONDAPENSIONE = "https://www.secondapensione.it/product-services/fdr/share/v3/isin/QS0000003561"
URL_COREPENSION = "https://www.corepension.it/product-services/fdr/share/v3/isin/QS0000061309"
URL_COMETA = "https://www.cometafondo.it/andamenti/crescita/"
TICKER_ALLIANZ = "0P0000CWZR.F"


# =====================================================
# STILE (tema chiaro fisso, contrasto alto)
# =====================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'Inter', sans-serif;
    color: #0F172A;
}

#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }

.stApp { background: #F1F5F9; }

.block-container {
    padding: 1rem 0.9rem 2.5rem 0.9rem;
    max-width: 760px;
}

/* Testi di Streamlit sempre scuri e leggibili */
.stApp p, .stApp li, .stApp span, .stApp label, .stApp h1,
.stApp h2, .stApp h3, .stApp h4 {
    color: #0F172A;
}

/* ---------- HERO ---------- */
.hero {
    background: #1E3A8A;
    border-radius: 16px;
    padding: 20px 18px;
    margin-bottom: 1rem;
}
.hero h1 {
    color: #FFFFFF !important;
    margin: 0;
    font-size: 1.45rem;
    font-weight: 800;
    line-height: 1.2;
}
.hero p {
    color: #FFFFFF !important;
    margin: 0.4rem 0 0 0;
    font-size: 0.95rem;
}

/* ---------- PANNELLO CONTROLLI ---------- */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF;
    border-radius: 14px !important;
    border: 1px solid #CBD5E1 !important;
}
.etichetta-controllo {
    color: #1E293B !important;
    font-weight: 700;
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin: 0 0 0.4rem 0;
}

/* Pillole: non selezionate ben visibili, selezionate piene e scure */
div[data-testid="stPills"] button {
    font-weight: 600;
    min-height: 40px;
    padding: 6px 14px;
    border-radius: 999px !important;
    border: 1.5px solid #94A3B8 !important;
    background: #FFFFFF !important;
    color: #1E293B !important;
}
div[data-testid="stPills"] button[aria-checked="true"],
div[data-testid="stPills"] button[aria-selected="true"] {
    background: #1E40AF !important;
    color: #FFFFFF !important;
    border-color: #1E40AF !important;
}

/* ---------- TITOLI ---------- */
.sezione { margin: 1.2rem 0 0.6rem 0; }
.sezione h2 {
    font-size: 1.15rem;
    font-weight: 800;
    color: #0F172A !important;
    margin: 0;
}
.sezione span {
    font-size: 0.85rem;
    color: #334155;
}

/* ---------- CARD FONDO ---------- */
.card-fondo {
    background: #FFFFFF;
    border-radius: 14px;
    padding: 14px 16px;
    margin-bottom: 0.7rem;
    border: 1px solid #CBD5E1;
    border-left: 6px solid var(--c);
}
.card-fondo .riga-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
}
.card-fondo .nome {
    font-size: 1rem;
    font-weight: 700;
    color: #0F172A;
}
.card-fondo .medaglia { font-size: 1.2rem; }
.card-fondo .rendimento {
    font-size: 1.8rem;
    font-weight: 800;
    margin-top: 2px;
}
.card-fondo .rendimento.pos { color: #047857; }
.card-fondo .rendimento.neg { color: #BE123C; }
.card-fondo .dettagli {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 6px;
    margin-top: 10px;
    padding-top: 10px;
    border-top: 1px solid #CBD5E1;
}
.card-fondo .dettagli .etichetta {
    font-size: 0.68rem;
    color: #334155;
    text-transform: uppercase;
    font-weight: 700;
}
.card-fondo .dettagli .numero {
    font-size: 0.95rem;
    font-weight: 700;
    color: #0F172A;
}

/* ---------- EFFICIENZA ---------- */
.efficienza {
    background: #FEF3C7;
    border: 1px solid #D97706;
    border-radius: 12px;
    padding: 12px 14px;
    margin: 0.4rem 0 0.8rem 0;
    font-size: 0.95rem;
    color: #0F172A;
}

/* ---------- NOTE ---------- */
.nota {
    font-size: 0.85rem;
    color: #78350F;
    background: #FEF3C7;
    border: 1px solid #D97706;
    border-radius: 12px;
    padding: 8px 12px;
    margin: 0.5rem 0;
}

/* ---------- TAB ---------- */
button[data-baseweb="tab"] {
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    color: #334155 !important;
}
button[data-baseweb="tab"][aria-selected="true"] { color: #1E40AF !important; }
div[data-baseweb="tab-highlight"] {
    background: #1E40AF !important;
    height: 3px !important;
}

/* ---------- FOOTER ---------- */
.footer {
    color: #475569;
    font-size: 0.78rem;
    margin-top: 1.8rem;
    text-align: center;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# HERO
# =====================================================

st.markdown(
    '<div class="hero">'
    '<h1>📊 Fondi Pensione</h1>'
    '<p>Confronta rendimento e rischio dei fondi a comparto Crescita.</p>'
    '</div>',
    unsafe_allow_html=True,
)


# =====================================================
# CONTROLLI (in cima, pensati per il tocco)
# =====================================================

with st.container(border=True):
    st.markdown('<p class="etichetta-controllo">📅 Periodo</p>', unsafe_allow_html=True)
    periodo = st.pills(
        "Periodo",
        PERIODI,
        default="YTD",
        selection_mode="single",
        label_visibility="collapsed",
    ) or "YTD"

    data_inizio_custom = None
    data_fine_custom = None

    if periodo == "Personalizzato":
        oggi = date.today()
        c1, c2 = st.columns(2)
        with c1:
            data_inizio_custom = st.date_input(
                "Dal",
                value=oggi - timedelta(days=365),
                min_value=DATA_MINIMA,
                max_value=oggi,
                format="DD/MM/YYYY",
            )
        with c2:
            data_fine_custom = st.date_input(
                "Al",
                value=oggi,
                min_value=DATA_MINIMA,
                max_value=oggi,
                format="DD/MM/YYYY",
            )
        if data_inizio_custom >= data_fine_custom:
            st.error("La data iniziale deve essere precedente alla finale.")
            st.stop()

    st.markdown(
        '<p class="etichetta-controllo" style="margin-top:0.8rem">📂 Fondi</p>',
        unsafe_allow_html=True,
    )
    fondi_selezionati = st.pills(
        "Fondi",
        list(COLORI.keys()),
        default=list(COLORI.keys()),
        selection_mode="multi",
        label_visibility="collapsed",
    ) or []

    if st.button("🔄 Aggiorna dati"):
        st.cache_data.clear()
        st.rerun()

if not fondi_selezionati:
    st.info("Seleziona almeno un fondo per iniziare.")
    st.stop()


# =====================================================
# FUNZIONI DI SUPPORTO
# =====================================================

def filtra_periodo(df):
    df = df.sort_values("Data").reset_index(drop=True)

    if periodo == "Dal Lancio":
        return df

    ultima_data = df["Data"].max()

    if periodo == "Personalizzato":
        return df[
            (df["Data"] >= pd.Timestamp(data_inizio_custom))
            & (df["Data"] <= pd.Timestamp(data_fine_custom))
        ].reset_index(drop=True)

    if periodo == "YTD":
        fine_anno_precedente = pd.Timestamp(year=ultima_data.year - 1, month=12, day=31)
        punto_partenza = df[df["Data"] <= fine_anno_precedente].tail(1)
        periodo_corrente = df[df["Data"] > fine_anno_precedente]
        return pd.concat([punto_partenza, periodo_corrente]).reset_index(drop=True)

    anni = {"1 Anno": 1, "3 Anni": 3, "5 Anni": 5}[periodo]
    data_inizio = ultima_data - pd.DateOffset(years=anni)
    return df[df["Data"] >= data_inizio].reset_index(drop=True)


def uniforma_mensile(df):
    return df.set_index("Data").resample("ME").last().ffill().reset_index()


def card_fondo(riga, posizione):
    medaglia = MEDAGLIE[posizione] if posizione < 3 else f"#{posizione + 1}"
    rend = riga["Rendimento %"]
    classe = "pos" if rend >= 0 else "neg"
    return (
        f'<div class="card-fondo" style="--c:{COLORI[riga["Fondo"]]}">'
        f'  <div class="riga-top">'
        f'    <div class="nome">{riga["Fondo"]}</div>'
        f'    <div class="medaglia">{medaglia}</div>'
        f'  </div>'
        f'  <div class="rendimento {classe}">{rend:+.2f}%</div>'
        f'  <div class="dettagli">'
        f'    <div><div class="etichetta">Volatilità</div>'
        f'      <div class="numero">{riga["Volatilità %"]:.2f}%</div></div>'
        f'    <div><div class="etichetta">Max DD</div>'
        f'      <div class="numero">{riga["Max Drawdown %"]:.2f}%</div></div>'
        f'    <div><div class="etichetta">Efficienza</div>'
        f'      <div class="numero">{riga["Efficienza"]:.2f}</div></div>'
        f'  </div>'
        f'</div>'
    )


# =====================================================
# CARICAMENTO DATI (cache di 1 ora, invariato)
# =====================================================

@st.cache_data(ttl=3600, show_spinner="Scarico i dati SecondaPensione...")
def carica_amundi(url):
    payload = {"fields": ["isin", "navHistory"]}
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
    }
    response = requests.post(url, json=payload, headers=headers, timeout=30)
    data = response.json()

    df = pd.DataFrame(data[0]["navHistory"])
    df["Data"] = pd.to_datetime(df["date"])
    df["NAV"] = pd.to_numeric(df["value"], errors="coerce")

    return df[["Data", "NAV"]].dropna().sort_values("Data").reset_index(drop=True)


@st.cache_data(ttl=3600, show_spinner="Scarico i dati Allianz...")
def carica_allianz():
    ticker = yf.Ticker(TICKER_ALLIANZ)
    df = ticker.history(period="max").reset_index()

    df["Data"] = pd.to_datetime(df["Date"]).dt.tz_localize(None)
    df["NAV"] = pd.to_numeric(df["Close"], errors="coerce")

    return df[["Data", "NAV"]].dropna().sort_values("Data").reset_index(drop=True)


@st.cache_data(ttl=3600, show_spinner="Scarico i dati Cometa...")
def carica_cometa():
    html = requests.get(URL_COMETA, timeout=30).text
    soup = BeautifulSoup(html, "html.parser")

    tabella = soup.find("table")

    righe = []
    for tr in tabella.find_all("tr")[1:]:
        celle = tr.find_all("td")
        if len(celle) >= 2:
            righe.append([
                celle[0].get_text(strip=True),
                celle[1].get_text(strip=True),
            ])

    df = pd.DataFrame(righe, columns=["Data", "NAV"])
    df = df[df["Data"] != "DATA"].copy()

    df["Data"] = pd.to_datetime("01/" + df["Data"], format="%d/%m/%Y")
    df["NAV"] = df["NAV"].str.replace(",", ".", regex=False).astype(float)

    return df.sort_values("Data").reset_index(drop=True)


LOADER = {
    "SecondaPensione": lambda: carica_amundi(URL_SECONDAPENSIONE),
    "CorePension": lambda: carica_amundi(URL_COREPENSION),
    "Allianz": carica_allianz,
    "Cometa Crescita": carica_cometa,
}


# =====================================================
# ELABORAZIONE
# =====================================================

fondi_df = {}
esclusi = []

for nome in fondi_selezionati:
    try:
        df = LOADER[nome]()
    except Exception as e:
        esclusi.append((nome, str(e)))
        continue

    df = filtra_periodo(df)
    if df.empty:
        esclusi.append((nome, "nessun dato nel periodo selezionato"))
        continue

    df = uniforma_mensile(df)
    df["Fondo"] = nome
    fondi_df[nome] = df

if not fondi_df:
    st.error("Nessun dato disponibile per i fondi selezionati.")
    st.stop()

inizio_comune = max(df["Data"].min() for df in fondi_df.values())
fine_comune = min(df["Data"].max() for df in fondi_df.values())

for nome in list(fondi_df.keys()):
    df = fondi_df[nome]
    df = df[(df["Data"] >= inizio_comune) & (df["Data"] <= fine_comune)]
    df = df.reset_index(drop=True).copy()
    df["Base100"] = df["NAV"] / df["NAV"].iloc[0] * 100
    fondi_df[nome] = df

dati = pd.concat(fondi_df.values(), ignore_index=True)


# ---------- STATISTICHE ----------

righe_stat = []
for nome, df in fondi_df.items():
    nav = df["NAV"]
    rendimento = (nav.iloc[-1] / nav.iloc[0] - 1) * 100

    rendimenti_mensili = nav.pct_change().dropna()
    volatilita = rendimenti_mensili.std() * (12 ** 0.5) * 100

    drawdown = (nav / nav.cummax() - 1) * 100

    righe_stat.append({
        "Fondo": nome,
        "Rendimento %": round(rendimento, 2),
        "Volatilità %": round(volatilita, 2),
        "Max Drawdown %": round(drawdown.min(), 2),
    })

statistiche = pd.DataFrame(righe_stat)
statistiche["Efficienza"] = (
    statistiche["Rendimento %"] / statistiche["Volatilità %"].replace(0, pd.NA)
).round(2)

statistiche = statistiche.sort_values(
    "Efficienza", ascending=False, na_position="last"
).reset_index(drop=True)

per_rendimento = (
    statistiche.sort_values("Rendimento %", ascending=False).reset_index(drop=True)
)


# =====================================================
# RIEPILOGO
# =====================================================

st.markdown(
    f'<div class="sezione"><h2>Rendimento {ETICHETTE_PERIODO[periodo]}</h2>'
    f'<span>{inizio_comune:%d/%m/%Y} → {fine_comune:%d/%m/%Y}</span></div>',
    unsafe_allow_html=True,
)

for i, (_, riga) in enumerate(per_rendimento.iterrows()):
    st.markdown(card_fondo(riga, i), unsafe_allow_html=True)

migliore = statistiche.dropna(subset=["Efficienza"])
if not migliore.empty:
    m = migliore.iloc[0]
    st.markdown(
        f'<div class="efficienza">🏆 <b>Migliore efficienza: {m["Fondo"]}</b>'
        f'<br>Indice {m["Efficienza"]:.2f}</div>',
        unsafe_allow_html=True,
    )

if esclusi:
    st.markdown(
        '<div class="nota">Non inclusi: '
        + ", ".join(n for n, _ in esclusi)
        + ". Vedi 'Dettagli' in fondo.</div>",
        unsafe_allow_html=True,
    )


# =====================================================
# GRAFICO (compatto, legenda sotto, testi scuri)
# =====================================================

def grafico_andamento(dati):
    fig = go.Figure()

    for nome, df in dati.groupby("Fondo", sort=False):
        fig.add_scatter(
            x=df["Data"],
            y=df["Base100"],
            mode="lines",
            name=nome,
            line=dict(color=COLORI[nome], width=2.8),
            hovertemplate=f"<b>{nome}</b>: %{{y:.2f}}<extra></extra>",
        )

    fig.add_hline(y=100, line_dash="dot", line_color="#64748B", line_width=1)

    fig.update_layout(
        template="plotly_white",
        height=360,
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=13, color="#0F172A"),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.12,
            xanchor="center",
            x=0.5,
            title=None,
            font=dict(color="#0F172A"),
        ),
        margin=dict(l=8, r=8, t=16, b=8),
        xaxis=dict(
            showgrid=False,
            tickformat="%b %y",
            title=None,
            tickfont=dict(color="#0F172A"),
            linecolor="#94A3B8",
        ),
        yaxis=dict(
            title=None,
            gridcolor="#CBD5E1",
            tickfont=dict(color="#0F172A"),
            range=[dati["Base100"].min() - 1, dati["Base100"].max() + 1],
        ),
    )
    return fig


# =====================================================
# SCHEDE
# =====================================================

tab_andamento, tab_ranking, tab_dettagli = st.tabs(
    ["📈 Andamento", "🏅 Ranking", "📋 Dettagli"]
)

with tab_andamento:
    st.plotly_chart(
        grafico_andamento(dati),
        width="stretch",
        config={"displayModeBar": False},
    )

with tab_ranking:
    for i, (_, riga) in enumerate(per_rendimento.iterrows()):
        medaglia = MEDAGLIE[i] if i < 3 else f"#{i + 1}"
        classe = "pos" if riga["Rendimento %"] >= 0 else "neg"
        st.markdown(
            f'<div class="card-fondo" style="--c:{COLORI[riga["Fondo"]]}">'
            f'<div class="riga-top">'
            f'<div class="nome">{medaglia} {riga["Fondo"]}</div>'
            f'<div class="rendimento {classe}" style="font-size:1.3rem">'
            f'{riga["Rendimento %"]:+.2f}%</div></div></div>',
            unsafe_allow_html=True,
        )

with tab_dettagli:
    with st.expander("ℹ️ Come leggere le metriche"):
        st.markdown(
            "- **Rendimento**: variazione della quota nel periodo.\n"
            "- **Volatilità**: quanto variano i rendimenti. Più è bassa, più il percorso è stabile.\n"
            "- **Max DD (drawdown)**: la perdita massima dal picco precedente. Più è vicino a zero, meglio è.\n"
            "- **Efficienza**: rendimento diviso volatilità. Più è alta, meglio è."
        )
    st.dataframe(statistiche, width="stretch", hide_index=True)

    if esclusi:
        with st.expander("🔎 Dettagli fonti"):
            for nome, msg in esclusi:
                st.markdown(f"⚠️ **{nome}**: {msg}")


st.markdown(
    '<div class="footer">Dati a fini informativi · non costituiscono consulenza finanziaria</div>',
    unsafe_allow_html=True,
)