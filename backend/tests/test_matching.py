import pytest

from fields import FIELDS
from matching import DEFAULT_FILTERS, in_area, in_field, matches

ANY = {"fields": [], "keywords": [], "excluded": [], "locations": []}


def job(title="Engineer", location="Istanbul"):
    return {"title": title, "location": location}


@pytest.mark.parametrize(
    ("title", "keyword", "expected"),
    [
        ("Software Intern", "intern", True),
        ("International Sales", "intern", False),
        ("Full-Stack Developer", "full stack", True),
        ("C++ Developer", "c++", True),
        ("STAJYER Yazılımcı", "stajyer", True),
        ("Yazılım Mühendisi", "YAZILIM", True),
        ("Yazılım Mühendisi", "mühendis", False),
        ("Yazılım Mühendisi", "mühendis*", True),
    ],
)
def test_keywords_match_whole_words(title, keyword, expected):
    assert matches(job(title), {**ANY, "keywords": [keyword]}) is expected


@pytest.mark.parametrize("location", ["İstanbul, Türkiye", "ISTANBUL", "istanbul"])
def test_turkish_letters_do_not_matter(location):
    assert matches(job(location=location), {**ANY, "locations": ["Istanbul"]})


def test_excluded_words_win_over_keywords():
    filters = {**ANY, "fields": ["software"], "excluded": ["senior"]}
    assert not matches(job("Senior Software Engineer"), filters)
    assert matches(job("Software Engineer (New Grad)"), filters)


# Titles of real jobs in Turkey.
@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Garson", {"hospitality"}),
        ("Waiter - In Room Dining", {"hospitality"}),
        ("Night Auditor", {"hospitality"}),
        ("Front Office Supervisor", {"hospitality"}),
        ("Trendyol Express - Şube Lideri - Edirne", {"sales"}),
        ("Digital Marketing Professionals", {"marketing"}),
        ("AP Supervisor / Ödemeler Şefi", {"finance"}),
        ("İnsan Kaynakları Departmanı", {"people"}),
        ("Executive Assistant", {"office"}),
        ("Customer Service Representative", {"support"}),
        ("Purchasing Specialist", {"logistics"}),
        ("Electrician/Elektrik Teknisyeni", {"engineering"}),
        ("Kimyasal Laboratuvar Analisti", {"health"}),
        ("Graphic Designer - Tersane Istanbul", {"design"}),
        ("Senior Backend Engineer", {"software", "engineering"}),
        ("Software Engineer, Performance Marketing", {"software", "engineering"}),
        ("Senior Data Scientist", {"software"}),
        ("Design Engineer", {"engineering"}),
        ("İngilizce Öğretmeni", {"education"}),
    ],
)
def test_jobs_belong_to_the_right_field(title, expected):
    assert {field_id for field_id in FIELDS if in_field({"title": title}, field_id)} == expected


def test_keywords_narrow_the_chosen_fields():
    filters = {**ANY, "fields": ["software"], "keywords": ["backend", "stajyer"]}
    assert matches(job("Senior Backend Engineer"), filters)
    assert matches(job("Stajyer Yazılım Mühendisi"), filters)
    assert not matches(job("Frontend Engineer"), filters)
    assert not matches(job("Backend Waiter"), {**filters, "fields": ["health"]})


# Titles of real jobs, and the areas of their field that they belong to.
@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Software Engineer, New Grad - Frontend", {"software.development", "engineering.software"}),
        ("Yazılım Mühendisi", {"software.development", "engineering.software"}),
        ("Bilgisayar Mühendisi", {"engineering.computer"}),
        ("Systems Engineer, DNS", {"engineering.computer"}),
        ("Senior Data Scientist", {"software.data"}),
        ("Lead DevOps Engineer (Azure+Terraform)", {"software.cloud"}),
        ("Offensive Security Engineer", {"software.security"}),
        ("Associate, IT Support", {"software.it"}),
        ("Senior QA Analyst", {"software.testing"}),
        ("Jr Mechanical Design Engineer", {"engineering.mechanical"}),
        ("Senior Electrical Engineer", {"engineering.electrical"}),
        ("Industrial Engineering Internship", {"engineering.industrial"}),
        ("Supplier Quality Engineer", {"engineering.quality"}),
        ("Maintenance Technician", {"engineering.maintenance"}),
        ("Engenheiro Civil | Fiscalização de Obra", {"engineering.construction"}),
        ("Chef De Partie (Isokyo)-Asian Restaurant", {"hospitality.kitchen", "hospitality.service"}),
        ("Resepsiyonist", {"hospitality.front_office"}),
        ("Kat Şefi", {"hospitality.housekeeping"}),
        ("Senior Talent Acquisition Specialist", {"people.recruiting"}),
        ("Executive Assistant", {"office.assistant"}),
        ("Depo Müdürü - Rixos Tersane Istanbul", {"logistics.warehouse"}),
        ("Product Designer, Design Systems", {"design.product"}),
    ],
)
def test_jobs_belong_to_the_right_areas(title, expected):
    found = {
        f"{field_id}.{area_id}"
        for field_id, field in FIELDS.items()
        for area_id in field["areas"]
        if in_area({"title": title}, field_id, area_id)
    }
    assert found == expected


def test_an_area_shows_only_its_part_of_the_field():
    filters = {**ANY, "fields": ["engineering.mechanical", "engineering.electrical"]}
    assert matches(job("Mechanical Design Engineer"), filters)
    assert matches(job("Elektrik Mühendisi"), filters)
    assert not matches(job("Civil Engineer"), filters)
    assert not matches(job("Backend Engineer"), filters)
    assert matches(job("Backend Engineer"), {**ANY, "fields": ["engineering.software"]})
    assert matches(job("Civil Engineer"), {**ANY, "fields": ["engineering"]})


def test_a_whole_field_has_titles_of_no_area():
    assert in_field(job("Chief Engineer"), "engineering")
    assert not matches(job("Chief Engineer"), {**ANY, "fields": ["engineering.mechanical"]})

def test_a_job_without_a_location_is_not_hidden():
    assert matches(job("Backend Engineer", ""), DEFAULT_FILTERS)


def test_empty_filters_accept_everything():
    assert matches(job("Chef", "Mars"), ANY)
