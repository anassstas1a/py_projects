from apps.users.permissions import (
    ROLE_ADMIN,
    ROLE_DEVELOPER,
    ROLE_MANAGER,
    ROLE_TESTER,
    can_comment,
    can_create_bug,
    can_delete_bug,
    can_edit_bug,
    can_manage_projects,
    user_has_role,
)


def role_flags(request):
    user = request.user

    is_admin = user_has_role(user, ROLE_ADMIN)
    is_tester = user_has_role(user, ROLE_TESTER)
    is_developer = user_has_role(user, ROLE_DEVELOPER)
    is_manager = user_has_role(user, ROLE_MANAGER)

    return {
        "role_flags": {
            "is_admin": is_admin,
            "is_tester": is_tester,
            "is_developer": is_developer,
            "is_manager": is_manager,
            "can_create_bug": can_create_bug(user),
            "can_edit_bug": can_edit_bug(user),
            "can_delete_bug": can_delete_bug(user),
            "can_manage_projects": can_manage_projects(user),
            "can_comment": can_comment(user),
            "can_view_reported_bugs": is_tester or is_manager or is_admin,
            "can_view_my_tasks": is_developer or is_manager or is_admin,
        }
    }
