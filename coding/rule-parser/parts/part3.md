# Part 3: parentheses

Parentheses group sub-conditions and may nest to any depth:

    BLOCK if trusted_partner OR (fraud_flag AND amount > 100)
    BLOCK if country = 'CA' AND (amount > 500 OR (card_type = 'prepaid' AND new_card))

Outside parentheses, Part 2's left-to-right rule still applies. Parentheses inside a string literal are just characters: 'Toys (R) Us'.
