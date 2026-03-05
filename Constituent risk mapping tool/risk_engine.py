"""
Risk Engine Module
Calculates risk scores, classifies tiers, and matches risk scenarios
for constituent records.
"""

import datetime


def calculate_risk_score(constituent: dict) -> float:
    """
    Calculate a composite risk score (0-100) for a constituent.
    
    Factors and weights:
      - Engagement score (inverted)     : 25%
      - Last contact days               : 20%
      - Gift frequency / count          : 15%
      - Total giving decline potential   : 15%
      - Compliance flag                  : 15%
      - Recency of last gift            : 10%
    """
    score = 0.0

    # --- Engagement risk (25%) ---
    # Lower engagement score → higher risk
    engagement = constituent.get("engagement_score", 50)
    engagement_risk = max(0, min(100, 100 - engagement))
    score += engagement_risk * 0.25

    # --- Last contact days risk (20%) ---
    last_contact = constituent.get("last_contact_days", 0)
    if last_contact >= 365:
        contact_risk = 100
    elif last_contact >= 180:
        contact_risk = 70 + (last_contact - 180) / (365 - 180) * 30
    elif last_contact >= 90:
        contact_risk = 40 + (last_contact - 90) / (180 - 90) * 30
    else:
        contact_risk = last_contact / 90 * 40
    score += contact_risk * 0.20

    # --- Gift count risk (15%) ---
    gift_count = constituent.get("gift_count", 0)
    if gift_count == 0:
        gift_risk = 100
    elif gift_count <= 2:
        gift_risk = 70
    elif gift_count <= 5:
        gift_risk = 40
    elif gift_count <= 10:
        gift_risk = 20
    else:
        gift_risk = 5
    score += gift_risk * 0.15

    # --- Total giving risk (15%) ---
    total_giving = constituent.get("total_giving", 0)
    if total_giving == 0:
        giving_risk = 100
    elif total_giving < 500:
        giving_risk = 70
    elif total_giving < 5000:
        giving_risk = 40
    elif total_giving < 25000:
        giving_risk = 20
    else:
        giving_risk = 5
    score += giving_risk * 0.15

    # --- Compliance risk (15%) ---
    compliance = constituent.get("compliance_flag", 0)
    compliance_risk = 100 if compliance == 1 else 0
    score += compliance_risk * 0.15

    # --- Last gift recency risk (10%) ---
    last_gift_date = constituent.get("last_gift_date", None)
    if last_gift_date is None or last_gift_date == "" or last_gift_date == "NULL":
        gift_recency_risk = 100
    else:
        try:
            if isinstance(last_gift_date, str):
                last_gift = datetime.datetime.strptime(last_gift_date, "%Y-%m-%d").date()
            else:
                last_gift = last_gift_date
            days_since_gift = (datetime.date.today() - last_gift).days
            if days_since_gift > 1095:  # 3+ years
                gift_recency_risk = 100
            elif days_since_gift > 730:  # 2-3 years
                gift_recency_risk = 70
            elif days_since_gift > 365:  # 1-2 years
                gift_recency_risk = 40
            else:
                gift_recency_risk = max(0, days_since_gift / 365 * 30)
        except (ValueError, TypeError):
            gift_recency_risk = 80

    score += gift_recency_risk * 0.10

    return round(min(100, max(0, score)), 2)


def classify_risk_tier(score: float) -> str:
    """Classify a risk score into a tier."""
    if score >= 75:
        return "Critical"
    elif score >= 50:
        return "High"
    elif score >= 25:
        return "Medium"
    else:
        return "Low"


def match_risk_scenarios(constituent: dict, scenarios: list[dict]) -> list[dict]:
    """
    Match applicable risk scenarios to a constituent based on their data.
    Returns list of matching scenario dicts.
    """
    matched = []

    engagement = constituent.get("engagement_score", 50)
    last_contact = constituent.get("last_contact_days", 0)
    gift_count = constituent.get("gift_count", 0)
    total_giving = constituent.get("total_giving", 0)
    compliance = constituent.get("compliance_flag", 0)
    last_gift_date = constituent.get("last_gift_date", None)
    grad_year = constituent.get("grad_year", 2000)

    for scenario in scenarios:
        name = scenario.get("scenario_name", "")
        match = False

        # --- ENGAGEMENT RISK ---
        if name == "No contact in 180+ days":
            match = last_contact >= 180
        elif name == "Engagement score below 20":
            match = engagement < 20
        elif name == "Missed 3 or more outreach attempts":
            match = last_contact >= 270 and engagement < 30
        elif name == "Declined last 2 fundraising appeals":
            match = gift_count <= 1 and engagement < 25
        elif name == "Never attended a university event":
            match = engagement < 15
        elif name == "Unsubscribed from email list":
            match = engagement < 10 and last_contact >= 365
        elif name == "No gift in 5 or more years":
            if last_gift_date and last_gift_date != "" and last_gift_date != "NULL":
                try:
                    if isinstance(last_gift_date, str):
                        lgd = datetime.datetime.strptime(last_gift_date, "%Y-%m-%d").date()
                    else:
                        lgd = last_gift_date
                    match = (datetime.date.today() - lgd).days >= 1825
                except (ValueError, TypeError):
                    match = False
            else:
                match = gift_count == 0
        elif name == "Lapsed major donor (gave over 1000 previously)":
            match = total_giving >= 1000 and last_contact >= 365
        elif name == "Email hard bounce on file":
            match = compliance == 1 and engagement < 20

        # --- COMPLIANCE RISK ---
        elif name == "Missing primary contact information":
            match = compliance == 1
        elif name == "Address not updated in 3 or more years":
            match = last_contact >= 1095 or (compliance == 1 and last_contact >= 365)
        elif name == "Opted out of all communications":
            match = engagement < 5
        elif name == "Incomplete demographic record":
            match = compliance == 1 and engagement < 30
        elif name == "GDPR or privacy flag on record":
            match = compliance == 1
        elif name == "Duplicate record suspected":
            match = compliance == 1 and engagement < 15
        elif name == "Deceased flag pending verification":
            match = compliance == 1 and last_contact >= 730
        elif name == "Legal hold on account":
            match = compliance == 1 and total_giving >= 10000
        elif name == "Do-not-contact request on file":
            match = compliance == 1 and engagement < 10

        # --- GIVING RISK ---
        elif name == "Consecutive giving streak broken":
            match = gift_count >= 3 and last_contact >= 365
        elif name == "Gift amount declined 50%+ year-over-year":
            match = total_giving > 0 and engagement < 40
        elif name == "No gift in current fiscal year":
            if last_gift_date and last_gift_date != "" and last_gift_date != "NULL":
                try:
                    if isinstance(last_gift_date, str):
                        lgd = datetime.datetime.strptime(last_gift_date, "%Y-%m-%d").date()
                    else:
                        lgd = last_gift_date
                    match = (datetime.date.today() - lgd).days >= 365
                except (ValueError, TypeError):
                    match = False
            else:
                match = True
        elif name == "Pledge balance outstanding over 12 months":
            match = total_giving >= 500 and last_contact >= 365
        elif name == "Downgraded giving level":
            match = total_giving >= 1000 and engagement < 35
        elif name == "Stopped recurring gift":
            match = gift_count >= 5 and last_contact >= 270
        elif name == "Major gift prospect not yet solicited":
            match = total_giving >= 5000 and engagement < 35
        elif name == "Donor advised fund inactive":
            match = total_giving >= 10000 and last_contact >= 545
        elif name == "Matching gift opportunity missed":
            match = gift_count >= 2 and engagement < 30

        # --- COMMUNICATION RISK ---
        elif name == "Email open rate below 10%":
            match = engagement < 20 and last_contact >= 90
        elif name == "No response to last 3 emails":
            match = last_contact >= 180 and engagement < 30
        elif name == "Preferred communication channel unknown":
            match = compliance == 1 or engagement < 15
        elif name == "Event invitation with no RSVP":
            match = last_contact >= 90 and engagement < 35
        elif name == "Social media engagement dropped":
            match = engagement < 25 and last_contact >= 120
        elif name == "Newsletter unsubscribe":
            match = engagement < 15 and last_contact >= 180
        elif name == "Phone number disconnected":
            match = compliance == 1 and last_contact >= 365
        elif name == "Mail returned undeliverable":
            match = compliance == 1 and last_contact >= 270
        elif name == "No acknowledgment of last gift":
            match = gift_count >= 1 and last_contact >= 180

        # --- STEWARDSHIP RISK ---
        elif name == "No thank-you sent within 48 hours":
            match = gift_count >= 1 and last_contact >= 120
        elif name == "Impact report not shared with donor":
            match = total_giving >= 1000 and last_contact >= 180
        elif name == "Endowment report overdue":
            match = total_giving >= 5000 and last_contact >= 365
        elif name == "Donor recognition missing from published list":
            match = total_giving >= 500 and engagement < 30
        elif name == "Stewardship event not attended":
            match = total_giving >= 1000 and engagement < 35
        elif name == "No personal touchpoint in 12+ months":
            match = last_contact >= 365
        elif name == "Gift intention not followed up":
            match = engagement >= 30 and last_contact >= 180
        elif name == "Naming opportunity commitment pending":
            match = total_giving >= 25000 and last_contact >= 270
        elif name == "Volunteer engagement lapsed":
            match = engagement < 25 and gift_count >= 2

        if match:
            matched.append(scenario)

    return matched


def get_risk_summary(constituent: dict, scenarios: list[dict]) -> dict:
    """
    Get a complete risk summary for a constituent.
    Returns dict with score, tier, matched scenarios, and category breakdown.
    """
    score = calculate_risk_score(constituent)
    tier = classify_risk_tier(score)
    matched = match_risk_scenarios(constituent, scenarios)

    category_counts = {}
    for s in matched:
        cat = s.get("category", "Unknown")
        category_counts[cat] = category_counts.get(cat, 0) + 1

    return {
        "risk_score": score,
        "risk_tier": tier,
        "matched_scenarios": matched,
        "matched_count": len(matched),
        "category_breakdown": category_counts,
    }
