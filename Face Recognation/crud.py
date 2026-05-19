
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework import status
from .models import FaceRecognition
from .serializers import FaceRecognitionSerializer
from rest_framework.permissions import IsAuthenticated

class FaceRecognitionAPI(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        faces = FaceRecognition.objects.filter(user=request.user)
        serializer = FaceRecognitionSerializer(faces, many=True)
        return Response(serializer.data, status=200)

    def post(self, request):
        serializer = FaceRecognitionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user)  # Attach logged-in user
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

    def put(self, request, pk):
        try:
            face = FaceRecognition.objects.get(pk=pk, user=request.user)
        except FaceRecognition.DoesNotExist:
            return Response({"error": "Face not found"}, status=404)

        serializer = FaceRecognitionSerializer(face, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=200)
        return Response(serializer.errors, status=400)

    def delete(self, request, pk):
        try:
            face = FaceRecognition.objects.get(pk=pk, user=request.user)
        except FaceRecognition.DoesNotExist:
            return Response({"error": "Face not found"}, status=404)

        face.delete()
        return Response({"message": "Deleted"}, status=200)


