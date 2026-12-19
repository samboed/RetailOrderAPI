"""
URL configuration for backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include

from orders.admin import seller_admin_site
from orders.views import (
    PriceListView, ProductListView, ShopView, ShopListView,
    ProductRetrieveView, CartItemsView, CartItemView,
    OrdersView, OrderView, OrderListView
)

API_V1_PREFIX = 'api/v1/'

urlpatterns = [
    path('admin/', admin.site.urls),
    path(f'{API_V1_PREFIX}auth/', include('authentication.urls')),
    path(f'{API_V1_PREFIX}products/', ProductListView.as_view()),
    path(f'{API_V1_PREFIX}products/<int:pk>', ProductRetrieveView.as_view()),
    path(f'{API_V1_PREFIX}shops/', ShopListView.as_view()),
    path(f'{API_V1_PREFIX}cart/items/', CartItemsView.as_view()),
    path(f'{API_V1_PREFIX}cart/items/<int:product_id>', CartItemView.as_view()),
    path(f'{API_V1_PREFIX}orders/', OrdersView.as_view()),
    path(f'{API_V1_PREFIX}orders/<int:pk>', OrderView.as_view()),
    path(f'{API_V1_PREFIX}seller/products/', PriceListView.as_view()),
    path(f'{API_V1_PREFIX}seller/shop/', ShopView.as_view())
    path(f'{API_V1_PREFIX}seller/orders/', OrderListView.as_view()),
    path(f'{API_V1_PREFIX}seller/shop/', ShopView.as_view()),
    path(f'{API_V1_PREFIX}seller/admin/', seller_admin_site.urls)
]
