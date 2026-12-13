"""Acquire and normalize the attributed India Data Portal mirror of UPAg district APY."""

import argparse
import csv
import hashlib
import json
import re
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
BASE = "https://ckandev.indiadataportal.com/api/3/action"
RAW = DATA / "source" / "indiadataportal_upag_karnataka.csv"
RECENT = DATA / "recent_apy.csv"
AVAILABILITY = DATA / "recent_crop_availability.csv"

# Match names in the project's legacy DES export. Preserve current names and LGD codes.
DISTRICT_ALIASES = {
    "Bagalkote": "Bagalkot",
    "Ballari": "Bellary",
    "Belagavi": "Belgaum",
    "Bengaluru Rural": "Bangalore rural",
    "Bengaluru South": "Ramanagara",
    "Bengaluru Urban": "Bengaluru urban",
    "Chikkaballapura": "Chikballapur",
    "Chikkamagaluru": "Chikmagalur",
    "Dakshina Kannada": "Dakshin kannad",
    "Davanagere": "Davangere",
    "Kalaburagi": "Gulbarga",
    "Mysuru": "Mysore",
    "Shivamogga": "Shimoga",
    "Tumakuru": "Tumkur",
    "Uttara Kannada": "Uttar kannad",
    "Vijayanagara": "Vijayanagar",
    "Vijayapura": "Bijapur",
}
CROP_ALIASES = {
    "Castorseed": "Castor seed",
    "Cotton": "Cotton(lint)",
    "Moong": "Moong(Green Gram)",
    "Nigerseed": "Niger seed",
    "Rapeseed & Mustard": "Rapeseed &Mustard",
    "Small Millets": "Small millets",
    "Soybean": "Soyabean",
    "Tur": "Arhar/Tur",
}
FIELDS = (
    "district", "crop", "season", "year", "yield_kg_ha", "area_ha",
    "production_t", "reported_yield", "reported_unit", "source",
    "estimate_status", "district_as_published", "district_code",
    "crop_as_published", "crop_code", "crop_category", "year_as_published",
    "source_row_id", "quality_status",
)


def request(endpoint, **parameters):
    url = f"{BASE}/{endpoint}?{urllib.parse.urlencode(parameters)}"
    with urllib.request.urlopen(url, timeout=60) as response:
        payload = json.load(response)
    if not payload["success"]:
        raise RuntimeError(f"CKAN returned a failure for {url}")
    return payload["result"]


def write_csv(path, rows, columns):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def acquire():
    package = request("package_show", id="area-production-yield-apy")
    resource, = [r for r in package["resources"] if "(UPAG)" in r["name"].upper()
                 and r["format"].upper() == "CSV"]
    rows = []
    while True:
        result = request("datastore_search", resource_id=resource["id"], sort="_id",
                         filters=json.dumps({"state_name": "Karnataka"}),
                         offset=len(rows), limit=1000)
        page = result["records"]
        if not page:
            raise RuntimeError("CKAN ended pagination before the reported total")
        rows.extend(page)
        if len(rows) >= result["total"]:
            break
    units = {f["id"]: f.get("info", {}).get("units") for f in result["fields"]}
    if (units["area"], units["production"], units["yield"]) != (
        "Hectares", "Tonnes", "Kg per Hectare"
    ):
        raise ValueError(f"Source units changed: {units}")
    if len(rows) != result["total"] or len({r["_id"] for r in rows}) != len(rows):
        raise ValueError("CKAN result changed during pagination or contains repeated IDs")
    RAW.parent.mkdir(parents=True, exist_ok=True)
    write_csv(RAW, rows, list(rows[0]))
    for name, value in (("package", package), ("fields", result["fields"])):
        path = RAW.parent / f"indiadataportal_{name}.json"
        path.write_text(json.dumps(value, indent=2), encoding="utf-8")
    write_provenance(package, resource, len(rows))


def write_provenance(package, resource, rows):
    attribution = {
        "publisher": "DES via UPAg, Ministry of Agriculture & Farmers Welfare, Government of India",
        "mirror": "India Data Portal, Area, Production, Yield (APY)",
        "package_url": BASE + "/package_show?id=area-production-yield-apy",
        "metadata_last_modified_as_reported": package["metadata_modified"],
        "resource": resource,
        "license": package["license_title"],
        "license_reference": "https://opendatacommons.org/licenses/by/1-0/",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "filter": {"state_name": "Karnataka"},
        "rows": rows,
        "sha256": hashlib.sha256(RAW.read_bytes()).hexdigest(),
    }
    (RAW.parent / "indiadataportal_provenance.json").write_text(
        json.dumps(attribution, indent=2), encoding="utf-8"
    )


def normalize():
    with RAW.open(encoding="utf-8-sig", newline="") as source:
        raw = list(csv.DictReader(source))
    recent = []
    seen = set()
    for record in raw:
        start, end = map(int, record["year"].split("-"))
        if record["state_name"] != "Karnataka" or end != start + 1:
            raise ValueError(f"Invalid source state or year for row {record['_id']}")
        if start < 2023:
            continue
        district = record["district_name"]
        crop = record["crop_name"]
        season = record["season"]
        code = record["district_code"]
        if district == "Bengaluru South" and code != "631":
            raise ValueError(f"Bengaluru South has unexpected district code {code}")
        if season not in {"Kharif", "Rabi", "Summer"} or not re.fullmatch(r"\d+", code):
            raise ValueError(f"Invalid season or district code for row {record['_id']}")
        key = start, code, season, record["crop_code"]
        if key in seen:
            raise ValueError(f"Repeated district-year-season-crop key {key}")
        seen.add(key)
        area, production, reported = (record[field] for field in ("area", "production", "yield"))
        amounts = [Decimal(value) for value in (area, production, reported) if value]
        if any(not value.is_finite() or value < 0 for value in amounts) or not area or Decimal(area) <= 0:
            raise ValueError(f"Invalid numeric value for row {record['_id']}")
        quality = "missing_yield_or_production"
        if reported and production:
            area_value, production_value, yield_value = amounts
            discrepancy = abs(production_value - area_value * yield_value / 1000)
            # Compare in tonnes, allowing rounding to 0.01 units for area and
            # production and to 1 kg/ha for yield. Keep any conflicts for audit.
            tolerance = (Decimal("0.005") + (area_value + Decimal("0.005")) * Decimal("0.0005")
                         + yield_value * Decimal("0.000005"))
            quality = "yield_ratio_discrepancy" if discrepancy > tolerance else "published"
        recent.append(dict(
            district=DISTRICT_ALIASES.get(district, district),
            crop=CROP_ALIASES.get(crop, crop),
            season=season, year=start, yield_kg_ha=reported,
            area_ha=area, production_t=production, reported_yield=reported,
            reported_unit="kg/ha", source="UPAg/DES via India Data Portal",
            estimate_status="unspecified", district_as_published=district,
            district_code=code, crop_as_published=crop, crop_code=record["crop_code"],
            crop_category=record["crop_category"], year_as_published=record["year"],
            source_row_id=record["_id"], quality_status=quality,
        ))
    if not recent:
        raise ValueError("No Karnataka rows from 2023–24 onward")
    write_csv(RECENT, recent, FIELDS)
    write_availability(recent)
    return raw, recent


def write_availability(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["crop"], row["season"], row["year"])].append(row)
    summary = []
    for (crop, season, year), group in sorted(groups.items()):
        observed = [row for row in group if row["yield_kg_ha"]]
        producers = sorted((row for row in group if row["production_t"]),
                           key=lambda row: (-Decimal(row["production_t"]), row["district"]))
        summary.append(dict(
            crop=crop, season=season, year=year, source_rows=len(group),
            observed_yields=len(observed), districts_reporting_yield=len(observed),
            major_districts_by_reported_production=" | ".join(
                row["district_as_published"] for row in producers[:3]),
        ))
    write_csv(AVAILABILITY, summary, list(summary[0]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="refresh the locally saved source")
    options = parser.parse_args()
    if options.download:
        acquire()
    source_rows, recent_rows = normalize()
    print(f"Downloaded source rows available: {len(source_rows)}")
    print("Recent rows by crop-year start:", dict(Counter(r["year"] for r in recent_rows)))
