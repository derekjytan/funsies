# Part 4: NOT and IN

NOT negates the single operand that follows it (a flag, comparison or parenthesised group). It binds tighter than AND / OR:

    BLOCK if NOT verified AND amount > 1000   ->  (NOT verified) AND ...

IN tests membership in a list of literals:

    BLOCK if merchant IN ('Casino Royale', 'Crypto and Co')
    BLOCK if NOT (country IN ('US', 'CA'))
