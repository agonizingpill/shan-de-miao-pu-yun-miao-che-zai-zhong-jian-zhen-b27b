from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, StringConstraints

Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class RecordReading(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    route: Code
    rack_type: Code
    stage: Annotated[str, StringConstraints(strip_whitespace=True)]
    load_kg: FiniteFloat
    rms: FiniteFloat
    sensor_ref: Code


class VerifyReading(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reading: Code


class WithdrawReading(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reading: Code


class SubmitOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    supplier: Code
    batch: Code
    route: Code
    rack_type: Code
    before: list[Code] = Field(min_length=2)
    after: list[Code] = Field(min_length=2)


class OrderRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order: Code
