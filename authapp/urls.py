from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import *

urlpatterns = [
    path('register/', RegisterAPIView.as_view(), name='register'),
    path('login/', CustomTokenObtainPairView.as_view(), name='custom_token_obtain_pair'), 
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'), 
    path('logout/', LogoutView.as_view(), name='logout'),
    path('users/', UserAPIView.as_view(), name='users'), 
    path('user/', UserView.as_view(), name='user'),
    path('usercount/', UserCountView.as_view(), name='user_count'),  
    path('otp_login/',OTPLoginView.as_view(),name='otp-login'),
    path('otp-verify/', OTPVerifyView.as_view(), name='otp-verify'),
    path('forgot-password/', ForgotPasswordView.as_view(), name='forgot-password'),
    path('verify-otp/', VerifyOtpView.as_view(), name='verify-otp'),
    path('reset-password/', ResetPasswordView.as_view(), name='reset-password'),
]
