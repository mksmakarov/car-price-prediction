from pydantic import BaseModel

class CarSaleAdModel(BaseModel):
    published: str | None = None
    price: str | None = None
    details_link: str | None = None
    car_name: str | None = None