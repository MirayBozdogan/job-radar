import pytest

from matching import DEFAULT_FILTERS, matches

ANY = {"keywords": [], "excluded": [], "locations": []}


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
    ],
)
def test_keywords_match_whole_words(title, keyword, expected):
    assert matches(job(title), {**ANY, "keywords": [keyword]}) is expected


@pytest.mark.parametrize("location", ["İstanbul, Türkiye", "ISTANBUL", "istanbul"])
def test_turkish_letters_do_not_matter(location):
    assert matches(job(location=location), {**ANY, "locations": ["Istanbul"]})


def test_excluded_words_win_over_keywords():
    assert not matches(job("Senior Software Engineer"), DEFAULT_FILTERS)
    assert matches(job("Software Engineer (New Grad)"), DEFAULT_FILTERS)


def test_a_job_without_a_location_is_not_hidden():
    assert matches(job("Backend Engineer", ""), DEFAULT_FILTERS)


def test_empty_filters_accept_everything():
    assert matches(job("Chef", "Mars"), ANY)
