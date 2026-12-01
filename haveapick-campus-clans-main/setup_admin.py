"""Set a private admin password from the terminal: python3 setup_admin.py"""

from getpass import getpass

from admin_auth import MIN_PASSWORD_LENGTH, save_admin_config


def main() -> None:
    username = input("Admin username [admin]: ").strip() or "admin"
    password = getpass(f"New password (at least {MIN_PASSWORD_LENGTH} characters): ")
    confirmation = getpass("Confirm new password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match. Nothing was changed.")
    try:
        save_admin_config(username, password)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    print("Admin credentials saved. You can now sign in at /admin-login.")


if __name__ == "__main__":
    main()
