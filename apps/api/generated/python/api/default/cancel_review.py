from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.cancel_review_request import CancelReviewRequest
from ...models.http_validation_error import HTTPValidationError
from ...models.review_task_response import ReviewTaskResponse
from typing import cast


def _get_kwargs(
    task_id: str,
    *,
    body: CancelReviewRequest,
    x_tenant_id: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Tenant-ID"] = x_tenant_id

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v2/reviews/{task_id}:cancel".format(
            task_id=quote(str(task_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> HTTPValidationError | ReviewTaskResponse | None:
    if response.status_code == 200:
        response_200 = ReviewTaskResponse.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = HTTPValidationError.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[HTTPValidationError | ReviewTaskResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    task_id: str,
    *,
    client: AuthenticatedClient,
    body: CancelReviewRequest,
    x_tenant_id: str,
) -> Response[HTTPValidationError | ReviewTaskResponse]:
    """Cancel Review

    Args:
        task_id (str):
        x_tenant_id (str):
        body (CancelReviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | ReviewTaskResponse]
    """

    kwargs = _get_kwargs(
        task_id=task_id,
        body=body,
        x_tenant_id=x_tenant_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    task_id: str,
    *,
    client: AuthenticatedClient,
    body: CancelReviewRequest,
    x_tenant_id: str,
) -> HTTPValidationError | ReviewTaskResponse | None:
    """Cancel Review

    Args:
        task_id (str):
        x_tenant_id (str):
        body (CancelReviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | ReviewTaskResponse
    """

    return sync_detailed(
        task_id=task_id,
        client=client,
        body=body,
        x_tenant_id=x_tenant_id,
    ).parsed


async def asyncio_detailed(
    task_id: str,
    *,
    client: AuthenticatedClient,
    body: CancelReviewRequest,
    x_tenant_id: str,
) -> Response[HTTPValidationError | ReviewTaskResponse]:
    """Cancel Review

    Args:
        task_id (str):
        x_tenant_id (str):
        body (CancelReviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | ReviewTaskResponse]
    """

    kwargs = _get_kwargs(
        task_id=task_id,
        body=body,
        x_tenant_id=x_tenant_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    task_id: str,
    *,
    client: AuthenticatedClient,
    body: CancelReviewRequest,
    x_tenant_id: str,
) -> HTTPValidationError | ReviewTaskResponse | None:
    """Cancel Review

    Args:
        task_id (str):
        x_tenant_id (str):
        body (CancelReviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | ReviewTaskResponse
    """

    return (
        await asyncio_detailed(
            task_id=task_id,
            client=client,
            body=body,
            x_tenant_id=x_tenant_id,
        )
    ).parsed
