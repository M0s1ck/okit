from __future__ import annotations

import base64
from typing import ClassVar

import javaobj


class OperationResponse:
    # Константы кодов
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    ACCOUNT_MANAGER_RESPONSE: ClassVar[OperationResponse]
    NO_USER_INCORRECT_PASSWORD_RESPONSE: ClassVar[OperationResponse]
    UNDEFINED_ERROR_RESPONSE: ClassVar[OperationResponse]
    NOT_LOGGED_RESPONSE: ClassVar[OperationResponse]
    INCORRECT_SESSION_RESPONSE: ClassVar[OperationResponse]
    SUCCEED_RESPONSE: ClassVar[OperationResponse]
    NO_MONEY_RESPONSE: ClassVar[OperationResponse]
    ENCODING_ERROR_RESPONSE: ClassVar[OperationResponse]
    ALREADY_INITIATED_RESPONSE: ClassVar[OperationResponse]
    NULL_ARGUMENT_EXCEPTION: ClassVar[OperationResponse]
    CONNECTION_ERROR_RESPONSE: ClassVar[OperationResponse]

    def __init__(self, code: int, body: object = None) -> None:
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        prefix = str(self.code)
        if self.body is None:
            return prefix
        if isinstance(self.body, OperationResponse):
            return prefix + "|3|" + self.body.to_result_string()
        if isinstance(self.body, str):
            return prefix + "|1|" + self.body
        return prefix + "|2|" + self._response_to_string(self.body)

    @classmethod
    def from_string(cls, string: str) -> OperationResponse:
        try:
            return cls._parse(string)
        except (ValueError, RuntimeError):
            return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _parse(cls, string: str) -> OperationResponse:
        parts = string.split("|", 2)
        code = int(parts[0])
        if code < 0:
            raise ValueError("Negative response code")
        if len(parts) == 1:
            return cls(code)
        if len(parts) != 3:
            raise ValueError("Missing response mode or payload")
        mode, payload = parts[1:]
        if mode == "1":
            return cls(code, payload)
        if mode == "2":
            return cls(code, cls._response_from_string(payload))
        if mode == "3":
            return cls(code, cls._parse(payload))
        raise ValueError("Unknown response mode")

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is not None:
            message += f"[{self.body}]"
        return message

    @staticmethod
    def _response_to_string(obj: object) -> str:
        # Java ObjectOutputStream templates for Long(0) and Double(0).
        templates: dict[type, str] = {
            int: (
                "rO0ABXNyAA5qYXZhLmxhbmcuTG9uZzuL5JDMjyPfAgABSgAFdmFsdWV4"
                "cgAQamF2YS5sYW5nLk51bWJlcoaslR0LlOCLAgAAeHAAAAAAAAAAAA=="
            ),
            float: (
                "rO0ABXNyABBqYXZhLmxhbmcuRG91YmxlgLPCSilr+wQCAAFEAAV2YWx1"
                "ZXhyABBqYXZhLmxhbmcuTnVtYmVyhqyVHQuU4IsCAAB4cAAAAAAAAAAA"
            ),
        }
        template = templates.get(type(obj))
        if template is None:
            raise TypeError("Only int and float response bodies are supported")
        java_number = javaobj.loads(base64.b64decode(template, validate=True))
        java_number.value = obj
        return base64.b64encode(javaobj.dumps(java_number)).decode("ascii")

    @staticmethod
    def _response_from_string(string: str) -> int | float:
        try:
            data = base64.b64decode(string, validate=True)
            java_obj = javaobj.loads(data)
            value = getattr(java_obj, "value", None)
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError("Expected a numeric Java response")
            return value
        except Exception as error:
            raise RuntimeError(f"Deserialization error: {error}") from error


# Инициализация статических экземпляров после определения класса
OperationResponse.ACCOUNT_MANAGER_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_LOGGED, None
)
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE = OperationResponse(
    OperationResponse.NO_USER_INCORRECT_PASSWORD, None
)
OperationResponse.UNDEFINED_ERROR_RESPONSE = OperationResponse(
    OperationResponse.UNDEFINED_ERROR, None
)
OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(
    OperationResponse.NOT_LOGGED, None
)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION, None
)
OperationResponse.SUCCEED_RESPONSE = OperationResponse(OperationResponse.SUCCEED, None)
OperationResponse.NO_MONEY_RESPONSE = OperationResponse(
    OperationResponse.NO_MONEY, None
)
OperationResponse.ENCODING_ERROR_RESPONSE = OperationResponse(
    OperationResponse.ENCODING_ERROR, None
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED, None
)
OperationResponse.NULL_ARGUMENT_EXCEPTION = OperationResponse(
    OperationResponse.NULL_ARGUMENT, None
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR, None
)
