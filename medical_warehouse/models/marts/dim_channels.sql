{{ config(materialized='table') }}

with source_data as (
    select distinct channel_id from {{ ref('stg_messages') }}
)

select
    row_number() over (order by channel_id) as channel_key,
    channel_id as channel_name,
    case 
        when channel_id = 'CheMed12' then 'Medical Products'
        when channel_id = 'LobeliaCosmetics' then 'Cosmetics & Health'
        when channel_id = 'tikvahpharma' then 'Pharmaceuticals'
        else 'General Medicine'
    end as business_category
from source_data
