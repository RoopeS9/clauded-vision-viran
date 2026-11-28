import duckdb
c=duckdb.connect()
c.sql("create view n as select * from 'data/notices.parquet'")
def q(s): print('###',s.strip()[:90]); print(c.sql(s))
q("select count(*), count(published_at), count(title), any_value(source), count(distinct source) from n where notice_type is null")
q("select source, count(*) from n where notice_type is null group by 1 order by 2 desc limit 5")
# monthly since Dec 2025
q("select strftime(date_trunc('month', published_at),'%Y-%m') m, count(*) filter(where notice_type='prior_info') pin, count(*) filter(where notice_type='competition') comp, count(*) filter(where notice_type='award') aw, count(*) filter(where notice_type='modification') modi, count(*) filter(where notice_type='cancellation') canc, count(*) filter (where notice_type is null) unk from n where published_at>='2025-12-01' group by 1 order by 1")
q("select count(*) filter (where published_at<'2025-12-01') from n")
# lifecycle patterns
q("""with h as (select tender_id, list(distinct coalesce(notice_type,'unknown') order by coalesce(notice_type,'unknown')) s from n group by 1)
select s, count(*) from h group by 1 order by 2 desc limit 12""")
# PIN -> competition lead time within tender
q("""with p as (select tender_id, min(published_at) filter(where notice_type='prior_info') pin, min(published_at) filter(where notice_type='competition') comp from n group by 1)
select count(*) both_, median(date_diff('day',pin,comp)) med, quantile_cont(date_diff('day',pin,comp),0.25) p25, quantile_cont(date_diff('day',pin,comp),0.75) p75 from p where pin is not null and comp is not null and comp>pin""")
q("""with p as (select tender_id, min(published_at) filter(where notice_type='prior_info') pin, min(published_at) filter(where notice_type='competition') comp from n group by 1)
select case when d<=30 then '0-30' when d<=60 then '31-60' when d<=90 then '61-90' when d<=180 then '91-180' when d<=365 then '181-365' else '>365' end b, count(*) from (select date_diff('day',pin,comp) d from p where pin is not null and comp is not null and comp>pin) group by 1 order by min(d)""")
# bids
q("""with a as (select unnest(awards) a from n where notice_type='award') select count(*) awards, count(a.tenders_received) with_bids, avg((a.tenders_received=1)::int) single_share, median(a.tenders_received) med from a""")
q("""with a as (select unnest(awards) a from n where notice_type='award') select case when a.tenders_received>=6 then '6+' else a.tenders_received::varchar end b, count(*) from a where a.tenders_received is not null and a.tenders_received>0 group by 1 order by 1""")
# contract end dates in lots
q("""with l as (select unnest(lots) l from n) select count(*) lots, count(l.contract_end) with_end, count(l.contract_duration_days) with_dur, median(l.contract_duration_days) med_dur from l""")
q("""with l as (select unnest(lots) l from n where l is not null) select strftime(date_trunc('quarter', l.contract_end::date),'%Y-Q') ||quarter(l.contract_end::date) qq, count(*) from l where l.contract_end is not null and l.contract_end::date between '2026-01-01' and '2030-12-31' group by 1 order by 1""")
# CPV top divisions
q("""with c as (select tender_id, left(unnest(cpv_codes),2) d from n where notice_type='competition') select d, count(distinct tender_id) t from c group by 1 order by 2 desc limit 12""")
# value
q("select currency, count(*), median(value) from n where value>0 group by 1 order by 2 desc limit 4")
