from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import *
from drf_extra_fields.fields import Base64ImageField
from authapp.serializers import UserSerializer

User = get_user_model()

# class SellerSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Seller
#         exclude = ['user']


# Category Serializers (with recursion fix)
class SubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'category_image']

class CategoriesSerializer(serializers.ModelSerializer):
    subcategories = SubCategorySerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'category_image', 'subcategories']

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


# Product-Related Serializers
class ProductImageSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(allow_null=True, required=False)
    class Meta:
        model = ProductImage
        fields = ['id', 'image']

class ProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = '__all__'

class ProductMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'

class VendorSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Seller
        fields = '__all__'

class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    varients=ProductVariantSerializer(many=True,read_only=True)
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all(), write_only=True, source='category')


    class Meta:
        model = Product
        fields = '__all__'

class SellerSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    products = ProductSerializer(many=True, read_only=True)  

    class Meta:
        model = Seller
        fields='__all__'

class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id','username','first_name', 'last_name', 'email','user_profile','role', 'phone_number', 'is_verified', 'is_indian']

class SellerUpdateSerializer(serializers.ModelSerializer):
    user=UserUpdateSerializer()
    class Meta:
        model = Seller
        fields = ['id','business_name','user']



class VendorSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    products = ProductSerializer(many=True, read_only=True)

    class Meta:
        model = Seller
        fields = '__all__'


# Cart Serializer
class CartItemSerializer(serializers.ModelSerializer):
    # product_image=ProductImageSerializer(read_only=True)
    product = ProductSerializer(read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ['id', 'product', 'quantity', 'total_price']

    def get_total_price(self, obj):
        try:
            return obj.product.price * obj.quantity
        except AttributeError:
            return 0


# Order & OrderItem Serializers
class OrderItemSerializer(serializers.ModelSerializer):
    product = ProductMiniSerializer(read_only=True)
    vendor = VendorSerializer(read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ['id', 'order', 'product', 'vendor', 'quantity', 'total_price']
        read_only_fields = ['total_price']

    def get_total_price(self, obj):
        try:
            return obj.product.price * obj.quantity
        except AttributeError:
            return 0
        
class ShippingAddressSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    # order = OrderSerializer(read_only=True)

    class Meta:
        model = ShippingAddress
        fields = '__all__'

class ShippingAddressUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = ShippingAddress
        exclude=('user','order',)

class OrderSerializer(serializers.ModelSerializer):
    customer=UserSerializer()
    shipping_address=ShippingAddressSerializer()
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ['id', 'customer', 'status','shipping_address', 'created_at', 'items']
        read_only_fields = ['created_at']


# Payment
class PaymentSerializer(serializers.ModelSerializer):
    vendor = VendorSerializer(read_only=True)
    order = OrderSerializer(read_only=True)

    class Meta:
        model = Payment
        fields = '__all__'


# Review
class ReviewSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    product = ProductMiniSerializer(read_only=True)

    class Meta:
        model = Review
        fields = ['id', 'product', 'user', 'rating', 'comment', 'created_at']

    def validate_rating(self, value):
        if not (1 <= value <= 5):
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value


# Shipping Address
class ShippingAddressSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    order = OrderSerializer(read_only=True)

    class Meta:
        model = ShippingAddress
        fields = '__all__'


# Notification
class NotificationSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Notification
        fields = '__all__'


# Wallet Transaction
class WalletTransactionSerializer(serializers.ModelSerializer):
    vendor = VendorSerializer(read_only=True)

    class Meta:
        model = WalletTransaction
        fields = '__all__'


# Wishlist
class WishlistSerializer(serializers.ModelSerializer):
    product = ProductMiniSerializer(read_only=True)

    class Meta:
        model = Wishlist
        fields = ['id', 'user', 'product', 'added_at']
