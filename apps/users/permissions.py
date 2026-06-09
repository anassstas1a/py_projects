from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

ROLE_ADMIN = "admin"
ROLE_TESTER = "tester"
ROLE_DEVELOPER = "developer"
ROLE_MANAGER = "manager"

ALL_ROLES = (ROLE_ADMIN, ROLE_TESTER, ROLE_DEVELOPER, ROLE_MANAGER)


def user_has_role(user, *roles):
    if not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    return user.groups.filter(name__in=roles).exists()


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            if not user_has_role(request.user, *roles):
                raise PermissionDenied

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def can_create_bug(user):
    return user_has_role(user, ROLE_TESTER, ROLE_MANAGER, ROLE_ADMIN)


def can_edit_bug(user, bug=None):
    if user_has_role(user, ROLE_MANAGER, ROLE_ADMIN):
        return True

    if bug is not None and user_has_role(user, ROLE_TESTER):
        return bug.author_id == user.id

    return False


def can_delete_bug(user):
    return user_has_role(user, ROLE_MANAGER, ROLE_ADMIN)


def can_manage_projects(user):
    return user_has_role(user, ROLE_MANAGER, ROLE_ADMIN)


def can_comment(user):
    return user_has_role(
        user,
        ROLE_TESTER,
        ROLE_DEVELOPER,
        ROLE_MANAGER,
        ROLE_ADMIN,
    )


def can_assign_bug(user, bug=None):
    if user_has_role(user, ROLE_MANAGER, ROLE_ADMIN):
        return True

    if bug is not None and user_has_role(user, ROLE_TESTER):
        return bug.author_id == user.id

    return False
