import pytest

from fields import FIELDS
from matching import DEFAULT_FILTERS, in_field, matches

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
        ("Senior Backend Engineer", {"software"}),
        ("Software Engineer, Performance Marketing", {"software"}),
        ("Design Engineer", {"engineering"}),
        ("İngilizce Öğretmeni", {"education"}),
    ],
)
def test_jobs_belong_to_the_right_field(title, expected):
    assert {field_id for field_id in FIELDS if in_field({"title": title}, field_id)} == expected


def test_keywords_add_to_the_chosen_fields():
    filters = {**ANY, "fields": ["health"], "keywords": ["pilot"]}
    assert matches(job("Nurse"), filters)
    assert matches(job("Pilot"), filters)
    assert not matches(job("Waiter"), filters)

def test_a_job_without_a_location_is_not_hidden():
    assert matches(job("Backend Engineer", ""), DEFAULT_FILTERS)


def test_empty_filters_accept_everything():
    assert matches(job("Chef", "Mars"), ANY)
