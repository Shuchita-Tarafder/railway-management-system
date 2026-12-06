class ServiceError(Exception):
    """A problem the person can fix; its message is shown to them."""


class PaymentError(ServiceError):
    """Wrong payment method or amount; the payment page is shown again."""
