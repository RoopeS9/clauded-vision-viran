import duckdb
c=duckdb.connect()
c.sql("create view n as select * from 'data/notices.parquet'")
print(c.sql("""with p as (select tender_id, any_value(country) cc, min(published_at) filter(where notice_type='prior_info') pin, min(published_at) filter(where notice_type='competition') comp from n group by 1)
select (date_diff('day',pin,comp) between 0 and 2) near, cc='FI' fi, count(*) from p where pin is not null and comp is not null and comp>=pin group by all order by all"""))
print(c.sql("select source, notice_type, strftime(published_at,'%Y-%m-%d') from n where tender_id='01a18e30-5909-798a-a8d1-de4cd66099e0' order by published_at"))
