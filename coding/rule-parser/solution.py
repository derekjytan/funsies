# class RuleProcessor:
    # def __init__(self):
    #     pass

    # def add_rule(self, rule):
    #     raise NotImplementedError

    # def evaluate(self, transaction):
    #     raise NotImplementedError

    # def process(self, transactions):
    #     raise NotImplementedError

from ast import literal_eval
class RuleProcessor:
    def __init__(self):
        pass

    def add_rule(self, raw):
        action, condition = raw.split(" IF ", 1)
        field, value = condition.split("==", 1)
        return action.strip().upper(), field.strip(), literal_eval(value.strip())

    def evaluate(self, parsed_rules, transaction):
        for action, field, value in parsed_rules:
            if field in transaction and transaction[field] == value:
                return action
        return "ALLOW"

    def process(self, raw_rules, transactions):
        parsed_rules = [self.add_rule(raw) for raw in raw_rules]
        return [self.evaluate(parsed_rules, transaction) for transaction in transactions]