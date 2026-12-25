from datetime import datetime

from pydantic import Field, model_validator

from app.schemas.common import ORMModel


# অনুমতি ও ভূমিকার API তথ্য যাচাই করে।
class PermissionCreate(ORMModel):
    code: str = Field(min_length=3, max_length=80, pattern=r"^[a-z][a-z0-9_-]*:[a-z][a-z0-9_-]*$")
    module: str = Field(min_length=1, max_length=50)
    action: str = Field(min_length=1, max_length=30)
    description: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def code_matches_module_action(self):
        if self.code != f"{self.module}:{self.action}":
            raise ValueError("অনুমতির কোড মডিউল:কাজ ফরম্যাটে লিখুন।")
        return self


class PermissionRead(ORMModel):
    id: int
    code: str
    module: str
    action: str
    description: str | None
    created_at: datetime | None


class RoleCreate(ORMModel):
    name: str = Field(min_length=2, max_length=50, pattern=r"^[a-z][a-z0-9_-]*$")
    display_name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    permission_ids: list[int] = Field(default_factory=list)


class RoleUpdate(ORMModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    permission_ids: list[int] | None = None


class RoleRead(ORMModel):
    id: int
    name: str
    display_name: str
    description: str | None
    is_system: bool
    permission_ids: list[int] = Field(default_factory=list)
