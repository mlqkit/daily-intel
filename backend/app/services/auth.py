"""管理端鉴权：静态 token，请求头 X-Admin-Token 或 ?token= 均可。"""

import hmac

from fastapi import Depends, HTTPException, Request, status

from ..config import get_settings

settings = get_settings()


def require_admin(request: Request) -> None:
    if not settings.admin_enabled:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "管理端已关闭")

    token = request.headers.get("x-admin-token") or request.query_params.get("token") or ""
    expected = settings.admin_token or ""
    if not expected or not hmac.compare_digest(token, expected):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "未授权：请提供有效的管理令牌",
            headers={"WWW-Authenticate": "X-Admin-Token"},
        )


AdminAuth = Depends(require_admin)
