import razorpay
import hmac
import hashlib
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from decimal import Decimal, InvalidOperation,ROUND_HALF_UP
from rest_framework.pagination import PageNumberPagination
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from rest_framework.parsers import MultiPartParser, FormParser,JSONParser
from rest_framework.permissions import IsAuthenticated,AllowAny,IsAuthenticatedOrReadOnly
from django.shortcuts import get_object_or_404
from django.db.models import Q,Sum,Count,F
from rest_framework.exceptions import NotFound
from django.utils.timezone import now
from datetime import datetime
from datetime import timedelta
from django.conf import settings
from .utils import *
from .permissions import *
from .permissions import *
from .models import *
from .serializers import *


class SearchProduct(APIView):
    def get(self, request):
        query = request.query_params.get('query', '') 

        try:
            price = Decimal(query)
            price_query = Q(price=price)
        except (InvalidOperation, TypeError):
            price_query = Q()

        products = Product.objects.filter(
            Q(name__icontains=query) |
            Q(category__name__icontains=query)|
            price_query
        )

        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

class ProductFilter(APIView):
    def get(self, request):
        query = request.query_params.get('query', '').strip()
        category = request.query_params.get('category', '').strip()
        brand = request.query_params.get('brand', '').strip()
        sort_by = request.query_params.get('sort_by', '').strip()
        min_price = request.query_params.get('min_price')
        max_price = request.query_params.get('max_price')
        min_stock = request.query_params.get('min_stock')
        max_stock = request.query_params.get('max_stock')
        status = request.query_params.get('status')

        filters = Q()
        if query:
            filters &= Q(name__icontains=query)
        if category:
            filters &= Q(category__name__icontains=category)
        
        if brand:
            filters &= Q(brand__icontains=brand)

        if status is not None:
            if status.lower() in ['true', '1']:
                filters &= Q(status=True)
            elif status.lower() in ['false', '0']:
                filters &= Q(status=False)

        try:
            if min_price:
                filters &= Q(price__gte=Decimal(min_price))
            if max_price:
                filters &= Q(price__lte=Decimal(max_price))
        except (InvalidOperation, TypeError):
            pass

        if min_stock:
            filters &= Q(stock__gte=min_stock)
        if max_stock:
            filters &= Q(stock__lte=max_stock)

        products = Product.objects.filter(filters)
        if sort_by == 'price_asc':
            products = products.order_by('price')
        elif sort_by == 'price_desc':
            products = products.order_by('-price')
        elif sort_by == 'highest_price':
            products = products.order_by('-price')[:1]
        elif sort_by == 'lowest_price':
            products = products.order_by('price')[:1]

        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

# class ProductFilter(APIView):
#     def get(self, request):
#         params = request.query_params
#         filters = Q()

#         # Text filters
#         query = params.get('query', '').strip()
#         if query:
#             filters &= Q(name__icontains=query)

#         name = params.get('name', '').strip()
#         if name:
#             filters &= Q(name__icontains=name)

#         category = params.get('category', '').strip()
#         if category:
#             filters &= Q(category__name__icontains=category)

#         brand = params.get('brand', '').strip()
#         if brand:
#             filters &= Q(brand__icontains=brand)

#         # Boolean filter
#         status = params.get('status')
#         if status is not None:
#             status = status.lower()
#             if status in ['true', '1']:
#                 filters &= Q(status=True)
#             elif status in ['false', '0']:
#                 filters &= Q(status=False)

#         # Numeric filters with decimal conversion
#         try:
#             min_price = Decimal(params.get('min_price')) if params.get('min_price') else None
#             max_price = Decimal(params.get('max_price')) if params.get('max_price') else None
#             if min_price is not None:
#                 filters &= Q(price__gte=min_price)
#             if max_price is not None:
#                 filters &= Q(price__lte=max_price)
#         except (InvalidOperation, TypeError):
#             pass

#         # Integer filters (stock)
#         min_stock = params.get('min_stock')
#         max_stock = params.get('max_stock')
#         if min_stock:
#             filters &= Q(stock__gte=min_stock)
#         if max_stock:
#             filters &= Q(stock__lte=max_stock)

#         # Apply filters
#         products = Product.objects.filter(filters)

#         # Sorting
#         sort_by = params.get('sort_by', '').strip().lower()
#         if sort_by == 'price_asc':
#             products = products.order_by('price')
#         elif sort_by == 'price_desc':
#             products = products.order_by('-price')
#         elif sort_by == 'highest_price':
#             products = products.order_by('-price')[:1]
#         elif sort_by == 'lowest_price':
#             products = products.order_by('price')[:1]

#         serializer = ProductSerializer(products, many=True)
#         return Response(serializer.data)

class ProductSalesSummaryAPIView(APIView):
    permission_classes=[IsAuthenticated,IsSeller]
    def get(self, request):
        today = now()
        start_of_week = today - timedelta(days=today.weekday())        # Monday
        start_of_month = today.replace(day=1)                          # 1st of month
        start_of_year = today.replace(month=1, day=1)                  # Jan 1st


        seller = request.user.seller

        weekly_sales = self.get_sales_total(start_of_week,seller)
        monthly_sales = self.get_sales_total(start_of_month,seller)
        yearly_sales = self.get_sales_total(start_of_year,seller)

        return Response({
            "weekly_sales": weekly_sales,
            "monthly_sales": monthly_sales,
            "yearly_sales": yearly_sales,
        }, status=status.HTTP_200_OK)

    def get_sales_total(self, start_date,seller):
        sales = OrderItem.objects.filter(order__created_at__gte=start_date,product__seller=seller).aggregate(
            total=Sum(F('quantity') * F('product__price'))
        )
        return float(sales['total']) if sales['total'] else 0.0

class ProductSalesAnalyticAPIView(APIView):
    permission_classes=[IsAuthenticated,IsSeller]
    def get(self, request):
        seller=request.user.seller
        today = now()
        start_of_week = today - timedelta(days=today.weekday())  # Monday
        start_of_month = today.replace(day=1) #month Jan
        start_of_year = today.replace(month=1, day=1) #One Year

        weekly_sales = self.get_sales_total(start_of_week,seller)
        monthly_sales = self.get_sales_total(start_of_month,seller)
        yearly_sales = self.get_sales_total(start_of_year,seller)
        monthly_sales_data = self.get_monthly_sales_data(today.year,seller)

        return Response({
            "weekly_sales": weekly_sales,
            "monthly_sales": monthly_sales,
            "yearly_sales": yearly_sales,
            "monthly_sales_data": monthly_sales_data,
        }, status=status.HTTP_200_OK)

    def get_sales_total(self, start_date,seller):
        sales = OrderItem.objects.filter(order__created_at__gte=start_date,product__seller=seller).aggregate(
            total=Sum(F('quantity') * F('product__price'))
        )
        return float(sales['total']) if sales['total'] else 0.0

    def get_monthly_sales_data(self, year,seller):
        monthly_sales = []
        for month in range(1, 13):
            start_date = datetime(year, month, 1)
            if month == 12:
                end_date = datetime(year + 1, 1, 1)
            else:
                end_date = datetime(year, month + 1, 1)

            total = OrderItem.objects.filter(
                Q(order__created_at__gte=start_date)|
                Q(order__created_at__lt=end_date)|
                Q(product__seller=seller)
            ).aggregate(
                total=Sum(F('quantity') * F('product__price'))
            )['total']

            monthly_sales.append(float(total) if total else 0.0)
        return monthly_sales

#seller give 5% gst to admin
class ProductSalesAnalyticAPIView(APIView):
    permission_classes = [IsAuthenticated, IsSeller]

    def get(self, request):
        seller = request.user.seller
        today = now()
        start_of_week = today - timedelta(days=today.weekday())
        start_of_month = today.replace(day=1)
        start_of_year = today.replace(month=1, day=1)

        weekly_sales, weekly_gst = self.get_sales_total(start_of_week, seller)
        monthly_sales, monthly_gst = self.get_sales_total(start_of_month, seller, save_record=True)
        yearly_sales, yearly_gst = self.get_sales_total(start_of_year, seller)
        monthly_sales_data = self.get_monthly_sales_data(today.year, seller)

        return Response({
            "weekly_net_income": weekly_sales,
            "weekly_gst_to_admin": weekly_gst,

            "monthly_net_income": monthly_sales,
            "monthly_gst_to_admin": monthly_gst,

            "yearly_net_income": yearly_sales,
            "yearly_gst_to_admin": yearly_gst,

            "monthly_sales_data": monthly_sales_data,  # still gross breakdown
        }, status=status.HTTP_200_OK)

    def get_sales_total(self, start_date, seller, save_record=False):
        total_sales = OrderItem.objects.filter(
            order__created_at__gte=start_date,
            product__seller=seller
        ).aggregate(
            total=Sum(F('quantity') * F('product__price'))
        )['total']

        total_sales = float(total_sales) if total_sales else 0.0
        gst = round(total_sales * 0.05, 2)
        net_income = round(total_sales - gst, 2)

        if save_record and total_sales > 0:
            AdminEarnings.objects.create(
                seller=seller,
                amount=gst,
                gross_amount=total_sales,
                net_amount=net_income,
                date=start_date.date() 
            )

        return net_income, gst

    def get_monthly_sales_data(self, year, seller):
        monthly_net_income = []
        for month in range(1, 13):
            start_date = datetime(year, month, 1)
            end_date = datetime(year + 1, 1, 1) if month == 12 else datetime(year, month + 1, 1)

            total = OrderItem.objects.filter(
                order__created_at__gte=start_date,
                order__created_at__lt=end_date,
                product__seller=seller
            ).aggregate(
                total=Sum(F('quantity') * F('product__price'))
            )['total']

            total = float(total) if total else 0.0
            gst = round(total * 0.05, 2)
            net = round(total - gst, 2)
            monthly_net_income.append(net)
        return monthly_net_income

class AllSellersAnalyticsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_staff:
            return Response({"detail": "Access denied"}, status=status.HTTP_403_FORBIDDEN)

        today = now()
        start_of_week = today - timedelta(days=today.weekday())
        start_of_month = today.replace(day=1)
        start_of_year = today.replace(month=1, day=1)

        analytics = []

        for seller in Seller.objects.all():
            weekly_net, weekly_gst = self.get_sales_total(start_of_week, seller)
            monthly_net, monthly_gst = self.get_sales_total(start_of_month, seller)
            yearly_net, yearly_gst = self.get_sales_total(start_of_year, seller)

            analytics.append({
                "seller_id": seller.id,
                "seller_name": seller.user.username,
                "weekly_net_income": weekly_net,
                "weekly_gst_to_admin": weekly_gst,
                "monthly_net_income": monthly_net,
                "monthly_gst_to_admin": monthly_gst,
                "yearly_net_income": yearly_net,
                "yearly_gst_to_admin": yearly_gst,
            })

        return Response(analytics, status=status.HTTP_200_OK)

    def get_sales_total(self, start_date, seller):
        total_sales = OrderItem.objects.filter(
            order__created_at__gte=start_date,
            product__seller=seller
        ).aggregate(
            total=Sum(F('quantity') * F('product__price'))
        )['total']

        total_sales = float(total_sales) if total_sales else 0.0
        gst = round(total_sales * 0.05, 2)
        net_income = round(total_sales - gst, 2)

        # Optionally save GST earnings if not recorded
        record_date = start_date.date() if isinstance(start_date, datetime) else start_date
        if total_sales > 0 and not AdminEarnings.objects.filter(seller=seller, date=record_date).exists():
            AdminEarnings.objects.create(
                seller=seller,
                amount=gst,
                gross_amount=total_sales,
                net_amount=net_income,
                date=record_date
            )

        return net_income, gst

    def get_monthly_sales_data(self, year, seller):
        monthly_data = []
        for month in range(1, 13):
            start_date = datetime(year, month, 1)
            if month == 12:
                end_date = datetime(year + 1, 1, 1)
            else:
                end_date = datetime(year, month + 1, 1)

            total = OrderItem.objects.filter(
                order__created_at__gte=start_date,
                order__created_at__lt=end_date,
                product__seller=seller
            ).aggregate(
                total=Sum(F('quantity') * F('product__price'))
            )['total']

            total = float(total) if total else 0.0
            gst = round(total * 0.05, 2)
            net_income = round(total - gst, 2)
            monthly_data.append(net_income)

        return monthly_data

class VendorListView(APIView):
    permission_classes = [IsAuthenticated, IsSeller]

    def get(self, request):
        try:
            seller = request.user.seller  # using related_name='vendor'
        except Seller.DoesNotExist:
            return Response({"detail": "Vendor profile not found."}, status=status.HTTP_404_NOT_FOUND)

        # Get all products by this vendor
        products = Product.objects.filter(seller=seller)

        # Get orders containing vendor's products
        orders = OrderItem.objects.filter(product__seller=seller).distinct()

        total_earnings = orders.aggregate(
            earnings=Sum(
                ExpressionWrapper(
                    F('product__price') * F('quantity'),
                    output_field=DecimalField()
                )
            )
        )['earnings'] or 0


        # Serialize data
        vendor_data = VendorSerializer(seller).data
        products_data = ProductSerializer(products, many=True).data
        orders_data = OrderItemSerializer(orders, many=True).data
        order_count = orders.count()

        return Response({
            "vendor": vendor_data,
            "products": products_data,
            "order_count": order_count,
            "total_earnings": total_earnings,
            "orders": orders_data
        }, status=status.HTTP_200_OK)

class SellerProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self):
        seller, _ = Seller.objects.get_or_create(user=self.request.user)
        return seller

    def get(self, request):
        seller = self.get_object()
        serializer = SellerSerializer(seller)
        return Response(serializer.data)

    def patch(self, request):
        seller = self.get_object()
        serializer = SellerSerializer(seller, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save()
            if seller.is_user_info_completed and seller.is_business_info_completed and seller.is_bank_info_completed:
                return Response({
                    "message": "Seller profile created successfully",
                    "data": serializer.data
                }, status=status.HTTP_201_CREATED)

            return Response({
                "message": "Step completed. Please proceed to the next step.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class SellerAdminUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated,IsSuperAdmin]

    def get(self, request, pk=None):
        if pk:
            seller = get_object_or_404(Seller, pk=pk)
            seller_serializer = SellerUpdateSerializer(seller)
            user_serializer = UserUpdateSerializer(user=request.user)
            
            return Response({
                "seller": seller_serializer.data,
                "user": user_serializer.data
            })
        else:
            sellers = Seller.objects.all()
            users = User.objects.all()  # or your custom user model

            seller_serializer = SellerUpdateSerializer(sellers, many=True)
            user_serializer = UserUpdateSerializer(users, many=True)

            return Response({
                "sellers": seller_serializer.data,
                "users": user_serializer.data
            }, status=status.HTTP_200_OK)


    def put(self, request, pk):
        seller = get_object_or_404(Seller, pk=pk)
        user = seller.user

        seller_data = request.data.get('seller', {})
        user_data = request.data.get('user', {})

        seller_serializer = SellerUpdateSerializer(seller, data=seller_data, partial=True)
        user_serializer = UserUpdateSerializer(user, data=user_data, partial=True)

        if seller_serializer.is_valid() and user_serializer.is_valid():
            seller_serializer.save()
            user_serializer.save()
            return Response({
                "message": "Seller and User updated successfully.",
                "seller": seller_serializer.data,
                "user": user_serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            "seller_errors": seller_serializer.errors,
            "user_errors": user_serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

class SellerAdminView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    def get(self, request, pk=None):
        if pk:
            seller = get_object_or_404(Seller, pk=pk, user__role='seller')
            serializer = SellerSerializer(seller)
            return Response(serializer.data)
        else:
            sellers = Seller.objects.filter(Q(user__role='seller')|Q(user__role='customer')).prefetch_related('products', 'user')
            serializer = SellerSerializer(sellers, many=True)
            return Response(serializer.data)
        
    # Update a seller by pk
    def patch(self, request, pk):
        seller = get_object_or_404(Seller, pk=pk, user__role='seller')
        user = seller.user 
        serializer = UserSerializer(user, data=request.data, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class SellerOrderSummaryView(APIView):
    permission_classes = [IsAuthenticated, IsSeller]

    def get(self, request):
        seller = request.user.seller

        order_items = OrderItem.objects.filter(product__seller=seller).select_related('product', 'order')

        summary = {}

        for item in order_items:
            product_id = item.product.id
            if product_id not in summary:
                summary[product_id] = {
                    'product_id': product_id,
                    'product_name': item.product.name,
                    'total_quantity_sold': 0,
                    'total_revenue': Decimal('0.0'),
                    'order_ids': set()
                }

            quantity = item.quantity
            price = item.product.price 

            summary[product_id]['total_quantity_sold'] += item.quantity
            summary[product_id]['total_revenue'] += quantity * price  # fallback to actual price field
            summary[product_id]['order_ids'].add(item.order.id)

        results = []
        for data in summary.values():
            results.append({
                'product_id': data['product_id'],
                'product_name': data['product_name'],
                'total_quantity_sold': data['total_quantity_sold'],
                'total_revenue': str(round(data['total_revenue'], 2)),
                'total_orders': len(data['order_ids']),
            })

        return Response(results)

class SellerOrders(APIView):
    def get(self,request):
        orders=Order.objects.filter(seller=request.user.seller)
        serializer=OrderSerializer(orders,many=True)
        return Response(serializer.data,status=status.HTTP_200_OK)

class VendorDetailAPIView(APIView):
    permission_classes = [IsAuthenticated, IsSeller]

    def get(self, request, pk):
        seller = get_object_or_404(Seller, pk=pk)
        if request.user.seller.pk != seller.pk:
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        serializer = VendorSerializer(seller)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        seller = get_object_or_404(Seller, pk=pk)
        if request.user.seller.pk != seller.pk:
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        serializer = VendorSerializer(seller, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        seller = get_object_or_404(Seller, pk=pk)
        if request.user.seller.pk != seller.pk:
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        seller.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

 ### Category
 
class CategoryList(APIView):
    def get(self, request):
        categories = Category.objects.filter(Q(parent__isnull=True)|Q(parent__isnull=False)).prefetch_related('subcategories') 
        serializer = CategoriesSerializer(categories, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class CategoryListCreateView(APIView):

    def get(self, request, category_name):
        category = get_object_or_404(Category, name__icontains=category_name)
        subcategories = Category.objects.filter(parent=category).prefetch_related('subcategories') 
        products = Product.objects.filter(Q(category=category) | Q(category__in=subcategories))

        serializer = ProductSerializer(products, many=True)
        return Response({
            "category": category.name,
            "products": serializer.data
        })

    def post(self, request):
        data = request.data
        is_bulk = isinstance(data, list)
        serializer = CategorySerializer(data=data, many=is_bulk)

        if serializer.is_valid():
            serializer.save()
            if is_bulk:
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CategoryDetailView(APIView):
    def get(self, request, pk):
        category = get_object_or_404(Category, pk=pk)
        subcategories = Category.objects.filter(parent=category)
        products = Product.objects.filter(Q(category=category) | Q(category__in=subcategories))

        serializer = ProductSerializer(products, many=True)
        return Response({
            "category": category.name,
            "products": serializer.data
        })  

class ProductListAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        products = Product.objects.all()
        paginator = PageNumberPagination()
        paginator.page_size = 25
        paginated_products = paginator.paginate_queryset(products, request)
        serializer = ProductSerializer(paginated_products, many=True)
        return paginator.get_paginated_response(serializer.data)


class UnderPrice(APIView):
    def get(self, request):
        under_499 = Product.objects.filter(price__lte=499)[:15]
        beauty = Product.objects.filter(category__name__iexact='beauty')[:10]
        home = Product.objects.filter(category__name__iexact='Home & Kitchen')[:10]
        wellness = Product.objects.filter(category__name__iexact='Health & Wellness')[:10]
        medical = Product.objects.filter(category__name__iexact='medical')[:10]

        response_data = {
            "under499": ProductSerializer(under_499, many=True).data,
            "beauty": ProductSerializer(beauty, many=True).data,
            "home": ProductSerializer(home, many=True).data,
            "wellness": ProductSerializer(wellness, many=True).data,
            "medical": ProductSerializer(medical, many=True).data,
        }

        return Response(response_data, status=status.HTTP_200_OK)
## Bulk Product create API
class ProductBulkCreateAPIView(APIView):
    permission_classes = [AllowAny,IsAuthenticatedOrReadOnly]
    def get(self, request):
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data,status=status.HTTP_200_OK)

    def post(self, request):
        try:
            seller = request.user.seller
        except Seller.DoesNotExist:
            return Response({"detail": "User is not a vendor."}, status=status.HTTP_403_FORBIDDEN)
        data = request.data
        is_bulk = isinstance(data, list)
        serializer = ProductSerializer(data=data, many=is_bulk)
        if serializer.is_valid():
            serializer.save(seller=seller)
            if is_bulk:
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProductListCreateAPIView(APIView):
    permission_classes = [AllowAny, IsAuthenticatedOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser, FormParser]  # Enable file upload support

    def get(self, request):
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        try:
            seller = request.user.seller
        except Seller.DoesNotExist:
            return Response({"detail": "User is not a seller."}, status=status.HTTP_403_FORBIDDEN)

        data = request.data.copy()
        serializer = ProductSerializer(data=data)

        if serializer.is_valid():
            product = serializer.save(seller=seller)

            images = request.FILES.getlist('images')
            print("image list",images)
            # if images:
            #     for image in images:
            #         if image:
            #             ProductImage.objects.create(product=product, image=image)
            if images:
                for image in images: 
                    if image:
                        resized_image = resize_image(image, size=(400, 400)) 
                        ProductImage.objects.create(product=product, image=resized_image)

            response_serializer = ProductSerializer(product)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class RelatedProductsAPIView(APIView):
    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)

        related_products = Product.objects.filter(category=product.category).exclude(pk=product.pk)[:6]
        serializer = ProductSerializer(related_products, many=True)
        return Response(serializer.data)

class ProductDetailAPIView(APIView):
    permission_classes=[AllowAny]
    def get(self, request, pk):
        product=get_object_or_404(Product, pk=pk)
        serializer=ProductSerializer(product)
        return Response(serializer.data,status=status.HTTP_200_OK)
    
    def patch(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        serializer = ProductSerializer(product, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data,status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        get_object_or_404(Product, pk=pk).delete()
        return Response(status=204)

class ProductVariantAPIView(APIView):
    permission_classes = [IsSeller, IsAuthenticated]

    def get(self, request):
        try:
            vendor = request.user.vendor
        except Seller.DoesNotExist:
            return Response({"detail": "User is not a vendor."}, status=status.HTTP_403_FORBIDDEN)
        
        products = Product.objects.filter(vendor=vendor)
        product_variants = ProductVariant.objects.filter(product__in=products)
        serializer = ProductVariantSerializer(product_variants, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        try:
            vendor = request.user.vendor
        except Seller.DoesNotExist:
            return Response({"detail": "User is not a vendor."}, status=status.HTTP_403_FORBIDDEN)

        data = request.data
        is_bulk = isinstance(data, list)
        if not is_bulk:
            product_id = data.get('product')  
            try:
                product = Product.objects.get(id=product_id, vendor=vendor)
            except Product.DoesNotExist:
                return Response({"detail": "Product does not belong to this vendor."}, status=status.HTTP_400_BAD_REQUEST)
            
            data['product'] = product.id 
        
        serializer = ProductVariantSerializer(data=data, many=is_bulk)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProductVarientDetailAPIView(APIView):
    permission_classes=[IsSeller,IsAuthenticated]
    
    def get(self, request, pk):
        variant=get_object_or_404(ProductVariant, pk=pk)
        serializer=ProductVariantSerializer(variant,many=True)
        return Response(serializer.data,status=status.HTTP_200_OK)
    
    def put(self, request, pk):
        product = get_object_or_404(ProductVariant, pk=pk)
        serializer = ProductVariantSerializer(product, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data,status=status.HTTP_200_OK)
        Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        get_object_or_404(ProductVariant, pk=pk).delete()
        return Response(status=204)

class CartListCreateView(APIView):
    permission_classes = [IsAuthenticated,AllowAny]

    def get(self, request):
        cart_items = CartItem.objects.filter(user=request.user,checked_out=False).select_related('product')
        serializer = CartItemSerializer(cart_items, many=True)
        return Response(serializer.data)

    def post(self, request):
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)

        # Validate product ID
        if not product_id:
            return Response({"error": "Product ID is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Validate quantity
        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError
        except (ValueError, TypeError):
            return Response({"error": "Quantity must be a positive integer."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({"error": f"Product with ID {product_id} not found."}, status=status.HTTP_404_NOT_FOUND)

        if request.user.is_authenticated:
            cart_item, created = CartItem.objects.get_or_create(
                user=request.user,
                product=product,
                checked_out=False,
                is_buy_now=False,
                defaults={'quantity': quantity}
            )

            if not created:
                cart_item.quantity += quantity
                cart_item.save()
                return Response({"message": "Quantity updated in cart."}, status=status.HTTP_200_OK)

            serializer = CartItemSerializer(cart_item)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        else:
            # Guest user → session cart
            session = request.session
            cart = session.get('cart', [])

            for item in cart:
                if item['product_id'] == product.id:
                    return Response({"message": "Product already in cart."}, status=status.HTTP_200_OK)

            cart.append({'product_id': product.id, 'quantity': quantity})
            session['cart'] = cart
            session.modified = True

            return Response({"message": "Added to cart."}, status=status.HTTP_201_CREATED)

class CartDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        user = request.user
        try:
            cart_item = CartItem.objects.get(id=id, user=user, checked_out=False)
        except CartItem.DoesNotExist:
            return Response({"message": "Cart item not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = CartItemSerializer(cart_item)
        return Response(serializer.data)

    def patch(self, request, id):
        user = request.user
        new_quantity = request.data.get('quantity')

        try:
            new_quantity = int(new_quantity)
            if new_quantity <= 0:
                raise ValueError
        except (ValueError, TypeError):
            return Response({"error": "Quantity must be a positive integer."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            cart_item = CartItem.objects.get(id=id, user=user, checked_out=False)
        except CartItem.DoesNotExist:
            return Response({"error": "Cart item not found."}, status=status.HTTP_404_NOT_FOUND)

        cart_item.quantity = new_quantity
        cart_item.save()

        serializer = CartItemSerializer(cart_item)
        return Response(serializer.data)

    def delete(self, request, id):
        user = request.user

        try:
            cart_item = CartItem.objects.get(id=id, user=user, checked_out=False)
        except CartItem.DoesNotExist:
            return Response({"error": "Cart item not found."}, status=status.HTTP_404_NOT_FOUND)

        cart_item.delete()
        return Response({"message": "Cart item removed successfully."}, status=status.HTTP_200_OK)

class BuyNowView(APIView):
    def post(self, request):
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)

        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError
        except Exception:
            return Response({"error": "Quantity must be a positive integer."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({"error": "Product not found."}, status=status.HTTP_404_NOT_FOUND)

        if request.user.is_authenticated:
            CartItem.objects.filter(user=request.user, is_buy_now=True, checked_out=False).delete()

            cart_item = CartItem.objects.create(
                user=request.user,
                product=product,
                quantity=quantity,
                checked_out=False,
                is_buy_now=True
            )

            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            order_data = {
                'amount': int(product.price * quantity * 100),
                'currency': 'INR',
                'receipt': f'buy_now_{cart_item.id}',
                'payment_capture': 1
            }
            razorpay_order = client.order.create(data=order_data)

            return Response({
                "message": "Buy Now order created.",
                "razorpay_order": razorpay_order
            }, status=status.HTTP_201_CREATED)

        else:
            request.session['buy_now'] = {
                "product_id": product.id,
                "quantity": quantity
            }
            request.session.modified = True
            return Response({"message": "Buy Now saved for guest."}, status=status.HTTP_201_CREATED)

class CheckoutView(APIView):
    def get(self, request):
        if request.user.is_authenticated:
            cart_items = CartItem.objects.filter(user=request.user, checked_out=False, is_buy_now=False)
            buy_now_items = CartItem.objects.filter(user=request.user, checked_out=False, is_buy_now=True)

            cart_serialized = CartItemSerializer(cart_items, many=True).data
            buy_now_serialized = CartItemSerializer(buy_now_items, many=True).data

            return Response({
                "cart_items": cart_serialized,
                "buy_now_items": buy_now_serialized
            }, status=status.HTTP_200_OK)

        else:
            guest_cart = request.session.get('cart', [])
            buy_now = request.session.get('buy_now', None)

            guest_items = []
            for item in guest_cart:
                try:
                    product = Product.objects.get(id=item['product_id'])
                    guest_items.append({
                        "product_id": product.id,
                        "name": product.name,
                        "price": product.price,
                        "quantity": item['quantity']
                    })
                except Product.DoesNotExist:
                    continue

            buy_now_data = None
            if buy_now:
                try:
                    product = Product.objects.get(id=buy_now['product_id'])
                    buy_now_data = {
                        "product_id": product.id,
                        "name": product.name,
                        "price": product.price,
                        "quantity": buy_now['quantity']
                    }
                except Product.DoesNotExist:
                    pass

            return Response({
                "cart_items": guest_items,
                "buy_now_items": [buy_now_data] if buy_now_data else []
            }, status=status.HTTP_200_OK)

#checkout payment verify
class VerifyRazorpayPaymentView(APIView):
    def post(self, request):
        payload = request.data

        required_keys = ['razorpay_order_id', 'razorpay_payment_id', 'razorpay_signature']
        if not all(k in payload for k in required_keys):
            return Response({"error": "Missing payment data."}, status=status.HTTP_400_BAD_REQUEST)

        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

        try:
            client.utility.verify_payment_signature({
                'razorpay_order_id': payload['razorpay_order_id'],
                'razorpay_payment_id': payload['razorpay_payment_id'],
                'razorpay_signature': payload['razorpay_signature'],
            })

            # Mark order as paid
            order = Order.objects.get(razorpay_order_id=payload['razorpay_order_id'])
            order.payment_id = payload['razorpay_payment_id']
            order.is_paid = True
            order.save()

            return Response({"message": "Payment verified successfully."}, status=status.HTTP_200_OK)

        except razorpay.errors.SignatureVerificationError:
            return Response({"error": "Invalid payment signature."}, status=status.HTTP_400_BAD_REQUEST)

        except Order.DoesNotExist:
            return Response({"error": "Order not found."}, status=status.HTTP_404_NOT_FOUND)

class MergeGuestCartView(APIView):
    permission_classes=[IsAuthenticated,IsCustomer]
    def post(self, request):
        if not request.user.is_authenticated:
            return Response({"error": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)

        guest_cart = request.session.get('guest_cart', [])
        print("guest cart",guest_cart)

        for item in guest_cart:
            product_id = item.get('product_id')
            quantity = item.get('quantity', 1)

            try:
                product = Product.objects.get(id=product_id)
                # Check for existing cart item
                existing = CartItem.objects.filter(
                    user=request.user,
                    product=product,
                    checked_out=False,
                    is_buy_now=False
                ).first()
                if not existing:
                    CartItem.objects.create(
                        user=request.user,
                        product=product,
                        quantity=quantity,
                        checked_out=False,
                        is_buy_now=False
                    )
            except Product.DoesNotExist:
                continue

        # Clear guest cart
        request.session['guest_cart'] = []
        request.session.modified = True

        return Response({"message": "Guest cart merged successfully."}, status=status.HTTP_200_OK)

class OrderListView(APIView):
    permission_classes = [IsAuthenticated,IsCustomer]

    def get(self, request):
        orders = Order.objects.filter(customer=request.user)
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)

class OrderCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OrderSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(customer=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class OrderDetailView(APIView):
    permission_classes = [IsCustomer,IsAuthenticated]

    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk, customer=request.user)
        serializer = OrderSerializer(order)
        return Response(serializer.data)
    
    def delete(self, request, pk):
        order = get_object_or_404(Order, pk=pk, customer=request.user)
        order.delete()
        return Response({"message": "Order removed successfully."}, status=status.HTTP_200_OK)

class OrderUpdateStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        order = get_object_or_404(Order, pk=pk, customer=request.user)
        status_choice = request.data.get('status')
        
        if status_choice not in dict(Order.STATUS_CHOICES):
            return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)
        
        order.status = status_choice
        order.save()
        return Response({'message': 'Order status updated successfully'})

class OrderItemCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        order_items = OrderItem.objects.filter(order__customer=request.user).select_related('product', 'seller', 'order')
        serializer = OrderItemSerializer(order_items, many=True)
        return Response(serializer.data)

    def post(self, request):
        order_id = request.data.get('order')
        product_id = request.data.get('product')
        seller_id = request.data.get('seller')
        quantity = request.data.get('quantity')

        # Validate required fields
        if not all([order_id, product_id, seller_id, quantity]):
            return Response({'error': 'Missing required fields'}, status=status.HTTP_400_BAD_REQUEST)

        # Fetch related objects
        order = get_object_or_404(Order, id=order_id, customer=request.user)
        product = get_object_or_404(Product, id=product_id)
        seller = product.seller
        try:
            seller = Seller.objects.get(id=seller_id)
        except Seller.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        if product.seller == seller.id:
            return Response({'error': 'Product does not belong to this vendor'}, status=status.HTTP_400_BAD_REQUEST)


        # Create OrderItem
        order_item = OrderItem.objects.create(
            order=order,
            product=product,
            seller=seller,
            quantity=quantity
        )

        serializer = OrderItemSerializer(order_item)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

#Payment API
class RazorpayVerifyAPIView(APIView): 
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            razorpay_order_id = data.get('razorpay_order_id')
            razorpay_payment_id = data.get('razorpay_payment_id')
            razorpay_signature = data.get('razorpay_signature')
            order_id = data.get('order_id')

            if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
                return Response({"error": "Missing Razorpay payment details"}, status=status.HTTP_400_BAD_REQUEST)

            generated_signature = hmac.new(
                key=bytes(settings.RAZORPAY_KEY_SECRET, 'utf-8'),
                msg=bytes(f"{razorpay_order_id}|{razorpay_payment_id}", 'utf-8'),
                digestmod=hashlib.sha256
            ).hexdigest()

            if generated_signature != razorpay_signature:
                return Response({"error": "Invalid signature"}, status=status.HTTP_400_BAD_REQUEST)

            payment = Payment.objects.get(razorpay_order_id=razorpay_order_id, order_id=order_id)
            payment.is_paid = True
            payment.status = 'completed'
            payment.save()

            order = payment.order
            order.status = 'paid'
            order.save()

            # items = OrderItem.objects.filter(order=order)
            # product_ids = [item.product.id for item in items]

            # CartItem.objects.filter(user=request.user, checked_out=False).update(checked_out=True)


            return Response({"message": "Payment verified and order marked as paid."}, status=status.HTTP_200_OK)

        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)    

class PaymentAPIView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    @transaction.atomic
    def post(self, request):
        data = request.data
        method = data.get('method', '').lower()
        items = data.get('order') or data.get('items', [])
        shipping_address_id = data.get('shipping_address')

        if not items or not isinstance(items, list):
            return Response({"error": "Items list is required."}, status=status.HTTP_400_BAD_REQUEST)

        if method not in ['cash', 'credit_card', 'upi', 'wallet', 'razorpay']:
            return Response({"error": "Invalid or missing payment method."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            subtotal = 0
            product_map = {}

            for item in items:
                product_id = item.get('product_id') or item.get('id')
                quantity = item.get('quantity', 1)

                if not product_id:
                    return Response({"error": "Each item must contain a product_id."}, status=status.HTTP_400_BAD_REQUEST)

                product = Product.objects.get(id=product_id)
                product_map[product_id] = product
                subtotal += product.price * quantity

        except Product.DoesNotExist:
            return Response({"error": f"Product with id {product_id} not found."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": f"Error processing items: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

        # Optional: validate client-sent amount (if you still want to keep it)
        client_amount = data.get('amount')
        if client_amount and round(float(client_amount), 2) != round(float(subtotal), 2):
            return Response({
                "error": "Mismatch between provided amount and computed subtotal."
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            first_item = items[0]
            product = product_map[first_item.get('product_id') or first_item.get('id')]
            seller = product.seller

            if not seller:
                return Response({"error": "Seller not found."}, status=status.HTTP_400_BAD_REQUEST)

            if shipping_address_id:
                try:
                    shipping_address = ShippingAddress.objects.get(id=shipping_address_id)
                except ShippingAddress.DoesNotExist:
                    return Response({"error": "Shipping address not found."}, status=status.HTTP_404_NOT_FOUND)
            else:
                # Create new shipping address
                required_fields = ['address', 'city', 'state', 'zip_code', 'phone_number', 'country']
                for field in required_fields:
                    if not data.get(field):
                        return Response({"error": f"{field} is required for shipping address."}, status=status.HTTP_400_BAD_REQUEST)

                shipping_address = ShippingAddress.objects.create(
                    user=request.user,
                    address=data['address'],
                    city=data['city'],
                    state=data['state'],
                    zip_code=data['zip_code'],
                    phone_number=data['phone_number'],
                    country=data['country'],
                )

            # Create Order
            order = Order.objects.create(
                customer=request.user,
                seller=seller,
                shipping_address=shipping_address,
                status='pending'
            )

            for item in items:
                product_id = item.get('product_id') or item.get('id')
                quantity = item.get('quantity', 1)
                product = product_map[product_id]
                OrderItem.objects.create(order=order, product=product, quantity=quantity)

            # Razorpay-specific flow
            if method == 'razorpay':
                try:
                    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
                    order_data = {
                        'amount': int(subtotal * 100),  # In paisa
                        'currency': 'INR',
                        'receipt': f"receipt_{order.id}",
                        # 'notes':"Good to buy it",
                        'notes': {
                            'customer_id': str(request.user.id),
                            'seller_id': str(seller.id)
                        },
                        'payment_capture': 1
                    }
                    razorpay_order = client.order.create(data=order_data)
                except Exception as e:
                    return Response({"error": f"Razorpay error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

                # Create payment record (not yet paid)
                payment = Payment.objects.create(
                    customer=request.user,
                    order=order,
                    seller=seller,
                    amount=subtotal,
                    method='razorpay',
                    razorpay_order_id=razorpay_order['id'],
                    is_paid=False  # Wait for Razorpay webhook confirmation
                )

                CartItem.objects.filter(user=request.user,product=product, checked_out=False,is_buy_now=False).update(checked_out=True,is_buy_now=True)
                order.status = 'completed'
                order.save()

                return Response({
                    "razorpay_order_id": razorpay_order['id'],
                    "razorpay_key": settings.RAZORPAY_KEY_ID,
                    "amount": round(subtotal, 2),
                    "currency": razorpay_order['currency'],
                    "order_id": order.id,
                    "payment_id": payment.id,
                    "is_paid": False,
                    "message": "Razorpay order created. Complete payment to activate order."
                }, status=status.HTTP_200_OK)

            # Non-Razorpay: Immediate Payment
            payment = Payment.objects.create(
                customer=request.user,
                order=order,
                seller=seller,
                amount=subtotal,
                method=method,
                is_paid=True
            )

            # ✅ Update cart items if applicable
            CartItem.objects.filter(user=request.user,product=product, checked_out=False,is_buy_now=False).update(checked_out=True,is_buy_now=True)

            # ✅ Mark order as complete
            order.status = 'completed'
            order.save()

            return Response({
                "success": True,
                "order_id": order.id,
                "method": payment.method,
                "payment_id": payment.id,
                "is_paid": True,
                "subtotal": round(subtotal, 2),
                "message": "Order and payment processed successfully."
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            transaction.set_rollback(True)
            return Response({"error": f"Error processing payment: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# REVIEWS
class ReviewAPIView(APIView):
    def get(self, request):
        reviews = Review.objects.all()
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = ReviewSerializer(data=request.data)

        if serializer.is_valid():
            product_id = request.data.get('product_id')
            product = get_object_or_404(Product, id=product_id)
            serializer.save(product=product)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# SHIPPING
class ShippingAddressAPIView(APIView):
    permission_classes=[IsAuthenticatedOrReadOnly]
    def get(self, request):
        address=ShippingAddress.objects.filter(user=request.user)
        serializer=ShippingAddressSerializer(address,many=True)
        return Response(serializer.data,status=status.HTTP_200_OK)
    
    def post(self, request):
        serializer = ShippingAddressSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(serializer.data,status=status.HTTP_200_OK)
        return Response(serializers.errors,status=status.HTTP_400_BAD_REQUEST)
    
    
    def delete(self, request, pk):
        address = get_object_or_404(ShippingAddress, pk=pk)
        if address.user != request.user:
            return Response({'detail': 'Unauthorized'}, status=status.HTTP_403_FORBIDDEN)
        address.delete()
        return Response({'message': 'Address deleted successfully.'}, status=status.HTTP_204_NO_CONTENT)
    
# NOTIFICATIONS
class NotificationAPIView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self, request):
        notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
        serializer = NotificationSerializer(notifications, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        if not request.user.is_authenticated:
            return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

        data = request.data
        user = request.user

        # 🔍 Auto-detect notification type based on payload
        if 'delivery_time' in data:
            notification_type = 'order_delivery'
            title = "Order Delivered"
            message = f"Your order has been delivered at {data['delivery_time']}."
        elif 'order_id' in data:
            notification_type = 'order_payment'
            title = "Order Payment Received"
            message = f"Thank you! We've received payment for order {data['order_id']}."
        else:
            notification_type = 'cart_reminder'
            title = "Cart Reminder"
            message = "You have items in your cart. Don’t forget to check out!"

        # Create and send notification
        notification = Notification.objects.create(
            user=user,
            title=title,
            message=message,
            notification_type=notification_type,
            delivery_time=data.get('delivery_time') if notification_type == 'order_delivery' else None
        )

        if user.email:
            send_email_notification(to_email=user.email, subject=title, message=message)

        if request.user.phone_number:
            send_sms_notification(
                to_number=request.user.phone_number,
                message=message
            )
            print("Sending SMS to:", request.user.phone_number)
        serializer = NotificationSerializer(notification)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

# WALLET
class WalletTransactionAPIView(APIView):
    def get(self, request):
        return Response(WalletTransactionSerializer(WalletTransaction.objects.all(), many=True).data)
    def post(self, request):
        s = WalletTransactionSerializer(data=request.data)
        return Response(s.data, status=201) if s.is_valid() and s.save() else Response(s.errors, status=400)

# WISHLIST
class WishlistAPIView(APIView):
    def get(self, request):
        return Response(WishlistSerializer(Wishlist.objects.all(), many=True).data)
    def post(self, request):
        s = WishlistSerializer(data=request.data)
        return Response(s.data, status=201) if s.is_valid() and s.save() else Response(s.errors, status=400)
