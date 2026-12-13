"""Taxonomy and conservative calendar assumptions for the research panel."""

CATEGORIES = {
    "cereals": ("Rice", "Maize", "Wheat", "Barley", "Other Cereals"),
    "millets": ("Jowar", "Ragi", "Bajra", "Small millets"),
    "pulses": ("Arhar/Tur", "Gram", "Moong(Green Gram)", "Urad", "Horse-gram",
               "Cowpea(Lobia)", "Masoor", "Other Kharif pulses", "Other Rabi pulses",
               "Peas & beans (Pulses)", "Khesari", "Moth", "Other Summer Pulses"),
    "oilseeds": ("Groundnut", "Sunflower", "Soyabean", "Sesamum", "Safflower",
                 "Castor seed", "Rapeseed &Mustard", "Niger seed", "Linseed", "Other Oilseeds"),
    "commercial": ("Cotton(lint)", "Sugarcane", "Tobacco", "Mesta", "Sannhamp"),
}
CATEGORY = {name: category for category, names in CATEGORIES.items() for name in names}

DISTRICTS = (
    "Bagalkote", "Ballari", "Belagavi", "Bengaluru Rural", "Bengaluru Urban", "Bidar",
    "Chamarajanagara", "Chikkaballapura", "Chikkamagaluru", "Chitradurga",
    "Dakshina Kannada", "Davanagere", "Dharwad", "Gadag", "Hassan", "Haveri",
    "Kalaburagi", "Kodagu", "Kolar", "Koppal", "Mandya", "Mysuru", "Raichur",
    "Ramanagara", "Shivamogga", "Tumakuru", "Udupi", "Uttara Kannada", "Vijayapura",
    "Vijayanagara", "Yadgir",
)
DISTRICT_ALIAS = {name.casefold(): name for name in DISTRICTS}
DISTRICT_ALIAS.update({
    "bagalkot": "Bagalkote", "bangalore rural": "Bengaluru Rural",
    "bengaluru south": "Ramanagara", "bengaluru rural": "Bengaluru Rural",
    "bangalore urban": "Bengaluru Urban", "bangalore": "Bengaluru Urban",
    "bellary": "Ballari", "belgaum": "Belagavi", "bijapur": "Vijayapura",
    "chamarajanagar": "Chamarajanagara", "chikballapur": "Chikkaballapura",
    "chikkaballapur": "Chikkaballapura", "chikmagalur": "Chikkamagaluru",
    "dakshin kannad": "Dakshina Kannada", "davangere": "Davanagere",
    "gulbarga": "Kalaburagi", "mysore": "Mysuru", "shimoga": "Shivamogga",
    "tumkur": "Tumakuru", "uttar kannad": "Uttara Kannada", "vijayanagar": "Vijayanagara",
})

# Exclude parent and successor series with structural changes until boundaries can be reconstructed.
SPLIT_AFFECTED = {
    "Bengaluru Rural", "Ramanagara", "Kolar", "Chikkaballapura",
    "Kalaburagi", "Yadgir", "Ballari", "Vijayanagara",
}
CROP_ALIAS = {
    "paddy": "Rice", "redgram": "Arhar/Tur", "arhar": "Arhar/Tur", "tur": "Arhar/Tur",
    "gram": "Gram", "bengal gram": "Gram", "soybean": "Soyabean", "soyabean": "Soyabean",
    "finger millet": "Ragi", "sorghum": "Jowar", "pearl millet": "Bajra",
    "sesame": "Sesamum", "green gram": "Moong(Green Gram)", "black gram": "Urad",
    "horse gram": "Horse-gram", "arecanut (raw)": "Atcanut (Raw)",
}
CROP_ALIAS.update({name.casefold(): name for name in CATEGORY})

# Format MM-DD. Rabi Jan/Feb cutoffs roll into the next calendar year.
# Fixed calendar proxies for retrospective comparison, based on SLBC November 2024 pp.25–26.
# Restrict to named annual crops with corresponding APY season and a documented calendar.
STAGES = ("pre_sowing", "early", "mid", "pre_harvest")
KHARIF = (
    "Rice", "Jowar", "Bajra", "Maize", "Arhar/Tur", "Groundnut", "Soyabean", "Ragi",
)
CALENDARS = {
    **{("Kharif", crop): ("05-01", "06-01", "07-15", "08-10", "08-31") for crop in KHARIF},
    ("Rabi", "Jowar"): ("08-31", "09-01", "10-20", "11-10", "11-30"),
    ("Rabi", "Gram"): ("09-30", "10-01", "11-07", "11-21", "11-30"),
    ("Rabi", "Wheat"): ("09-30", "10-01", "11-07", "12-15", "01-31"),
    ("Rabi", "Maize"): ("09-30", "10-01", "11-07", "12-01", "12-31"),
    ("Rabi", "Rice"): ("09-30", "10-01", "11-07", "12-01", "12-31"),
    ("Rabi", "Sunflower"): ("09-30", "10-01", "10-31", "11-15", "11-30"),
}
