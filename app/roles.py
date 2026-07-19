from app.permissions import PERMISSIONS

ROLES = {
    "admin": [
        *PERMISSIONS,
    ],

    "user": [
        "book.read",
        "book.create",
        "book.update",
        "book.delete",

        "profile.read",
        "profile.update",
    ],

    "support": [
        "user.read",
        "user.update",
        "profile.read",
    ],
}