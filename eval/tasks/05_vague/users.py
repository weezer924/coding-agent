def find_user_by_name(users, name):
    matches = [user for user in users if user["name"] == name]
    return matches[0] if matches else None


def find_user_by_email(users, email):
    matches = [user for user in users if user["email"] == email]
    return matches[0] if matches else None
