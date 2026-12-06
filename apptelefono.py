import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import yfinance as yf
from bs4 import BeautifulSoup


st.set_page_config(layout="wide", page_title="Comparatore Fondi Pensione")


# =====================================================
# STILE
# =====================================================

st.markdown("""
<style>
.stApp {
    background-color: #F8FAFC;
}

/* ---------- SIDEBAR ---------- */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0A3D91 0%, #082D6B 100%);
    width: 280px !important;
    min-width: 280px !important;
    border-right: 1px solid rgba(255,255,255,0.08);
}
section[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] h4 {
    color: #FFFFFF !important;
}
section[data-testid="stSidebar"] label p,
section[data-testid="stSidebar"] p {
    color: #FFFFFF !important;
}
section[data-testid="stSidebar"] small,
section[data-testid="stSidebar"] .stCaptionContainer p {
    color: #B9D7FF !important;
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.2) !important;
    margin: 1rem 0;
}

/* Selectbox e date: sfondo bianco, testo blu */
section[data-testid="stSidebar"] [data-baseweb="select"] > div,
section[data-testid="stSidebar"] [data-baseweb="input"] {
    background-color: #FFFFFF !important;
    border: 2px solid #4DA3FF !important;
    border-radius: 10px !important;
    min-height: 44px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.15);
}
section[data-testid="stSidebar"] [data-baseweb="select"] *,
section[data-testid="stSidebar"] input {
    color: #0A3D91 !important;
    font-weight: 600 !important;
}
section[data-testid="stSidebar"] [data-baseweb="select"] svg {
    fill: #0A3D91 !important;
}

/* Menu a tendina aperto (è in un portale, fuori dalla sidebar) */
div[role="listbox"] { background-color: #FFFFFF !important; }
div[role="option"] { color: #0A3D91 !important; }
div[role="option"]:hover { background-color: #EAF4FF !important; }

/* ---------- MAIN ---------- */
h1, h2, h3 {
    color: #0A3D91;
}

div[data-testid="stMetric"] {
    background: linear-gradient(135deg, #ffffff, #f5f9ff);
    border-left: 6px solid #0078D4;
    border-radius: 12px;
    padding: 8px;
    min-height: 95px;
    box-shadow: 0px 4px 12px rgba(0,120,212,0.15);
}

div[data-testid="stDataFrame"] {
    background: white;
    border-radius: 12px;
    padding: 10px;
}
</style>
""", unsafe_allow_html=True)

st.title("📊 Comparatore Fondi Pensione")
st.caption(
    "Analisi comparativa di fondi pensione con "
    "rendimento, volatilità, drawdown ed efficienza."
)
st.markdown("""
### 📱 Versione Mobile
Confronta rapidamente rendimenti, volatilità e drawdown dei fondi pensione selezionati.
""")

# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:
    st.markdown("## ⚙️ Impostazioni")
    st.caption("Scegli il periodo e i fondi da confrontare")
    st.divider()

    st.markdown("#### 📅 Periodo")
    periodo = st.selectbox(
        "Periodo",
        ["YTD", "1 Anno", "3 Anni", "5 Anni", "Dal Lancio", "Personalizzato"],
        label_visibility="collapsed",
    )

    data_inizio_custom = None
    data_fine_custom = None

    if periodo == "Personalizzato":
        data_inizio_custom = st.date_input(
            "Data iniziale",
            value=pd.Timestamp.today() - pd.DateOffset(years=1),
        )
        data_fine_custom = st.date_input(
            "Data finale",
            value=pd.Timestamp.today(),
        )
        st.caption(
            f"{data_inizio_custom:%d/%m/%Y} → {data_fine_custom:%d/%m/%Y}"
        )

    st.divider()

    st.markdown("#### 📂 Fondi da confrontare")
    sp_sel = st.toggle("SecondaPensione", value=True)
    cp_sel = st.toggle("CorePension", value=True)
    al_sel = st.toggle("Allianz", value=True)
    com_sel = st.toggle("Cometa Crescita", value=True)

    fondi_selezionati = [
        nome
        for nome, attivo in [
            ("SecondaPensione", sp_sel),
            ("CorePension", cp_sel),
            ("Allianz", al_sel),
            ("Cometa Crescita", com_sel),
        ]
        if attivo
    ]

    st.divider()
    st.caption(f"✅ {len(fondi_selezionati)} fondi selezionati")


if not fondi_selezionati:
    st.warning("Seleziona almeno un fondo dalla sidebar.")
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
        fine_anno_precedente = pd.Timestamp(
            year=ultima_data.year - 1, month=12, day=31
        )
        punto_partenza = df[df["Data"] <= fine_anno_precedente].tail(1)
        periodo_corrente = df[df["Data"] > fine_anno_precedente]
        return pd.concat(
            [punto_partenza, periodo_corrente]
        ).reset_index(drop=True)

    anni = {"1 Anno": 1, "3 Anni": 3, "5 Anni": 5}[periodo]
    data_inizio = ultima_data - pd.DateOffset(years=anni)

    return df[df["Data"] >= data_inizio].reset_index(drop=True)


def uniforma_mensile(df):
    return (
        df.set_index("Data")
        .resample("ME")
        .last()
        .ffill()
        .reset_index()
    )


# =====================================================
# CARICAMENTO DATI (con cache di 1 ora)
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

    return (
        df[["Data", "NAV"]]
        .dropna()
        .sort_values("Data")
        .reset_index(drop=True)
    )


@st.cache_data(ttl=3600, show_spinner="Scarico i dati Allianz...")
def carica_allianz():
    ticker = yf.Ticker("0P0000CWZR.F")
    df = ticker.history(period="max").reset_index()

    df["Data"] = pd.to_datetime(df["Date"]).dt.tz_localize(None)
    df["NAV"] = pd.to_numeric(df["Close"], errors="coerce")

    return (
        df[["Data", "NAV"]]
        .dropna()
        .sort_values("Data")
        .reset_index(drop=True)
    )


@st.cache_data(ttl=3600, show_spinner="Scarico i dati Cometa...")
def carica_cometa():
    url = "https://www.cometafondo.it/andamenti/crescita/"
    html = requests.get(url, timeout=30).text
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
    df = df[df["Data"] != "DATA"]

    df["Data"] = pd.to_datetime("01/" + df["Data"], format="%d/%m/%Y")
    df["NAV"] = df["NAV"].str.replace(",", ".", regex=False).astype(float)

    return df.sort_values("Data").reset_index(drop=True)


LOADER = {
    "SecondaPensione": lambda: carica_amundi(
        "https://www.secondapensione.it/product-services/fdr/share/v3/isin/QS0000003561"
    ),
    "CorePension": lambda: carica_amundi(
        "https://www.corepension.it/product-services/fdr/share/v3/isin/QS0000061309"
    ),
    "Allianz": carica_allianz,
    "Cometa Crescita": carica_cometa,
}


# =====================================================
# ELABORAZIONE
# =====================================================

# 1. Scarica solo i fondi selezionati, filtra il periodo, uniforma a mese
fondi_df = {}
for nome in fondi_selezionati:
    df = LOADER[nome]()
    df = filtra_periodo(df)
    df = uniforma_mensile(df)
    df["Fondo"] = nome
    fondi_df[nome] = df

# 2. Usa solo le date comuni a tutti i fondi selezionati
inizio_comune = max(df["Data"].min() for df in fondi_df.values())
fine_comune = min(df["Data"].max() for df in fondi_df.values())

for nome in fondi_df:
    df = fondi_df[nome]
    df = df[(df["Data"] >= inizio_comune) & (df["Data"] <= fine_comune)]
    df = df.reset_index(drop=True).copy()
    df["Base100"] = df["NAV"] / df["NAV"].iloc[0] * 100
    fondi_df[nome] = df

dati = pd.concat(fondi_df.values(), ignore_index=True)


# 3. Statistiche per ogni fondo selezionato
statistiche = []

for nome, df in fondi_df.items():
    rendimento = (df["NAV"].iloc[-1] / df["NAV"].iloc[0] - 1) * 100

    rendimenti_mensili = df["NAV"].pct_change().dropna()
    volatilita = rendimenti_mensili.std() * (12 ** 0.5) * 100

    drawdown = (df["NAV"] / df["NAV"].cummax() - 1) * 100
    max_drawdown = drawdown.min()

    statistiche.append({
        "Fondo": nome,
        "Rendimento %": round(rendimento, 2),
        "Volatilità %": round(volatilita, 2),
        "Max Drawdown %": round(max_drawdown, 2),
    })

statistiche = pd.DataFrame(statistiche)

statistiche["Efficienza"] = (
    statistiche["Rendimento %"]
    / statistiche["Volatilità %"].replace(0, pd.NA)
).round(2)

statistiche = statistiche.sort_values(
    "Efficienza", ascending=False
).reset_index(drop=True)


# =====================================================
# KPI RENDIMENTO
# =====================================================

st.subheader(f"🏆 Rendimento periodo selezionato ({periodo})")

for _, riga in statistiche.iterrows():
    st.metric(
        label=riga["Fondo"],
        value=f"{riga['Rendimento %']:.2f}%"
    )

migliore = statistiche.dropna(subset=["Efficienza"])
if not migliore.empty:
    migliore = migliore.iloc[0]
    st.info(
        f"🏆 Migliore efficienza: {migliore['Fondo']} "
        f"(Indice {migliore['Efficienza']:.2f})"
    )


# =====================================================
# GRAFICO
# =====================================================

fig = px.line(
    dati,
    x="Data",
    y="Base100",
    color="Fondo",
    title=f"Confronto Fondi Pensione - {periodo}",
)

fig.update_traces(
    line=dict(width=4),
    hovertemplate=(
        "<b>%{fullData.name}</b><br>"
        "Data: %{x|%d/%m/%Y}<br>"
        "Indice: %{y:.2f}<extra></extra>"
    ),
)

fig.update_layout(
    template="plotly_white",
    height=700,
    hovermode="x unified",
    legend_title="Fondi",
    margin=dict(l=20, r=20, t=40, b=20),
    yaxis_range=[
        dati["Base100"].min() - 1,
        dati["Base100"].max() + 1,
    ],
)

# Etichetta di rendimento alla fine di ogni curva
ultimi = dati.sort_values("Data").groupby("Fondo").tail(1).copy()
ultimi["Etichetta"] = (
    "+" + (ultimi["Base100"] - 100).round(2).astype(str) + "%"
)

fig.add_scatter(
    x=ultimi["Data"],
    y=ultimi["Base100"],
    mode="text",
    text=ultimi["Etichetta"],
    textposition="middle right",
    showlegend=False,
    hoverinfo="skip",
)

st.plotly_chart(fig, width="stretch")


# =====================================================
# RANKING E DETTAGLIO
# =====================================================

st.subheader("🏅 Ranking rendimento")

ranking = (
    statistiche[["Fondo", "Rendimento %"]]
    .sort_values("Rendimento %", ascending=False)
    .reset_index(drop=True)
)

medaglie = ["🥇", "🥈", "🥉"]

for i, (_, riga) in enumerate(ranking.iterrows(), start=1):

    emoji = medaglie[i - 1] if i <= 3 else "🏅"

    st.success(
        f"{emoji} {i}° {riga['Fondo']}  |  {riga['Rendimento %']:.2f}%"
    )

with st.expander("📈 Dettaglio statistiche"):
    st.dataframe(statistiche, use_container_width=True, hide_index=True)