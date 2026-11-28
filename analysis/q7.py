import duckdb
c=duckdb.connect()
c.sql("create view n as select * from 'data/notices.parquet' where notice_type is not null")
c.sql("""create table t as select tender_id, any_value(country) cc, any_value(procedure_type) pt,
 min(published_at) filter(where notice_type='competition') comp,
 min(deadline) filter(where notice_type='competition' and deadline is not null) dl,
 min(published_at) filter(where notice_type='award') aw,
 max(value) filter(where notice_type='competition') val,
 any_value(left(cpv_codes[1],2)) filter(where notice_type='competition') cpv
 from n group by 1""")
def q(s): print('###',s[:70]); print(c.sql(s))
q("select count(*) filter(where comp is not null) calls, count(*) filter(where comp is not null and aw>comp) with_award, count(*) filter(where comp is not null and dl>comp) with_dl from t")
q("""select median(date_diff('day',comp,aw)) med, quantile_cont(date_diff('day',comp,aw),[0.1,0.25,0.75,0.9]) q from t where aw>comp""")
q("""select median(date_diff('day',comp,dl)) win_med, quantile_cont(date_diff('day',comp,dl),[0.25,0.75]) q from t where dl>comp and date_diff('day',comp,dl)<400""")
q("""select median(date_diff('day',dl,aw)) eval_med, quantile_cont(date_diff('day',dl,aw),[0.25,0.75]) q, count(*) from t where aw>dl and dl>comp""")
q("""select case when d<=30 then '0-30' when d<=60 then '31-60' when d<=90 then '61-90' when d<=120 then '91-120' when d<=180 then '121-180' when d<=270 then '181-270' when d<=365 then '271-365' else '365+' end b, count(*) from (select date_diff('day',comp,aw) d from t where aw>comp) group by 1 order by min(d)""")
q("""select cc, count(*) n, median(date_diff('day',comp,aw)) med from t where aw>comp group by 1 having n>=80 order by med""")
q("""select cpv, count(*) n, median(date_diff('day',comp,aw)) med from t where aw>comp and cpv is not null group by 1 having n>=60 order by med""")
q("""select case when val is null then 'unknown' when val<221000 then '<221k' when val<1e6 then '221k-1M' when val<5e6 then '1-5M' else '5M+' end vb, count(*) n, median(date_diff('day',comp,aw)) med from t where aw>comp group by 1 order by med""")
q("""select pt, count(*) n, median(date_diff('day',comp,aw)) med from t where aw>comp group by 1 having n>=40 order by med""")
q("""select strftime(date_trunc('quarter',comp),'%Y-%m') qtr, count(*) calls, count(*) filter(where aw>comp) awarded from t where comp>='2025-12-01' group by 1 order by 1""")
q("""select count(*) calls, count(*) filter(where aw>comp) awarded, median(date_diff('day',comp,aw)) filter(where aw>comp) med, quantile_cont(date_diff('day',comp,aw),[0.25,0.75]) filter(where aw>comp) q,
 count(*) filter(where aw>comp and date_diff('day',comp,aw)<=90)/count(*) by90, count(*) filter(where aw>comp and date_diff('day',comp,aw)<=180)/count(*) by180
 from t where comp between '2025-12-01' and '2026-03-31' and pt='open'""")
