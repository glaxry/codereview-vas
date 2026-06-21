from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.http_validation_error import HTTPValidationError
from ...models.webhook_accepted_response import WebhookAcceptedResponse
from typing import cast


def _get_kwargs(
    *,
    x_tenant_id: str,
    x_git_hub_delivery: str,
    x_hub_signature_256: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Tenant-ID"] = x_tenant_id

    headers["X-GitHub-Delivery"] = x_git_hub_delivery

    headers["X-Hub-Signature-256"] = x_hub_signature_256

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v2/webhooks/github",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> HTTPValidationError | WebhookAcceptedResponse | None:
    if response.status_code == 200:
        response_200 = WebhookAcceptedResponse.from_dict(response.json())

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
) -> Response[HTTPValidationError | WebhookAcceptedResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_tenant_id: str,
    x_git_hub_delivery: str,
    x_hub_signature_256: str,
) -> Response[HTTPValidationError | WebhookAcceptedResponse]:
    """Github Webhook

    Args:
        x_tenant_id (str):
        x_git_hub_delivery (str):
        x_hub_signature_256 (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | WebhookAcceptedResponse]
    """

    kwargs = _get_kwargs(
        x_tenant_id=x_tenant_id,
        x_git_hub_delivery=x_git_hub_delivery,
        x_hub_signature_256=x_hub_signature_256,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    x_tenant_id: str,
    x_git_hub_delivery: str,
    x_hub_signature_256: str,
) -> HTTPValidationError | WebhookAcceptedResponse | None:
    """Github Webhook

    Args:
        x_tenant_id (str):
        x_git_hub_delivery (str):
        x_hub_signature_256 (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | WebhookAcceptedResponse
    """

    return sync_detailed(
        client=client,
        x_tenant_id=x_tenant_id,
        x_git_hub_delivery=x_git_hub_delivery,
        x_hub_signature_256=x_hub_signature_256,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_tenant_id: str,
    x_git_hub_delivery: str,
    x_hub_signature_256: str,
) -> Response[HTTPValidationError | WebhookAcceptedResponse]:
    """Github Webhook

    Args:
        x_tenant_id (str):
        x_git_hub_delivery (str):
        x_hub_signature_256 (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | WebhookAcceptedResponse]
    """

    kwargs = _get_kwargs(
        x_tenant_id=x_tenant_id,
        x_git_hub_delivery=x_git_hub_delivery,
        x_hub_signature_256=x_hub_signature_256,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    x_tenant_id: str,
    x_git_hub_delivery: str,
    x_hub_signature_256: str,
) -> HTTPValidationError | WebhookAcceptedResponse | None:
    """Github Webhook

    Args:
        x_tenant_id (str):
        x_git_hub_delivery (str):
        x_hub_signature_256 (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | WebhookAcceptedResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            x_tenant_id=x_tenant_id,
            x_git_hub_delivery=x_git_hub_delivery,
            x_hub_signature_256=x_hub_signature_256,
        )
    ).parsed
