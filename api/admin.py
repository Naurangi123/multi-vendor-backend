from django.contrib import admin
from .models import *

admin.site.register(Category)
admin.site.register(ProductImage)
admin.site.register(ProductVariant)
admin.site.register(CartItem)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(ShippingAddress)
admin.site.register(Payment)
admin.site.register(Notification)
admin.site.register(Review)
admin.site.register(Wishlist)
admin.site.register(WalletTransaction)


@admin.register(Seller)
class SellerAdmin(admin.ModelAdmin):
    list_display = ('user', 'business_name', 'is_user_info_completed', 'is_business_info_completed', 'is_bank_info_completed')
    search_fields = ('user__username', 'business_name')

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ( 'name', 'seller', 'price','brand','status', 'stock', 'category')
    search_fields = ('name','seller')