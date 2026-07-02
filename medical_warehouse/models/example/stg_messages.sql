{{ config(materialized='view') }}

with raw_source as (
    select * from {{ source('telegram_raw_source', 'telegram_messages') }}
)

select
    cast(message_id as integer) as message_id,
    cast(channel_name as varchar) as channel_id,
    cast(message_date as timestamp) as posted_at,
    coalesce(message_text, '') as content_text,
    cast(has_media as boolean) as contains_media,
    cast(image_path as varchar) as system_image_path,
    coalesce(views, 0) as total_views,
    coalesce(forwards, 0) as total_forwards
from raw_source
where message_id is not null
