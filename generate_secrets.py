import json
import os

from pathlib import Path


# Replace with your NEW downloaded JSON filename

json_file = (
    Path.home()
    / "Desktop"
    / "baby-tracker.json"
)

with open(json_file, "r") as file:
    credentials = json.load(file)


streamlit_dir = Path(__file__).parent / ".streamlit"

streamlit_dir.mkdir(exist_ok=True)

secrets_file = streamlit_dir / "secrets.toml"


with open(secrets_file, "w") as file:

    file.write("[google_sheets]\n")

    file.write(
        'spreadsheet_id = '
        '"1rZ8Dx_mmE7ewHA-ny1Aj2tB91kV3fb6W1GfUl5YWEO0"\n'
    )

    file.write('worksheet_name = "Activities"\n\n')

    file.write("[gcp_service_account]\n")

    for key, value in credentials.items():

        if isinstance(value, str):

            file.write(
                f"{key} = {json.dumps(value)}\n"
            )


os.chmod(secrets_file, 0o600)

print("✅ secrets.toml generated successfully")
print(f"Location: {secrets_file}")