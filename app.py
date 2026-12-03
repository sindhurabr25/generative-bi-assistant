import os
import sys
import re  # New library to handle string extraction patterns
from dotenv import load_dotenv
import ollama
import mysql.connector  # Establish our direct bridge to MySQL Workbench
import streamlit as st
from anthropic import Anthropic
import json


def initialize_secure_environment():
    """Loads secrets from the local hidden .env file into system memory."""
    load_dotenv()
    db_name = os.getenv("DB_NAME")
    return True if db_name else False

def load_schema_context():
    """Reads the token-optimized schema map from data/schema_context.md."""
    file_path = os.path.join("data", "schema_context.md")
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()
    except Exception as e:
        print(f"❌ File read failed: {str(e)}")
        return None

#def clean_ai_output(raw_text):
  #  """Strips conversational fluff and formatting layout wrappers from local models."""
   # cleaned = raw_text.strip()
   # cleaned = re.sub(r"```sql", "", cleaned, flags=re.IGNORECASE)
   # cleaned = re.sub(r"```", "", cleaned)
    #if '"query":' in cleaned or '"sql":' in cleaned:
    #    match = re.search(r'"(?:query|sql)"\s*:\s*"([^"]+)"', cleaned)
    #    if match: cleaned = match.group(1)
    #cleaned = cleaned.replace("{", "").replace("}", "").strip()
    ## Strip any trailing semicolons if they cause double-termination errors
    #if cleaned.endswith(';'): cleaned = cleaned[:-1]
   # return cleaned

def generate_sql(user_prompt):
    """Routes the prompt to local Ollama and returns a structured JSON dictionary."""
    schema_context = load_schema_context()
    if not schema_context:
        return {"sql": "", "chart_type": "table", "x_axis": None, "y_axis": None}

    try:
        response = ollama.chat(
            model="llama3",
            format="json",  # <--- CHANGE 1: Force valid JSON output
            messages=[
                {"role": "system", "content": schema_context},
                # <--- CHANGE 2: Explicitly request the 4 JSON keys
                {"role": "user", "content": f"Return a JSON object with keys 'sql', 'chart_type', 'x_axis', and 'y_axis' for: {user_prompt}"}
            ],
            options={"temperature": 0.0}
        )

        # <--- CHANGE 3: Parse the JSON object safely
        raw_json = response["message"]["content"].strip()
        start_idx = raw_json.find("{")
        if start_idx != -1:
            parsed_spec, _ = json.JSONDecoder().raw_decode(raw_json, start_idx)
        else:
            parsed_spec = {}

        if not isinstance(parsed_spec, dict):
            return {"sql": "", "chart_type": "table", "x_axis": None, "y_axis": None}

        # Normalize the SQL key in case Llama 3 names it 'query'
        sql_text = parsed_spec.get("sql") or parsed_spec.get("query") or ""
        if isinstance(sql_text, str) and sql_text.endswith(";"):
            sql_text = sql_text[:-1].strip()

        parsed_spec["sql"] = sql_text
        return parsed_spec

    except Exception as e:
        print(f"❌ OLLAMA CONNECTION ERROR: {str(e)}")
        # <--- CHANGE 4: Return an empty dictionary instead of None so Streamlit never crashes
        return {"sql": "", "chart_type": "table", "x_axis": None, "y_axis": None}    
    

def execute_mysql_query(sql_query):
    """
    Establishes an active handshake with the local MySQL server instance,
    executes the parsed SQL command, and extracts dataset records securely.
    """
    print("🔌 Establishing secure pipeline connection to MySQL Workbench...")
    sys.stdout.flush()

    load_dotenv()  # Guarantees credentials load inside Streamlit's worker thread
    connection = None
    try:
        # Initialize the active connection pool using our secure .env keys
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME")
        )
        
        # Open an operational dictionary cursor (returns columns as dictionary keys)
        cursor = connection.cursor(dictionary=True)
        
        print(f"🖥️ Running Query: {sql_query}")
        cursor.execute(sql_query)
        
        # Fetch the entire dataset payload from the server back into memory
        result_dataset = cursor.fetchall()
        
        cursor.close()
        connection.close()
        return result_dataset

    except mysql.connector.Error as db_err:
        print(f"❌ DATABASE EXECUTION ERROR: Server rejected the query grammar.\n -> Details: {str(db_err)}")
        return None
        
    finally:
        # Guarantee the connection thread closes safely to prevent memory leaks
        if connection and connection.is_connected():
            connection.close()


def update_powerbi_mysql_view(sql_query, user_prompt, x_col=None, y_col=None):
    """
    Wraps the AI-generated SELECT query into a standardized MySQL View (`live_ai_view`)
    so Power BI Desktop can pull live data directly without CSV files.
    """
    if not sql_query or not sql_query.strip().upper().startswith("SELECT"):
        return False

    load_dotenv()
    connection = None
    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME")
        )
        cursor = connection.cursor()

        # Escape single quotes in the user prompt so SQL syntax stays valid
        safe_prompt = user_prompt.replace("'", "''")

        # Map dynamic columns into fixed Power BI schema names
        cat_expr = f"CAST(sub.`{x_col}` AS CHAR)" if x_col else "'Total'"
        val_expr = f"CAST(sub.`{y_col}` AS DECIMAL(18,2))" if y_col else "0.00"

        # Update the view Power BI is connected to
        view_sql = f"""
        CREATE OR REPLACE VIEW live_ai_view AS
        SELECT 
            {cat_expr} AS Category,
            {val_expr} AS Metric_Value,
            '{safe_prompt}' AS Query_Prompt,
            NOW() AS Updated_At
        FROM ({sql_query}) AS sub;
        """

        cursor.execute(view_sql)
        connection.commit()
        cursor.close()
        return True

    except mysql.connector.Error as db_err:
        print(f"⚠️ Failed to update MySQL staging table for Power BI: {db_err}")
        return False
    finally:
        if connection and connection.is_connected():
            connection.close()