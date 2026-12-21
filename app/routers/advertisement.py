from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Advertisement
from app.schemas import (
    AdvertisementCreate,
    AdvertisementOut,
    AdvertisementUpdate,
)

router = APIRouter(prefix="/advertisement", tags=["advertisement"])


@router.post("", response_model=AdvertisementOut, status_code=201)
async def create_ad(
    ad: AdvertisementCreate,
    db: AsyncSession = Depends(get_db),
):
    obj = Advertisement(**ad.model_dump())
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.get("", response_model=list[AdvertisementOut])
async def search_ads(
    title: str | None = None,
    description: str | None = None,
    author: str | None = None,
    price: Decimal | None = None,
    price_min: Decimal | None = Query(None, ge=0),
    price_max: Decimal | None = Query(None, ge=0),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    query = select(Advertisement)

    if title:
        query = query.where(Advertisement.title.ilike(f"%{title}%"))
    if description:
        query = query.where(Advertisement.description.ilike(f"%{description}%"))
    if author:
        query = query.where(Advertisement.author.ilike(f"%{author}%"))
    if price is not None:
        query = query.where(Advertisement.price == price)
    if price_min is not None:
        query = query.where(Advertisement.price >= price_min)
    if price_max is not None:
        query = query.where(Advertisement.price <= price_max)

    query = (
        query.order_by(Advertisement.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{advertisement_id}", response_model=AdvertisementOut)
async def get_ad(
    advertisement_id: int,
    db: AsyncSession = Depends(get_db),
):
    obj = await db.get(Advertisement, advertisement_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return obj


@router.patch("/{advertisement_id}", response_model=AdvertisementOut)
async def update_ad(
    advertisement_id: int,
    ad: AdvertisementUpdate,
    db: AsyncSession = Depends(get_db),
):
    obj = await db.get(Advertisement, advertisement_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Advertisement not found")

    data = ad.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=400, detail="No fields to update")

    for field, value in data.items():
        setattr(obj, field, value)

    await db.commit()
    await db.refresh(obj)
    return obj


@router.delete("/{advertisement_id}", status_code=204)
async def delete_ad(
    advertisement_id: int,
    db: AsyncSession = Depends(get_db),
):
    obj = await db.get(Advertisement, advertisement_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Advertisement not found")

    await db.delete(obj)
    await db.commit()