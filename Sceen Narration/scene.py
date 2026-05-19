import os
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from .scene_caption import generate_scene_caption


@api_view(['POST'])
@permission_classes([AllowAny])
def scene_narration(request):
    if 'image' not in request.FILES:
        return Response(
            {"error": "No image provided"},
            status=status.HTTP_400_BAD_REQUEST
        )

    # ── Optimization: Read image directly into memory — no temp file on disk ──
    image_bytes = request.FILES['image'].read()

    try:
        caption = generate_scene_caption(image_bytes)
    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    return Response({
        "scene": caption
    })