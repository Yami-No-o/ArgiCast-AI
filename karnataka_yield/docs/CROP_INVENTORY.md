# Karnataka crop inventory and modeling coverage

The inventory documents **68 original or referenced crop labels across 125 crop–season rows**, including all 61 labels from the legacy workbooks, the recent APY label Other Pulses, and six additional crops verified in Karnataka references. Some labels describe crop groups or processed products. Counting labels therefore gives a larger number than counting distinct species. [Crop inventory CSV](crop_inventory.csv)

The cleaned master contributes 34,968 observations. Its latest added district–crop–season rows cover 2023–24 and 2024–25, with 1,761 metric yield observations across those years. Original estimate status is unspecified in the imported APY dataset. A season with rows in the inventory has evidence of reporting or cultivation. Scientific identification, suitable growing conditions and forecast validation are separate checks. [Recent APY data](../data/recent_apy.csv) · [Legacy availability and model audit](LEGACY_AUDIT.md)

## Read the inventory

- **Cultivation seasons and geography.** The inventory retains reported Kharif, Rabi, Summer and Whole Year separately. A season added from a calendar source with zero master observations indicates that the linked reference documents the crop or its planting window. Whole Year is an annual reporting category. Crops can have multiple growing cycles. [Karnataka SLBC crop calendar](https://slbckarnataka.com/UserFiles/slbc/167th%20SLBC%20Meeting%20Proceedings.pdf#page=25) · [TNAU regional paddy calendar](https://agritech.tnau.ac.in/expert_system/paddy/season.html)
- **Major districts.** The three highest districts in each row are ranked by area in hectares pooled across the last three observed legacy seasons for the crop. Where a label exists only in the recent APY data, the ranking uses the available recent years. Area values align with the district names in the adjacent field. These are rankings of the available reports. Boundaries and coverage can change, so the ranking is unsuitable for subdistrict allocation. Coffee is ranked by 2023–24 bearing area in Coffee Board statistics. [Coffee Board, July 2024 database](https://coffeeboard.gov.in/Database/DATABASE3_JULY2024.pdf#page=8)
- **Scientific names.** The literature provides an identification or taxon group for 61 of the 68 labels. The seven broad cereal, fruit, millet or pulse labels have no species assignment. The archive labels for raw and processed arecanut and cashew are preserved. Cotton, rapeseed and mustard, mesta, tobacco, banana and sugarcane can contain several species, crop types or hybrids. Numeric conversion requires comparable product bases. [Government crop botanical glossary](https://agritech.tnau.ac.in/govt_schemes_services/pdf/Agricultural-Statistics-at-a-Glance-2022.pdf#page=257) · [PPV&FR Authority crop descriptors](https://plantauthority.gov.in/crop-dus-guidelines) · [Kew pearl millet](https://powo.science.kew.org/taxon/77105978-1) · [Kew horse gram](https://powo.science.kew.org/taxon/505875-1)
- **Calendar and irrigation evidence.** The CSV links a cultivation or calendar reference for 49 rows and has numeric month windows where the source provides them. Month values run from 01 for January through 12 for December. Harvest month numbers below the sowing month roll into the next calendar year unless the source note specifies another crop cycle. Grain and dry-product timing may differ. Empty sowing, harvest and duration fields denote unresolved values. SLBC's state-level lending reference provides indicative windows. University crop weather calendars and dated district records are needed for deployment cutoffs. [Karnataka SLBC crop calendar](https://slbckarnataka.com/UserFiles/slbc/167th%20SLBC%20Meeting%20Proceedings.pdf#page=26) · [UAS Bengaluru district crop weather calendars](https://www.uasbangalore.edu.in/en/agrometerology/)
- **Training availability.** The CSV reports raw cleaned target counts, kg/ha target counts, recent counts, and distinct district-years with features for at least one model stage. It includes a pre-2020 staged count for reproducible historical coverage comparisons. Specific training, calibration and held-out sample counts depend on the selected experiment split and stage. Four stage rows for the same crop-season–district–year represent one yield observation. Model readiness requires the separate evaluation results. [Model coverage by stage](../data/processed/model_coverage.csv)

## Selected examples from the inventory

| Crop | Season | Cleaned observations | Feature-panel district-years | Highest reported area districts |
|---|---|---:|---:|---|
| Paddy rice | Kharif | 802 | 590 | Raichur, Ballari, Yadgir |
| Paddy rice | Rabi | 399 | 267 | Raichur, Udupi, Vijayanagara |
| Paddy rice | Summer | 725 | 0 | Raichur, Ballari, Davanagere |
| Maize | Kharif | 752 | 543 | Haveri, Ballari, Belagavi |
| Maize | Rabi | 703 | 502 | Belagavi, Haveri, Bagalkote |
| Maize | Summer | 706 | 0 | Belagavi, Haveri, Shivamogga |
| Pigeon pea | Kharif | 727 | 521 | Kalaburagi, Vijayapura, Raichur |
| Chickpea | Rabi | 676 | 497 | Gadag, Dharwad, Belagavi |
| Finger millet | Kharif | 612 | 430 | Tumakuru, Hassan, Ramanagara |
| Banana | Whole Year | 333 | 0 | Chamarajanagara, Shivamogga, Mysuru |

The archive has labels for crops such as banana and coconut with different bearing cycles. A published planting window for an annual crop is useful for defining cutoff dates. A plantation crop needs bearing-area records, crop-specific harvest cycles and, when available, age and cultivar. The current staged panel covers 14 annual crop–season groups. Summer rice and maize have substantial target histories and remain feature-development candidates. [Crop inventory](crop_inventory.csv)

Coffee has a separate verified supply of district production figures, with 2025–26 marked final and 2026–27 marked post-blossom. The Coffee Board also publishes 2023–24 bearing area, production and productivity for Kodagu, Chikkamagaluru and Hassan. Arabica and robusta harvest windows differ. This inventory records Coffee as cultivated and retains zero joined training rows until consistent species, bearing-area and historical coverage have been assembled. [Coffee production and status](https://coffeeboard.gov.in/coffee-statistics.html) · [Coffee Board harvest windows](https://coffeeboard.gov.in/IndexContent.html)

## Agro-climatic zones and water regimes

Karnataka's NARP system has ten zones. The inventory reports zone codes associated with its leading districts. The companion crosswalk retains multiple zones where documented because zones follow subdistrict geography. Vijayanagara is a separate label in the master and has no direct entry in the cited crosswalk. A historical taluk boundary reconciliation would be needed to assign its areas confidently. Coverage by district cannot identify the zone of a particular field or crop observation. [District-to-zone crosswalk](district_agroclimatic_zones.csv) · [Karnataka LRI agro-climatic zone tables](https://sujala3lri.karnataka.gov.in/MenuItem.aspx?type=acz)

| Code | NARP zone |
|---:|---|
| 1 | North Eastern Transition |
| 2 | North Eastern Dry |
| 3 | Northern Dry |
| 4 | Central Dry |
| 5 | Eastern Dry |
| 6 | Southern Dry |
| 7 | Southern Transition |
| 8 | Northern Transition |
| 9 | Hilly |
| 10 | Coastal |

APY does not label observations as rainfed or irrigated. The inventory records **contextual evidence** such as rainfed seed-production examples in northern Karnataka and the state's 38.66% irrigated share for maize across seasons in 2023–24. That statewide statistic describes a mix of growing systems. Irrigation availability, required water volumes and rainfed/irrigated performance remain unresolved at the district–crop–season–year level. Coffee notes indicate timing of supplemental water in the cited reference. They do not establish field water needs for any individual crop request. [UAS Dharwad seed farms](https://uasd.edu/en/seed-farms/) · [ICAR Karnataka Kharif advisory](https://icar.gov.in/sites/default/files/Circulars/ICAR%20En-Kharif%20Agro-Advisories%20for%20Farmers%202025.pdf#page=126) · [Government maize irrigation table](https://nccd.gov.in/uploads/Agricultural_Statisitcs_at_a_Glance_2024_25_11da3cd37d.pdf#page=100)

## Refresh and expand coverage

Run `python karnataka_yield/build_crop_inventory.py` after regenerating the master and stage panels. The script recalculates counts, area rankings and the crosswalk from the current data and cited reference tables. When new observations arrive, verify district boundaries, crop identities, product bases, estimate status, water regimes and district–crop growing dates before introducing new stage models. The archive-plus-reference inventory still needs more crop-specific calendars and district labels for horticultural and minor crops.

References accessed 12 December 2026.
