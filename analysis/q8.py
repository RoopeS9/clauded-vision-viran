import duckdb
c=duckdb.connect()
print(c.sql("""select tender_id, notice_ref, notice_type, strftime(published_at,'%Y-%m-%d') d, left(title,110) t, cpv_codes[1:2] cpv, value, strftime(deadline,'%Y-%m-%d') dl from 'data/notices.parquet'
where (buyer_name ilike '%neumarkt%' and title ilike '%feuerwache%' and notice_type in ('competition','award')) or (buyer_name ilike '%alter do ch%' and notice_type is not null) order by buyer_name, published_at""").fetchall())
