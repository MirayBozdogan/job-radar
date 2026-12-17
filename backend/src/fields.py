"""Fields of work and the words that job titles in each of them use.

A word ending in * also matches longer words: "mühendis*" matches "Mühendisi".
A title with one of the "never" words does not belong to the field.
"""

FIELDS = {
    "hospitality": {
        "label": "Hotel & food",
        "words": [
            "waiter", "waitress", "garson*", "barista", "bartender", "barmen", "chef", "cook",
            "aşçı*", "kitchen", "mutfak*", "steward*", "bulaşıkçı*", "reception", "receptionist", "recepsionist", "recep*ist",
            "resepsiyon*", "front desk", "front office", "concierge", "bellboy", "hostess",
            "reservation*", "rezervasyon*", "housekeep*", "kat şefi", "kat görevlisi",
            "food & beverage", "f&b", "restaurant*", "restoran*", "banquet", "night auditor",
            "rooms division", "floor supervisor", "hygiene", "kids club", "spa", "hotel*", "otel*",
        ],
        "never": [],
    },
    "sales": {
        "label": "Sales & retail",
        "words": [
            "sales", "satış*", "business development", "account manager", "account executive",
            "account director", "partnership*", "marketplace", "mağaza*", "şube*", "store", "shops",
            "kasiyer*", "cashier", "merchandising", "buying", "category", "ürün uzmanı",
        ],
        "never": ["engineer", "after sales technical"],
    },
    "marketing": {
        "label": "Marketing",
        "words": [
            "marketing", "pazarlama*", "social media", "sosyal medya*", "communication*",
            "iletişim*", "brand", "marka", "content", "içerik*", "crm", "growth", "campaign*",
            "kampanya*", "seo", "public relations", "halkla ilişkiler", "event*", "etkinlik*",
        ],
        "never": ["engineer"],
    },
    "finance": {
        "label": "Finance & accounting",
        "words": [
            "finance", "financial", "finans*", "accounting", "accountant", "muhasebe*", "audit*",
            "denetim*", "denetçi*", "credit", "budget", "bütçe*", "controller", "payroll",
            "bordro*", "treasury", "hazine*", "fp&a", "ap supervisor", "ödemeler", "tax",
            "vergi*", "revenue",
        ],
        "never": ["night auditor"],
    },
    "people": {
        "label": "Human resources",
        "words": [
            "human resources", "insan kaynakları", "hr", "hrbp", "recruiter", "recruitment",
            "talent", "people", "işe alım*",
        ],
        "never": [],
    },
    "office": {
        "label": "Office & management",
        "words": [
            "assistant", "asistan*", "administrative", "idari*", "secretary", "sekreter*",
            "office", "ofis*", "operations", "operasyon*", "project manager", "proje yönetici*",
            "product manager", "product owner", "business analyst", "strategy", "bölge yönetici*",
            "workplace", "legal", "hukuk*", "avukat*", "lawyer", "compliance",
        ],
        "never": ["front office"],
    },
    "support": {
        "label": "Customer service",
        "words": [
            "customer service*", "customer support", "customer success", "customer experience",
            "müşteri*", "call center", "çağrı merkezi", "technical support", "support specialist",
        ],
        "never": [],
    },
    "logistics": {
        "label": "Logistics & purchasing",
        "words": [
            "logistics", "lojistik*", "purchasing", "procurement", "satın alma*", "satınalma*",
            "warehouse", "depo", "depocu", "courier", "kurye*", "driver", "şoför*", "sürücü*",
            "supply chain", "tedarik*", "foreign trade", "dış ticaret*", "cross border",
            "import", "export", "ithalat*", "ihracat*", "sevkiyat*", "source to pay",
        ],
        "never": [],
    },
    "engineering": {
        "label": "Engineering & technical",
        "words": [
            "engineer", "engineering", "mühendis*", "maintenance", "bakım*", "technician",
            "teknisyen*", "tekniker*", "electrician", "elektrik*", "mechanical", "makine*",
            "production", "üretim*", "quality", "kalite*", "architect", "mimar*", "automation",
            "assembly", "technical product", "technical supporter",
        ],
        "never": [
            "software*", "yazılım*", "backend", "frontend", "android", "ios", "data", "ai",
            "security", "sales engineer", "solution architect", "solutions architect",
        ],
    },
    "health": {
        "label": "Health & laboratory",
        "words": [
            "nurse", "hemşire*", "doctor", "doktor*", "physician", "hekim*", "pharmacist",
            "eczacı*", "laboratory", "lab", "laboratuvar*", "medical", "medikal*", "tıbbi*",
            "therapist", "terapist*", "clinical", "klinik*", "psychologist", "psikolog*",
            "dietitian", "diyetisyen*", "fizyoterapist*", "sağlık*", "dermatoloji*",
        ],
        "never": ["spa"],
    },
    "design": {
        "label": "Design & art",
        "words": [
            "design", "designer", "tasarım*", "graphic", "grafik*", "illustrator", "artist",
            "animator", "ui", "ux", "photographer", "fotoğraf*", "video",
        ],
        "never": ["engineer", "mühendis*"],
    },
    "software": {
        "label": "Software & IT",
        "words": [
            "software*", "yazılım*", "developer", "backend", "back end", "frontend", "front end",
            "full stack", "fullstack", "android", "ios", "devops", "cloud", "data engineer",
            "data science", "data scientist", "data analyst", "data analytics", "veri analist*", "veri bilim*", "veri mühendis*",
            "ai engineer", "ai transformation", "security engineer", "it specialist",
            "it manager", "system administrator", "sistem yönetici*", "bilgi işlem*", "sap",
        ],
        "never": ["product manager"],
    },
    "education": {
        "label": "Education",
        "words": [
            "teacher", "öğretmen*", "instructor", "eğitmen*", "trainer", "eğitim*", "tutor",
            "academic", "akademik", "lecturer",
        ],
        "never": [],
    },
}
