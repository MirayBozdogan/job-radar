"""Fields of work, their areas, and the words that job titles in each of them use.

A word ending in * also matches longer words: "mühendis*" matches "Mühendisi".
A title with one of the "never" words of a field, or of an area, does not belong to it.
An area made with field_never=False ignores the "never" words of its field: engineering keeps
software out of its general words, but its software area is made of software jobs.
Users choose a whole field, like "engineering", or areas of it, like "engineering.mechanical".
A whole field also has the general "words" that fit none of its areas, like "engineer".
The panel has the names of the fields and areas, in every language it speaks.
"""


def area(*words, never=(), field_never=True):
    return {"words": list(words), "never": list(never), "field_never": field_never}


SOFTWARE_DEVELOPMENT = area(
    "software engineer*", "software develop*", "developer", "programmer", "backend",
    "back end", "frontend", "front end", "full stack", "fullstack", "android", "ios",
    "mobile engineer", "mobile developer", "web developer", "game developer",
    "yazılım mühendis*", "yazılım geliştir*", "yazılımcı", "application engineer",
    "distributed systems", "engineering manager", "director of engineering",
    "director, engineering",
    never=[
        "business developer", "business development", "developer advocate",
        "developer relations", "developer engagement", "hw developer", "hardware",
        "plc", "front end planning",
    ],
)


FIELDS = {
    "software": {
        "words": ["yazılım*", "software*"],
        "never": ["product manager", "product owner", "sales"],
        "areas": {
            "development": SOFTWARE_DEVELOPMENT,
            "data": area(
                "data engineer*", "data scien*", "data analyst", "data analytics", "machine learning",
                "ml engineer", "ai engineer", "ai transformation", "llm", "nlp",
                "business intelligence", "veri analist*", "veri bilim*", "veri mühendis*",
            ),
            "cloud": area(
                "devops", "cloud", "site reliability", "sre", "platform engineer*",
                "infrastructure engineer*", "bulut",
                never=["finance", "alliances", "design"],
            ),
            "security": area(
                "security engineer*", "security analyst", "information security", "cyber*",
                "siber güvenlik*", "bilgi güvenliği", "penetration", "blue team", "red team",
                "soc analyst", "application security", "security operations",
            ),
            "it": area(
                "it specialist", "it manager", "it support", "it/av", "it administrator",
                "system administrator", "sistem yönetici*", "sistem uzman*", "bilgi işlem*",
                "network engineer", "ağ yönetici*", "help desk", "sap", "erp",
                never=["account manager", "distributed systems"],
            ),
            "testing": area(
                "qa engineer", "qa analyst", "test automation", "software test*", "software quality",
                "sdet", "quality assurance engineer", "yazılım test*", "test uzman*",
            ),
        },
    },
    "engineering": {
        "words": ["engineer", "engineering", "mühendis*"],
        "never": [
            "software*", "yazılım*", "developer", "backend", "frontend", "android", "ios", "data",
            "ai", "security", "cloud", "devops", "sales engineer", "solution architect",
            "solutions architect", "support engineer", "qa", "test", "site reliability",
            "platform", "infrastructure", "engineering manager", "director of engineering",
            "director, engineering", "customer engineer*", "customer success", "analytics",
            "distributed systems", "systems engineer", "reliability", "creative", "demo engineer",
            "full stack", "fullstack", ".net", "forward deployed", "integration engineer*",
            "sales engineering", "support engineering", "solutions engineer*", "iam",
        ],
        "areas": {
            "computer": area(
                "computer engineer*", "computer science", "bilgisayar*", "embedded", "gömülü*",
                "firmware", "hardware engineer*", "hardware developer", "hw developer",
                "donanım*", "fpga", "systems engineer*", "network engineer*", "ağ mühendis*",
                field_never=False,
            ),
            "software": {**SOFTWARE_DEVELOPMENT, "field_never": False},
            "mechanical": area(
                "mechanical", "makine*", "design engineer", "tasarım mühendis*",
                "assembly technolog*", "montaj*", "surface technology", "hydraulic*", "hidrolik*",
                "machinery", "hvac",
            ),
            "electrical": area(
                "electrical", "electronics", "electronic", "elektrik*", "elektronik*", "electrician",
                "elektroniker", "automation engineer*", "automation technician", "automation specialist",
                "otomasyon*", "automatisierung*", "image processing", "embedded", "gömülü*",
                "firmware", "power electronic*", "emc",
            ),
            "industrial": area(
                "industrial engineer*", "endüstri mühendis*", "endüstriyel*", "production engineer*",
                "production planning", "production manager", "production supervisor", "üretim*",
                "manufacturing engineer*", "manufacturing trainee", "imalat*", "work planning",
                "process engineer*", "lean", "plant manager", "fabrika*",
                never=["sales"],
            ),
            "quality": area(
                "quality", "kalite*", "inspection",
                never=["clinical", "content", "food", "translation", "software"],
            ),
            "maintenance": area(
                "maintenance", "bakım*", "technician", "teknisyen*", "tekniker*", "servis*",
                "field expert", "technical supporter", "facility", "facilities",
                never=[
                    "laboratory", "lab", "sample", "research", "chemist*", "vivarium", "microbiology",
                    "environmental", "animal", "warehouse", "quality", "login", "kitchen",
                ],
            ),
            "construction": area(
                "civil", "inşaat*", "architect", "mimar*", "construction", "şantiye*", "structural",
                "statik*",
                never=[
                    "solution*", "services", "system*", "customer", "cloud*", "azure", "sap",
                    "technical", "journey", "fraud", "enterprise", "data", "network*",
                ],
            ),
            "chemistry": area(
                "chemical", "chemist", "kimya*", "materials science", "materials engineer*",
                "malzeme mühendis*", "metallurg*", "metalurji*",
                never=["laborat*"],
            ),
        },
    },
    "hospitality": {
        "words": ["hotel*", "otel*", "tourism", "turizm*"],
        "never": [],
        "areas": {
            "kitchen": area(
                "chef", "cook", "aşçı*", "kitchen", "mutfak*", "steward*", "bulaşıkçı*", "pastry",
                "pasta*", "commis", "baker", "fırın*", "culinary",
                never=["chef de projet", "chef de reception", "chef principal", "chef de rang",
                       "commis de salle", "laundry", "equipe*"],
            ),
            "service": area(
                "waiter", "waitress", "garson*", "barista", "bartender", "barmen", "hostess",
                "restaurant*", "restoran*", "banquet", "in room dining", "food & beverage", "f&b",
                "sommelier", "servis elemanı",
            ),
            "front_office": area(
                "reception", "receptionist", "recepsionist", "resepsiyon*", "front desk",
                "front office", "concierge", "bellboy", "reservation*", "rezervasyon*",
                "night auditor", "guest relations", "misafir ilişkileri",
                never=["echantillon*", "people"],
            ),
            "housekeeping": area(
                "housekeep*", "kat şefi", "kat görevlisi", "laundry", "çamaşır*",
                "room attendant",
            ),
            "spa": area(
                "spa", "kids club", "entertain*", "animasyon*", "animatör*", "wellness",
                never=["spain"],
            ),
            "management": area(
                "hotel manager", "rooms division", "otel müdür*", "general manager", "resort manager",
                never=["assistant"],
            ),
        },
    },
    "sales": {
        "words": ["sales", "satış*"],
        "never": ["engineer", "after sales technical", "sales operations engineer"],
        "areas": {
            "corporate": area(
                "account manager", "account executive", "account director", "business development",
                "pre sales", "presales", "partnership*", "corporate sales", "field sales",
                "kurumsal satış*", "sales executive", "sales manager", "sales specialist",
                "sales representative", "sales agent", "sales development",
            ),
            "retail": area(
                "mağaza*", "store", "shops", "şube*", "kasiyer*", "cashier", "satış danışman*",
                "reyon*", "retail",
            ),
            "category": area("category", "buying", "buyer", "merchandis*", "marketplace", "e commerce"),
            "medical": area("ürün uzmanı", "tıbbi satış*", "medical representative", "medical sales"),
        },
    },
    "marketing": {
        "words": ["marketing", "pazarlama*"],
        "never": ["engineer"],
        "areas": {
            "digital": area(
                "digital marketing", "performance marketing", "growth", "seo", "sem", "crm",
                "campaign*", "kampanya*", "dijital pazarlama*", "paid media", "demand generation",
                never=["product manager", "account executive"],
            ),
            "brand": area(
                "brand", "marka", "communication*", "iletişim*", "public relations",
                "halkla ilişkiler", "pr manager", "pr specialist",
                never=["designer"],
            ),
            "content": area(
                "content", "içerik*", "social media", "sosyal medya*", "copywriter", "metin yazar*",
            ),
            "events": area("event", "events", "etkinlik*"),
            "research": area(
                "insights", "market research", "pazar araştırma*", "consumer research",
                "marketing analyst",
                never=["hr", "finance"],
            ),
        },
    },
    "finance": {
        "words": ["finance", "financial", "finans*"],
        "never": ["night auditor", "fintech"],
        "areas": {
            "accounting": area(
                "accounting", "accountant", "muhasebe*", "ödemeler", "ap supervisor", "payable",
                "receivable", "cost controller", "income controller", "bordro*", "payroll",
                "general ledger",
            ),
            "planning": area(
                "fp&a", "budget", "bütçe*", "financial reporting", "reporting specialist",
                "financial analyst", "finansal analist*", "controlling", "revenue manager",
                "revenue analyst",
            ),
            "audit": area(
                "audit*", "denetim*", "denetçi*", "risk analyst", "risk manager", "risk management",
                "risk operations", "credit risk", "tax", "vergi*", "internal control",
                never=[
                    "night auditor", "engineer*", "data scientist", "account executive", "architect",
                    "sales manager",
                ],
            ),
            "credit": area(
                "credit", "treasury", "hazine*", "collection", "tahsilat*", "kredi*",
                never=["engineer*", "account executive", "design*"],
            ),
        },
    },
    "people": {
        "words": ["human resources", "insan kaynakları", "hr", "people"],
        "never": [],
        "areas": {
            "recruiting": area(
                "recruit*", "talent acquisition", "talent attraction", "sourcer", "işe alım*",
                "seçme yerleştirme",
            ),
            "generalist": area(
                "hrbp", "hr business partner", "hr specialist", "hr generalist", "hr manager",
                "insan kaynakları uzman*", "people & culture", "people partner", "hr operations",
                "employee relations",
            ),
            "learning": area(
                "learning & development", "learning and development", "l&d", "learning experience",
                "people experience", "people & culture", "people and culture", "employee engagement",
                "organizational development", "eğitim ve gelişim*",
            ),
        },
    },
    "office": {
        "words": ["office", "ofis*"],
        "never": ["front office"],
        "areas": {
            "assistant": area(
                "assistant", "asistan*", "administrative", "idari*", "secretary", "sekreter*",
                "office manager", "office coordinator",
            ),
            "projects": area(
                "project manager", "proje yönetici*", "product manager", "product owner",
                "program manager", "scrum master", "project coordinator",
            ),
            "operations": area(
                "operations manager", "operations specialist", "operations associate",
                "business operations", "strategy & operations", "strategy and operations",
                "operasyon*", "business analyst", "iş analist*", "bölge yönetici*", "workplace",
                never=["engineer*", "risk", "compliance", "recruiting", "data", "revenue", "sales"],
            ),
            "legal": area("legal", "hukuk*", "avukat*", "lawyer", "counsel", "compliance", "uyum*"),
        },
    },
    "support": {
        "words": ["customer", "müşteri*"],
        "never": [],
        "areas": {
            "service": area(
                "customer service*", "customer support", "müşteri hizmet*", "call center",
                "çağrı merkezi", "customer care", "customer representative",
            ),
            "success": area("customer success", "customer experience", "müşteri deneyim*"),
            "technical": area(
                "technical support", "support specialist", "support engineer", "teknik destek*",
            ),
        },
    },
    "logistics": {
        "words": ["logistics", "lojistik*"],
        "never": [],
        "areas": {
            "purchasing": area(
                "purchasing", "procurement", "satın alma*", "satınalma*", "source to pay", "sourcing",
            ),
            "warehouse": area(
                "warehouse", "depo", "depocu", "courier", "kurye*", "driver", "şoför*", "sürücü*",
                "sevkiyat*", "delivery driver", "delivery associate", "teslimat*", "dağıtım*", "fleet",
                "filo*",
            ),
            "supply_chain": area(
                "supply chain", "tedarik*", "demand planning", "planning specialist",
                "cross border", "transportation", "nakliye*",
            ),
            "trade": area(
                "foreign trade", "dış ticaret*", "import", "export", "ithalat*", "ihracat*",
                "customs", "gümrük*",
            ),
        },
    },
    "health": {
        "words": [
            "medical", "medikal*", "tıbbi*", "clinical", "klinik*", "sağlık*", "health",
            "dermatoloji*",
        ],
        "never": ["spa", "health & safety"],
        "areas": {
            "nursing": area("nurse", "nursing", "hemşire*", "caregiver", "bakıcı*", "ebe"),
            "doctors": area(
                "doctor", "doktor*", "physician", "hekim*", "pharmacist", "eczacı*", "medical director",
            ),
            "laboratory": area("laboratory", "lab", "laboratuvar*", "biolog*", "biyolog*"),
            "therapy": area(
                "therapist", "terapist*", "psychologist", "psikolog*", "dietitian", "diyetisyen*",
                "fizyoterapist*", "physiotherap*",
            ),
        },
    },
    "design": {
        "words": ["design", "designer", "tasarım*", "artist"],
        "never": ["engineer", "mühendis*"],
        "areas": {
            "graphic": area(
                "graphic", "grafik*", "illustrat*", "illüstrat*", "visual", "görsel*",
                "art director",
            ),
            "product": area(
                "ui", "ux", "product designer", "user experience", "interaction design*",
                "ürün tasarım*",
            ),
            "motion": area(
                "motion", "3d", "animator", "video", "photographer", "fotoğraf*", "editor",
                never=["product manager"],
            ),
            "interior": area("interior", "iç mimar*", "fashion", "moda tasarım*", "textile", "tekstil*"),
        },
    },
    "education": {
        "words": ["education", "eğitim*"],
        "never": [],
        "areas": {
            "teaching": area(
                "teacher", "öğretmen*", "lecturer", "instructor", "eğitmen*", "tutor", "academic",
                "akademik", "öğretim*",
            ),
            "training": area("trainer", "training specialist", "eğitim uzman*", "learning designer"),
        },
    },
}

CHOICES = {
    choice
    for field_id, field in FIELDS.items()
    for choice in (field_id, *(f"{field_id}.{area_id}" for area_id in field["areas"]))
}
