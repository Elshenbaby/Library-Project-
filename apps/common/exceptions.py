class BusinessRuleError(Exception):
    """Raised by the service layer when an operation would violate a business rule.

    `rule` holds the handoff identifier (e.g. "BR-05") so views and tests can
    tell violations apart without parsing the message.
    """

    def __init__(self, message: str, rule: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.rule = rule

    def __str__(self) -> str:
        return self.message
