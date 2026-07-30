from typing import List, Optional
from pydantic import BaseModel

class HealthStatus(BaseModel):
    status: str
    message: str
    database: str

class ChannelPerformance(BaseModel):
    channel_name: str
    business_category: str
    total_posts: int
    total_views: int
    total_forwards: int
    avg_engagement: float

class MessageSearchResult(BaseModel):
    message_id: int
    channel_id: str
    posted_at: str
    content_text: str
    contains_media: bool
    total_views: int
    total_forwards: int

class ImageDetectionSummary(BaseModel):
    detected_object: str
    total_detections: int
    avg_confidence: float
    channels: List[str]

class MedicalProductInsight(BaseModel):
    channel_name: str
    business_category: str
    detected_products: int
    high_confidence_rate: float

class EngagementTrend(BaseModel):
    message_id: int
    channel_id: str
    posted_at: str
    content_text: str
    total_views: int
    total_forwards: int
    engagement_score: float
