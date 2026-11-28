import duckdb
c=duckdb.connect()
c.sql("create view n as select * from 'data/notices.parquet'")
r=c.sql("""with t as (select tender_id from n group by 1 having count(*) filter(where notice_type='prior_info')>0 and count(*) filter(where notice_type='competition')>0 and count(*) filter(where notice_type='award')>0)
select n.tender_id, strftime(published_at,'%Y-%m-%d') d, notice_type, country, left(title,70), buyer_name, value, [x.tenders_received for x in awards] bids, [x.company for x in awards][1:2] co from n join t using(tender_id) where country in ('FI','SE','IE','DK','NL','NO') order by tender_id, published_at limit 60""").fetchall()
for x in r: print(x)
