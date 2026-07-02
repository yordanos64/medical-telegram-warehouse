{{ config(materialized='table') }}

with messages as (
    select * from {{ ref('stg_messages') }}
),
channels as (
    select * from {{ ref('dim_channels') }}
)

select
    m.message_id,
    c.channel_key,
    m.posted_at,
    m.contains_media,
    m.total_views,
    m.total_forwards,
    (m.total_views * 0.1) + (m.total_forwards * 2.0) as engagement_score
from messages m
join channels c on m.channel_id = c.channel_name
