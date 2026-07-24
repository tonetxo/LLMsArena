"""Estilos CSS para a interface de Streamlit."""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;1,400&family=Courier+Prime:wght@400;700&display=swap');

:root {
    --bg-ocre: #A68A64; /* Pergamino envejecido más oscuro / Cuero claro */
    --bg-sidebar: #8E734E; /* Tono más profundo para la sidebar */
    --deep-blue: #030C14; /* Azul casi negro */
    --moss-green: #2A3B29; /* Verde musgo aún más oscuro */
    --moss-light: #3D4F3C;
    --paper-white: #DCC7A1; /* Tono crema oscuro para el interior de cajas */
    --border-dark: #6D5636;
    --shadow: 3px 3px 12px rgba(0,0,0,0.3);
}

/* Main Background */
.stApp {
    background-color: var(--bg-ocre);
    background-image: 
        linear-gradient(135deg, rgba(255,255,255,0.05) 0%, rgba(0,0,0,0.05) 100%),
        radial-gradient(circle at 50% 50%, #bca37d 0%, var(--bg-ocre) 100%);
    color: var(--deep-blue) !important;
    font-family: 'Courier Prime', monospace;
}

/* Force text color on all generic containers */
.stApp [data-testid="stMarkdownContainer"] p, 
.stApp [data-testid="stMarkdownContainer"] li,
.stApp [data-testid="stMarkdownContainer"] span,
.stApp label, 
.stApp .stText,
.stApp .stMarkdown {
    color: var(--deep-blue) !important;
}

/* Typography */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Playfair Display', serif !important;
    color: var(--deep-blue) !important;
    text-transform: none;
    letter-spacing: 0.5px;
}

h1 {
    border-bottom: 4px double var(--moss-green);
    padding-bottom: 10px;
    margin-bottom: 25px;
    text-align: center;
    font-size: 3rem !important;
    font-weight: 700;
    text-shadow: 1px 1px 1px rgba(255,255,255,0.2);
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: var(--bg-sidebar);
    border-right: 3px solid var(--border-dark);
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label {
    color: var(--deep-blue) !important;
    font-weight: 700;
}

/* Buttons */
.stButton > button {
    background-color: var(--moss-green) !important;
    border: 2px solid var(--deep-blue) !important;
    color: #FFF5E1 !important;
    font-family: 'Courier Prime', monospace !important;
    font-weight: bold !important;
    border-radius: 4px;
    transition: all 0.2s ease;
    box-shadow: 3px 3px 0px rgba(0,0,0,0.2);
}

/* Target only the text inside to prevent "nested button" look */
.stButton > button p, 
.stButton > button span, 
.stButton > button div {
    color: #FFF5E1 !important;
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

.stButton > button:hover {
    background-color: var(--moss-light) !important;
}

.stButton > button:hover p, 
.stButton > button:hover span, 
.stButton > button:hover div {
    color: #FFFFFF !important;
}

/* Inputs & Selectboxes */
.stTextInput > div > div > input, 
.stNumberInput > div > div > input,
.stSelectbox > div [data-baseweb="select"],
.stTextArea > div > div > textarea {
    background-color: var(--paper-white) !important;
    border: 1px solid var(--border-dark) !important;
    color: var(--deep-blue) !important;
    font-family: 'Courier Prime', monospace;
    border-radius: 4px;
}

/* Chat Bubbles Container */
[data-testid="stChatMessage"] {
    background-color: var(--paper-white);
    border: 1px solid var(--border-dark);
    border-radius: 8px;
    margin-bottom: 15px;
    padding: 15px;
    box-shadow: var(--shadow);
}

[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p {
    color: #1a1a1a !important; 
}

[data-testid="stChatMessage"][data-testid*="user"] {
    border-left: 10px solid var(--moss-green);
    background-color: #CBB996; /* Ocre más profundo para el usuario */
}

[data-testid="stChatMessage"][data-testid*="assistant"] {
    border-left: 10px solid var(--deep-blue);
    background-color: #BCC6CC; /* Gris azulado profundo para el asistente */
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background-color: rgba(0,0,0,0.05);
    padding: 5px;
    border-radius: 5px;
}

.stTabs [data-baseweb="tab"] {
    color: var(--deep-blue) !important;
    opacity: 0.6;
}

.stTabs [aria-selected="true"] {
    opacity: 1 !important;
    border-bottom: 3px solid var(--moss-green) !important;
}

/* Metrics */
[data-testid="stMetricValue"] {
    font-family: 'Courier Prime', monospace;
    color: var(--deep-blue) !important;
    font-weight: 700;
}

/* Sliders */
div[data-baseweb="slider"] > div > div > div {
    background-color: var(--moss-green) !important;
}

div[role="slider"] {
    background-color: var(--paper-white) !important;
    border: 2px solid var(--deep-blue) !important;
}

/* Dataframe Overrides */
[data-testid="stDataFrame"] {
    border: 1px solid var(--border-dark);
}

/* RPS Animations */
.rps-icon {
    font-size: 4rem;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 20px;
    min-height: 100px;
}

.rps-icon.animating {
    animation: rps-shake 0.3s infinite;
}

.rps-icon.thinking {
    animation: rps-pulse 1s ease-in-out infinite;
}

@keyframes rps-shake {
    0%, 100% { transform: rotate(0deg); }
    25% { transform: rotate(-15deg) scale(1.1); }
    50% { transform: rotate(0deg) scale(1); }
    75% { transform: rotate(15deg) scale(1.1); }
}

@keyframes rps-pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.5; transform: scale(1.1); }
}

.rps-hands-container {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 60px;
}

.versus-text {
    font-family: 'Playfair Display', serif;
    font-size: 2rem;
    font-weight: 700;
    color: var(--moss-green);
    text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
}

</style>
"""