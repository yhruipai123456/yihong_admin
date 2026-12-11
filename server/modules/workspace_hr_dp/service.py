# _*_ coding : UTF-8 _*_
# @File : service.py
# @Comment : 人力行政部工作台菜单与按钮权限初始化（幂等）


class WorkspaceHrDpPermissionService:
    """人力行政部工作台菜单与按钮权限初始化（幂等）。"""

    MENUS = [
        {
            "code": "HrDp",
            "name": "HrDp",
            "path": "/workspace/hr_dp",
            "component": "/workspace/hr_dp/index",
            "title": "menus.workspace.hr_dp",
            "icon": "&#xe608;",
            "order": 2,
            "parent": "Workspace",
        },
    ]

    BUTTONS = [
        ("hr-dp:btn:list", "buttons.list", 1),
        ("hr-dp:btn:info", "buttons.info", 2),
        ("hr-dp:btn:add", "buttons.add", 3),
        ("hr-dp:btn:update", "buttons.update", 4),
        ("hr-dp:btn:delete", "buttons.delete", 5),
    ]

    @classmethod
    async def ensure_permissions(cls, redis=None) -> bool:
        from modules import SystemPermission, SystemRole, SystemRolePermission
        from utils.get_redis import RedisKeyConfig

        changed = False
        menu_ids: dict = {}

        for menu in cls.MENUS:
            parent_id = None
            if menu["parent"]:
                parent = await SystemPermission.get_or_none(
                    name=menu["parent"], menu_type=0, is_del=False
                )
                parent_id = parent.id if parent else None
            obj = await SystemPermission.get_or_none(
                name=menu["name"], menu_type=0, is_del=False
            )
            if not obj:
                obj = await SystemPermission.create(
                    menu_type=0,
                    code=menu["code"],
                    parent_id=parent_id,
                    name=menu["name"],
                    path=menu["path"],
                    component=menu["component"],
                    title=menu["title"],
                    icon=menu["icon"],
                    order=menu["order"],
                )
                changed = True
            else:
                updates = {
                    field: value
                    for field, value in {
                        "parent_id": parent_id,
                        "path": menu["path"],
                        "component": menu["component"],
                        "title": menu["title"],
                        "icon": menu["icon"],
                        "order": menu["order"],
                    }.items()
                    if getattr(obj, field) != value
                }
                if updates:
                    for field, value in updates.items():
                        setattr(obj, field, value)
                    await obj.save(update_fields=list(updates.keys()))
                    changed = True
            menu_ids[menu["code"]] = obj.id

        hr_dp_menu_id = menu_ids["HrDp"]
        permission_ids = list(menu_ids.values())

        for code, title, order in cls.BUTTONS:
            btn = await SystemPermission.get_or_none(code=code, menu_type=1, is_del=False)
            if not btn:
                btn = await SystemPermission.create(
                    menu_type=1,
                    code=code,
                    parent_id=hr_dp_menu_id,
                    name=code,
                    title=title,
                    order=order,
                )
                changed = True
            else:
                updates = {
                    field: value
                    for field, value in {
                        "parent_id": hr_dp_menu_id,
                        "title": title,
                        "order": order,
                    }.items()
                    if getattr(btn, field) != value
                }
                if updates:
                    for field, value in updates.items():
                        setattr(btn, field, value)
                    await btn.save(update_fields=list(updates.keys()))
                    changed = True
            permission_ids.append(btn.id)

        admin_roles = await SystemRole.filter(code="admin", is_del=False).all()
        for role in admin_roles:
            for perm_id in permission_ids:
                exists = await SystemRolePermission.filter(
                    role_id=role.id, permission_id=perm_id, is_del=False
                ).exists()
                if not exists:
                    await SystemRolePermission.create(
                        role_id=role.id, permission_id=perm_id
                    )
                    changed = True

        if changed and redis:
            route_keys = await redis.keys(f"{RedisKeyConfig.USER_ROUTES.key}:*")
            if route_keys:
                await redis.delete(*route_keys)

        return changed
