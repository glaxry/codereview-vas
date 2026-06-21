from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.http_validation_error import HTTPValidationError
from ...models.review_action_request import ReviewActionRequest
from typing import cast


def _get_kwargs(
    task_id: str,
    issue_id: str,
    *,
    body: ReviewActionRequest,
    x_tenant_id: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Tenant-ID"] = x_tenant_id

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v2/reviews/{task_id}/issues/{issue_id}:approve".format(
            task_id=quote(str(task_id), safe=""),
            issue_id=quote(str(issue_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | HTTPValidationError | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 422:
        response_422 = HTTPValidationError.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | HTTPValidationError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    task_id: str,
    issue_id: str,
    *,
    client: AuthenticatedClient,
    body: ReviewActionRequest,
    x_tenant_id: str,
) -> Response[Any | HTTPValidationError]:
    """Approve Issue

    Args:
        task_id (str):
        issue_id (str):
        x_tenant_id (str):
        body (ReviewActionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | HTTPValidationError]
    """

    kwargs = _get_kwargs(
        task_id=task_id,
        issue_id=issue_id,
        body=body,
        x_tenant_id=x_tenant_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    task_id: str,
    issue_id: str,
    *,
    client: AuthenticatedClient,
    body: ReviewActionRequest,
    x_tenant_id: str,
) -> Any | HTTPValidationError | None:
    """Approve Issue

    Args:
        task_id (str):
        issue_id (str):
        x_tenant_id (str):
        body (ReviewActionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | HTTPValidationError
    """

    return sync_detailed(
        task_id=task_id,
        issue_id=issue_id,
        client=client,
        body=body,
        x_tenant_id=x_tenant_id,
    ).parsed


async def asyncio_detailed(
    task_id: str,
    issue_id: str,
    *,
    client: AuthenticatedClient,
    body: ReviewActionRequest,
    x_tenant_id: str,
) -> Response[Any | HTTPValidationError]:
    """Approve Issue

    Args:
        task_id (str):
        issue_id (str):
        x_tenant_id (str):
        body (ReviewActionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | HTTPValidationError]
    """

    kwargs = _get_kwargs(
        task_id=task_id,
        issue_id=issue_id,
        body=body,
        x_tenant_id=x_tenant_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    task_id: str,
    issue_id: str,
    *,
    client: AuthenticatedClient,
    body: ReviewActionRequest,
    x_tenant_id: str,
) -> Any | HTTPValidationError | None:
    """Approve Issue

    Args:
        task_id (str):
        issue_id (str):
        x_tenant_id (str):
        body (ReviewActionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | HTTPValidationError
    """

    return (
        await asyncio_detailed(
            task_id=task_id,
            issue_id=issue_id,
            client=client,
            body=body,
            x_tenant_id=x_tenant_id,
        )
    ).parsed
