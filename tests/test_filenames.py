from utils.filenames import sanitize_slug, unique_name

def test_sanitize_slug_basic():
    assert sanitize_slug("Child Running in the Rain!") == "child_running_in_the_rain"

def test_sanitize_slug_empty():
    assert sanitize_slug("") == "untitled_image"

def test_unique_name_dedup():
    used = {}
    assert unique_name("cat", ".jpg", used) == "cat.jpg"
    assert unique_name("cat", ".jpg", used) == "cat_2.jpg"
