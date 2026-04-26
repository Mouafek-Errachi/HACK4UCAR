import streamlit as st
import os
import re
import ast
import pandas as pd
from langchain_community.utilities import SQLDatabase
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage, AIMessage
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="UCAR Intelligence Chat",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────────────────────
# PREMIUM CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

*, *::before, *::after { box-sizing: border-box; }
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background: #f8fafc;
    color: #0f172a;
}

[data-testid="collapsedControl"] { display: none !important; }
header[data-testid="stHeader"]   { display: none !important; }
#MainMenu, footer                 { display: none !important; }

.stApp {
    background: #f8fafc;
    min-height: 100vh;
}

[data-testid="stChatMessage"] {
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 12px !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05) !important;
    margin-bottom: 12px !important;
    padding: 12px !important;
    color: #0f172a !important;
}

[data-testid="stChatMessage"] p {
    color: #0f172a !important;
}

[data-testid="stChatInput"] {
    background: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 12px !important;
    color: #0f172a !important;
}

[data-testid="stChatInput"] textarea {
    color: #0f172a !important;
}

.hero {
    text-align: center;
    padding: 40px 24px 20px;
}
.hero h1 {
    font-size: 2.5rem;
    font-weight: 800;
    color: #0f172a;
    margin-bottom: 10px;
    letter-spacing: -0.025em;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────────────────────
DB_USER  = os.getenv("DB_USER",     "postgres")
DB_PASS  = os.getenv("DB_PASSWORD", "postgres")
DB_HOST  = os.getenv("DB_HOST",     "postgres") # In docker-compose, service name is postgres
DB_PORT  = os.getenv("DB_PORT",     "5432")
DB_NAME  = os.getenv("DB_NAME",     "faculty_kpi")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "minimax-m2.7:cloud") # Defaulting to llama3 if not set
OLLAMA_HOST  = os.getenv("OLLAMA_HOST",  "http://host.docker.internal:11434")

# ─────────────────────────────────────────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────────────────────────────────────────
db_uri = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

@st.cache_resource
def init_db(_uri):
    try:
        return SQLDatabase.from_uri(_uri, sample_rows_in_table_info=2)
    except Exception as e:
        st.error(f"DB Error: {e}")
        return None

db = init_db(db_uri)

# ─────────────────────────────────────────────────────────────────────────────
# LLM
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_resource
def init_llm(model, host):
    return ChatOllama(model=model, base_url=host, temperature=0)

llm = init_llm(OLLAMA_MODEL, OLLAMA_HOST)

# ─────────────────────────────────────────────────────────────────────────────
# STAGE 1 – DETERMINISTIC TABLE RESOLVER
# ─────────────────────────────────────────────────────────────────────────────
TABLE_KEYWORD_MAP = {
    "dim_faculty":           ["faculté","facultés","faculty","université","établissement","fac","school"],
    "dim_student":           ["étudiant","étudiants","élève","élèves","student","students","inscrit","apprenant"],
    "dim_program":           ["programme","programmes","filière","filières","cursus","program","licence","master","doctorat"],
    "dim_department":        ["département","départements","department"],
    "dim_staff":             ["staff","personnel","enseignant","professeur","teacher","employé"],
    "dim_course":            ["cours","matière","course","module","subject"],
    "fact_grades":           ["note","notes","résultat","score","grade","examen","notation"],
    "fact_attendance":       ["présence","absence","assiduité","attendance"],
    "fact_budget":           ["budget","finance","dépense","argent","funding","coût"],
    "fact_research_project": ["recherche","projet","research","publication"],
    "kpi_academic_summary":  ["kpi","statistique","taux","indicateur","performance","réussite","échec","dropout"],
    "dim_infrastructure":    ["infrastructure","équipement","salle","bâtiment","room","building"],
}

def resolve_tables(question: str) -> list:
    q = question.lower()
    scores = {}
    for table, keywords in TABLE_KEYWORD_MAP.items():
        for kw in keywords:
            if kw in q:
                scores[table] = scores.get(table, 0) + 1
    if not scores:
        return ["dim_faculty", "dim_student", "dim_program"]
    return sorted(scores, key=scores.get, reverse=True)[:4]

def get_focused_schema(table_names: list) -> str:
    try:
        usable = db.get_usable_table_names()
        valid  = [t for t in table_names if t in usable] or list(usable)[:3]
        return db.get_table_info(table_names=valid)
    except Exception as e:
        return f"Schema unavailable: {e}"

# ─────────────────────────────────────────────────────────────────────────────
# STAGE 2 – PROMPTS
# ─────────────────────────────────────────────────────────────────────────────
sql_prompt = ChatPromptTemplate.from_messages([
    ("system", """You are a PostgreSQL query generator. Output ONLY a valid SQL query — no explanation.
RELEVANT TABLE SCHEMA:
{schema}
RULES:
1. Use ONLY the tables/columns in the schema above.
2. Use ILIKE for text comparisons.
3. Always add LIMIT 100 unless the user asks for an aggregate.
4. No markdown, no backticks, no comments — raw SQL only."""),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{question}"),
])

response_prompt = ChatPromptTemplate.from_messages([
    ("system", """You are UCAR Data Assistant. Answer the user's question using ONLY the database results.
- Be concise, professional, and clear.
- If results are empty or '[]', say no data was found.
- Summarize numbers and insights when helpful.
- Do NOT mention SQL or table names.
DATABASE RESULTS:
{results}"""),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{question}"),
])

# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE
# ─────────────────────────────────────────────────────────────────────────────
def extract_sql(raw: str) -> str:
    raw = re.sub(r"```(?:sql)?", "", raw, flags=re.IGNORECASE).strip()
    match = re.search(r"(SELECT|WITH|INSERT|UPDATE|DELETE)\b.*", raw, re.IGNORECASE | re.DOTALL)
    if match:
        sql = match.group(0).strip()
        if ";" in sql: sql = sql[:sql.index(";") + 1]
        return sql
    return "SELECT 'Could not generate SQL.' AS message;"

def run_pipeline(question: str, history: list) -> dict:
    tables = resolve_tables(question)
    schema = get_focused_schema(tables)
    chain  = sql_prompt | llm | StrOutputParser()
    raw    = chain.invoke({"question": question, "chat_history": history, "schema": schema})
    sql    = extract_sql(raw)
    
    results, error = None, None
    try:
        results = db.run(sql)
    except Exception as e:
        error = str(e)
        results = "[]"
    
    return {"tables": tables, "sql": sql, "results": results, "error": error}

# ─────────────────────────────────────────────────────────────────────────────
# UI
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="hero"><h1>UCAR AI Assistant</h1></div>', unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "sql" in msg:
            with st.expander("🔍 Query Insight"):
                st.code(msg["sql"], language="sql")

if user_input := st.chat_input("Ask about faculties, students, budgets..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        history = []
        for m in st.session_state.messages[:-1]:
            history.append(HumanMessage(content=m["content"]) if m["role"] == "user" else AIMessage(content=m["content"]))
        
        with st.spinner("Analyzing database..."):
            result = run_pipeline(user_input, history)
        
        with st.expander("🔍 Query Insight"):
            st.code(result["sql"], language="sql")
        
        with st.spinner("Generating answer..."):
            answer = (response_prompt | llm | StrOutputParser()).invoke({
                "question": user_input, 
                "results": str(result["results"]), 
                "chat_history": history
            })
        
        st.markdown(answer)
        st.session_state.messages.append({"role": "assistant", "content": answer, "sql": result["sql"]})
