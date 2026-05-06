from app.core.security import hash_password, verify_password
from app.models import Role, User


class UserStore:
    """Simple user repository; replace with PostgreSQL in production."""

    def __init__(self) -> None:
        self._users_by_name: dict[str, User] = {}
        self._users_by_id: dict[str, User] = {}
        self.add_user("admin", "admin@example.com", "admin-password", Role.ADMIN)
        self.add_user("analyst", "analyst@example.com", "analyst-password", Role.ANALYST)
        self.add_user("viewer", "viewer@example.com", "viewer-password", Role.READ_ONLY)

    def add_user(self, username: str, email: str, password: str, role: Role) -> User:
        user = User(username=username, email=email, hashed_password=hash_password(password), role=role)
        self._users_by_name[username] = user
        self._users_by_id[user.id] = user
        return user

    def authenticate(self, username: str, password: str) -> User | None:
        user = self._users_by_name.get(username)
        if not user or not verify_password(password, user.hashed_password):
            return None
        return user

    def get_by_id(self, user_id: str) -> User | None:
        return self._users_by_id.get(user_id)
