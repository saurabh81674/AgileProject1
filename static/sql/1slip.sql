create or replace function countproject40(eid int)
returns int
as'
declare
        total int;
begin
      select count(*) into total from projemp40 where eno=eid;
	  return total;
end;
'language 'plpgsql';

select countproject40(101);