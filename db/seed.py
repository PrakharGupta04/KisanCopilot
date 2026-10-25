"""
Seed script to initialize database tables and populate 5 synthetic farmer scenarios,
KCC accounts, PMFBY scheme rules, and cached Mandi prices.
"""
from datetime import date, datetime, timedelta
import uuid
from sqlalchemy import text
from db.database import Base, sync_engine, SyncSessionLocal
from db.models import Farmer, KCCAccount, Repayment, MandiPrice, PMFBYScheme, AuditRun


def reset_and_seed():
    print("Dropping existing tables and recreating schema...")
    Base.metadata.drop_all(bind=sync_engine)
    Base.metadata.create_all(bind=sync_engine)

    session = SyncSessionLocal()
    try:
        print("Inserting 5 synthetic farmer profiles...")
        # Fixed UUIDs for predictable testing and evaluation runs
        farmer_ids = [
            uuid.UUID("11111111-1111-1111-1111-111111111111"),
            uuid.UUID("22222222-2222-2222-2222-222222222222"),
            uuid.UUID("33333333-3333-3333-3333-333333333333"),
            uuid.UUID("44444444-4444-4444-4444-444444444444"),
            uuid.UUID("55555555-5555-5555-5555-555555555555"),
        ]

        f1 = Farmer(
            farmer_id=farmer_ids[0],
            name="Ramesh Kumar (Synthetic)",
            village="Daurala",
            district="Meerut",
            state="Uttar Pradesh",
            lat=28.9845,
            lon=77.7064,
            land_area_ha=1.5,
            primary_crop="Wheat",
            secondary_crop="Sugarcane",
            soil_type="Alluvial",
            irrigation_type="Tube Well",
        )
        f2 = Farmer(
            farmer_id=farmer_ids[1],
            name="Gurpreet Singh (Synthetic)",
            village="Samrala",
            district="Ludhiana",
            state="Punjab",
            lat=30.9010,
            lon=75.8573,
            land_area_ha=2.2,
            primary_crop="Paddy",
            secondary_crop="Wheat",
            soil_type="Clay Loam",
            irrigation_type="Canal + Tube Well",
        )
        f3 = Farmer(
            farmer_id=farmer_ids[2],
            name="Santosh Patil (Synthetic)",
            village="Kalmeshwar",
            district="Nagpur",
            state="Maharashtra",
            lat=21.1458,
            lon=79.0882,
            land_area_ha=1.8,
            primary_crop="Cotton",
            secondary_crop="Soybean",
            soil_type="Black Cotton Soil",
            irrigation_type="Rainfed/Borewell",
        )
        f4 = Farmer(
            farmer_id=farmer_ids[3],
            name="Kailash Meena (Synthetic)",
            village="Bassi",
            district="Jaipur",
            state="Rajasthan",
            lat=26.9124,
            lon=75.7873,
            land_area_ha=1.2,
            primary_crop="Maize",
            secondary_crop="Mustard",
            soil_type="Sandy Loam",
            irrigation_type="Drip/Borewell",
        )
        f5 = Farmer(
            farmer_id=farmer_ids[4],
            name="Bijoy Mahto (Synthetic)",
            village="Danapur",
            district="Patna",
            state="Bihar",
            lat=25.5941,
            lon=85.1376,
            land_area_ha=0.9,
            primary_crop="Wheat",
            secondary_crop="Gram",
            soil_type="Alluvial Loamy",
            irrigation_type="Tube Well",
        )
        session.add_all([f1, f2, f3, f4, f5])
        session.flush()

        print("Inserting synthetic KCC accounts...")
        today = date.today()
        kcc1 = KCCAccount(
            farmer_id=f1.farmer_id,
            account_number="KCC-SYN-UP-001",
            bank_name="State Bank of India",
            sanctioned_limit=150000.00,
            outstanding=30000.00,
            interest_rate_pct=7.0,
            renewal_due_date=today + timedelta(days=120),
            overdue_days=0,
            collateral_type="Hypothecation of Crops",
        )
        kcc2 = KCCAccount(
            farmer_id=f2.farmer_id,
            account_number="KCC-SYN-PB-002",
            bank_name="Punjab National Bank",
            sanctioned_limit=250000.00,
            outstanding=150000.00,
            interest_rate_pct=7.0,
            renewal_due_date=today + timedelta(days=45),
            overdue_days=0,
            collateral_type="Land Mortgage",
        )
        kcc3 = KCCAccount(
            farmer_id=f3.farmer_id,
            account_number="KCC-SYN-MH-003",
            bank_name="Bank of Maharashtra",
            sanctioned_limit=180000.00,
            outstanding=171000.00,  # 95% utilization
            interest_rate_pct=7.0,
            renewal_due_date=today + timedelta(days=5),  # Urgent!
            overdue_days=0,
            collateral_type="Hypothecation of Crops",
        )
        kcc4 = KCCAccount(
            farmer_id=f4.farmer_id,
            account_number="KCC-SYN-RJ-004",
            bank_name="Baroda Rajasthan Kshetriya Gramin Bank",
            sanctioned_limit=120000.00,
            outstanding=125000.00,  # Over-limit
            interest_rate_pct=11.5,
            renewal_due_date=today - timedelta(days=45),  # Overdue!
            overdue_days=45,
            collateral_type="Land Mortgage",
        )
        kcc5 = KCCAccount(
            farmer_id=f5.farmer_id,
            account_number="KCC-SYN-BR-005",
            bank_name="Uttar Bihar Gramin Bank",
            sanctioned_limit=90000.00,
            outstanding=15000.00,
            interest_rate_pct=7.0,
            renewal_due_date=today + timedelta(days=180),
            overdue_days=0,
            collateral_type="Hypothecation of Crops",
        )
        session.add_all([kcc1, kcc2, kcc3, kcc4, kcc5])
        session.flush()

        print("Inserting PMFBY official notification scheme benchmarks...")
        schemes = [
            PMFBYScheme(
                state="Uttar Pradesh",
                crop="Wheat",
                season="Rabi",
                premium_pct=1.5,
                sum_insured_per_ha=55000.00,
                notification_year="2024-25",
            ),
            PMFBYScheme(
                state="Punjab",
                crop="Paddy",
                season="Kharif",
                premium_pct=2.0,
                sum_insured_per_ha=60000.00,
                notification_year="2024-25",
            ),
            PMFBYScheme(
                state="Maharashtra",
                crop="Cotton",
                season="Kharif",
                premium_pct=5.0,
                sum_insured_per_ha=48000.00,
                notification_year="2024-25",
            ),
            PMFBYScheme(
                state="Rajasthan",
                crop="Maize",
                season="Kharif",
                premium_pct=2.0,
                sum_insured_per_ha=38000.00,
                notification_year="2024-25",
            ),
            PMFBYScheme(
                state="Bihar",
                crop="Wheat",
                season="Rabi",
                premium_pct=1.5,
                sum_insured_per_ha=50000.00,
                notification_year="2024-25",
            ),
        ]
        session.add_all(schemes)

        print("Inserting cached Mandi prices...")
        yesterday = today - timedelta(days=1)
        prices = [
            # Meerut / Wheat
            MandiPrice(state="Uttar Pradesh", district="Meerut", market="Meerut", commodity="Wheat", min_price=2275, max_price=2350, modal_price=2320, arrival_date=yesterday, data_source="CACHED"),
            MandiPrice(state="Uttar Pradesh", district="Hapur", market="Hapur", commodity="Wheat", min_price=2300, max_price=2380, modal_price=2360, arrival_date=yesterday, data_source="CACHED"),
            MandiPrice(state="Uttar Pradesh", district="Muzaffarnagar", market="Muzaffarnagar", commodity="Wheat", min_price=2250, max_price=2325, modal_price=2300, arrival_date=yesterday, data_source="CACHED"),
            # Ludhiana / Paddy
            MandiPrice(state="Punjab", district="Ludhiana", market="Ludhiana", commodity="Paddy", min_price=2183, max_price=2250, modal_price=2220, arrival_date=yesterday, data_source="CACHED"),
            MandiPrice(state="Punjab", district="Ludhiana", market="Khanna", commodity="Paddy", min_price=2200, max_price=2280, modal_price=2260, arrival_date=yesterday, data_source="CACHED"),
            # Nagpur / Cotton
            MandiPrice(state="Maharashtra", district="Nagpur", market="Nagpur APMC", commodity="Cotton", min_price=6800, max_price=7400, modal_price=7150, arrival_date=yesterday, data_source="CACHED"),
            MandiPrice(state="Maharashtra", district="Nagpur", market="Katol", commodity="Cotton", min_price=6750, max_price=7300, modal_price=7050, arrival_date=yesterday, data_source="CACHED"),
            # Jaipur / Maize
            MandiPrice(state="Rajasthan", district="Jaipur", market="Muhana", commodity="Maize", min_price=2050, max_price=2200, modal_price=2150, arrival_date=yesterday, data_source="CACHED"),
            MandiPrice(state="Rajasthan", district="Jaipur", market="Chomu", commodity="Maize", min_price=2000, max_price=2150, modal_price=2100, arrival_date=yesterday, data_source="CACHED"),
            # Patna / Wheat
            MandiPrice(state="Bihar", district="Patna", market="Patna City", commodity="Wheat", min_price=2200, max_price=2300, modal_price=2260, arrival_date=yesterday, data_source="CACHED"),
            MandiPrice(state="Bihar", district="Patna", market="Fatuha", commodity="Wheat", min_price=2180, max_price=2270, modal_price=2240, arrival_date=yesterday, data_source="CACHED"),
        ]
        session.add_all(prices)

        session.commit()
        print("Database initialized and seeded successfully with 5 synthetic profiles!")
    except Exception as e:
        session.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    reset_and_seed()
