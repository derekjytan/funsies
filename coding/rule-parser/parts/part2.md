# Part 2: comparisons and AND / OR

Conditions can compare a field against a literal:

    =  !=  >  <  >=  <=

Literals are numbers (10000, 99.5) or single-quoted strings ('US'). For = and != the field and the literal may appear on either side:

    BLOCK if amount > 10000
    BLOCK if 'RU' = country
    ACCEPT if country = 'US' AND amount <= 500

Conditions combine with AND / OR, evaluated strictly LEFT TO RIGHT with NO operator precedence:

    a OR b AND c    means    (a OR b) AND c

Flag conditions from Part 1 still work and can be mixed in. String literals may contain spaces and keywords: 'Black and Decker' is one value, not three tokens.
