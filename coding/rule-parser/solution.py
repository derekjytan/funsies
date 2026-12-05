class RuleProcessor:
    def __init__(self):
        pass

    def add_rule(self, rule):
        raise NotImplementedError

    def evaluate(self, transaction):
        raise NotImplementedError

    def process(self, transactions):
        raise NotImplementedError
