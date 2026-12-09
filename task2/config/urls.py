from django.urls import path
from shop import views

urlpatterns = [
    path('', views.main_view, name='main'),
    path('catalog/results/', views.catalog_results_view, name='catalog_results'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('products/<int:product_id>/', views.product_detail_view, name='product_detail'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/<int:stock_id>/change/', views.cart_update_view, name='cart_update'),
    path('cart/<int:stock_id>/remove/', views.cart_remove_view, name='cart_remove'),
    path('cart/clear/', views.cart_clear_view, name='cart_clear'),
    path('cart/confirm/', views.cart_confirm_view, name='cart_confirm'),
    path('cart/success/', views.order_success_view, name='order_success'),
]
