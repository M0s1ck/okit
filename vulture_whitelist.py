"""Explicit public API and dynamic pytest/mock uses; analyzed, never imported by src."""

from unittest.mock import Mock

from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client

# Public methods invoked by consumers and regression tests, outside a src-only scan.
ApiClient.ping
Client.get_account_manager

# Preserve the original public response constants for client code.
OperationResponse.ACCOUNT_MANAGER_RESPONSE
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE
OperationResponse.UNDEFINED_ERROR_RESPONSE
OperationResponse.INCORRECT_SESSION_RESPONSE
OperationResponse.SUCCEED_RESPONSE
OperationResponse.NO_MONEY_RESPONSE
OperationResponse.ENCODING_ERROR_RESPONSE

# unittest.mock consumes these assignments internally.
_mock = Mock()
_mock.return_value
_mock.side_effect

# Pytest discovers the autouse fixture by its decorator, without a direct call.
_pytest = Mock()
_pytest.server_for_tests
