from typing import Annotated

from pydantic import AfterValidator, Field, SecretStr, StringConstraints

from app.schemas.common import Input, Label, Output

Login = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=40,
        pattern=r"^[a-zA-Z0-9._-]+$",
        to_lower=True,
    ),
    Field(examples=["example_user"]),
]
Password = Annotated[SecretStr, Field(min_length=8, max_length=128)]
PersonName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)
]


def nonblank(password: SecretStr) -> SecretStr:
    if not password.get_secret_value().strip():
        raise ValueError("Пароль не может состоять только из пробелов")
    return password


NewPassword = Annotated[Password, AfterValidator(nonblank)]


class Credentials(Input):
    login: Login
    password: Password


class Register(Credentials):
    password: NewPassword
    first_name: PersonName
    last_name: PersonName


class ChangePassword(Input):
    current_password: Password
    new_password: NewPassword


class Refresh(Input):
    refresh_token: SecretStr = Field(min_length=32, max_length=128)


class AccessToken(Output):
    access_token: str
    token_type: str = "bearer"


class Tokens(AccessToken):
    refresh_token: str


class SellerCreate(Input):
    login: Login
    name: Label


class SellerOut(Output):
    id: int
    name: str


class Profile(Output):
    id: int
    login: str
    first_name: str
    last_name: str
    is_admin: bool
    seller: SellerOut | None
