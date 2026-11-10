from rest_framework import serializers
from .models import Resort, RoomType, State, TouristPlace, PlacePhoto

class StateSerializer(serializers.ModelSerializer):
    class Meta:
        model = State
        fields = ['id','name','slug','local_name','tagline','description','culture','highlights',
                  'primary_color','accent_color','motif','hero_image_url','image_credit','image_source','latitude','longitude']

class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomType
        fields = ['id','name','description','price_per_night','max_adults','max_children','image_url','is_available']

class ResortSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    stay_type_display = serializers.CharField(source='get_stay_type_display', read_only=True)
    district = serializers.StringRelatedField()
    state = StateSerializer(source='district.state', read_only=True)
    price_from = serializers.SerializerMethodField()
    room_type_id = serializers.SerializerMethodField()
    room_types = RoomSerializer(many=True, read_only=True)
    facilities = serializers.StringRelatedField(many=True)
    class Meta:
        model = Resort
        fields = ['id','name','slug','category','category_display','stay_type','stay_type_display',
                  'rating','total_reviews','district','state','description','short_description','address','phone',
                  'image_url','is_featured','is_demo','price_from','room_type_id','room_types','latitude','longitude','facilities']
    def cheapest(self, obj):
        return next((room for room in obj.room_types.all() if room.is_available), None)
    def get_price_from(self, obj):
        room = self.cheapest(obj)
        return str(room.price_per_night) if room else None
    def get_room_type_id(self, obj):
        room = self.cheapest(obj)
        return room.pk if room else None

class PhotoSerializer(serializers.ModelSerializer):
    photo_url = serializers.CharField(read_only=True)
    class Meta:
        model = PlacePhoto
        fields = ['photo_url', 'caption', 'credit', 'source_url']

class PlaceSerializer(serializers.ModelSerializer):
    state = StateSerializer(read_only=True)
    photo_url = serializers.CharField(read_only=True)
    photos = PhotoSerializer(many=True, read_only=True)
    class Meta:
        model = TouristPlace
        fields = ['id','name','slug','state','city','category','summary','description','address',
                  'latitude','longitude','photo_url','image_credit','image_source','photos','ticket_price',
                  'ticket_label','ticket_notes','ticket_source','ticket_checked_on','opening_hours','visit_duration','official_url']


class PaymentSummarySerializer(serializers.Serializer):
    """The same representation is consumed by Flutter and website account views."""
    def to_representation(self, instance):
        from .finance_views import account_data
        return account_data(instance, self.context.get('request'))
