create or replace function  sum_income_by_type(a_type varchar)
returns void
as'
declare
         total money;
begin
      if a_type<>''urban'' and a_type<>''rural'' then
	       raise notice''Invalid area type'';
	       return;
	  end if;

	  select sum(income) into total
	  from person40,area40
	  where person40.aname=area40.aname
	  and area40.area_type=a_type;
	  raise notice''total income:%'',total;
end;
'language'plpgsql';


select  sum_income_by_type('urban');

