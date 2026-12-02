from users import find_user_by_email, find_user_by_id, find_user_by_name

USERS = [
    {"id": 1, "name": "aki", "email": "aki@example.com"},
    {"id": 2, "name": "ben", "email": "ben@example.com"},
]


def test_find_by_id():
    assert find_user_by_id(USERS, 2) == USERS[1]


def test_missing_id_returns_none():
    assert find_user_by_id(USERS, 99) is None


def test_old_functions_still_work():
    assert find_user_by_name(USERS, "aki") == USERS[0]
    assert find_user_by_email(USERS, "nope@example.com") is None
