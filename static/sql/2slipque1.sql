create or replace function count_persons(area_name varchar)
returns integer as
'
declare
    total integer;
begin
    select count(*) into total
    from person40
    where aname = area_name;
    return total;
end;
'language 'plpgsql';

select count_persons('Pune');