import streamlit as st
import pandas as pd
from decimal import Decimal
from datetime import datetime

from dotenv import load_dotenv
# Load environment variables BEFORE importing backend modules
load_dotenv()

from app import generate_sql, execute_mysql_query, update_powerbi_mysql_view


# Configure the browser canvas
st.set_page_config(
    page_title="Generative BI Agent",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Design Executive Banner
st.title("📊 Generative BI Executive Assistant")

st.markdown("Ask natural language business questions to query your data warehouse and generate instant visuals.")

def render_auto_chart(df, visual_spec):
    """Renders the exact chart type and axes chosen by Ollama, with safe column fallbacks."""
    if df is None or df.empty:
        return

    # Guard against NoneType when rendering older messages or failed parses
    if not isinstance(visual_spec, dict):
        visual_spec = {}  

    chart_df = df.copy()
    for col in chart_df.columns:
        if chart_df[col].apply(lambda x: isinstance(x, Decimal)).any():
            chart_df[col] = chart_df[col].astype(float)

    chart_type = visual_spec.get("chart_type", "bar").lower()
    x_col = visual_spec.get("x_axis")
    y_col = visual_spec.get("y_axis")

    num_cols = chart_df.select_dtypes(include=["number"]).columns.tolist()
    cat_cols = chart_df.select_dtypes(exclude=["number"]).columns.tolist()

    # Fallback protection in case AI's axis name slightly differs from SQL alias
    if x_col not in chart_df.columns and len(cat_cols) > 0:
        x_col = cat_cols[0]
    if y_col not in chart_df.columns and len(num_cols) > 0:
        y_col = num_cols[0]

    # 1. Single-Number KPI Card
    if chart_type == "kpi" and len(df) == 1 and y_col in chart_df.columns:
        st.metric(label=y_col.replace("_", " ").title(), value=f"{chart_df[y_col].iloc[0]:,.2f}")
        return

    # 2. Line or Bar Chart
    if len(df) >= 2 and x_col in chart_df.columns and y_col in chart_df.columns:
        st.subheader(f"📈 AI-Selected Visual ({chart_type.upper()}): {y_col.replace('_', ' ').title()} by {x_col.replace('_', ' ').title()}")
        if chart_type == "line":
            st.line_chart(chart_df, x=x_col, y=y_col, use_container_width=True)
        elif chart_type == "bar":
            st.bar_chart(chart_df, x=x_col, y=y_col, use_container_width=True)



# If this is a brand new browser session, build an empty storage list inside the state vault
if "messages" not in st.session_state:
    st.session_state.messages = []

# Add an interactive sidebar with a reset control button
with st.sidebar:
    st.header("⚙️ Session Controls")
    
    # When clicked, this button clears out the memory arrays and refreshes the canvas
    if st.button("🗑️ Clear Chat & Reset Session", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
        
    st.divider()


with st.sidebar:
    st.header("🤖 AI Engine Selector")
    ai_engine = st.radio(
        "Choose SQL Compiler:",
        ["Ollama (Local Free)", "Claude (Cloud Pro)"],
        index=0
    )
    st.divider() 
#
# Iterate through your session memory arrays to re-draw past messages onto the screen
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "data" in message and message["data"] is not None:
            render_auto_chart(message["data"], message.get("spec", {}))
            st.dataframe(message["data"], use_container_width=True)


if user_prompt := st.chat_input("Ask your database a question..."):
    
    # 1. Render the user's message instantly on screen
    with st.chat_message("user"):
        st.markdown(user_prompt)
        
    # 2. COMMIT TO VAULT: Push the new message into your persistent history list
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    
    with st.chat_message("assistant"):
        with st.spinner("Analyzing parameters..."):
           try:
                visual_spec = generate_sql(user_prompt)
                compiled_sql = visual_spec.get("sql", "")
                chart_choice = visual_spec.get("chart_type", "table")
                query_result = execute_mysql_query(compiled_sql)
        
                response_text = f"**Compiled SQL:**\n```sql\n{compiled_sql}\n```"
                st.markdown(response_text)
        
                if isinstance(query_result, list) and len(query_result) > 0:
                    # Convert raw dictionary list into a clean Pandas DataFrame
                    df = pd.DataFrame(query_result)

                    num_col = df.select_dtypes(include=["number"]).columns.tolist()
                    cat_col = df.select_dtypes(exclude=["number"]).columns.tolist()

                    x_col = cat_col[0] if len(cat_col) > 0 else None
                    y_col = num_col[0] if len(num_col) > 0 else None

                    # Update the live MySQL View directly
                    if update_powerbi_mysql_view(compiled_sql, user_prompt, x_col, y_col):
                        st.toast("🗄️ Updated MySQL View (`live_ai_view`) for Power BI!")
                    else:
                        st.warning("⚠️ MySQL query ran, but Power BI table/view failed to update. Check your Anaconda Prompt terminal for the exact MySQL error.")
                        
                    render_auto_chart(df, visual_spec)
                    st.dataframe(df, use_container_width=True)  

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response_text,
                        "data": df
                    })
                elif isinstance(query_result, list):
                    st.warning("Query succeeded, but 0 rows matched your filters.")
                else:
                    st.error(query_result)
                    
           except Exception as e:
                st.error(f"Execution Error: {str(e)}")