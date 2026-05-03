from typing import Any, Optional


def success_response(
    data: Any = None,
    message: str = "Success",
    code: int = 200
) -> dict:
    return {
        "code": code,
        "message": message,
        "data": data
    }


def error_response(
    message: str = "Error",
    code: int = 500,
    details: Optional[dict] = None
) -> dict:
    response = {
        "code": code,
        "message": message
    }
    if details:
        response["details"] = details
    return response
