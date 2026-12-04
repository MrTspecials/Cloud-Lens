"""Generates a sample AWS cost CSV with deliberate waste patterns."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)  # same output every run

START = date(2026, 10, 1)
DAYS = 60

# (service, region, resource_id, base daily cost, project tag)
RESOURCES = [
    ("Amazon EC2", "ap-south-1", "i-0a1b2c3d4e5f", 8.50, "web-app"),
    ("Amazon EC2", "ap-south-1", "i-0f9e8d7c6b5a", 6.20, "data-pipeline"),
    ("Amazon EC2", "ap-south-1", "i-01234abcde99", 4.10, ""),   # untagged
    ("Amazon RDS", "ap-south-1", "db-prod-main", 5.80, "web-app"),
    ("Amazon S3", "ap-south-1", "s3-logs-bucket", 1.20, ""),    # untagged
    ("Amazon S3", "ap-south-1", "s3-assets-bucket", 0.90, "web-app"),
    ("Amazon VPC", "ap-south-1", "nat-0abc123", 2.70, "data-pipeline"),
    ("AWS Lambda", "ap-south-1", "fn-resize-images", 0.40, "web-app"),
    ("Amazon CloudWatch", "ap-south-1", "logs-main", 0.60, ""),  # untagged
]

SPIKE_RESOURCE = "i-0f9e8d7c6b5a"
SPIKE_DAYS = range(50, 53)  # days 50-52 cost 5x more

out = Path("sample_data/aws_costs_sample.csv")
out.parent.mkdir(exist_ok=True)

with out.open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["date", "service", "region", "resource_id", "cost_usd", "project_tag"])
    for day in range(DAYS):
        current = START + timedelta(days=day)
        for service, region, resource, base, tag in RESOURCES:
            cost = base * random.uniform(0.9, 1.1)
            if resource == SPIKE_RESOURCE and day in SPIKE_DAYS:
                cost *= 5
            writer.writerow([current.isoformat(), service, region, resource, f"{cost:.2f}", tag])

print(f"Wrote {out} ({DAYS * len(RESOURCES)} rows)")