-- A combination of columns must appear only once (like a composite primary key).
{% test unique_combination(model, columns) %}
select {{ columns | join(', ') }}, count(*) as n
from {{ model }}
group by {{ columns | join(', ') }}
having count(*) > 1
{% endtest %}

-- Shares such as coverage and precision must stay between 0 and 1 (nulls are allowed: nothing to divide).
{% test share_between_0_and_1(model, columns) %}
select *
from {{ model }}
where
    {% for column in columns %}
    ({{ column }} < 0 or {{ column }} > 1){% if not loop.last %} or {% endif %}
    {% endfor %}
{% endtest %}
