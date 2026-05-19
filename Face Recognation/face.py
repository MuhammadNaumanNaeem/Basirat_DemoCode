
import numpy as np
import cv2
import face_recognition
from rest_framework import serializers
from django.core.files.base import ContentFile
from .models import FaceRecognition
import io

class FaceRecognitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FaceRecognition
        fields = '__all__'
        read_only_fields = ['user']

    def validate_image(self, value):
        # Read image bytes
        image_bytes = value.read()
        value.seek(0)  # reset pointer for saving
        
        image_array = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if image is None:
            raise serializers.ValidationError("Invalid image.")

        # Convert to RGB for face_recognition
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_image)

        if len(face_locations) == 0:
            raise serializers.ValidationError("No face detected in the image.")

        # Pick the largest face if multiple faces detected
        if len(face_locations) > 1:
            face_sizes = [(bottom-top)*(right-left) for (top,right,bottom,left) in face_locations]
            largest_index = np.argmax(face_sizes)
            face_locations = [face_locations[largest_index]]

        # Crop the largest face
        top, right, bottom, left = face_locations[0]
        cropped_face = image[top:bottom, left:right]

        # Encode cropped face as JPEG
        is_success, buffer = cv2.imencode(".jpg", cropped_face)
        if not is_success:
            raise serializers.ValidationError("Failed to process the face image.")

        # Wrap in ContentFile so Django can save it
        value = ContentFile(buffer.tobytes(), name=getattr(value, 'name', 'face.jpg'))

        return value

    def create(self, validated_data):
        return FaceRecognition.objects.create(**validated_data)

    def update(self, instance, validated_data):
        instance.name = validated_data.get('name', instance.name)
        instance.relation = validated_data.get('relation', instance.relation)
        instance.text = validated_data.get('text', instance.text)
        instance.image = validated_data.get('image', instance.image)
        instance.save()
        return instance


