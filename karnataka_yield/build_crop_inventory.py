"""Combine cited crop references with counts from the current cleaned exports."""

import csv
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
PROCESSED = ROOT / "data" / "processed"

GLOSSARY = "https://agritech.tnau.ac.in/govt_schemes_services/pdf/Agricultural-Statistics-at-a-Glance-2022.pdf#page=257"
VARIETIES = "https://plantauthority.gov.in/crop-dus-guidelines"
SLBC = "https://slbckarnataka.com/UserFiles/slbc/167th%20SLBC%20Meeting%20Proceedings.pdf#page="
ZONES = "https://sujala3lri.karnataka.gov.in/MenuItem.aspx?type=acz"
COFFEE_AREA = "https://coffeeboard.gov.in/Database/DATABASE3_JULY2024.pdf#page=8"
COFFEE_CROP = "https://coffeeboard.gov.in/IndexContent.html"
COFFEE_WATER = "https://coffeeboard.gov.in/Publications/OctDec2025/India_Coffee_E-Magazine%28Oct-Dec2025%29.pdf#page=12"
MAIZE_IRRIGATION = "https://nccd.gov.in/uploads/Agricultural_Statisitcs_at_a_Glance_2024_25_11da3cd37d.pdf#page=100"
UAS_RAINFED = "https://uasd.edu/en/seed-farms/"
ICAR_RAINFED = "https://icar.gov.in/sites/default/files/Circulars/ICAR%20En-Kharif%20Agro-Advisories%20for%20Farmers%202025.pdf#page=126"
HORTICULTURE = "https://icar.gov.in/sites/default/files/Circulars/ICAR%20En-Kharif%20Agro-Advisories%20for%20Farmers%202025.pdf#page=133"

# Crop labels are retained as reported. Parent taxa and species mixtures are explicit.
TAXON_REFERENCES = {
    "glossary": GLOSSARY,
    "varieties": VARIETIES,
    "bajra": "https://powo.science.kew.org/taxon/77105978-1",
    "horsegram": "https://powo.science.kew.org/taxon/505875-1",
    "niger": "https://powo.science.kew.org/taxon/210735-1",
    "mesta": "https://icar.gov.in/sites/default/files/Circulars/AICRPsCropScience.pdf#page=125",
    "sunnhemp": "https://plantauthority.gov.in/sites/default/files/agrobio2010v1.pdf#page=187",
    "safflower": "https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A324467-2/general-information",
    "linseed": "https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A77223782-1",
    "coffee": "https://www.coffeeboard.gov.in/RTI/Coffee%20Board%20Annual%20Report_2018_19_Eng_Hindi.pdf#page=45",
    "horticulture": HORTICULTURE,
}

TAXONOMY = """Arcanut (Processed)|Processed arecanut|Areca catechu|plantation product|varieties|Probable spelling variant. Retain the processed-product series separately.
Arecanut|Arecanut|Areca catechu|plantation|varieties|
Arhar/Tur|Pigeon pea|Cajanus cajan|pulse|glossary|
Atcanut (Raw)|Raw arecanut|Areca catechu|plantation product|varieties|Probable spelling variant. Retain the raw-product series separately.
Bajra|Pearl millet|Cenchrus americanus|millet|bajra|Pennisetum glaucum is a synonym.
Banana|Banana|Musa spp. and hybrids|fruit|varieties|Cultivar and genomic group are unrecorded.
Barley|Barley|Hordeum vulgare|cereal|glossary|
Black pepper|Black pepper|Piper nigrum|spice|glossary|
Brinjal|Eggplant|Solanum melongena|vegetable|glossary|
Cabbage|Cabbage|Brassica oleracea Capitata Group|vegetable|varieties|
Cardamom|Cardamom|Elettaria cardamomum|spice|varieties|Small cardamom is the contextual identification. The source label does not specify species.
Cashewnut|Cashew|Anacardium occidentale|plantation|varieties|
Cashewnut Processed|Processed cashew|Anacardium occidentale|plantation product|varieties|Retain the processed-product series separately.
Cashewnut Raw|Raw cashew|Anacardium occidentale|plantation product|varieties|Retain the raw-product series separately.
Castor seed|Castor|Ricinus communis|oilseed|varieties|
Citrus Fruit|Citrus fruit|Citrus spp. and hybrids|fruit aggregate|glossary|The category contains multiple citrus fruits.
Coconut|Coconut|Cocos nucifera|plantation|varieties|Legacy yield is nuts per hectare.
Coffee|Coffee|Coffea arabica and Coffea canephora|plantation|coffee|Arabica and robusta should have separate series and bearing-area denominators.
Coriander|Coriander|Coriandrum sativum|spice|varieties|
Cotton(lint)|Cotton lint|Gossypium spp. and hybrids|fibre|varieties|Species mix and lint basis must be confirmed. Legacy yield is bales per hectare.
Cowpea(Lobia)|Cowpea|Vigna unguiculata|pulse|varieties|
Cucumber|Cucumber|Cucumis sativus|vegetable|glossary|
Dry Ginger|Dry ginger|Zingiber officinale|spice product|varieties|Dry weight differs from fresh ginger.
Dry chillies|Dry chilli|Capsicum spp., commonly Capsicum annuum|spice product|varieties|Dry-product basis. The source label does not distinguish Capsicum species.
Garlic|Garlic|Allium sativum|vegetable|varieties|
Ginger|Ginger|Zingiber officinale|spice|varieties|
Gram|Chickpea|Cicer arietinum|pulse|glossary|
Grapes|Grapes|Vitis vinifera|fruit|glossary|
Groundnut|Groundnut|Arachis hypogaea|oilseed|varieties|
Horse-gram|Horse gram|Macrotyloma uniflorum|pulse|horsegram|
Jowar|Sorghum|Sorghum bicolor|millet|glossary|
Linseed|Linseed|Linum usitatissimum|oilseed|linseed|
Maize|Maize|Zea mays|cereal|glossary|
Mango|Mango|Mangifera indica|fruit|glossary|
Masoor|Lentil|Lens culinaris|pulse|varieties|
Mesta|Mesta fibre|Hibiscus cannabinus and Hibiscus sabdariffa|fibre|mesta|Kenaf and roselle are distinct taxa. Legacy yield is bales per hectare.
Moong(Green Gram)|Mung bean|Vigna radiata|pulse|glossary|
Niger seed|Niger|Guizotia abyssinica|oilseed|niger|
Onion|Onion|Allium cepa|vegetable|varieties|
Other Cereals|Other cereals||crop aggregate||Species composition is unreported.
Other Fresh Fruits|Other fresh fruits||crop aggregate||Species composition is unreported.
Other Kharif pulses|Other Kharif pulses||crop aggregate||Species composition is unreported.
Other Pulses|Other pulses||crop aggregate||Retained as a recent source label. Crosswalk to historical other-pulse labels needs verification.
Other Rabi pulses|Other Rabi pulses||crop aggregate||Species composition is unreported.
Papaya|Papaya|Carica papaya|fruit|glossary|
Peas & beans (Pulses)|Peas and beans||crop aggregate||Multiple pulse species possible.
Pome Fruit|Pome fruit|Malus spp. and Pyrus spp., among others|fruit aggregate|glossary|Apples and pears are examples. The actual mix is unreported.
Pomegranate|Pomegranate|Punica granatum|fruit|glossary|
Potato|Potato|Solanum tuberosum|vegetable|varieties|
Ragi|Finger millet|Eleusine coracana|millet|glossary|
Rapeseed &Mustard|Rapeseed and mustard|Brassica spp.|oilseed aggregate|varieties|Species and crop-type mix are unreported.
Rice|Paddy rice|Oryza sativa|cereal|glossary|
Safflower|Safflower|Carthamus tinctorius|oilseed|safflower|
Sannhamp|Sunn hemp|Crotalaria juncea|fibre|sunnhemp|Probable historical spelling variant. The raw label is retained.
Sesamum|Sesame|Sesamum indicum|oilseed|varieties|
Small millets|Small millets||crop aggregate||Could include several minor millet species. Keep as a reported aggregate until disaggregated data are available.
Soyabean|Soybean|Glycine max|oilseed|varieties|
Sugar beet|Sugar beet|Beta vulgaris|commercial|glossary|
Sugarcane|Sugarcane|Saccharum spp. and hybrids|commercial|glossary|The source does not identify the plant or ratoon crop.
Sunflower|Sunflower|Helianthus annuus|oilseed|varieties|
Sweet potato|Sweet potato|Ipomoea batatas|vegetable|varieties|
Tapioca|Cassava|Manihot esculenta|vegetable|varieties|
Tobacco|Tobacco|Nicotiana spp.|commercial|glossary|The consolidated label may include more than one species and product class.
Tomato|Tomato|Solanum lycopersicum|vegetable|varieties|
Turmeric|Turmeric|Curcuma longa|spice|varieties|
Urad|Black gram|Vigna mungo|pulse|glossary|
Watermelon|Watermelon|Citrullus lanatus|fruit|varieties|
Wheat|Wheat|Triticum spp., commonly Triticum aestivum|cereal|varieties|The source does not separate common and durum wheat."""
TAXONOMY = dict((label, values) for label, *values in (row.split("|") for row in TAXONOMY.splitlines()))

# Source calendar windows in numeric month notation. Values reproduce reporting windows
# independent of the season names in the yield data. 01 in an autumn calendar rolls into the next year.
CALENDAR_TEXT = """Rice|Kharif|06|09–10|120–145 days|25|
Jowar|Kharif|06–07|09–10|120–150 days|25|
Bajra|Kharif|06–07|09–10|90–120 days|25|
Maize|Kharif|06–07|09–10|80–120 days|25|
Arhar/Tur|Kharif|06–07|10–12|120–180 days|25|
Moong(Green Gram)|Kharif|06–07|08–09|80–90 days|25|
Groundnut|Kharif|06–07|09–10|120–145 days|25|
Soyabean|Kharif|06–07|09–10|120–145 days|25|
Sunflower|Kharif|07|09–10|80–110 days|25|
Sesamum|Kharif|06–07|08–09|80–120 days|25|
Cotton(lint)|Kharif|06–07|12–01|150–180 days|25|
Dry chillies|Kharif|06–07|11–12|180–190 days|25|The calendar refers to chilli cultivation. The archive measures the dry product.
Tomato|Kharif|06–07|10–11|136–150 days|25|
Onion|Kharif|06–07|09–10|120–150 days|25|
Brinjal|Kharif|07–08|09–10|111–120 days|25|
Potato|Kharif|06–07|09–10|120–130 days|25|
Turmeric|Kharif|05–06|02|7–9 months|25|
Ginger|Kharif|05–06|03–04|8–10 months|25|
Ragi|Kharif|06–07|09–10|120–135 days|25|
Horse-gram|Kharif|06–07|09–10|110–125 days|25|
Cowpea(Lobia)|Kharif|05–06|07–08|95–110 days|25|
Jowar|Rabi|09–10|12–01|110–130 days|25|
Wheat|Rabi|10–11|02–03|130–150 days|25|
Gram|Rabi|10–11|12–01|85–130 days|25|
Sunflower|Rabi|10|12–01|80–110 days|25|
Safflower|Rabi|09–11|01–02|110–150 days|26|Two SLBC entries describe overlapping windows and different durations.
Onion|Rabi|11–12|01–02|110–130 days|25|
Maize|Rabi|10–11|01–02|80–120 days|25|
Sesamum|Rabi|10|12–01|80–90 days|26|
Potato|Rabi|10–11|02|90–100 days|26|
Cabbage|Rabi|09–10|12–01|90–120 days|26|
Urad|Rabi|11–12|02–03|85–90 days|26|
Horse-gram|Rabi|09–10|12–01|115–120 days|26|
Moong(Green Gram)|Rabi|11–12|02–03|90–100 days|26|
Rice|Rabi|10–11|01–02|120–135 days|26|
Ragi|Rabi|10–11|01–02|125–130 days|26|
Tomato|Rabi|10–11|01–02|100–110 days|26|
Maize|Summer|01-15–02-15|04-15–05-15|80–120 days|26|
Groundnut|Summer|01-16–02-15|04–05|100–120 days|26|
Sunflower|Summer|02–03|04–05|120–130 days|26|
Watermelon|Summer|02–03|04–05|80–90 days|26|
Cucumber|Summer|02–03|04–05|70–90 days|26|
Tomato|Summer|02–03|05–06|140–145 days|26|
Sugar beet|Summer|10|12|3 months|26|Published in the SLBC Summer section with October planting. Confirm the season locally before use.
Sugarcane|Whole Year|Varies by planting or ratoon system|Varies by planting or ratoon system|13–18 months|26|SLBC examples include Adsali, pre-seasonal and ratoon. The archive lacks these classifications.
Banana|Whole Year|06–07|03, second subsequent year|21 months|26|A specific SLBC biennial example. Other varieties and crop cycles require separate calendars."""
CALENDARS = {}
for line in CALENDAR_TEXT.splitlines():
    crop, season, sow, harvest, duration, page, note = line.split("|")
    CALENDARS[crop, season] = (sow, harvest, duration, SLBC + page, note)
CALENDARS["Safflower", "Rabi"] = (
    *CALENDARS["Safflower", "Rabi"][:3], SLBC + "25 | " + SLBC + "26",
    CALENDARS["Safflower", "Rabi"][4],
)
CALENDARS["Rice", "Summer"] = (
    "01, last week or earlier", "", "", "https://agritech.tnau.ac.in/expert_system/paddy/season.html#Karnataka",
    "TNAU Karnataka regional planting table. The source gives a sowing deadline and general growing season.",
)
CALENDARS["Coffee", "Perennial"] = ("", "Arabica 11–01, Robusta 12–02", "", COFFEE_CROP, "Separate cultivar calendars.")
CALENDARS["Pomegranate", "Perennial"] = ("", "", "", HORTICULTURE, "Karnataka advisory corroborates cultivation.")

# Multi-zone district associations from Karnataka LRI. These sets do not locate a crop within a district.
ZONE_DISTRICTS = {
    "1": ("Bidar", "Kalaburagi"),
    "2": ("Raichur", "Kalaburagi", "Yadgir"),
    "3": ("Davanagere", "Ballari", "Koppal", "Raichur", "Belagavi", "Bagalkote", "Vijayapura", "Gadag", "Dharwad"),
    "4": ("Tumakuru", "Chitradurga", "Davanagere", "Hassan", "Chikkamagaluru"),
    "5": ("Bengaluru Urban", "Bengaluru Rural", "Ramanagara", "Kolar", "Chikkaballapura", "Tumakuru"),
    "6": ("Tumakuru", "Chamarajanagara", "Mysuru", "Mandya", "Hassan"),
    "7": ("Davanagere", "Mysuru", "Shivamogga", "Hassan", "Chikkamagaluru"),
    "8": ("Belagavi", "Gadag", "Haveri", "Dharwad"),
    "9": ("Belagavi", "Haveri", "Dharwad", "Shivamogga", "Hassan", "Chikkamagaluru", "Kodagu", "Uttara Kannada"),
    "10": ("Dakshina Kannada", "Udupi", "Uttara Kannada"),
}

RAIN_EXAMPLES = frozenset((
    "Soyabean", "Groundnut", "Moong(Green Gram)", "Urad", "Cowpea(Lobia)", "Onion",
    "Gram", "Jowar", "Wheat", "Safflower", "Sannhamp",
))

def irrigation_evidence(crop, season):
    if crop == "Coffee":
        return "Rainfall or supplemental irrigation during blossom and fruit set. Plantation-level status is unobserved.", COFFEE_WATER
    if crop == "Maize":
        return "38.66% of Karnataka maize area was irrigated in 2023–24 across all seasons. District-season irrigation share is unobserved.", MAIZE_IRRIGATION
    if season == "Kharif" and crop in {"Groundnut", "Ragi", "Arhar/Tur", "Cowpea(Lobia)"}:
        return "Rainfed and moisture-conservation contexts documented for Karnataka Kharif systems.", ICAR_RAINFED
    if crop in RAIN_EXAMPLES:
        return "Rainfed seed-production examples in northern Karnataka. District-season irrigation share is unobserved.", UAS_RAINFED
    return "", ""

def read(name):
    with (PROCESSED / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def write(name, rows):
    with (DOCS / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def top_names(areas):
    return [name for name, area in sorted(areas.items(), key=lambda item: (-item[1], item[0]))[:3]]

def build():
    master = defaultdict(list)
    for row in read("master_yield.csv"):
        master[row["crop"], row["season"]].append(row)
    eligible = defaultdict(set)
    for row in read("model_panel.csv"):
        eligible[row["crop"], row["season"]].add((row["district"], int(row["year"])))

    output = []
    for crop, season in sorted(master.keys() | CALENDARS.keys()):
        observations = master[crop, season]
        years = sorted({int(float(row["year"])) for row in observations})
        ranking_years = [year for year in years if year <= 2022][-3:] or years[-3:]
        area_by_district = Counter()
        for row in observations:
            if row["area_ha"] and int(float(row["year"])) in ranking_years:
                area = float(row["area_ha"])
                if area > 0:
                    area_by_district[row["district"]] += area
        ranking_basis = "Pooled reported area during " + ", ".join(map(str, ranking_years)) if area_by_district else ""
        if crop == "Coffee":
            area_by_district.update({"Kodagu": 101959, "Chikkamagaluru": 93339, "Hassan": 38355})
            ranking_basis = "Coffee Board 2023–24 bearing area"
        top = top_names(area_by_district)
        zones = [code for code, names in ZONE_DISTRICTS.items() if set(names) & set(top)]
        common, scientific, category, taxonomy_source, taxonomy_note = TAXONOMY.get(
            crop, [crop, "", "unverified classification", "", "New source label needs a verified taxonomic crosswalk."],
        )
        sow, harvest, duration, calendar_url, calendar_note = CALENDARS.get((crop, season), ("", "", "", "", ""))
        water, water_url = irrigation_evidence(crop, season)
        candidates = eligible[crop, season]
        if candidates:
            screen = "Staged weather panel available. Check per-stage validation before use."
        elif crop == "Coffee":
            screen = "Separate Coffee Board district data verified. Assemble a harmonized bearing-area history."
        elif observations:
            screen = "Observations retained. Verify crop calendar, target basis and support before modeling."
        else:
            screen = "Cultivation reference found. Joined district-year target history unavailable."

        output.append({
            "source_crop_label": crop, "crop_name": common, "observed_or_reference_season": season,
            "crop_category": category, "scientific_name_or_group": scientific,
            "taxonomy_note": taxonomy_note, "taxonomy_source_url": TAXON_REFERENCES.get(taxonomy_source, ""),
            "master_observations": len(observations), "districts_with_observations": len({r["district"] for r in observations}),
            "metric_target_rows": sum(bool(r["yield_kg_ha"]) for r in observations),
            "metric_target_rows_from_2023": sum(bool(r["yield_kg_ha"]) and int(float(r["year"])) >= 2023 for r in observations),
            "first_crop_year_start": min(years, default=""), "last_crop_year_start": max(years, default=""),
            "source_units": " | ".join(sorted({r["reported_unit"] for r in observations})),
            "staged_candidate_district_years": len(candidates),
            "staged_candidate_district_years_through_2019": sum(year <= 2019 for _, year in candidates),
            "top_districts": " | ".join(top),
            "top_district_reported_area_ha": " | ".join(f"{area_by_district[district]:.2f}" for district in top),
            "district_rank_basis": ranking_basis,
            "major_districts_reference_url": COFFEE_AREA if crop == "Coffee" else "",
            "top_district_associated_zones": " | ".join(zones),
            "irrigation_evidence": water, "irrigation_source_url": water_url,
            "sowing_period": sow, "harvest_period": harvest, "duration": duration,
            "calendar_note": calendar_note, "calendar_source_url": calendar_url,
            "model_screen": screen,
        })

    write("crop_inventory.csv", output)
    write("district_agroclimatic_zones.csv", [
        {"district": district, "narp_zone_number": zone, "source_url": ZONES}
        for zone, districts in ZONE_DISTRICTS.items() for district in districts
    ])
    print(f"{len(output)} crop-season inventory rows; {len({r['source_crop_label'] for r in output})} source or reference crop labels.")

if __name__ == "__main__":
    build()
