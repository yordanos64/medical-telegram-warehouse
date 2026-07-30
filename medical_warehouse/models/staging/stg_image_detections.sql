{{ config(materialized='view') }}

with raw_detections as (
    select * from {{ source('telegram_raw_source', 'image_detections') }}
)

select
    cast(detection_id as varchar) as detection_id,
    cast(message_id as integer) as message_id,
    cast(channel_name as varchar) as channel_name,
    cast(image_path as varchar) as image_path,
    cast(detected_object as varchar) as detected_object,
    cast(confidence as float) as confidence,
    cast(box_x1 as float) as box_x1,
    cast(box_y1 as float) as box_y1,
    cast(box_x2 as float) as box_x2,
    cast(box_y2 as float) as box_y2,
    cast(detected_at as timestamp) as detected_at
from raw_detections
where detection_id is not null
