import duckdb,sys
c=duckdb.connect()
c.sql("create view n as select * from 'data/notices.parquet'")
def q(s):
    print('###',s.strip()[:80]); print(c.sql(s).fetchall() if False else c.sql(s))
q("describe n")
q("select count(*), count(distinct tender_id), min(published_at), max(published_at) from n")
q("select notice_type, count(*) from n group by 1 order by 2 desc")
q("select source, count(*) from n group by 1 order by 2 desc limit 12")
q("select country, count(*) c, count(distinct tender_id) t from n group by 1 order by 2 desc limit 15")
q("select date_trunc('month', published_at::timestamp) m, notice_type, count(*) from n group by all order by 1,2")
