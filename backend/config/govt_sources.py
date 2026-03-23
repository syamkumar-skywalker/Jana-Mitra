"""
Jana Mitra — Government Sources Registry (Complete)
=====================================================
The comprehensive knowledge map for Jana Mitra. Contains every known
government source URL organized by category. This is NOT the limit of
what the system knows — the three-tier + discovery agent handles anything
not listed here. This registry makes common queries faster by skipping
straight to the right source.

Source dictionaries:
    MASTER_PORTALS              — aggregator portals (check first)
    CENTRAL_CITIZEN_SOURCES     — central govt citizen welfare
    KERALA_CITIZEN_SOURCES      — Kerala state citizen welfare
    CENTRAL_SME_SOURCES         — central SME/MSME compliance + funding
    KERALA_SME_SOURCES          — Kerala state SME support
    INDUSTRIAL_EXPORT_SOURCES   — PLI, Make in India, export, trade
    LEGAL_SOURCES               — RTI, consumer, labour, grievance
    MINISTRY_DIRECTORY          — central ministry URLs for fallback
    DISCOVERY_PRIORITY_SOURCES  — sources the discovery agent always checks

Helper functions:
    get_all_sources()
    get_sources_by_category(category)
    get_sources_by_keyword(keyword)
    get_source_by_key(key)
"""

from typing import Any, Dict, List, Optional


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MASTER AGGREGATOR PORTALS — check these FIRST
# They cover thousands of schemes in one place.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MASTER_PORTALS: Dict[str, Dict[str, Any]] = {
    "myscheme": {
        "url": "https://www.myscheme.gov.in",
        "search_url": "https://www.myscheme.gov.in/search?q={query}",
        "description": "GOI official portal with 3000+ Central and State schemes",
        "category": "aggregator",
        "priority": 1,
        "keywords": ["scheme", "government scheme", "central scheme",
                     "state scheme", "benefit", "eligibility"],
    },
    "india_gov": {
        "url": "https://www.india.gov.in",
        "search_url": "https://www.india.gov.in/my-government/schemes",
        "description": "National Portal of India — all government schemes",
        "category": "aggregator",
        "priority": 2,
        "keywords": ["india scheme", "government portal",
                     "national portal", "india gov"],
    },
    "jansamarth": {
        "url": "https://www.jansamarth.in",
        "search_url": "https://www.jansamarth.in/home",
        "description": "GOI loan and financial scheme portal",
        "category": "aggregator",
        "priority": 3,
        "keywords": ["loan portal", "jansamarth", "financial scheme",
                     "government loan"],
    },
    "kerala_gov": {
        "url": "https://kerala.gov.in",
        "search_url": "https://kerala.gov.in/schemes-programs",
        "description": "Official Kerala Government portal — all departments",
        "category": "aggregator",
        "priority": 4,
        "keywords": ["kerala scheme", "kerala government",
                     "kerala portal", "state scheme kerala"],
    },
    "kerala_esevanam": {
        "url": "https://services.kerala.gov.in",
        "description": "900+ Kerala government services online",
        "category": "aggregator",
        "priority": 5,
        "keywords": ["esevanam", "kerala services",
                     "online service", "certificate"],
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CENTRAL GOVERNMENT — CITIZEN SCHEMES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CENTRAL_CITIZEN_SOURCES: Dict[str, Dict[str, Any]] = {

    # ── Housing ────────────────────────────────────────────────────────────
    "pm_awas_urban": {
        "url": "https://pmaymis.gov.in",
        "category": "housing",
        "keywords": ["housing urban", "awas urban", "city house", "flat subsidy"],
    },
    "pm_awas_rural": {
        "url": "https://pmayg.nic.in",
        "category": "housing",
        "keywords": ["housing rural", "awas gramin", "village house", "pucca house"],
    },

    # ── Healthcare ─────────────────────────────────────────────────────────
    "ayushman_bharat": {
        "url": "https://pmjay.gov.in",
        "category": "healthcare",
        "keywords": ["ayushman", "health insurance", "hospital free",
                     "pmjay", "5 lakh health"],
    },
    "pm_jan_arogya": {
        "url": "https://pmjay.gov.in",
        "category": "healthcare",
        "keywords": ["jan arogya", "health card", "golden card",
                     "hospital cashless"],
    },

    # ── Employment ─────────────────────────────────────────────────────────
    "mgnrega": {
        "url": "https://nrega.nic.in",
        "category": "employment",
        "keywords": ["mgnrega", "nrega", "job card", "100 days work",
                     "employment guarantee", "wages rural"],
    },
    "pm_rojgar": {
        "url": "https://pmrpy.gov.in",
        "category": "employment",
        "keywords": ["rojgar protsahan", "pf subsidy",
                     "employer subsidy", "new employment"],
    },
    "pm_kaushal": {
        "url": "https://www.pmkvyofficial.org",
        "category": "skill_training",
        "keywords": ["skill training", "kaushal vikas", "pmkvy",
                     "vocational training", "free training certificate"],
    },
    "e_shram": {
        "url": "https://eshram.gov.in",
        "category": "unorganised_workers",
        "keywords": ["e shram", "unorganised worker", "labour card",
                     "construction worker", "migrant worker", "gig worker"],
    },

    # ── Pensions and Social Security ───────────────────────────────────────
    "nsap": {
        "url": "https://nsap.nic.in",
        "category": "pension",
        "keywords": ["nsap", "old age pension", "widow pension",
                     "disability pension", "national social assistance"],
    },
    "pm_jan_dhan": {
        "url": "https://pmjdy.gov.in",
        "category": "banking",
        "keywords": ["jan dhan", "zero balance account",
                     "bank account free", "pmjdy", "overdraft facility"],
    },
    "pm_suraksha_bima": {
        "url": "https://jansuraksha.gov.in",
        "category": "insurance",
        "keywords": ["suraksha bima", "accident insurance",
                     "12 rupee insurance", "death benefit"],
    },
    "pm_jeevan_jyoti": {
        "url": "https://jansuraksha.gov.in",
        "category": "insurance",
        "keywords": ["jeevan jyoti", "life insurance",
                     "330 rupee insurance", "natural death benefit"],
    },
    "atal_pension": {
        "url": "https://npscra.nsdl.co.in",
        "category": "pension",
        "keywords": ["atal pension", "apy", "pension scheme worker",
                     "retirement pension informal"],
    },

    # ── Education and Scholarships ─────────────────────────────────────────
    "national_scholarships": {
        "url": "https://scholarships.gov.in",
        "category": "scholarship",
        "keywords": ["scholarship", "student financial", "education support",
                     "nsp", "minority scholarship", "sc st scholarship"],
    },
    "pm_poshan": {
        "url": "https://pmposhan.education.gov.in",
        "category": "education",
        "keywords": ["mid day meal", "school meal", "pm poshan",
                     "nutrition scheme"],
    },

    # ── Agriculture ────────────────────────────────────────────────────────
    "pm_kisan": {
        "url": "https://pmkisan.gov.in",
        "category": "agriculture",
        "keywords": ["pm kisan", "farmer 6000", "kisan samman",
                     "agriculture money", "farmer direct benefit"],
    },
    "pm_fasal_bima": {
        "url": "https://pmfby.gov.in",
        "category": "agriculture",
        "keywords": ["fasal bima", "crop insurance", "agriculture insurance",
                     "flood crop loss", "drought"],
    },
    "kisan_credit_card": {
        "url": "https://www.nabard.org",
        "category": "agriculture_finance",
        "keywords": ["kisan credit card", "kcc", "farmer loan",
                     "crop loan", "agriculture credit"],
    },

    # ── Women and Child ────────────────────────────────────────────────────
    "beti_bachao": {
        "url": "https://wcd.nic.in/bbbp-schemes",
        "category": "women_child",
        "keywords": ["beti bachao", "girl child", "daughter scheme", "sukanya"],
    },
    "sukanya_samriddhi": {
        "url": "https://www.nsiindia.gov.in",
        "category": "savings",
        "keywords": ["sukanya samriddhi", "girl savings",
                     "daughter account", "girl education fund"],
    },
    "ujjwala": {
        "url": "https://pmuy.gov.in",
        "category": "energy",
        "keywords": ["ujjwala", "lpg free", "gas cylinder bpl",
                     "cooking gas", "free gas connection"],
    },

    # ── Digital and Financial Inclusion ────────────────────────────────────
    "digidhan": {
        "url": "https://digipay.gov.in",
        "category": "digital_payments",
        "keywords": ["digital payment", "cashback",
                     "upi reward", "lucky draw digital"],
    },
    "pm_svamitva": {
        "url": "https://svamitva.nic.in",
        "category": "property_rights",
        "keywords": ["svamitva", "property card",
                     "village property", "land record drone"],
    },
    "jal_jeevan": {
        "url": "https://jaljeevanmission.gov.in",
        "category": "water",
        "keywords": ["jal jeevan", "tap water",
                     "har ghar jal", "water connection home"],
    },
    "pm_svanidhi": {
        "url": "https://pmsvanidhi.mohua.gov.in",
        "category": "street_vendor",
        "keywords": ["svanidhi", "street vendor loan", "rehdi patri",
                     "hawker loan", "10000 loan vendor"],
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KERALA STATE — CITIZEN SCHEMES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KERALA_CITIZEN_SOURCES: Dict[str, Dict[str, Any]] = {

    # ── Pensions — Sevana ──────────────────────────────────────────────────
    "sevana_pension": {
        "url": "https://ikm.gov.in",
        "alt_url": "https://sjd.kerala.gov.in",
        "category": "pension",
        "keywords": ["sevana", "kerala pension", "agricultural pension",
                     "fishermen pension", "widow pension kerala",
                     "disability pension kerala", "unmarried women pension"],
    },
    "aaswasakiranam": {
        "url": "https://sjd.kerala.gov.in",
        "category": "pension",
        "keywords": ["aaswasakiranam", "aswasakiranam",
                     "destitute pension", "poorest pension"],
    },

    # ── Healthcare ─────────────────────────────────────────────────────────
    "karunya_health": {
        "url": "https://kasp.kerala.gov.in",
        "category": "healthcare",
        "keywords": ["karunya", "kasp", "health coverage",
                     "5 lakh health kerala", "below poverty health"],
    },
    "medisep": {
        "url": "https://medisep.kerala.gov.in",
        "category": "healthcare",
        "keywords": ["medisep", "government employee health",
                     "health insurance kerala employee"],
    },

    # ── Housing ────────────────────────────────────────────────────────────
    "life_mission": {
        "url": "https://lifemission.kerala.gov.in",
        "category": "housing",
        "keywords": ["life mission", "life kerala", "homeless housing",
                     "free house kerala", "eal housing"],
    },

    # ── Social Welfare ─────────────────────────────────────────────────────
    "social_justice_dept": {
        "url": "https://sjd.kerala.gov.in",
        "search_paths": ["/schemes.php"],
        "category": "social_welfare",
        "keywords": ["social justice", "welfare kerala",
                     "disability welfare", "sc st welfare",
                     "minority welfare", "transgender"],
    },
    "mandahasam": {
        "url": "https://sjd.kerala.gov.in",
        "category": "senior_citizen",
        "keywords": ["mandahasam", "dentures elderly",
                     "teeth senior citizen", "dental scheme"],
    },
    "sabhalam": {
        "url": "https://sjd.kerala.gov.in",
        "category": "transgender",
        "keywords": ["sabhalam", "transgender scholarship",
                     "transgender education"],
    },
    "mangalyam": {
        "url": "https://schemes.wcd.kerala.gov.in",
        "category": "marriage_assistance",
        "keywords": ["mangalyam", "marriage assistance",
                     "wedding support", "girl marriage scheme"],
    },
    "vidyadhanam": {
        "url": "https://schemes.wcd.kerala.gov.in",
        "category": "scholarship",
        "keywords": ["vidyadhanam", "education scholarship",
                     "student support wcd kerala"],
    },

    # ── Women ──────────────────────────────────────────────────────────────
    "women_child_dept": {
        "url": "https://schemes.wcd.kerala.gov.in",
        "category": "women_child",
        "keywords": ["women scheme kerala", "wcd kerala",
                     "abhayakiranam", "sahayahastham"],
    },
    "kudumbashree": {
        "url": "https://kudumbashree.org",
        "category": "women_enterprise",
        "keywords": ["kudumbashree", "women self help", "nhg",
                     "neighbourhood group", "micro enterprise women",
                     "cm helping hand loan"],
    },

    # ── Employment and Skills ──────────────────────────────────────────────
    "norka_roots": {
        "url": "https://norkaroots.org",
        "category": "nri_welfare",
        "keywords": ["norka", "nri kerala", "return migrant",
                     "gulf returnee", "pravasi welfare", "emigrant scheme"],
    },
    "kerala_ewf": {
        "url": "https://ewfkerala.in",
        "category": "workers_welfare",
        "keywords": ["employee welfare", "worker fund",
                     "ewf kerala", "employee welfare fund"],
    },

    # ── Local Governance ───────────────────────────────────────────────────
    "lsg_schemes": {
        "url": "https://lsgkerala.gov.in",
        "search_paths": ["/en/schemes"],
        "category": "local_governance",
        "keywords": ["panchayat scheme", "ward scheme", "grama sabha scheme",
                     "chicken distribution", "goat scheme", "seed distribution",
                     "fertiliser", "solar panel panchayat",
                     "toilet construction panchayat", "well deepening",
                     "beneficiary list"],
    },
    "k_smart": {
        "url": "https://lsgkerala.gov.in",
        "category": "digital_services",
        "keywords": ["k smart", "ksmart", "local body",
                     "online services panchayat",
                     "municipality services online"],
    },
    "akshaya": {
        "url": "https://akshaya.kerala.gov.in",
        "category": "digital_services",
        "keywords": ["akshaya", "e-kendram", "akshaya centre",
                     "certificate online", "digital seva"],
    },

    # ── Agriculture and Fisheries ──────────────────────────────────────────
    "kerala_agriculture": {
        "url": "https://keralaagriculture.gov.in",
        "category": "agriculture",
        "keywords": ["kerala agriculture", "krishi bhavan",
                     "farm subsidy kerala", "paddy support",
                     "vegetable cultivation scheme"],
    },
    "supplyco_paddy": {
        "url": "https://civilsupplieskerala.gov.in",
        "category": "agriculture",
        "keywords": ["supplyco paddy", "paddy procurement",
                     "rice purchase government", "msp paddy kerala"],
    },
    "matsyafed": {
        "url": "https://matsyafed.kerala.gov.in",
        "category": "fisheries",
        "keywords": ["matsyafed", "fishermen scheme", "fisher welfare",
                     "boat subsidy", "fishing net scheme",
                     "fishermen insurance"],
    },
    "karshaka_welfare": {
        "url": "https://keralaagriculture.gov.in",
        "category": "farmer_welfare",
        "keywords": ["karshaka", "farmer pension", "agriculture worker",
                     "plantation worker", "farmer accident insurance"],
    },

    # ── Scheduled Caste and Tribe ──────────────────────────────────────────
    "sc_department": {
        "url": "https://scstdc.kerala.gov.in",
        "category": "sc_welfare",
        "keywords": ["sc scheme", "dalit welfare", "scheduled caste kerala",
                     "harijan scheme", "ambedkar scheme"],
    },
    "tribal_dept": {
        "url": "https://tribes.kerala.gov.in",
        "category": "tribal_welfare",
        "keywords": ["tribal scheme", "adivasi welfare",
                     "scheduled tribe kerala",
                     "forest land title", "tribal housing"],
    },

    # ── Education ──────────────────────────────────────────────────────────
    "higher_education": {
        "url": "https://highereducation.kerala.gov.in",
        "category": "education",
        "keywords": ["higher education kerala", "college scholarship",
                     "merit scholarship kerala",
                     "minority scholarship kerala"],
    },
    "general_education": {
        "url": "https://education.kerala.gov.in",
        "category": "education",
        "keywords": ["school scheme kerala", "free textbook",
                     "scholarship school", "special school"],
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CENTRAL GOVERNMENT — SME AND MSME
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CENTRAL_SME_SOURCES: Dict[str, Dict[str, Any]] = {

    # ── Registration and Compliance ────────────────────────────────────────
    "udyam": {
        "url": "https://udyamregistration.gov.in",
        "category": "msme_registration",
        "keywords": ["udyam", "msme registration", "small business register",
                     "enterprise certificate"],
    },
    "gst_portal": {
        "url": "https://gst.gov.in",
        "category": "taxation",
        "keywords": ["gst", "tax registration", "gst return", "invoice",
                     "input tax credit", "composition scheme", "gst threshold"],
    },
    "mca21": {
        "url": "https://www.mca.gov.in",
        "category": "company_registration",
        "keywords": ["company registration", "pvt ltd", "llp", "mca",
                     "incorporation", "directors", "annual return"],
    },
    "gem_portal": {
        "url": "https://gem.gov.in",
        "category": "government_procurement",
        "keywords": ["gem", "government procurement", "government marketplace",
                     "sell to govt", "tender small business"],
    },
    "shram_suvidha": {
        "url": "https://shramsuvidha.gov.in",
        "category": "labour_compliance",
        "keywords": ["labour compliance", "pf registration",
                     "esi registration", "factory act",
                     "shop establishment central"],
    },
    "epfo": {
        "url": "https://www.epfindia.gov.in",
        "category": "pf_compliance",
        "keywords": ["pf", "provident fund", "epfo",
                     "employee pf", "pf registration employer"],
    },
    "esic": {
        "url": "https://www.esic.in",
        "category": "esi_compliance",
        "keywords": ["esi", "employee state insurance", "esic",
                     "health insurance employee", "medical benefit worker"],
    },
    "fssai": {
        "url": "https://fssai.gov.in",
        "category": "food_license",
        "keywords": ["fssai", "food license", "food safety",
                     "food registration", "food business operator",
                     "bakery license", "restaurant license",
                     "home food business"],
    },
    "bis_india": {
        "url": "https://www.bis.gov.in",
        "category": "quality_certification",
        "keywords": ["bis", "isi mark", "quality certification",
                     "product certification", "hallmarking gold",
                     "bis registration"],
    },

    # ── Funding and Loans ──────────────────────────────────────────────────
    "mudra": {
        "url": "https://mudra.org.in",
        "category": "loan",
        "keywords": ["mudra", "shishu loan", "kishor loan", "tarun loan",
                     "mudra yojana", "small business loan 50000",
                     "business loan without collateral"],
    },
    "pmegp": {
        "url": "https://www.kviconline.gov.in",
        "category": "startup_funding",
        "keywords": ["pmegp", "employment generation", "manufacturing subsidy",
                     "service subsidy", "new unit subsidy", "kvic scheme"],
    },
    "startup_india": {
        "url": "https://startupindia.gov.in",
        "category": "startup",
        "keywords": ["startup india", "dpiit recognition",
                     "80iac tax exemption", "startup fund of funds",
                     "startup registration"],
    },
    "cgtmse": {
        "url": "https://cgtmse.in",
        "category": "credit_guarantee",
        "keywords": ["cgtmse", "collateral free loan", "credit guarantee",
                     "no security business loan", "cgfmu"],
    },
    "sidbi": {
        "url": "https://www.sidbi.in",
        "category": "msme_finance",
        "keywords": ["sidbi", "msme finance", "small industry bank",
                     "refinance msme"],
    },
    "stand_up_india": {
        "url": "https://www.standupmitra.in",
        "category": "sc_st_women_loan",
        "keywords": ["stand up india", "sc st entrepreneur",
                     "women entrepreneur loan",
                     "10 lakh 1 crore loan", "greenfield enterprise"],
    },
    "pm_formalisation": {
        "url": "https://pmsvanidhi.mohua.gov.in",
        "category": "informal_business",
        "keywords": ["svanidhi", "street vendor", "hawker scheme",
                     "vendor loan", "digital payment reward"],
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KERALA STATE — SME AND MSME
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KERALA_SME_SOURCES: Dict[str, Dict[str, Any]] = {
    "kerala_industry": {
        "url": "https://industry.kerala.gov.in",
        "category": "kerala_industrial",
        "keywords": ["kerala msme", "kerala industry", "state subsidy",
                     "kerala industrial", "single window clearance kerala"],
    },
    "kfc": {
        "url": "https://www.kfc.org",
        "category": "kerala_finance",
        "keywords": ["kfc", "kerala financial corporation", "term loan kerala",
                     "kfc loan", "medium industry loan kerala"],
    },
    "ksidc": {
        "url": "https://www.ksidc.org",
        "category": "industrial_development",
        "keywords": ["ksidc", "industrial development",
                     "kerala industrial estate",
                     "plot factory kerala", "shed rental industrial"],
    },
    "kinfra": {
        "url": "https://kinfra.org",
        "category": "infrastructure",
        "keywords": ["kinfra", "industrial park",
                     "export promotion zone kerala",
                     "apparel park", "food park kerala"],
    },
    "kied": {
        "url": "https://kied.info",
        "category": "entrepreneurship",
        "keywords": ["kied", "entrepreneurship training",
                     "startup kerala", "edp training",
                     "business idea development"],
    },
    "kerala_startup": {
        "url": "https://startupmission.kerala.gov.in",
        "category": "startup",
        "keywords": ["kerala startup mission", "ksum",
                     "startup incubator kerala",
                     "technology startup kerala"],
    },
    "keralabusiness": {
        "url": "https://keralabusiness.in",
        "category": "business_aggregator",
        "keywords": ["kerala business", "invest kerala",
                     "business opportunities kerala"],
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# INDUSTRIAL MISSIONS AND EXPORT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

INDUSTRIAL_EXPORT_SOURCES: Dict[str, Dict[str, Any]] = {

    # ── PLI and Manufacturing ──────────────────────────────────────────────
    "pli_portal": {
        "url": "https://pli.gov.in",
        "category": "pli",
        "keywords": ["pli", "production linked incentive",
                     "manufacturing incentive", "electronics pli",
                     "textile pli", "pharma pli", "food pli",
                     "auto component pli"],
    },
    "make_in_india": {
        "url": "https://makeinindia.com",
        "category": "manufacturing",
        "keywords": ["make in india", "domestic manufacturing",
                     "gem procurement", "indian manufacturer",
                     "verified manufacturer"],
    },
    "dpiit": {
        "url": "https://dpiit.gov.in",
        "category": "industrial_policy",
        "keywords": ["dpiit", "industrial policy", "fdi policy",
                     "startup policy", "ip india", "patent filing"],
    },

    # ── Semiconductor and Electronics ──────────────────────────────────────
    "isem_meity": {
        "url": "https://meity.gov.in",
        "category": "semiconductor",
        "keywords": ["semiconductor mission", "isem", "chip manufacturing",
                     "pcb", "electronics manufacturing cluster",
                     "emc scheme", "msips", "electronics assembly"],
    },
    "iesa": {
        "url": "https://iesaonline.org",
        "category": "electronics_association",
        "keywords": ["iesa", "electronics industry",
                     "semiconductor association india"],
    },

    # ── Export Portals ─────────────────────────────────────────────────────
    "dgft": {
        "url": "https://dgft.gov.in",
        "category": "foreign_trade",
        "keywords": ["iec", "import export code", "foreign trade policy",
                     "rodtep", "advance authorisation", "epcg",
                     "export incentive", "deemed export", "meis seis"],
    },
    "export_hubs": {
        "url": "https://commerce.gov.in",
        "category": "export_districts",
        "keywords": ["districts as export hubs", "depc",
                     "district export committee", "export hub kerala",
                     "local product export"],
    },
    "ecgc": {
        "url": "https://www.ecgc.in",
        "category": "export_insurance",
        "keywords": ["ecgc", "export credit insurance",
                     "buyer default insurance", "export risk cover",
                     "export guarantee"],
    },

    # ── Export Promotion Councils ──────────────────────────────────────────
    "apeda": {
        "url": "https://apeda.gov.in",
        "category": "agricultural_export",
        "keywords": ["apeda", "agricultural export", "food export",
                     "spices export", "rice export", "meat export",
                     "processed food export"],
    },
    "spices_board": {
        "url": "https://www.indianspices.com",
        "category": "spices_export",
        "keywords": ["spices board", "pepper export", "cardamom export",
                     "spice certification", "kerala spices international"],
    },
    "coir_board": {
        "url": "https://coirboard.gov.in",
        "category": "coir_export",
        "keywords": ["coir board", "coir export", "coconut fibre",
                     "coir scheme", "coir subsidy kerala"],
    },
    "eepc": {
        "url": "https://www.eepcindia.org",
        "category": "engineering_export",
        "keywords": ["eepc", "engineering export",
                     "metal products export", "machinery export"],
    },
    "texprocil": {
        "url": "https://www.texprocil.org",
        "category": "textile_export",
        "keywords": ["texprocil", "textile export",
                     "cotton export", "fabric export"],
    },
    "handicrafts_export": {
        "url": "https://www.epch.in",
        "category": "handicrafts_export",
        "keywords": ["handicrafts export", "epch",
                     "artisan export", "craft export"],
    },
    "fieo": {
        "url": "https://www.fieo.org",
        "category": "export_federation",
        "keywords": ["fieo", "exporter federation", "export training",
                     "buyer seller meet", "export documentation training"],
    },

    # ── Trade Fair ─────────────────────────────────────────────────────────
    "india_trade": {
        "url": "https://www.indiatradeindia.com",
        "category": "trade_fair",
        "keywords": ["trade fair", "exhibition",
                     "buyer seller meet", "export fair"],
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LEGAL AND RIGHTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

LEGAL_SOURCES: Dict[str, Dict[str, Any]] = {
    "rti_portal": {
        "url": "https://rtionline.gov.in",
        "alt_url": "https://rti.gov.in",
        "category": "rti",
        "keywords": ["rti", "right to information", "information request",
                     "government record access",
                     "pio public information officer"],
    },
    "india_code": {
        "url": "https://indiacode.nic.in",
        "category": "legislation",
        "keywords": ["act text", "law section",
                     "legislation india", "statute book"],
    },
    "kerala_panchayat_act": {
        "url": "https://lsgkerala.gov.in",
        "search_paths": ["/en/acts-rules"],
        "category": "local_governance_law",
        "keywords": ["panchayat act", "grama sabha rights",
                     "ward member duty", "beneficiary selection rules",
                     "panchayat raj act kerala"],
    },
    "kerala_right_services": {
        "url": "https://kerala.gov.in",
        "category": "public_services_law",
        "keywords": ["right to public service",
                     "service delivery timeline",
                     "government service deadline",
                     "appeal officer service"],
    },
    "consumer_forum": {
        "url": "https://consumerhelpline.gov.in",
        "category": "consumer_rights",
        "keywords": ["consumer complaint", "product defect",
                     "service complaint", "refund right",
                     "consumer court", "consumer forum"],
    },
    "labour_ministry": {
        "url": "https://labour.gov.in",
        "category": "labour_law",
        "keywords": ["labour law", "minimum wage", "overtime rights",
                     "termination rights", "maternity benefit",
                     "gratuity", "labour code"],
    },
    "msme_samadhaan": {
        "url": "https://msmesamadhaan.gov.in",
        "category": "payment_dispute",
        "keywords": ["msme payment", "delayed payment", "samadhaan",
                     "45 days payment", "large company payment dispute"],
    },
    "lokayukta_kerala": {
        "url": "https://vigilance.kerala.gov.in",
        "category": "anti_corruption",
        "keywords": ["lokayukta", "corruption complaint",
                     "elected representative complaint",
                     "bribery complaint", "vigilance kerala"],
    },
    "grievance_portal": {
        "url": "https://pgportal.gov.in",
        "category": "central_grievance",
        "keywords": ["central grievance", "cpgrams",
                     "central government complaint",
                     "ministry complaint"],
    },
    "cm_kerala_helpline": {
        "url": "https://cmdistressrelief.kerala.gov.in",
        "category": "kerala_helpline",
        "keywords": ["cm helpline", "kerala helpline",
                     "distress relief", "chief minister complaint"],
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CENTRAL MINISTRIES DIRECTORY — used by discovery agent fallback
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MINISTRY_DIRECTORY: Dict[str, str] = {
    "agriculture": "https://agricoop.nic.in",
    "animal_husbandry": "https://dahd.nic.in",
    "chemicals": "https://chemicals.nic.in",
    "civil_aviation": "https://civilaviation.gov.in",
    "coal": "https://coal.nic.in",
    "commerce": "https://commerce.gov.in",
    "consumer_affairs": "https://consumeraffairs.nic.in",
    "defence": "https://mod.gov.in",
    "education": "https://education.gov.in",
    "electronics_it": "https://meity.gov.in",
    "environment": "https://moef.gov.in",
    "finance": "https://finmin.nic.in",
    "fisheries": "https://dof.gov.in",
    "food_processing": "https://mofpi.gov.in",
    "food_public_distribution": "https://dfpd.gov.in",
    "health": "https://mohfw.gov.in",
    "heavy_industries": "https://heavyindustry.gov.in",
    "home": "https://mha.gov.in",
    "housing": "https://mohua.gov.in",
    "jal_shakti": "https://jalshakti-ddws.gov.in",
    "labour": "https://labour.gov.in",
    "law_justice": "https://lawmin.gov.in",
    "micro_small_medium": "https://msme.gov.in",
    "mines": "https://mines.gov.in",
    "new_renewable_energy": "https://mnre.gov.in",
    "petroleum": "https://petroleum.nic.in",
    "power": "https://powermin.gov.in",
    "railways": "https://indianrailways.gov.in",
    "road_transport": "https://morth.nic.in",
    "rural_development": "https://rural.nic.in",
    "science_technology": "https://dst.gov.in",
    "shipping": "https://shipmin.gov.in",
    "skill_development": "https://skilldevelopment.gov.in",
    "social_justice": "https://socialjustice.gov.in",
    "statistics": "https://mospi.gov.in",
    "steel": "https://steel.gov.in",
    "textiles": "https://texmin.nic.in",
    "tourism": "https://tourism.gov.in",
    "tribal": "https://tribal.nic.in",
    "women_child": "https://wcd.nic.in",
    "youth_sports": "https://yas.nic.in",
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DISCOVERY PRIORITY SOURCES — the discovery agent checks these first
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DISCOVERY_PRIORITY_SOURCES: Dict[str, Dict[str, Any]] = {
    "pib": {
        "url": "https://pib.gov.in",
        "search_url": "https://pib.gov.in/search.aspx?reg=3&lang=1&query={query}",
        "description": "Press Information Bureau — every new Central scheme announced here first",
    },
    "myscheme_search": {
        "url": "https://www.myscheme.gov.in",
        "search_url": "https://www.myscheme.gov.in/search?q={query}",
        "description": "3000+ schemes with full eligibility details",
    },
    "egazette": {
        "url": "https://egazette.nic.in",
        "search_url": "https://egazette.nic.in/SearchBrowse.aspx",
        "description": "Official Gazette of India — ground truth for legal changes",
    },
    "india_budget": {
        "url": "https://indiabudget.gov.in",
        "description": "New schemes announced in Union Budget",
    },
    "kerala_prd": {
        "url": "https://prd.kerala.gov.in",
        "description": "Kerala Public Relations Dept — all state scheme announcements",
    },
}

# ── Background discovery schedule URLs ─────────────────────────────────────

DAILY_DISCOVERY_URLS: List[str] = [
    "https://pib.gov.in/AllRelease.aspx",
    "https://prd.kerala.gov.in/latest-news",
    "https://www.myscheme.gov.in/schemes?sort=newest",
]

WEEKLY_DISCOVERY_URLS: List[str] = [
    "https://egazette.nic.in",
    "https://sjd.kerala.gov.in/news.php",
    "https://lsgkerala.gov.in/en/news",
    "https://industry.kerala.gov.in/news.php",
]

KERALA_FALLBACK_URLS: List[str] = [
    "https://kerala.gov.in/schemes-programs",
    "https://sjd.kerala.gov.in/schemes.php",
    "https://lsgkerala.gov.in/en/schemes",
    "https://industry.kerala.gov.in/schemes.php",
    "https://keralabusiness.in",
    "https://www.kfc.org/schemes",
    "https://www.ksidc.org/schemes",
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MERGED FLAT LOOKUP — used by smart_retrieval.py
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ALL_SOURCES: Dict[str, Dict[str, Any]] = {
    **MASTER_PORTALS,
    **CENTRAL_CITIZEN_SOURCES,
    **KERALA_CITIZEN_SOURCES,
    **CENTRAL_SME_SOURCES,
    **KERALA_SME_SOURCES,
    **INDUSTRIAL_EXPORT_SOURCES,
    **LEGAL_SOURCES,
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def get_all_sources() -> Dict[str, Dict[str, Any]]:
    """
    Returns ALL sources as a flat dictionary.
    This is the primary lookup used by smart_retrieval.py.
    """
    return ALL_SOURCES


def get_source_by_key(key: str) -> Optional[Dict[str, Any]]:
    """
    Look up a single source by its registry key.

    Args:
        key: source registry key (e.g. "ayushman_bharat", "gst_portal")

    Returns:
        source dict if found, None otherwise
    """
    return ALL_SOURCES.get(key)


def get_sources_by_category(category: str) -> Dict[str, Dict[str, Any]]:
    """
    Get all sources that belong to a given category.

    Args:
        category: category string (e.g. "housing", "pension", "taxation")

    Returns:
        dict of matching source_key → source_info
    """
    return {
        key: info for key, info in ALL_SOURCES.items()
        if info.get("category", "") == category
    }


def get_sources_by_keyword(keyword: str) -> Dict[str, Dict[str, Any]]:
    """
    Find sources whose keyword lists contain or match the given keyword.
    Uses case-insensitive substring matching for flexibility.

    Args:
        keyword: search term (English)

    Returns:
        dict of matching source_key → source_info, scored by overlap count
    """
    keyword_lower = keyword.lower().strip()
    if not keyword_lower:
        return {}

    matches: Dict[str, Dict[str, Any]] = {}
    keyword_words = set(keyword_lower.split())

    for key, info in ALL_SOURCES.items():
        source_keywords = info.get("keywords", [])
        score = 0

        for src_kw in source_keywords:
            src_kw_lower = src_kw.lower()
            # Exact substring match
            if keyword_lower in src_kw_lower or src_kw_lower in keyword_lower:
                score += 2
            # Word overlap match
            else:
                src_words = set(src_kw_lower.split())
                overlap = keyword_words & src_words
                if overlap:
                    score += len(overlap)

        if score > 0:
            enriched_info = dict(info)
            enriched_info["_match_score"] = score
            matches[key] = enriched_info

    # Sort by score descending
    return dict(
        sorted(matches.items(), key=lambda x: x[1].get("_match_score", 0), reverse=True)
    )


def get_ministry_url(ministry_key: str) -> Optional[str]:
    """
    Look up a ministry URL from the directory.

    Args:
        ministry_key: ministry identifier (e.g. "agriculture", "health")

    Returns:
        URL string if found, None otherwise
    """
    return MINISTRY_DIRECTORY.get(ministry_key)


def get_all_ministry_urls() -> Dict[str, str]:
    """Returns the full ministry directory."""
    return dict(MINISTRY_DIRECTORY)
