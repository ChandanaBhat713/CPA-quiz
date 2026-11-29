TOPICS = {
    "F1": "Financial Reporting",
    "F2": "Financial Reporting and Disclosures",
    "F3": "Assets and Related Topics",
    "F4": "Liabilities",
    "F5": "Investments, Statement of Cash Flows, and Income Taxes",
    "F6": "NFP Accounting and Governmental Accounting",
}


def topic_name_for_code(topic_code: str, stored_name: str | None = None) -> str:
    """Return the human-readable topic name without exposing its internal code."""
    if stored_name and stored_name != topic_code:
        return stored_name
    return TOPICS.get(topic_code, stored_name or topic_code)
