# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - Load Mock Data
# MAGIC 
# MAGIC This notebook injects scalable synthetic data representing B2B Wholesale interactions into our Gold tables.

# COMMAND ----------
import pandas as pd
import datetime
import random
from pyspark.sql.functions import col

def get_dbutils():
    try:
        from pyspark.dbutils import DBUtils
        return DBUtils(spark)
    except Exception:
        return None

dbutils = get_dbutils()
if dbutils:
    # Create widgets with default values
    dbutils.widgets.text("catalog", "b2b_wholesale_agent_dev", "Catalog Name")
    dbutils.widgets.text("schema", "retail", "Schema Name")
    
    catalog_name = dbutils.widgets.get("catalog")
    schema_name = dbutils.widgets.get("schema")
else:
    # Fallbacks for local testing
    catalog_name = "b2b_wholesale_agent_dev"
    schema_name = "retail"

# Helper for truncating before load
def truncate_table(table_name):
    print(f"Truncating {catalog_name}.{schema_name}.{table_name}")
    spark.sql(f"TRUNCATE TABLE {catalog_name}.{schema_name}.{table_name}")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Wholesale Accounts & Contacts

# COMMAND ----------
# Generate 100 Accounts
bases = ["Cafe", "Diner", "Auto", "Garage", "Office", "Supplies", "Mart", "Wholesale", "Market", "Bistro"]
prefixes = ["Joe's", "Eastside", "Westside", "Metro", "City", "Central", "Valley", "Apex", "Summit", "Prime"]
segments = ["T3-Hospitality", "T3-Automotive", "T3-Retail"]
terms = ["Net 30", "Net 45", "Net 60", "CIA"]
channels = ["SMS", "Email", "WhatsApp", "Portal"]
roles = ["Owner", "Purchasing Manager", "Store Manager", "Procurement"]

accounts_data = []
contacts_data = []

for i in range(1, 101):
    acc_id = f"ACC-SMB-{i:03d}"
    seg = random.choice(segments)
    vert = "Food & Beverage" if seg == "T3-Hospitality" else "Auto Parts" if seg == "T3-Automotive" else "Office Supplies"
    
    accounts_data.append({
        "account_id": acc_id,
        "account_name": f"{random.choice(prefixes)} {random.choice(bases)} {random.randint(1,99)}",
        "segment": seg,
        "industry_vertical": vert,
        "sla_level": random.choice(["Standard", "Premium"]),
        "credit_limit_remaining": round(random.uniform(1000, 25000), 2),
        "payment_terms": random.choice(terms),
        "account_health_score": random.randint(40, 99),
        "onboarding_date": datetime.date(2022, 1, 1) + datetime.timedelta(days=random.randint(0, 1000))
    })
    
    contacts_data.append({
        "contact_id": f"CON-{i:03d}",
        "account_id": acc_id,
        "primary_contact_name": f"Contact_{i}",
        "role": random.choice(roles),
        "channel_preference": random.choice(channels),
        "opt_out_flag": False,
        "best_time_to_contact": random.choice(["Mornings", "Afternoons", "Evenings", "Tuesdays"])
    })

truncate_table("gold_account_master")
accounts_df = spark.createDataFrame(pd.DataFrame(accounts_data))
accounts_df = accounts_df.withColumn("account_health_score", col("account_health_score").cast("int"))
accounts_df.write.format("delta").mode("append").saveAsTable(f"{catalog_name}.{schema_name}.gold_account_master")

truncate_table("gold_contact_preferences")
spark.createDataFrame(pd.DataFrame(contacts_data)).write.format("delta").mode("append").saveAsTable(f"{catalog_name}.{schema_name}.gold_contact_preferences")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Products, Pricing & Inventory

# COMMAND ----------
# Generate 50 Products
categories = ["Beverage", "Fluids", "Supplies", "Consumables", "Packaging"]
tiers = ["Premium", "Value", "Standard"]
dcs = ["DC-East", "DC-West", "DC-Midwest", "DC-South"]

catalog_data = []
pricing_data = []
inventory_data = []
target_skus = []

for p in range(1, 51):
    sku = f"SKU-{p:04d}"
    target_skus.append(sku)
    cat = random.choice(categories)
    base_price = round(random.uniform(5.0, 150.0), 2)
    margin = base_price * random.uniform(0.7, 0.9)
    
    catalog_data.append({
        "sku": sku,
        "description": f"Product {cat} Generic {p}",
        "category": cat,
        "subcategory": f"Sub-{cat}",
        "substitute_group_id": f"SUB-{cat}-1",
        "is_eco_friendly": random.choice([True, False]),
        "moq": random.choice([5, 10, 24, 50]),
        "lead_time_days": random.randint(1, 7),
        "pack_size": "Case",
        "brand_tier": random.choice(tiers)
    })
    
    for seg in segments:
        pricing_data.append({
            "sku": sku,
            "segment": seg,
            "base_price": base_price,
            "margin_floor_price": round(margin, 2),
            "max_discount_pct": round(random.uniform(0.05, 0.25), 2)
        })
        
    for dc in random.sample(dcs, 2):
        inventory_data.append({
            "sku": sku,
            "dc_location": dc,
            "available_qty": random.randint(0, 5000),
            "blocked_qty": random.randint(0, 500),
            "incoming_po_qty": random.randint(0, 1000),
            "next_replenish_date": datetime.date.today() + datetime.timedelta(days=random.randint(2, 30))
        })

truncate_table("gold_product_catalog")
catalog_df = spark.createDataFrame(pd.DataFrame(catalog_data))
catalog_df = catalog_df.withColumn("moq", col("moq").cast("int")) \
                       .withColumn("lead_time_days", col("lead_time_days").cast("int"))
catalog_df.write.format("delta").mode("append").saveAsTable(f"{catalog_name}.{schema_name}.gold_product_catalog")

truncate_table("gold_price_books")
spark.createDataFrame(pd.DataFrame(pricing_data)).write.format("delta").mode("append").saveAsTable(f"{catalog_name}.{schema_name}.gold_price_books")

truncate_table("gold_inventory_atp")
inventory_df = spark.createDataFrame(pd.DataFrame(inventory_data))
inventory_df = inventory_df.withColumn("available_qty", col("available_qty").cast("int")) \
                           .withColumn("blocked_qty", col("blocked_qty").cast("int")) \
                           .withColumn("incoming_po_qty", col("incoming_po_qty").cast("int"))
inventory_df.write.format("delta").mode("append").saveAsTable(f"{catalog_name}.{schema_name}.gold_inventory_atp")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Promotions & Reorder Patterns (Triggers)

# COMMAND ----------
# Generate Promotions
promo_data = []
for i in range(1, 6):
    promo_data.append({
        "promo_id": f"PRM-2026-{i}",
        "dc_location": random.choice(dcs),
        "target_skus": random.sample(target_skus, random.randint(2, 5)),
        "discount_pct": round(random.uniform(0.05, 0.2), 2),
        "start_date": datetime.date.today(),
        "end_date": datetime.date.today() + datetime.timedelta(days=30),
        "rule_criteria": f"Seasonal Push {i}"
    })

# Generate 200 Reorder Patterns across the 100 accounts
rhythms = ["Weekly", "Bi-weekly", "Seasonal", "Monthly", "Quarterly"]
reorder_data = []

today = datetime.date.today()
for i in range(1, 201):
    acc = random.choice(accounts_data)["account_id"]
    sku = random.choice(catalog_data)["sku"]
    # 20% chance the expected date is intentionally in the past to trigger "Missed Order" anomalies
    is_anomaly = random.random() < 0.20
    next_date = today - datetime.timedelta(days=random.randint(1,10)) if is_anomaly else today + datetime.timedelta(days=random.randint(1,30))
    
    reorder_data.append({
        "account_id": acc,
        "sku": sku,
        "usual_qty": random.randint(10, 500),
        "rhythm_type": random.choice(rhythms),
        "last_order_date": today - datetime.timedelta(days=random.randint(7,90)),
        "next_expected_date": next_date
    })

# Deduplicate just in case 
reorder_df = pd.DataFrame(reorder_data).drop_duplicates(subset=['account_id', 'sku'])

truncate_table("gold_promotional_calendar")
spark.createDataFrame(pd.DataFrame(promo_data)).write.format("delta").mode("append").saveAsTable(f"{catalog_name}.{schema_name}.gold_promotional_calendar")

truncate_table("gold_reorder_patterns")
reorder_spark_df = spark.createDataFrame(reorder_df)
reorder_spark_df = reorder_spark_df.withColumn("usual_qty", col("usual_qty").cast("int"))
reorder_spark_df.write.format("delta").mode("append").saveAsTable(f"{catalog_name}.{schema_name}.gold_reorder_patterns")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Control Plane State (Negotiations & Audits)

# COMMAND ----------
import json

negotiation_data = []

# Generate 10 active draft sessions for testing the LLM's state awareness
for i in range(1, 11):
    acc = random.choice(accounts_data)["account_id"]
    sku = random.choice(catalog_data)["sku"]
    basket = [{"sku": sku, "qty": random.randint(5, 50)}]
    
    negotiation_data.append({
        "session_id": f"SESS-{i:04d}",
        "account_id": acc,
        "status": "Draft",
        "current_basket_skus": json.dumps(basket),
        "current_discount_offered": round(random.uniform(0.01, 0.05), 2),
        "turn_count": random.randint(1, 4), # Some drafts are already long into negotiation
        "margin_floor_hit": False
    })
    
truncate_table("control_negotiation_state_table")
negotiation_df = spark.createDataFrame(pd.DataFrame(negotiation_data))
negotiation_df = negotiation_df.withColumn("turn_count", col("turn_count").cast("int"))
negotiation_df.write.format("delta").mode("append").saveAsTable(f"{catalog_name}.{schema_name}.control_negotiation_state_table")
print("Successfully generated mock control state tables.")

print("Successfully generated all complex mock datasets (50+ rows).")
