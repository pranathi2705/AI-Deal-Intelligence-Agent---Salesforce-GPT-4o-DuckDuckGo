# Salesforce AI Deal Intelligence Agent

This project creates Salesforce Accounts and Opportunities for 8 companies, searches DuckDuckGo for recent news, uses OpenAI GPT-4o to generate deal health scores, and writes results back into Salesforce custom fields.

## Files

- `agent.py` - main Python script
- `requirements.txt` - dependencies
- `.env` - Salesforce and OpenAI credentials (not committed)

## Required `.env` values

This script uses **Salesforce session token authentication** (direct session auth).

```env
SF_ACCESS_TOKEN=<your_salesforce_session_id>
SF_INSTANCE_URL=https://data-energy-4503.my.salesforce.com
OPENAI_API_KEY=<your_openai_api_key>
```

### How to get SF_ACCESS_TOKEN (Salesforce Session ID)

1. Log in to Salesforce in your browser
2. Open **DevTools** (F12 or Right-click → Inspect)
3. Go to the **Application** tab → **Cookies**
4. Find the cookie named `sid` (Session ID)
5. Copy its value and paste it as `SF_ACCESS_TOKEN` in `.env`

**Important:** Session IDs expire after inactivity. If the script fails with a session error, get a fresh session ID from your browser cookies.

## Setup

1. Activate your virtual environment:

   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

2. Install dependencies from the pinned versions file:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Confirm the installed versions are fixed in `requirements.txt`:

   - `python-dotenv==1.2.2`
   - `simple-salesforce==1.12.9`
   - `langchain==1.3.11`
   - `langchain-core==1.4.8`
   - `langchain-openai==1.3.3`
   - `openai==2.44.0`
   - `duckduckgo-search==8.1.1`
   - `requests==2.31.0`

## Run

```powershell
python .\agent.py
```

## Example Output

```
Connecting to Salesforce at https://data-energy-XXXX.my.salesforce.com...
Salesforce connection successful.
Found existing Account for HubSpot: 001hm000002pazuAAA
Found existing Opportunity for HubSpot: 006hm000000AeAfAAK
Found existing Account for Zendesk: 001hm000002pb4PAAQ
Found existing Opportunity for Zendesk: 006hm000000AeCHAA0
Found existing Account for Twilio: 001hm000002pb61AAA
Found existing Opportunity for Twilio: 006hm000000AeDtAAK
Found existing Account for ServiceNow: 001hm000002pb7dAAA
Found existing Opportunity for ServiceNow: 006hm000000AeFVAA0
Found existing Account for Snowflake: 001hm000002pb9FAAQ
Found existing Opportunity for Snowflake: 006hm000000AeH7AAK
Found existing Account for Databricks: 001hm000002pbArAAI
Found existing Opportunity for Databricks: 006hm000000AeIjAAK
Found existing Account for MongoDB: 001hm000002pb9GAAQ
Found existing Opportunity for MongoDB: 006hm000000AeKLAA0
Found existing Account for Stripe: 001hm000002pbCTAAY
Found existing Opportunity for Stripe: 006hm000000AdRJAA0
Pulling opportunities back from Salesforce...
Retrieved 8 opportunity records.
Searching DuckDuckGo for: Stripe recent news
Updated Opportunity 006hm000000AdRJAA0 with score 7.
Searching DuckDuckGo for: HubSpot recent news
Updated Opportunity 006hm000000AeAfAAK with score 4.
Searching DuckDuckGo for: Zendesk recent news
Updated Opportunity 006hm000000AeCHAA0 with score 5.
Searching DuckDuckGo for: Twilio recent news
Updated Opportunity 006hm000000AeDtAAK with score 6.
Searching DuckDuckGo for: ServiceNow recent news
Updated Opportunity 006hm000000AeFVAA0 with score 6.
Searching DuckDuckGo for: Snowflake recent news
Updated Opportunity 006hm000000AeH7AAK with score 4.
Searching DuckDuckGo for: Databricks recent news
Updated Opportunity 006hm000000AeIjAAK with score 6.
Searching DuckDuckGo for: MongoDB recent news
Updated Opportunity 006hm000000AeKLAA0 with score 4.
Deal intelligence update complete.
```

## What it does

- Connects to Salesforce using the `.env` credentials
- Creates Accounts for:
  - HubSpot, Zendesk, Twilio, ServiceNow, Snowflake, Databricks, MongoDB, Stripe
- Creates Opportunities for each Account if not already present
- Fetches Opportunities from Salesforce
- Searches DuckDuckGo for recent news per company
- Uses GPT-4o via LangChain to create a deal health score and summary
- Writes score and summary into Salesforce Opportunity fields:
  - `AI_Deal_Health_Score__c`
  - `AI_Deal_Health_Summary__c`

## Notes

- Use the `venv` environment to avoid global package conflicts.
- Session IDs are temporary. Refresh your browser session if the script fails.
- If any custom fields are missing in Salesforce, create them first with the exact API names listed above.
