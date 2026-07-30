{{ config(materialized='table') }}

with detections as (
    select * from {{ ref('stg_image_detections') }}
),
messages as (
    select * from {{ ref('stg_messages') }}
),
channels as (
    select * from {{ ref('dim_channels') }}
)

select
    d.detection_id,
    d.message_id,
    c.channel_key,
    c.channel_name,
    c.business_category,
    d.image_path,
    d.detected_object,
    d.confidence,
    case 
        when d.confidence >= 0.80 then true 
        else false 
    end as is_high_confidence_detection,
    m.posted_at,
    m.total_views,
    m.total_forwards,
    d.detected_at
from detections d
join channels c on d.channel_name = c.channel_name
left join messages m on d.message_id = m.message_id and d.channel_name = m.channel_id
