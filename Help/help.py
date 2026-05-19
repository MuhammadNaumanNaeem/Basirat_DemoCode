from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .models import HelpContact, HelpRequest
from .serializers import *
from decimal import Decimal
from django.utils import timezone

class HelpTriggerCallAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        contact = HelpContact.objects.filter(user=user).first()
        if not contact:
            return Response({"error": "No guardian contact configured"}, status=400)

        # Optional last known location
        helpreq = HelpRequest.objects.filter(user=user, active=True).first()
        lat = helpreq.last_latitude if helpreq else None
        lng = helpreq.last_longitude if helpreq else None
        map_link = f"https://maps.google.com/?q={lat},{lng}" if lat and lng else None

        return Response({
            "guardian_number": str(contact.contact_number),
            "map_link": map_link
        }, status=200)


class UpdateLocationAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        
        user = request.user
        lat = request.data.get("latitude")
        lng = request.data.get("longitude")

        try:
            latitude = Decimal(str(lat))
            longitude = Decimal(str(lng))
        except Exception:
            return Response({"error":"Invalid lat/lng"}, status=400)

        helpreq = HelpRequest.objects.filter(user=user, active=True).first()
        if not helpreq:
            return Response({"error":"No active help session"}, status=400)

        helpreq.update_location(latitude, longitude)
        return Response({"message":"Location updated"}, status=200)


class StopHelpAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        helpreq = HelpRequest.objects.filter(user=user, active=True).first()
        if not helpreq:
            return Response({"error":"No active help session"}, status=400)
        helpreq.stop()
        return Response({"message":"Help session stopped"}, status=200)

class GuardianAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        contacts = HelpContact.objects.filter(user=request.user)
        serializer = HelpContactSerializer(contacts, many=True)
        return Response(serializer.data, status=200)

    def post(self, request):
        serializer = HelpContactSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user) 
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

    def put(self, request, pk=None):
        if not pk:
            return Response({"error": "Provide guardian ID"}, status=400)
        try:
            contact = HelpContact.objects.get(id=pk, user=request.user)
        except HelpContact.DoesNotExist:
            return Response({"error": "Guardian not found"}, status=404)
        serializer = HelpContactSerializer(contact, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=200)
        return Response(serializer.errors, status=400)

    def delete(self, request, pk=None):
        if not pk:
            return Response({"error": "Provide guardian ID"}, status=400)
        try:
            contact = HelpContact.objects.get(id=pk, user=request.user)
        except HelpContact.DoesNotExist:
            return Response({"error": "Guardian not found"}, status=404)
        contact.delete()
        return Response({"message": "Guardian deleted"}, status=200)
