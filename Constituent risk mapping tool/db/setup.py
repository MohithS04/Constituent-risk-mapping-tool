"""
Database Setup Script
Creates and seeds the constituent_risk.db SQLite database
with 120 constituents and 45 risk scenarios.
Auto-runs on first app launch if DB doesn't exist.
"""

import sqlite3
import os
import random
import sys

# Add parent dir so we can import risk_engine
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from faker import Faker
from risk_engine import calculate_risk_score, classify_risk_tier

fake = Faker()
Faker.seed(42)
random.seed(42)

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "constituent_risk.db")

DEPARTMENTS = [
    "Annual Giving",
    "Alumni Relations",
    "Major Gifts",
    "Planned Giving",
    "Corporate Partnerships",
]

RISK_SCENARIOS = [
    # --- ENGAGEMENT RISK (weight 7) ---
    ("No contact in 180+ days", "Engagement Risk", 7, "Constituent has not been contacted by any staff member in over 180 days, indicating potential disengagement."),
    ("Engagement score below 20", "Engagement Risk", 7, "Constituent's overall engagement score has fallen below 20 out of 100, signaling very low involvement."),
    ("Missed 3 or more outreach attempts", "Engagement Risk", 7, "Staff have attempted to reach this constituent at least 3 times without a response."),
    ("Declined last 2 fundraising appeals", "Engagement Risk", 7, "Constituent explicitly declined participation in the last 2 fundraising campaigns."),
    ("Never attended a university event", "Engagement Risk", 7, "No record of this constituent ever attending a university-sponsored event."),
    ("Unsubscribed from email list", "Engagement Risk", 7, "Constituent has opted out of all email communications from the university."),
    ("No gift in 5 or more years", "Engagement Risk", 7, "Constituent has not made any gift or donation in the last 5 fiscal years."),
    ("Lapsed major donor (gave over 1000 previously)", "Engagement Risk", 7, "Previously contributed over $1,000 but has not given recently, indicating donor lapse."),
    ("Email hard bounce on file", "Engagement Risk", 7, "The email address on file has returned a hard bounce, suggesting it is no longer valid."),

    # --- COMPLIANCE RISK (weight 9) ---
    ("Missing primary contact information", "Compliance Risk", 9, "Essential contact fields (phone, email, or mailing address) are missing from the record."),
    ("Address not updated in 3 or more years", "Compliance Risk", 9, "The mailing address has not been verified or updated in over 3 years."),
    ("Opted out of all communications", "Compliance Risk", 9, "Constituent has formally requested no further communications of any type."),
    ("Incomplete demographic record", "Compliance Risk", 9, "Key demographic fields are missing, making segmentation and outreach unreliable."),
    ("GDPR or privacy flag on record", "Compliance Risk", 9, "A privacy regulation flag exists on this record requiring special data handling procedures."),
    ("Duplicate record suspected", "Compliance Risk", 9, "This record may be a duplicate of another constituent record in the system."),
    ("Deceased flag pending verification", "Compliance Risk", 9, "A deceased flag has been raised but has not yet been verified, requiring immediate attention."),
    ("Legal hold on account", "Compliance Risk", 9, "This account is under a legal hold and requires careful handling before any outreach."),
    ("Do-not-contact request on file", "Compliance Risk", 9, "Constituent has explicitly requested not to be contacted for any reason."),

    # --- GIVING RISK (weight 8) ---
    ("Consecutive giving streak broken", "Giving Risk", 8, "Constituent had a consecutive annual giving streak that has now been broken."),
    ("Gift amount declined 50%+ year-over-year", "Giving Risk", 8, "The most recent gift was 50% or more lower than the previous year's contribution."),
    ("No gift in current fiscal year", "Giving Risk", 8, "Constituent has not made any gift during the current fiscal year."),
    ("Pledge balance outstanding over 12 months", "Giving Risk", 8, "An outstanding pledge balance has remained unpaid for more than 12 months."),
    ("Downgraded giving level", "Giving Risk", 8, "Constituent has moved to a lower giving level compared to prior years."),
    ("Stopped recurring gift", "Giving Risk", 8, "A previously recurring gift (monthly/quarterly) has been cancelled or lapsed."),
    ("Major gift prospect not yet solicited", "Giving Risk", 8, "Identified as a major gift prospect but no solicitation has been made yet."),
    ("Donor advised fund inactive", "Giving Risk", 8, "The donor's advised fund has shown no activity in the recent period."),
    ("Matching gift opportunity missed", "Giving Risk", 8, "A corporate matching gift opportunity was identified but not pursued."),

    # --- COMMUNICATION RISK (weight 6) ---
    ("Email open rate below 10%", "Communication Risk", 6, "Constituent opens fewer than 10% of emails sent, indicating communications are not reaching them."),
    ("No response to last 3 emails", "Communication Risk", 6, "The last 3 email communications received no response or engagement."),
    ("Preferred communication channel unknown", "Communication Risk", 6, "No preferred communication channel has been recorded for this constituent."),
    ("Event invitation with no RSVP", "Communication Risk", 6, "Constituent was invited to a recent event but did not RSVP."),
    ("Social media engagement dropped", "Communication Risk", 6, "Constituent's social media interactions with university content have significantly decreased."),
    ("Newsletter unsubscribe", "Communication Risk", 6, "Constituent has unsubscribed from the university newsletter."),
    ("Phone number disconnected", "Communication Risk", 6, "The phone number on file appears to be disconnected or no longer in service."),
    ("Mail returned undeliverable", "Communication Risk", 6, "Physical mail sent to this constituent was returned as undeliverable."),
    ("No acknowledgment of last gift", "Communication Risk", 6, "The constituent's most recent gift was not properly acknowledged by the office."),

    # --- STEWARDSHIP RISK (weight 5) ---
    ("No thank-you sent within 48 hours", "Stewardship Risk", 5, "A gift was received but no thank-you communication was sent within the 48-hour standard."),
    ("Impact report not shared with donor", "Stewardship Risk", 5, "The annual impact report has not been shared with this donor."),
    ("Endowment report overdue", "Stewardship Risk", 5, "The endowment performance report for this donor is overdue."),
    ("Donor recognition missing from published list", "Stewardship Risk", 5, "This donor's name was omitted from the published recognition list."),
    ("Stewardship event not attended", "Stewardship Risk", 5, "Constituent was invited to a stewardship event but did not attend."),
    ("No personal touchpoint in 12+ months", "Stewardship Risk", 5, "No personal contact (call, visit, handwritten note) has been made in over 12 months."),
    ("Gift intention not followed up", "Stewardship Risk", 5, "Constituent expressed intent to give but no follow-up was conducted."),
    ("Naming opportunity commitment pending", "Stewardship Risk", 5, "A naming opportunity commitment is pending completion or fulfillment."),
    ("Volunteer engagement lapsed", "Stewardship Risk", 5, "Constituent was previously an active volunteer but participation has lapsed."),
]


def create_database():
    """Create tables and seed all data."""
    # Remove existing DB for clean setup
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # --- Create tables ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS constituents (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            email TEXT NOT NULL,
            grad_year INTEGER NOT NULL,
            engagement_score INTEGER NOT NULL,
            last_contact_days INTEGER NOT NULL,
            gift_count INTEGER NOT NULL,
            total_giving REAL NOT NULL,
            last_gift_date TEXT,
            compliance_flag INTEGER NOT NULL DEFAULT 0,
            risk_score REAL NOT NULL DEFAULT 0,
            risk_tier TEXT NOT NULL DEFAULT 'Low'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS risk_scenarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_name TEXT NOT NULL,
            category TEXT NOT NULL,
            weight INTEGER NOT NULL,
            description TEXT NOT NULL
        )
    """)

    # --- Seed risk_scenarios ---
    for name, category, weight, description in RISK_SCENARIOS:
        cursor.execute(
            "INSERT INTO risk_scenarios (scenario_name, category, weight, description) VALUES (?, ?, ?, ?)",
            (name, category, weight, description),
        )

    # --- Seed constituents ---
    used_emails = set()
    for i in range(1, 121):
        name = fake.name()
        department = random.choice(DEPARTMENTS)
        
        # Create realistic email
        email_base = name.lower().replace(" ", ".").replace("'", "")
        email = f"{email_base}@{fake.free_email_domain()}"
        while email in used_emails:
            email = f"{email_base}{random.randint(1,99)}@{fake.free_email_domain()}"
        used_emails.add(email)

        grad_year = random.randint(1975, 2022)
        
        # Create varied engagement profiles
        profile = random.choices(
            ["disengaged", "at_risk", "moderate", "engaged", "highly_engaged"],
            weights=[15, 20, 30, 25, 10],
            k=1,
        )[0]

        if profile == "disengaged":
            engagement_score = random.randint(0, 15)
            last_contact_days = random.randint(300, 900)
            gift_count = random.randint(0, 2)
            total_giving = round(random.uniform(0, 500), 2)
            compliance_flag = random.choices([0, 1], weights=[40, 60])[0]
        elif profile == "at_risk":
            engagement_score = random.randint(15, 35)
            last_contact_days = random.randint(120, 500)
            gift_count = random.randint(1, 5)
            total_giving = round(random.uniform(100, 5000), 2)
            compliance_flag = random.choices([0, 1], weights=[60, 40])[0]
        elif profile == "moderate":
            engagement_score = random.randint(30, 60)
            last_contact_days = random.randint(30, 200)
            gift_count = random.randint(2, 10)
            total_giving = round(random.uniform(500, 15000), 2)
            compliance_flag = random.choices([0, 1], weights=[80, 20])[0]
        elif profile == "engaged":
            engagement_score = random.randint(55, 85)
            last_contact_days = random.randint(5, 90)
            gift_count = random.randint(5, 20)
            total_giving = round(random.uniform(2000, 50000), 2)
            compliance_flag = random.choices([0, 1], weights=[90, 10])[0]
        else:  # highly_engaged
            engagement_score = random.randint(80, 100)
            last_contact_days = random.randint(0, 30)
            gift_count = random.randint(10, 40)
            total_giving = round(random.uniform(10000, 250000), 2)
            compliance_flag = 0

        # Generate last_gift_date
        if gift_count == 0:
            last_gift_date = None
        else:
            days_ago = random.randint(0, min(last_contact_days + 200, 2500))
            from datetime import date, timedelta
            last_gift_date = (date.today() - timedelta(days=days_ago)).strftime("%Y-%m-%d")

        # Calculate risk score and tier
        constituent_data = {
            "engagement_score": engagement_score,
            "last_contact_days": last_contact_days,
            "gift_count": gift_count,
            "total_giving": total_giving,
            "last_gift_date": last_gift_date,
            "compliance_flag": compliance_flag,
        }
        risk_score = calculate_risk_score(constituent_data)
        risk_tier = classify_risk_tier(risk_score)

        cursor.execute(
            """INSERT INTO constituents 
            (id, name, department, email, grad_year, engagement_score, 
             last_contact_days, gift_count, total_giving, last_gift_date, 
             compliance_flag, risk_score, risk_tier)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (i, name, department, email, grad_year, engagement_score,
             last_contact_days, gift_count, total_giving, last_gift_date,
             compliance_flag, risk_score, risk_tier),
        )

    conn.commit()
    conn.close()
    print(f"✅ Database created at {DB_PATH}")
    print(f"   → 120 constituents seeded")
    print(f"   → 45 risk scenarios seeded")


if __name__ == "__main__":
    create_database()
