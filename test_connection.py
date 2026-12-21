import streamlit as st
import gspread
import sys

from pathlib import Path
from google.oauth2.service_account import Credentials


st.title("Google Sheets Connection Test")


# STEP 1 - Check environment

st.subheader("1. Environment")

st.write("Python:", sys.executable)

st.write("Working directory:", str(Path.cwd()))

st.write("Streamlit version:", st.__version__)


# STEP 2 - Check secrets file

st.subheader("2. Secrets file")

secrets_path = Path.cwd() / ".streamlit" / "secrets.toml"

st.write("Expected path:", str(secrets_path))

st.write("File exists:", secrets_path.exists())

if secrets_path.exists():

    st.success("Secrets file found")

    st.write(
        "File size:",
        secrets_path.stat().st_size,
        "bytes"
    )


# STEP 3 - Load secrets

st.subheader("3. Load Streamlit secrets")

try:

    st.write(
        "Available sections:",
        list(st.secrets.keys())
    )

    service_account = dict(
        st.secrets["gcp_service_account"]
    )

    spreadsheet_id = (
        st.secrets["google_sheets"]["spreadsheet_id"]
    )

    worksheet_name = (
        st.secrets["google_sheets"]["worksheet_name"]
    )

    st.success("Secrets loaded successfully")

except Exception as error:

    st.error(f"Secrets error: {type(error).__name__}")

    st.stop()


# STEP 4 - Create credentials

st.subheader("4. Google credentials")

try:

    credentials = Credentials.from_service_account_info(
        service_account,
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets"
        ]
    )

    client = gspread.authorize(credentials)

    st.success("Credentials created successfully")

except Exception as error:

    st.error(f"Credential error: {type(error).__name__}")

    st.stop()


# STEP 5 - Connect to spreadsheet

st.subheader("5. Spreadsheet connection")

try:

    spreadsheet = client.open_by_key(spreadsheet_id)

    st.success("Spreadsheet connected successfully")

    st.write("Spreadsheet name:", spreadsheet.title)

except Exception as error:

    st.error(f"Spreadsheet error: {type(error).__name__}")

    st.stop()


# STEP 6 - Open worksheet

st.subheader("6. Worksheet connection")

try:

    worksheet = spreadsheet.worksheet(worksheet_name)

    st.success("Worksheet connected successfully")

    st.write("Worksheet:", worksheet.title)

    st.write("Headers:", worksheet.row_values(1))

    st.balloons()

except Exception as error:

    st.error(f"Worksheet error: {type(error).__name__}")

    st.stop()