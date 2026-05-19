from .models import User
from rest_framework import serializers
import random
from django.core.mail import send_mail

class UserRegistrationSerializer(serializers.ModelSerializer):
    confirm_password = serializers.CharField(style={'input_type': 'password'}, write_only=True)

    class Meta:
        model = User
        fields = ['id', 'name', 'phone', 'email', 'password', 'confirm_password']
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError("Passwords do not match.")
        return attrs

    def create(self, validated_data):
        otp = str(random.randint(100000, 999999))
        validated_data.pop('confirm_password')

        user = User(
            name=validated_data['name'],
            phone=validated_data['phone'],
            email=validated_data['email'],
            otp=otp,
            is_active=False
        )
        user.set_password(validated_data['password'])
        user.save()
        send_otp_email(user.email, otp)
        return user

def send_otp_email(email, otp):
    subject = 'Your OTP Code:'
    message = f'Your verification otp = {otp}'
    from_email = 'nauman1283@gmail.com'
    recipient_list = [email]
    send_mail(subject, message, from_email, recipient_list, fail_silently=False)

class OtpVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)

    def validate(self, attrs):
        email = attrs.get('email')
        otp = attrs.get('otp')

        try:
            user = User.objects.get(email=email, otp=otp)
            attrs['user'] = user
            return attrs
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid OTP or email.")

    def save(self, **kwargs):
        user = self.validated_data['user']
        user.is_active = True  
        user.save()
        return user
    
class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        user = User.objects.filter(email=email).first()
        if user is None:
            raise serializers.ValidationError("User with this email does not exist.")

        if not user.check_password(password):
            raise serializers.ValidationError("Incorrect password.")

        if not user.is_active:
            raise serializers.ValidationError("User account is inactive.")

        attrs['user'] = user
        return attrs

class ForgotPasswordOtpSerializer(serializers.Serializer):
    email = serializers.EmailField()
    
    def validate(self, attrs):
        email = attrs.get('email')
        try:
            user = User.objects.get(email=email)
            if not user.is_active:
                raise serializers.ValidationError("User account is not active.")
            self.context['user'] = user
            return attrs
        except User.DoesNotExist:
            raise serializers.ValidationError("User with this email does not exist.")

    def save(self, **kwargs):
        user = self.context['user']
        otp = str(random.randint(100000, 999999))
        user.otp = otp
        user.save()
        send_otp_email(user.email, otp)
        return user

class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        otp = attrs.get('otp')
        new_password = attrs.get('new_password')
        confirm_password = attrs.get('confirm_password')

        if new_password != confirm_password:
            raise serializers.ValidationError("Passwords do not match.")

        try:
            user = User.objects.get(email=email, otp=otp)
            attrs['user'] = user
            return attrs
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid OTP or email.")

    def save(self, **kwargs):
        user = self.validated_data['user']
        user.set_password(self.validated_data['new_password'])  # store new password
        user.is_active = True
        user.otp = None  # clear OTP after use
        user.save()
        return user



class UserProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'name', 'phone', 'email']

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

class DeactiveUserProfileSerializer(serializers.ModelSerializer):
    confirm = serializers.BooleanField(default=False)

    def validate(self, attrs):
        if not attrs.get('confirm'):
            raise serializers.ValidationError("You must confirm deactivation.")
        return attrs
