from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Category, Product, ProductBranchAvailability

@transaction.atomic
def create_product(*, cafe, name, slug, price_toman, category=None, **fields):
    if category and category.cafe_id != cafe.id:
        raise ValidationError("دسته‌بندی متعلق به این کافه نیست.")
    if price_toman < 0:
        raise ValidationError("قیمت نمی‌تواند منفی باشد.")
    return Product.objects.create(
        cafe=cafe, name=name.strip(), slug=slug, price_toman=price_toman,
        category=category, **fields
    )

def products_for_branch(cafe, branch):
    if branch.cafe_id != cafe.id:
        raise ValidationError("شعبه متعلق به این کافه نیست.")
    return Product.objects.filter(cafe=cafe, is_active=True, is_available=True).filter(
        branch_settings__branch=branch, branch_settings__is_available=True
    ) | Product.objects.filter(cafe=cafe, is_active=True, is_available=True, branch_settings__isnull=True)
