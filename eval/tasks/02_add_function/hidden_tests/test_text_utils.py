from num_utils import double, square
from text_utils import reverse, shout, whisper


def test_reverse():
    assert reverse("abc") == "cba"
    assert reverse("") == ""


def test_old_functions_still_work():
    assert shout("hi") == "HI!"
    assert whisper("HI") == "hi..."
    assert double(3) == 6
    assert square(3) == 9
