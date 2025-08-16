from django.conf import settings
from django.db import models

User = settings.AUTH_USER_MODEL

class Seller(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    # Step 1: User Info
    full_name = models.CharField(max_length=150, blank=True, null=True)
    phone_no = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)

    # Step 2: Business Info
    business_name = models.CharField(max_length=255, blank=True, null=True)
    category = models.CharField(max_length=100, blank=True, null=True)
    store_description = models.TextField(blank=True, null=True)
    store_address = models.TextField(blank=True, null=True)
    gst_no = models.CharField(max_length=15, blank=True, null=True)

    # Step 3: Bank Info
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    account_holder_name = models.CharField(max_length=100, blank=True, null=True)
    account_no = models.CharField(max_length=30, blank=True, null=True)
    ifsc_code = models.CharField(max_length=20, blank=True, null=True)
    bank_branch_name = models.CharField(max_length=100, blank=True, null=True)

    # Completion Status
    is_user_info_completed = models.BooleanField(default=False)
    is_business_info_completed = models.BooleanField(default=False)
    is_bank_info_completed = models.BooleanField(default=False)

    def __str__(self):
        return self.user.username

    def is_profile_complete(self):
        return all([
            self.is_user_info_completed,
            self.is_business_info_completed,
            self.is_bank_info_completed
        ])





class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    category_image = models.ImageField(upload_to='category_images/', null=True, blank=True)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='subcategories')

    def __str__(self):
        return self.name


class Product(models.Model):
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=200,null=True,blank=True)
    brand=models.CharField(max_length=100,null=True,blank=True)
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0)
    description = models.TextField(null=True,blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField()
    status = models.BooleanField(default=True)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='product_images/', null=True, blank=True)

    def __str__(self):
        return f"{self.product.name}"


class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    name = models.CharField(max_length=100, null=True, blank=True)
    value = models.CharField(max_length=100, null=True, blank=True)
    additional_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    stock = models.IntegerField()

    class Meta:
        unique_together = ('product', 'name', 'value')
        indexes = [
            models.Index(fields=['name', 'value']),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.name}: {self.value}"


class CartItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='carts')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    checked_out = models.BooleanField(default=False)
    is_buy_now=models.BooleanField(default=False)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')

    # class Meta:
        
    #     constraints = [
    #         models.UniqueConstraint(
    #             fields=['user', 'product'],
    #         )
    #     ]


    def __str__(self):
        return f"{self.quantity} x {self.product.name} user {self.user.username}"


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE, null=True, blank=True)
    shipping_address = models.ForeignKey('ShippingAddress', on_delete=models.CASCADE, null=True, blank=True,related_name='shipping_ddress')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id} - {self.customer} status {self.status}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()

    @property
    def total_price(self):
        return self.product.price * self.quantity

    def __str__(self):
        return f"Order #{self.order.id} x {self.quantity} x {self.product.name}"

class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    PAYMENT_CHOICES = [
        ('cash', 'Cash'),
        ('credit_card', 'Credit Card'),
        ('razorpay', 'Razor Pay'),
        ('upi', 'UPI'),
    ]
    customer=models.ForeignKey(User,on_delete=models.CASCADE,related_name='payments',null=True,blank=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    method = models.CharField(max_length=50, choices=PAYMENT_CHOICES)
    razorpay_order_id = models.CharField(max_length=100, null=True, blank=True)
    is_paid=models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


    def __str__(self):
        return f"Payment ID {self.id},for order ID {self.order.id} by {self.customer} via {self.method} to {self.seller}"


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.rating}/5 by {self.user.username}"


class ShippingAddress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE,null=True,blank=True)
    order = models.OneToOneField(Order, on_delete=models.CASCADE,null=True,blank=True)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    zip_code = models.CharField(max_length=10)
    country = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Buyer ({self.user}) Order ID ({self.order}) Address ({self.address})"


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('cart_reminder', 'Cart Reminder'),
        ('order_payment', 'Order Payment'),
        ('order_delivery', 'Order Delivery'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE,related_name='notifications')
    title = models.CharField(max_length=255,null=True,blank=True)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES,null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    delivery_time = models.DateTimeField(null=True, blank=True)  # Optional: for delivery notifications

    def __str__(self):
        return f'{self.user.username} - {self.notification_type}'

class WalletTransaction(models.Model):
    TYPE_CHOICES = [
        ('credit', 'Credit'),
        ('debit', 'Debit'),
    ]
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE, related_name='transactions')
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    source = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)


class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')



class AdminEarnings(models.Model):
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)  
    gross_amount = models.DecimalField(max_digits=12, decimal_places=2)  
    net_amount = models.DecimalField(max_digits=12, decimal_places=2) 
    date = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.seller.user.username} - {self.amount} on {self.date}"
