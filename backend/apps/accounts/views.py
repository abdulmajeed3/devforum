from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .queries import with_stats
from .serializers import (
    ChangePasswordSerializer,
    CurrentUserSerializer,
    CustomTokenObtainPairSerializer,
    PublicUserSerializer,
    RegisterSerializer,
    UpdateProfileSerializer,
    UserListSerializer,
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses={201: CurrentUserSerializer})
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': CurrentUserSerializer(user, context={'request': request}).data,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }, status=status.HTTP_201_CREATED)


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer  # type: ignore[assignment]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            user = User.objects.get(email=request.data.get('email'))
            response.data['user'] = CurrentUserSerializer(user, context={'request': request}).data
        return response


class CurrentUserView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UpdateProfileSerializer
        return CurrentUserSerializer

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return super().update(request, *args, **kwargs)


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response({'detail': 'Password changed successfully.'})


class PublicProfileView(generics.RetrieveAPIView):
    queryset = User.objects.filter(is_active=True)
    serializer_class = PublicUserSerializer
    lookup_field = 'username'
    permission_classes = [permissions.AllowAny]


class StableOrderingFilter(filters.OrderingFilter):
    """Appends the primary key so rows that tie (e.g. equal reputation) keep a fixed page order."""

    def get_ordering(self, request, queryset, view):
        ordering = super().get_ordering(request, queryset, view)
        return [*ordering, 'pk'] if ordering else ordering


class UserListView(generics.ListAPIView):
    """Users directory and leaderboard.

    Sort with ?ordering=-reputation_score (default), -date_joined or username;
    search with ?search= across username and display name.
    """

    serializer_class = UserListSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter, StableOrderingFilter]
    search_fields = ['username', 'display_name']
    ordering_fields = ['reputation_score', 'date_joined', 'username']
    ordering = ['-reputation_score', 'username']

    def get_queryset(self):
        return with_stats(User.objects.filter(is_active=True))
