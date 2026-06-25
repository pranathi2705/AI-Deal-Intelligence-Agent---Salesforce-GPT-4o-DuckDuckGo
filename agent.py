import os
import re
from datetime import date, timedelta

import requests
from dotenv import load_dotenv
from ddgs import DDGS
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from simple_salesforce import Salesforce, SalesforceMalformedRequest

# Load environment variables from .env
load_dotenv()
SF_ACCESS_TOKEN = os.getenv("SF_ACCESS_TOKEN")
SF_INSTANCE_URL = os.getenv("SF_INSTANCE_URL")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

COMPANIES = [
    "HubSpot",
    "Zendesk",
    "Twilio",
    "ServiceNow",
    "Snowflake",
    "Databricks",
    "MongoDB",
    "Stripe",
]

OPPORTUNITY_TEMPLATE = {
    "StageName": "Prospecting",
    "CloseDate": (date.today() + timedelta(days=45)).isoformat(),
    "Amount": 90000,
    "Probability": 25,
    "Type": "New Business",
}

CUSTOM_FIELDS = {
    "score": "AI_Deal_Health_Score__c",
    "summary": "AI_Deal_Health_Summary__c",
}


def require_env_vars():
    missing = [
        name for name, value in [
            ("OPENAI_API_KEY", OPENAI_API_KEY),
        ]
        if not value
    ]
    if missing:
        raise EnvironmentError(
            f"Missing environment variables: {', '.join(missing)}."
        )


def connect_salesforce():
    require_env_vars()
    
    if not SF_ACCESS_TOKEN or not SF_INSTANCE_URL:
        raise EnvironmentError(
            "Salesforce session authentication is required.\n"
            "Set these environment variables in .env:\n"
            "  SF_ACCESS_TOKEN=<session_id>\n"
            "  SF_INSTANCE_URL=https://data-energy-4503.my.salesforce.com\n\n"
            "To get a session ID: Log in to Salesforce, open browser DevTools, "
            "find the 'sid' cookie, and paste its value as SF_ACCESS_TOKEN."
        )
    
    print(f"Connecting to Salesforce at {SF_INSTANCE_URL}...")
    try:
        sf = Salesforce(
            session_id=SF_ACCESS_TOKEN,
            instance_url=SF_INSTANCE_URL,
        )
        print("Salesforce connection successful.")
        return sf
    except Exception as exc:
        raise EnvironmentError(
            f"Salesforce connection failed: {exc}\n"
            "Verify that SF_ACCESS_TOKEN and SF_INSTANCE_URL are correct and the session is still valid."
        ) from exc


def connect_openai():
    require_env_vars()
    llm = ChatOpenAI(
        openai_api_key=OPENAI_API_KEY,
        model_name="gpt-4o",
        temperature=0.0,
        verbose=False,
    )
    return llm


def create_or_get_account(sf, company_name):
    escaped_name = company_name.replace("'", "\\'")
    query = (
        f"SELECT Id, Name FROM Account WHERE Name = '{escaped_name}' LIMIT 1"
    )
    result = sf.query(query)
    if result["totalSize"] > 0:
        account_id = result["records"][0]["Id"]
        print(f"Found existing Account for {company_name}: {account_id}")
        return account_id

    print(f"Creating Account for {company_name}...")
    account_data = {
        "Name": company_name,
        "Website": f"https://www.{company_name.lower().replace(' ', '')}.com",
        "Description": f"AI intelligence account for {company_name} deal scoring.",
    }
    created = sf.Account.create(account_data)
    account_id = created.get("id")
    print(f"Created Account {company_name}: {account_id}")
    return account_id


def create_or_get_opportunity(sf, company_name, account_id):
    query = (
        f"SELECT Id, Name FROM Opportunity WHERE Name = '{company_name} Opportunity' AND AccountId = '{account_id}' LIMIT 1"
    )
    result = sf.query(query)
    if result["totalSize"] > 0:
        opp_id = result["records"][0]["Id"]
        print(f"Found existing Opportunity for {company_name}: {opp_id}")
        return opp_id

    print(f"Creating Opportunity for {company_name}...")
    opportunity_data = {
        "Name": f"{company_name} Opportunity",
        "AccountId": account_id,
        "StageName": OPPORTUNITY_TEMPLATE["StageName"],
        "CloseDate": OPPORTUNITY_TEMPLATE["CloseDate"],
        "Amount": OPPORTUNITY_TEMPLATE["Amount"],
        "Probability": OPPORTUNITY_TEMPLATE["Probability"],
        "Type": OPPORTUNITY_TEMPLATE["Type"],
    }
    created = sf.Opportunity.create(opportunity_data)
    opp_id = created.get("id")
    print(f"Created Opportunity {company_name}: {opp_id}")
    return opp_id


def get_opportunities(sf, account_ids):
    if not account_ids:
        return []
    ids_literal = ",".join([f"'{acct_id}'" for acct_id in account_ids])
    soql = (
        "SELECT Id, Name, StageName, CloseDate, Amount, Probability, AccountId, Account.Name "
        f"FROM Opportunity WHERE AccountId IN ({ids_literal})"
    )
    result = sf.query(soql)
    return result.get("records", [])


def fetch_recent_news(company_name, max_results=3):
    query = f"{company_name} recent news"
    print(f"Searching DuckDuckGo for: {query}")
    try:
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=max_results)
    except Exception as exc:
        print(f"DuckDuckGo search failed for {company_name}: {exc}")
        return []

    news_items = []
    if not results:
        return news_items

    for entry in results[:max_results]:
        title = entry.get("title") or entry.get("heading") or "No title"
        href = entry.get("href") or entry.get("link") or entry.get("url") or ""
        snippet = entry.get("body") or entry.get("snippet") or entry.get("text") or ""
        news_items.append({"title": title, "url": href, "snippet": snippet})

    return news_items


def build_prompt(opportunity, account_name, news_items):
    news_summary = "\n".join(
        [f"- {item['title']} ({item['url']}): {item['snippet']}" for item in news_items]
    )
    if not news_summary:
        news_summary = "No recent news found for this company."

    prompt = (
        "You are a deal intelligence assistant. Use the sales opportunity data and recent news to generate an objective deal health score from 1 to 10, "
        "and provide concise reasoning. Do not invent unrelated details. "
        "Return the answer in plain text with a numeric score and a short summary.\n\n"
        "Opportunity details:\n"
        f"- Company: {account_name}\n"
        f"- Opportunity Name: {opportunity.get('Name')}\n"
        f"- Stage: {opportunity.get('StageName')}\n"
        f"- Close Date: {opportunity.get('CloseDate')}\n"
        f"- Amount: {opportunity.get('Amount')}\n"
        f"- Probability: {opportunity.get('Probability')}\n"
        "\nRecent news:\n"
        f"{news_summary}\n\n"
        "Answer like this:\n"
        "Deal health score: <integer 1-10>\n"
        "Deal health summary: <explanation>"
    )
    return prompt


def parse_score_and_summary(response_text):
    score = None
    summary = response_text.strip()
    score_match = re.search(r"\b([1-9]|10)\b", response_text)
    if score_match:
        score = int(score_match.group(1))
        if score < 1 or score > 10:
            score = None
    if not score:
        score = 5
    return score, summary


def generate_deal_health(llm, opportunity, account_name, news_items):
    prompt = build_prompt(opportunity, account_name, news_items)
    messages = [
        SystemMessage(content="You are a deal health scoring assistant."),
        HumanMessage(content=prompt),
    ]
    response = llm.invoke(messages)
    text = response.content if hasattr(response, "content") else str(response)
    score, summary = parse_score_and_summary(text)
    return score, summary


def update_opportunity_fields(sf, opportunity_id, score, summary):
    fields = {
        CUSTOM_FIELDS["score"]: score,
        CUSTOM_FIELDS["summary"]: summary,
    }
    try:
        sf.Opportunity.update(opportunity_id, fields)
        print(f"Updated Opportunity {opportunity_id} with score {score}.")
    except SalesforceMalformedRequest as exc:
        print(f"Failed to update Opportunity {opportunity_id}: {exc}")


def main():
    sf = connect_salesforce()
    llm = connect_openai()

    created_account_ids = []
    for company in COMPANIES:
        account_id = create_or_get_account(sf, company)
        created_account_ids.append(account_id)
        create_or_get_opportunity(sf, company, account_id)

    print("Pulling opportunities back from Salesforce...")
    opportunities = get_opportunities(sf, created_account_ids)
    print(f"Retrieved {len(opportunities)} opportunity records.")

    for opp in opportunities:
        account_name = opp.get("Account", {}).get("Name") or "Unknown"
        news_items = fetch_recent_news(account_name)
        score, summary = generate_deal_health(llm, opp, account_name, news_items)
        update_opportunity_fields(sf, opp.get("Id"), score, summary)

    print("Deal intelligence update complete.")


if __name__ == "__main__":
    main()
