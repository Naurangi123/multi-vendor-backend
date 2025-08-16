from django.urls import path
from .views import *

urlpatterns = [
    path('search/', SearchProduct.as_view(), name='search-product'),
    path('filter-product/', ProductFilter.as_view(), name='filter-product'),
    path('sales-summary/', ProductSalesSummaryAPIView.as_view(), name='sales-summary'),
    path('sales-analytic/', ProductSalesAnalyticAPIView.as_view(), name='sales-summary'),
    path('seller/sales-analytics/', ProductSalesAnalyticAPIView.as_view(), name='sales-analytics'),
    path('admin/all-sellers-analytics/', AllSellersAnalyticsAPIView.as_view(), name='all-sellers-analytics'),
    # Vendors
    path('vendors/', VendorListView.as_view(), name='vendor-list-create'),
    path('vendors/<int:pk>/', VendorDetailAPIView.as_view(), name='vendor-detail'),

    path('under-price/',UnderPrice.as_view(),name='under-price'),

    path('seller/', SellerProfileAPIView.as_view(), name='seller-profile'),
    path('admin/sellers/<int:pk>/', SellerAdminView.as_view()),
    path('admin/sellers/', SellerAdminView.as_view()), 
    path('admin/all-sellers/', SellerAdminUpdateAPIView.as_view(), name='admin-update-seller'),
    path('admin/sellers/<int:pk>/update', SellerAdminUpdateAPIView.as_view(), name='admin-update-seller'),


    # Products
    path('products/', ProductListAPIView.as_view(), name='product-list'),#for pagination
    path('productslist/', ProductListCreateAPIView.as_view(), name='product-list-create'),#For all product releted to Vendor
    path('products/<int:pk>/', ProductDetailAPIView.as_view(), name='product-detail'),
    path('products/<int:pk>/related/', RelatedProductsAPIView.as_view(), name='related-products'),


    #Bulk product create
    path('products/bulk/', ProductBulkCreateAPIView.as_view(), name='product-bulk-create'),
    
    # Product Varient
    path('pvarients/', ProductVariantAPIView.as_view(), name='product-list-create'),
    path('pvarients/<int:pk>/', ProductVarientDetailAPIView.as_view(), name='product-detail'),
    
    
    #Category
    path('categories/', CategoryList.as_view(), name='category-list-create'),
    path('category/<int:pk>/', CategoryDetailView.as_view(), name='category-detail'),
    path('category/<str:category_name>/', CategoryListCreateView.as_view(), name='category-products'),
    
    # Cart URLs
    path('carts/', CartListCreateView.as_view(), name='cart-list-create'),
    path('carts/<int:id>/', CartDetailView.as_view(), name='cart-detail'),

    # Order Item URLs
    path('orders/', OrderListView.as_view(), name='order-list'),
    path('seller-orders/', SellerOrderSummaryView.as_view(), name='seller-order-list'),
    path('orders/create/', OrderCreateView.as_view(), name='order-create'),
    path('orders/<int:pk>/', OrderDetailView.as_view(), name='order-detail'),
    path('orders/<int:pk>/update-status/', OrderUpdateStatusView.as_view(), name='order-update-status'),
    path('order-items/create/', OrderItemCreateView.as_view(), name='order-item-create'),

    path('sellers-orders/',SellerOrders.as_view(),name="seller-orders"),
    # Payment URLs
    path('payments/', PaymentAPIView.as_view(), name='payment-create'),
    path('verify-payment/', RazorpayVerifyAPIView.as_view(), name='verify-payment'),

    path('buy-now/', BuyNowView.as_view(),name="buy-now"),
    path('merge-cart/', MergeGuestCartView.as_view(),name='merge-cart'),
    path('checkout/', CheckoutView.as_view(),name='checkout'),
    path('verify-payment/', VerifyRazorpayPaymentView.as_view(), name='checkout-verify-payment'),

    # Reviews
    path('reviews/', ReviewAPIView.as_view(), name='review'),

    # Shipping
    path('shipping-addresses/', ShippingAddressAPIView.as_view(), name='shipping-address'),
    path('shipping-addresses/<int:pk>/', ShippingAddressAPIView.as_view(), name='shipping-address'),

    # Notifications
    path('notifications/', NotificationAPIView.as_view(), name='notification'),

    # Wallet
    path('wallet-transactions/', WalletTransactionAPIView.as_view(), name='wallet-transaction'),

    # Wishlist
    path('wishlist/', WishlistAPIView.as_view(), name='wishlist'),

]