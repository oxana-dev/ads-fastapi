from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Advertisement, User
from app.schemas import (
    AdvertisementCreate,
    AdvertisementOut,
    AdvertisementUpdate,
)
from app.security import get_current_user, get_current_user_optional

router = APIRouter(prefix="/advertisement", tags=["advertisement"])


@router.post("", response_model=AdvertisementOut, status_code=201)
async def create_ad(
    ad: AdvertisementCreate,
    db: AsyncSession = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """Create an advertisement. Requires an authenticated user."""
    obj = Advertisement(**ad.model_dump(), owner_id=current.id)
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
    _current: User | None = Depends(get_current_user_optional),
):
    """Search advertisements. Public access."""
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
    _current: User | None = Depends(get_current_user_optional),
):
    """Get an advertisement by id. Public access."""
    obj = await db.get(Advertisement, advertisement_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return obj


@router.patch("/{advertisement_id}", response_model=AdvertisementOut)
async def update_ad(
    advertisement_id: int,
    ad: AdvertisementUpdate,
    db: AsyncSession = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """Update an advertisement. Only the owner or an admin may do this."""
    obj = await db.get(Advertisement, advertisement_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Advertisement not found")

    if current.role != "admin" and obj.owner_id != current.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own advertisements",
        )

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
    current: User = Depends(get_current_user),
):
    """Delete an advertisement. Only the owner or an admin may do this."""
    obj = await db.get(Advertisement, advertisement_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Advertisement not found")

    if current.role != "admin" and obj.owner_id != current.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own advertisements",
        )

    await db.delete(obj)
    await db.commit()
    return None