"""Provision local accounts with an interactive password prompt."""

import argparse
import re
from getpass import getpass

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from .core.database import database_engine
from .core.security import hash_password
from .models import User


def create_user(session: Session, username: str, password: str, role: str) -> User:
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", username):
        raise ValueError("Invalid username")
    if role not in {"admin", "reviewer"}:
        raise ValueError("Invalid role")
    user = User(username=username, password_hash=hash_password(password), role=role)
    session.add(user)
    session.commit()
    return user


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("--role", choices=("admin", "reviewer"), default="reviewer")
    args = parser.parse_args()
    password = getpass("New password: ")
    if password != getpass("Confirm password: "):
        parser.exit(1, "Passwords do not match\n")
    engine = database_engine()
    try:
        with Session(engine) as session:
            create_user(session, args.username, password, args.role)
    except IntegrityError:
        parser.exit(1, "Username already exists\n")
    except SQLAlchemyError:
        parser.exit(1, "Could not create account in the configured database\n")
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    finally:
        engine.dispose()
    print("Local account created")


if __name__ == "__main__":
    main()
