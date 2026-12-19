"""Tests for the exception handlers that are not reached by any current endpoint."""

import json


def test_request_validation_error_other_locations(client):
    """Errors outside the query string (path, header, missing values) also give
    400 Bad Request, without `source.parameter`."""
    from fastapi.exceptions import RequestValidationError
    from starlette.requests import Request

    from optimade.server.exception_handlers import (
        request_validation_exception_handler,
    )

    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/v1/structures/1",
            "query_string": b"",
            "headers": [],
            "app": client.app,
            "server": ("testserver", 80),
            "scheme": "http",
            "root_path": "",
        }
    )
    exc = RequestValidationError(
        [
            {
                "type": "string_type",
                "loc": ("path", "entry_id"),
                "msg": "Input should be a valid string",
                "input": 1,
            },
            {
                "type": "missing",
                "loc": ("header", "x-token"),
                "msg": "Field required",
                "input": None,
            },
        ]
    )

    response = request_validation_exception_handler(request, exc)

    assert response.status_code == 400
    errors = json.loads(response.body)["errors"]
    assert [error["detail"] for error in errors] == [
        "Invalid value 1 for path/entry_id: Input should be a valid string",
        "Missing value for header/x-token",
    ]
    for error in errors:
        assert error["status"] == "400"
        assert error["title"] == "Bad Request"
        assert "source" not in error
