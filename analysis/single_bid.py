"""Single-bid share in the Viran dataset. Run from the dataset folder.

Definition: one row per distinct (tender_id, lot_ref, winning company, tenders_received) among award entries that report a
bid count, so an award repeated across notices counts once. Other dedups give 33-37% (raw award rows 33.5%, adding value and
date to the key 36.6%, dropping zero counts 37.3%), so say "about a third to 37%" if the definition is questioned.
"""
import duckdb

q = """with a as (select tender_id, unnest(awards) aw from 'data/notices.parquet' where awards is not null),
b as (select distinct tender_id, aw.lot_ref lot, aw.company co, aw.tenders_received tr from a where aw.tenders_received is not null)
select count(*) n, sum(case when tr = 1 then 1 else 0 end) single from b"""
n, single = duckdb.sql(q).fetchall()[0]
print(f"single-bid: {single}/{n} = {single / n:.1%}")
