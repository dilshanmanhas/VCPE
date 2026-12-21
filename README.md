# IronGrid Energy interactive demo

A Streamlit application with five modules: executive overview, battery simulator, energy analytics, financial dashboard and investor portal.

## Run locally

1. Install Python 3.10 or later.
2. Open a terminal in this folder.
3. Create and activate a virtual environment (recommended).
4. Install dependencies:

   `pip install -r requirements.txt`

5. Start the app:

   `streamlit run app.py`

6. Open the local URL shown in the terminal (usually http://localhost:8501).

## Financial workbook

The app reads `IronGrid_Financial_Model.xlsx` in this folder. You can also upload a replacement workbook from the sidebar. Keep the five expected worksheet names and row labels unchanged.

## Important limitations

- Battery telemetry, state of charge and energy profiles are simulated. No physical battery or sensor is connected.
- The app is a demonstration, not a battery controller or safety-critical system.
- Financial values are read from the supplied illustrative workbook and are not audited or guaranteed.
- The investor enquiry form only displays the entered details in the session; it does not send email or persist data.
