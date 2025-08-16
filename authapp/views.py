from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import get_user_model
from django.shortcuts import redirect
from .tokens import email_verification_token
from .utils import *
from .serializers import *
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from api.models import Product,Seller,ShippingAddress
from api.serializers import ProductSerializer,ShippingAddressUpdateSerializer
from api.permissions import IsSuperAdmin



User = get_user_model()



class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            refresh = RefreshToken.for_user(user)
            return Response({
                'message': 'User registered successfully',
                'username': user.username,
                'role': user.role,
                'token': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token)
                }
            }, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"detail": "Logged out successfully."}, status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response({"error": "Invalid refresh token."}, status=status.HTTP_400_BAD_REQUEST)

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class UserView(APIView):
    permission_classes = [IsAuthenticated,AllowAny]
    def get(self, request):
        user_serializer = UserSerializer(request.user)
        products_data = []

        try:
            seller = Seller.objects.get(user=request.user)
            products = Product.objects.filter(seller=seller)
            product_serializer = ProductSerializer(products, many=True)
            products_data = product_serializer.data
        except Seller.DoesNotExist:
            pass

        return Response({
            'user': user_serializer.data,
            'products': products_data
        })
    
class UserAPIView(APIView):
    permission_classes = [IsAuthenticated]  
    # def get(self, request):
    #     user_serializer = UserSerializer(request.user)
    #     return Response(user_serializer.data,status=status.HTTP_200_OK)

    def get(self, request):
        user_data = UserSerializer(request.user).data

        shipping_addresses = ShippingAddress.objects.filter(user=request.user)
        shipping_data = ShippingAddressUpdateSerializer(shipping_addresses, many=True).data

        response_data = {
            "user": user_data,
            "addresses": shipping_data  
        }

        return Response(response_data, status=status.HTTP_200_OK)

    
    def put(self, request):
        user = request.user
        data = request.data

        user_serializer = UserSerializer(user, data=data, partial=True)
        if user_serializer.is_valid():
            user_serializer.save()
        else:
            return Response(user_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        shipping_data = data.get('shipping_address', None)
        if shipping_data:
            shipping_data.pop('order', None)
            shipping_data.pop('id', None)

            print("what the fuck",shipping_data)

            shipping_address = ShippingAddress.objects.filter(user=user).first()
            print("What's going on",shipping_address)
            if shipping_address:
                for field, value in shipping_data.items():
                    setattr(shipping_address, field, value)
                shipping_address.save()
            else:
                ShippingAddress.objects.create(user=user, **shipping_data)

        return Response(user_serializer.data, status=status.HTTP_200_OK)

    
class UserCountView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        users = User.objects.all()
        serializer = UserSerializer(users, many=True)
        return Response({
            'total_users': users.count(),
            'users': serializer.data
        })
    
class ForgotPasswordView(APIView):
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']

            otp = str(random.randint(100000, 999999))
            user.otp = otp
            user.otp_created_at = timezone.now()
            user.is_otp_verified = False
            user.save()

            if user.email:
                send_mail(
                    subject="Your Password Reset OTP",
                    message=f"Your OTP to reset the password is: {otp}. It is valid for 10 minutes.",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                )
            elif user.phone:
                send_sms(user.phone, f"Your password reset OTP is: {otp}")

            return Response({"message": "OTP sent successfully."}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class VerifyOtpView(APIView):
    def post(self, request):
        email = request.data.get('email')
        phone = request.data.get('phone')
        otp = request.data.get('otp')

        if not otp or not (email or phone):
            return Response({"error": "Email or phone and OTP are required."}, status=status.HTTP_400_BAD_REQUEST)

        user = None
        if email:
            user = User.objects.filter(email=email).first()
        elif phone:
            user = User.objects.filter(phone=phone).first()

        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        if user.otp != otp:
            return Response({"otp": "Invalid OTP."}, status=status.HTTP_400_BAD_REQUEST)

        if timezone.now() > user.otp_created_at + timedelta(minutes=10):
            return Response({"otp": "OTP has expired."}, status=status.HTTP_400_BAD_REQUEST)

        user.is_otp_verified = True
        user.save()

        return Response({"message": "OTP verified successfully."}, status=status.HTTP_200_OK)

class ResetPasswordView(APIView):
    def post(self, request):
        email = request.data.get('email')
        new_password = request.data.get('new_password')

        if not new_password or not email :
            return Response({"error": "Email or phone and new password are required."}, status=status.HTTP_400_BAD_REQUEST)

        user = None
        if email:
            user = User.objects.filter(email=email).first()
        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        if not user.is_otp_verified:
            return Response({"otp": "OTP verification is required before resetting password."}, status=status.HTTP_403_FORBIDDEN)

        user.set_password(new_password)
        user.is_otp_verified = False
        user.otp = None
        user.otp_created_at = None
        user.save()

        return Response({"message": "Password has been reset successfully."}, status=status.HTTP_200_OK)

class OTPLoginView(APIView):
    def post(self, request):
        serializer = OTPLoginSerializer(data=request.data)
        if serializer.is_valid():
            phone = serializer.validated_data['phone']
            try:
                user = User.objects.get(phone=phone)
                otp = generate_otp()
                user.otp = otp
                user.otp_created = timezone.now()
                user.save()

                try:
                    send_otp_via_sms(user.phone, otp)
                except Exception as e:
                    print("Twilio error:", str(e))
                if user.email:
                    try:
                        send_otp_via_email(user.email, otp)
                    except Exception as e:
                        print("Email error:", str(e))

                return Response({"message": "OTP sent successfully"}, status=status.HTTP_200_OK)

            except User.DoesNotExist:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class OTPVerifyView(APIView):
    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        if serializer.is_valid():
            phone = serializer.validated_data['phone']
            otp = serializer.validated_data['otp']
            try:
                user = User.objects.get(phone=phone)
                if user.otp == otp and is_otp_valid(user):
                    user.is_verified = True
                    user.otp = None
                    user.save()
                    refresh = RefreshToken.for_user(user)
                    return Response({
                        "message": "OTP verified. Login successful.",
                        'refresh': str(refresh),
                        'access': str(refresh.access_token),
                        "role":user.role
                        }, status=status.HTTP_200_OK)
                return Response({"error": "Invalid or expired OTP"}, status=status.HTTP_400_BAD_REQUEST)
            except User.DoesNotExist:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
